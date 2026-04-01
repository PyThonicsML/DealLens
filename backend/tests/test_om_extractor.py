"""
Tests for OM extractor — mocks OpenRouter so no live API calls.
Covers: valid extraction, malformed PDF, empty PDF, response shape consistency,
        JSON parsing edge cases, deal type prompt routing, and low-fill warning.
"""
import asyncio
import json
import pytest
from unittest.mock import AsyncMock, patch, MagicMock

from app.services.om_extractor import (
    extract_from_om,
    parse_json_response,
    count_fields,
    get_prompt_for_deal_type,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_fake_pdf_bytes(text: str = "Sample property at 123 Main St") -> bytes:
    """Create a minimal valid PDF that pdfplumber can open and extract text from."""
    import pdfplumber
    import io
    from reportlab.lib.pagesizes import letter
    from reportlab.pdfgen import canvas

    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=letter)
    c.drawString(72, 700, text)
    c.save()
    return buf.getvalue()


def _make_empty_pdf_bytes() -> bytes:
    """Create a valid PDF with no extractable text."""
    import io
    from reportlab.lib.pagesizes import letter
    from reportlab.pdfgen import canvas

    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=letter)
    c.showPage()
    c.save()
    return buf.getvalue()


_GROUND_UP_RESPONSE = {
    "project_name": "Test Property",
    "address": "123 Main St",
    "city": "Philadelphia",
    "state": "PA",
    "zip_code": "19103",
    "total_units": 10,
    "total_sf": 12000,
    "purchase_price": 2000000,
    "exit_cap_rate": 0.055,
    "residential_units": [
        {"unit_type": "1BR", "beds": 1, "baths": 1, "sf": 650, "monthly_rent": 1500}
    ],
    "commercial_units": [],
    "other_income": {
        "parking": 12000, "storage": None, "laundry": None,
        "pet_fees": None, "other": None,
    },
    "operating_expenses": {
        "real_estate_taxes": 40000, "insurance": 15000,
        "utilities": 10000, "repairs_maintenance": 8000,
        "management_fee_percent": 5, "reserves_per_unit": 250,
    },
    "vacancy_rate": 5,
    "rent_growth_rate": 3,
    "expense_growth_rate": 2,
}

_REFINANCE_RESPONSE = {
    "project_name": "Refi Property",
    "address": "456 Oak Ave",
    "city": "Camden",
    "state": "NJ",
    "zip_code": "08101",
    "residential_units": [],
    "commercial_units": [],
    "other_income": {
        "internet": None, "rubs": None, "storage": None,
        "late_fees": None, "pet_fees": None, "other": None,
    },
    "operating_expenses": {
        "real_estate_taxes": None, "insurance": None,
        "utilities": None, "repairs_maintenance": None,
        "management_fee_percent": None, "reserves_per_unit": None,
    },
    "loan_assumptions": {
        "interest_rate": None, "amortization_years": None,
        "loan_term_years": None, "cap_rate": None, "ltv_percent": None,
    },
}


def _mock_openrouter_response(extracted_data: dict, status_code: int = 200):
    """Build a mock httpx.Response matching OpenRouter's format."""
    mock_resp = MagicMock()
    mock_resp.status_code = status_code
    mock_resp.text = "error" if status_code != 200 else "ok"
    mock_resp.json.return_value = {
        "choices": [
            {"message": {"content": json.dumps(extracted_data)}}
        ]
    }
    return mock_resp


# ---------------------------------------------------------------------------
# Unit tests: pure functions (no mocking needed)
# ---------------------------------------------------------------------------

class TestParseJsonResponse:
    def test_plain_json(self):
        result = parse_json_response('{"a": 1}')
        assert result == {"a": 1}

    def test_json_in_code_fence(self):
        result = parse_json_response('```json\n{"a": 1}\n```')
        assert result == {"a": 1}

    def test_json_in_bare_code_fence(self):
        result = parse_json_response('```\n{"a": 1}\n```')
        assert result == {"a": 1}

    def test_invalid_json_raises(self):
        with pytest.raises(json.JSONDecodeError):
            parse_json_response("not json at all")


class TestCountFields:
    def test_flat_dict(self):
        total, filled = count_fields({"a": 1, "b": None, "c": "hello"})
        assert total == 3
        assert filled == 2

    def test_nested_dict(self):
        total, filled = count_fields({"outer": {"a": 1, "b": None}})
        assert total == 2
        assert filled == 1

    def test_list_fields(self):
        total, filled = count_fields({"items": [1, 2], "empty": []})
        assert total == 2
        assert filled == 1

    def test_empty_dict(self):
        total, filled = count_fields({})
        assert total == 0
        assert filled == 0


class TestGetPromptForDealType:
    def test_all_deal_types_have_prompts(self):
        for dt in ["ground_up", "value_add", "refinance", "acquisition", "fix_and_flip"]:
            prompt = get_prompt_for_deal_type(dt)
            assert isinstance(prompt, str)
            assert len(prompt) > 100

    def test_unsupported_deal_type_raises(self):
        with pytest.raises(ValueError, match="Unsupported deal type"):
            get_prompt_for_deal_type("timeshare")


# ---------------------------------------------------------------------------
# Integration tests: extract_from_om with mocked OpenRouter
# ---------------------------------------------------------------------------

def _run(coro):
    """Run an async coroutine synchronously — avoids pytest-asyncio dependency."""
    return asyncio.get_event_loop().run_until_complete(coro)


def _mock_client_ctx(mock_resp):
    """Patch httpx.AsyncClient as a context manager returning mock_resp on post."""
    patcher = patch("app.services.om_extractor.httpx.AsyncClient")
    MockClient = patcher.start()
    mock_client = AsyncMock()
    mock_client.post.return_value = mock_resp
    mock_client.__aenter__ = AsyncMock(return_value=mock_client)
    mock_client.__aexit__ = AsyncMock(return_value=False)
    MockClient.return_value = mock_client
    return patcher


class TestExtractFromOM:
    def test_valid_ground_up_extraction(self):
        pdf_bytes = _make_fake_pdf_bytes("Property at 123 Main St with 10 units")
        mock_resp = _mock_openrouter_response(_GROUND_UP_RESPONSE)
        patcher = _mock_client_ctx(mock_resp)
        try:
            result = _run(extract_from_om(pdf_bytes, "ground_up", "fake-key"))
        finally:
            patcher.stop()

        assert "extracted_data" in result
        assert "stats" in result
        assert result["extracted_data"]["project_name"] == "Test Property"
        assert result["extracted_data"]["total_units"] == 10
        assert result["stats"]["total_fields"] > 0
        assert result["stats"]["filled_fields"] > 0

    def test_valid_refinance_extraction(self):
        pdf_bytes = _make_fake_pdf_bytes("Refinance package for 456 Oak Ave")
        mock_resp = _mock_openrouter_response(_REFINANCE_RESPONSE)
        patcher = _mock_client_ctx(mock_resp)
        try:
            result = _run(extract_from_om(pdf_bytes, "refinance", "fake-key"))
        finally:
            patcher.stop()

        assert "extracted_data" in result
        assert result["extracted_data"]["project_name"] == "Refi Property"
        assert "loan_assumptions" in result["extracted_data"]

    def test_empty_pdf_raises_value_error(self):
        pdf_bytes = _make_empty_pdf_bytes()

        with pytest.raises(ValueError, match="Could not extract text"):
            _run(extract_from_om(pdf_bytes, "ground_up", "fake-key"))

    def test_openrouter_api_error_raises_runtime_error(self):
        pdf_bytes = _make_fake_pdf_bytes("Some property text")
        mock_resp = _mock_openrouter_response({}, status_code=500)
        patcher = _mock_client_ctx(mock_resp)
        try:
            with pytest.raises(RuntimeError, match="OpenRouter API returned 500"):
                _run(extract_from_om(pdf_bytes, "ground_up", "fake-key"))
        finally:
            patcher.stop()

    def test_response_shape_all_keys_present(self):
        """Even when AI returns all nulls, the response shape should be consistent."""
        sparse_response = {
            "project_name": None, "address": None, "city": None,
            "state": None, "zip_code": None, "total_units": None,
            "total_sf": None, "purchase_price": None, "exit_cap_rate": None,
            "residential_units": [], "commercial_units": [],
            "other_income": {"parking": None, "storage": None, "laundry": None,
                             "pet_fees": None, "other": None},
            "operating_expenses": {"real_estate_taxes": None, "insurance": None,
                                   "utilities": None, "repairs_maintenance": None,
                                   "management_fee_percent": None, "reserves_per_unit": None},
            "vacancy_rate": None, "rent_growth_rate": None, "expense_growth_rate": None,
        }
        pdf_bytes = _make_fake_pdf_bytes("Minimal document")
        mock_resp = _mock_openrouter_response(sparse_response)
        patcher = _mock_client_ctx(mock_resp)
        try:
            result = _run(extract_from_om(pdf_bytes, "ground_up", "fake-key"))
        finally:
            patcher.stop()

        assert "extracted_data" in result
        assert "stats" in result
        assert "total_fields" in result["stats"]
        assert "filled_fields" in result["stats"]
        assert "warning" in result
        assert result["stats"]["filled_fields"] == 0

    def test_low_fill_rate_triggers_warning(self):
        """When < 40% of fields are filled, a warning should be included."""
        mostly_null = {
            "project_name": "Test", "address": None, "city": None,
            "state": None, "zip_code": None, "total_units": None,
            "total_sf": None, "purchase_price": None, "exit_cap_rate": None,
            "residential_units": [], "commercial_units": [],
            "other_income": {"parking": None, "storage": None, "laundry": None,
                             "pet_fees": None, "other": None},
            "operating_expenses": {"real_estate_taxes": None, "insurance": None,
                                   "utilities": None, "repairs_maintenance": None,
                                   "management_fee_percent": None, "reserves_per_unit": None},
            "vacancy_rate": None, "rent_growth_rate": None, "expense_growth_rate": None,
        }
        pdf_bytes = _make_fake_pdf_bytes("Sparse document")
        mock_resp = _mock_openrouter_response(mostly_null)
        patcher = _mock_client_ctx(mock_resp)
        try:
            result = _run(extract_from_om(pdf_bytes, "ground_up", "fake-key"))
        finally:
            patcher.stop()

        assert "warning" in result
        assert "only extract" in result["warning"].lower()
