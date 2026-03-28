"""
OM Extractor — uses Claude Sonnet via OpenRouter to extract structured data
from real estate Offering Memorandum PDFs.
"""
import io
import json
import logging
import re
from typing import Tuple

import httpx
import pdfplumber

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Deal-type-specific prompts
# ---------------------------------------------------------------------------

_GROUND_UP_PROMPT = """Extract fields from this real estate Offering Memorandum. Return ONLY valid JSON:
{
  "project_name": string or null,
  "address": string or null,
  "city": string or null,
  "state": string or null,
  "zip_code": string or null,
  "total_units": number or null,
  "total_sf": number or null,
  "purchase_price": number or null,
  "exit_cap_rate": number or null (as decimal, e.g. 0.055),
  "residential_units": [
    { "unit_type": string, "beds": number, "baths": number, "sf": number, "monthly_rent": number }
  ] or [],
  "commercial_units": [
    { "tenant_name": string, "sf": number, "monthly_rent": number }
  ] or [],
  "other_income": {
    "parking": number or null, "storage": number or null, "laundry": number or null,
    "pet_fees": number or null, "other": number or null
  },
  "operating_expenses": {
    "real_estate_taxes": number or null, "insurance": number or null,
    "utilities": number or null, "repairs_maintenance": number or null,
    "management_fee_percent": number or null (as whole number like 5),
    "reserves_per_unit": number or null
  },
  "vacancy_rate": number or null (as whole number like 5),
  "rent_growth_rate": number or null (as whole number like 3),
  "expense_growth_rate": number or null (as whole number like 2)
}

IMPORTANT: All income and expense dollar amounts MUST be ANNUAL totals. If the document shows monthly figures (e.g. from a T12 or trailing 12-month statement), multiply by 12 to convert to annual. Rents should remain as monthly_rent per unit.

If a field cannot be found in the document, set it to null. For arrays, include all items you can find. Return ONLY the JSON object, no explanation."""

_REFINANCE_PROMPT = """Extract fields from this real estate Offering Memorandum / refinance package. Return ONLY valid JSON:
{
  "project_name": string or null,
  "address": string or null,
  "city": string or null,
  "state": string or null,
  "zip_code": string or null,
  "residential_units": [
    { "unit_type": string, "beds": number, "baths": number, "sf": number, "monthly_rent": number }
  ] or [],
  "commercial_units": [
    { "tenant_name": string, "sf": number, "monthly_rent": number }
  ] or [],
  "other_income": {
    "internet": number or null, "rubs": number or null, "storage": number or null,
    "late_fees": number or null, "pet_fees": number or null, "other": number or null
  },
  "operating_expenses": {
    "real_estate_taxes": number or null, "insurance": number or null,
    "utilities": number or null, "repairs_maintenance": number or null,
    "management_fee_percent": number or null,
    "reserves_per_unit": number or null
  },
  "loan_assumptions": {
    "interest_rate": number or null (as whole number like 6.5),
    "amortization_years": number or null,
    "loan_term_years": number or null,
    "cap_rate": number or null (as whole number like 5.5),
    "ltv_percent": number or null (as whole number like 75)
  }
}

IMPORTANT: All income and expense dollar amounts MUST be ANNUAL totals. If the document shows monthly figures (e.g. from a T12 or trailing 12-month statement), multiply by 12 to convert to annual. Rents should remain as monthly_rent per unit.

If a field cannot be found in the document, set it to null. For arrays, include all items you can find. Return ONLY the JSON object, no explanation."""

_ACQUISITION_PROMPT = """Extract fields from this real estate Offering Memorandum / acquisition package. Return ONLY valid JSON:
{
  "project_name": string or null,
  "address": string or null,
  "city": string or null,
  "state": string or null,
  "zip_code": string or null,
  "residential_units": [
    { "unit_type": string, "beds": number, "baths": number, "sf": number, "monthly_rent": number }
  ] or [],
  "commercial_units": [
    { "tenant_name": string, "sf": number, "monthly_rent": number }
  ] or [],
  "other_income": {
    "internet": number or null, "rubs": number or null, "storage": number or null,
    "late_fees": number or null, "pet_fees": number or null, "other": number or null
  },
  "operating_expenses": {
    "real_estate_taxes": number or null, "insurance": number or null,
    "utilities": number or null, "repairs_maintenance": number or null,
    "management_fee_percent": number or null,
    "reserves_per_unit": number or null
  },
  "loan_assumptions": {
    "interest_rate": number or null (as whole number like 6.5),
    "amortization_years": number or null,
    "loan_term_years": number or null,
    "cap_rate": number or null (as whole number like 5.5),
    "ltv_percent": number or null (as whole number like 75)
  },
  "disposition": {
    "exit_cap_rate": number or null,
    "selling_costs_percent": number or null,
    "hold_years": number or null
  }
}

IMPORTANT: All income and expense dollar amounts MUST be ANNUAL totals. If the document shows monthly figures (e.g. from a T12 or trailing 12-month statement), multiply by 12 to convert to annual. Rents should remain as monthly_rent per unit.

If a field cannot be found in the document, set it to null. For arrays, include all items you can find. Return ONLY the JSON object, no explanation."""

_FIX_AND_FLIP_PROMPT = """Extract fields from this real estate document. Return ONLY valid JSON:
{
  "project_name": string or null,
  "address": string or null,
  "city": string or null,
  "state": string or null,
  "zip_code": string or null,
  "year_built": number or null,
  "home_sf": number or null,
  "lot_size": number or null,
  "beds": number or null,
  "baths": number or null,
  "purchase_price": number or null,
  "arv_per_sf": number or null,
  "budget_items": [
    { "name": string, "total": number }
  ] or [],
  "hold_months": number or null,
  "interest_rate": number or null (as whole number like 9.5),
  "ltc_percent": number or null (as whole number like 80),
  "ltv_percent": number or null (as whole number like 75)
}

If a field cannot be found in the document, set it to null. For arrays, include all items you can find. Return ONLY the JSON object, no explanation."""

_PROMPTS = {
    "ground_up": _GROUND_UP_PROMPT,
    "value_add": _GROUND_UP_PROMPT,
    "refinance": _REFINANCE_PROMPT,
    "acquisition": _ACQUISITION_PROMPT,
    "fix_and_flip": _FIX_AND_FLIP_PROMPT,
}


def get_prompt_for_deal_type(deal_type: str) -> str:
    """Return the extraction prompt for a given deal type."""
    prompt = _PROMPTS.get(deal_type)
    if prompt is None:
        raise ValueError(f"Unsupported deal type for OM extraction: {deal_type}")
    return prompt


def parse_json_response(content: str) -> dict:
    """Parse JSON from Claude's response, stripping ```json``` wrappers if present."""
    text = content.strip()
    # Strip markdown code fences
    match = re.search(r"```(?:json)?\s*\n?(.*?)\n?\s*```", text, re.DOTALL)
    if match:
        text = match.group(1).strip()
    return json.loads(text)


def count_fields(data: dict, prefix: str = "") -> Tuple[int, int]:
    """
    Recursively count total fields vs non-null filled fields.
    - Scalar: counts as 1 total, 1 filled if not None
    - Dict value: recurse into it
    - List value: counts as 1 total, 1 filled if length > 0
    """
    total = 0
    filled = 0
    for key, value in data.items():
        if isinstance(value, dict):
            sub_total, sub_filled = count_fields(value, prefix=f"{prefix}{key}.")
            total += sub_total
            filled += sub_filled
        elif isinstance(value, list):
            total += 1
            if len(value) > 0:
                filled += 1
        else:
            total += 1
            if value is not None:
                filled += 1
    return total, filled


async def extract_from_om(pdf_bytes: bytes, deal_type: str, api_key: str) -> dict:
    """
    Send a PDF to Claude Sonnet via OpenRouter and extract structured form data.

    Returns dict with 'extracted_data' and 'stats'.
    """
    # Extract text from PDF
    pdf_text = ""
    with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text() or ""
            # Also extract tables as structured text
            tables = page.extract_tables()
            for table in tables:
                for row in table:
                    if row:
                        page_text += "\n" + " | ".join(str(cell or "") for cell in row)
            pdf_text += page_text + "\n\n"

    if not pdf_text.strip():
        raise ValueError("Could not extract text from PDF. The document may be scanned/image-only.")

    # Truncate to ~100K chars to stay within token limits
    pdf_text = pdf_text[:100_000]

    prompt = get_prompt_for_deal_type(deal_type)
    full_prompt = f"Here is the text extracted from a real estate document:\n\n---\n{pdf_text}\n---\n\n{prompt}"

    async with httpx.AsyncClient(timeout=120.0) as client:
        response = await client.post(
            "https://openrouter.ai/api/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
            json={
                "model": "anthropic/claude-sonnet-4",
                "messages": [
                    {
                        "role": "user",
                        "content": full_prompt,
                    }
                ],
                "max_tokens": 8000,
                "temperature": 0,
            },
        )

    if response.status_code != 200:
        logger.error(f"OpenRouter API error {response.status_code}: {response.text}")
        raise RuntimeError(f"OpenRouter API returned {response.status_code}: {response.text}")

    result = response.json()
    logger.info(f"OpenRouter response keys: {list(result.keys())}")

    # Handle different response formats
    if "choices" in result:
        content = result["choices"][0]["message"]["content"]
    elif "content" in result:
        # Direct Anthropic format
        content = result["content"][0]["text"] if isinstance(result["content"], list) else result["content"]
    else:
        logger.error(f"Unexpected response format: {result}")
        raise RuntimeError(f"Unexpected response format from AI model")

    logger.info(f"Extracted content (first 200 chars): {content[:200]}")
    extracted = parse_json_response(content)

    total_fields, filled_fields = count_fields(extracted)

    result = {
        "extracted_data": extracted,
        "stats": {
            "total_fields": total_fields,
            "filled_fields": filled_fields,
        },
    }

    # Warn if less than 40% of fields were extracted
    if total_fields > 0 and filled_fields / total_fields < 0.4:
        result["warning"] = (
            f"This document doesn't appear to be a structured Offering Memorandum. "
            f"We could only extract {filled_fields} of {total_fields} fields. "
            f"Try uploading a document with a rent roll and financial summary for better results."
        )

    return result
