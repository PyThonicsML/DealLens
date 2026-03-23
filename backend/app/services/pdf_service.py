"""
PDF proforma memo generation for DealLens.

Two public functions:
  - build_ground_up_pdf(engine_output, model, company_profile) -> BytesIO
  - build_refinance_pdf(engine_output, model, company_profile) -> BytesIO
"""

import io
import logging
import urllib.request
from datetime import date
from typing import Any, Dict, List, Optional, Union

from reportlab.lib import colors
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    HRFlowable,
    Image,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

GOLD = HexColor("#c8a960")
BLACK = colors.black
WHITE = colors.white
LIGHT_GRAY = HexColor("#f5f5f5")
MID_GRAY = HexColor("#e0e0e0")

MARGIN = 0.65 * inch
PAGE_W, PAGE_H = letter
CONTENT_W = PAGE_W - 2 * MARGIN

FONT_BODY = "Helvetica"
FONT_BOLD = "Helvetica-Bold"

# Shared table style applied to all data tables
BASE_TABLE_STYLE = TableStyle([
    ("FONTNAME", (0, 0), (-1, 0), FONT_BOLD),
    ("FONTSIZE", (0, 0), (-1, 0), 8),
    ("FONTNAME", (0, 1), (-1, -1), FONT_BODY),
    ("FONTSIZE", (0, 1), (-1, -1), 8),
    ("BACKGROUND", (0, 0), (-1, 0), GOLD),
    ("TEXTCOLOR", (0, 0), (-1, 0), WHITE),
    ("ALIGN", (1, 0), (-1, -1), "RIGHT"),
    ("ALIGN", (0, 0), (0, -1), "LEFT"),
    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ("GRID", (0, 0), (-1, -1), 0.5, MID_GRAY),
    ("TOPPADDING", (0, 0), (-1, -1), 3),
    ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ("LEFTPADDING", (0, 0), (-1, -1), 4),
    ("RIGHTPADDING", (0, 0), (-1, -1), 4),
])


def _alternating_rows(row_count: int) -> TableStyle:
    """Return a TableStyle that shades even data rows (skipping header row 0)."""
    cmds: list = []
    for i in range(1, row_count):
        if i % 2 == 0:
            cmds.append(("BACKGROUND", (0, i), (-1, i), LIGHT_GRAY))
    return TableStyle(cmds)


# ---------------------------------------------------------------------------
# Formatters
# ---------------------------------------------------------------------------

def _fmt_currency(val: Union[float, int, None]) -> str:
    if val is None:
        return "$0"
    v = float(val)
    if v < 0:
        return f"(${abs(v):,.0f})"
    return f"${v:,.0f}"


def _fmt_pct(val: Union[float, int, None]) -> str:
    if val is None:
        return "0.00%"
    return f"{float(val) * 100:.2f}%"


def _fmt_em(val: Union[float, int, None]) -> str:
    if val is None:
        return "0.00x"
    return f"{float(val):.2f}x"


# ---------------------------------------------------------------------------
# Shared builders
# ---------------------------------------------------------------------------

def _fetch_logo(url: str) -> Optional[io.BytesIO]:
    """Fetch a logo image from URL. Returns BytesIO or None on failure."""
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "DealLens-PDF/1.0"})
        with urllib.request.urlopen(req, timeout=3) as resp:
            data = resp.read()
        buf = io.BytesIO(data)
        buf.seek(0)
        return buf
    except Exception:
        logger.warning("Failed to fetch logo from %s", url, exc_info=True)
        return None


def _build_header(
    story: list,
    company_profile: Optional[Dict[str, Any]],
    deal_name: str,
    address: str,
    deal_type_label: str,
) -> None:
    """Append header elements (logo, company name, deal info) to the story."""
    styles = getSampleStyleSheet()

    # Company row — logo left, deal info right
    left_parts: list = []
    logo_img = None

    if company_profile:
        logo_url = company_profile.get("logo_url")
        if logo_url:
            logo_data = _fetch_logo(logo_url)
            if logo_data:
                logo_img = Image(logo_data, width=1.2 * inch, height=0.6 * inch)
                logo_img.hAlign = "LEFT"
                left_parts.append(logo_img)

        co_name = company_profile.get("company_name", "")
        if co_name:
            left_parts.append(
                Paragraph(
                    co_name,
                    ParagraphStyle("CoName", fontName=FONT_BOLD, fontSize=14, leading=16),
                )
            )
        tagline = company_profile.get("tagline", "")
        if tagline:
            left_parts.append(
                Paragraph(
                    tagline,
                    ParagraphStyle("Tagline", fontName=FONT_BODY, fontSize=8, leading=10, textColor=HexColor("#666666")),
                )
            )

    if not left_parts:
        left_parts.append(
            Paragraph(
                "DealLens",
                ParagraphStyle("FallbackName", fontName=FONT_BOLD, fontSize=14, leading=16),
            )
        )

    right_parts = [
        Paragraph(
            deal_name,
            ParagraphStyle("DealName", fontName=FONT_BOLD, fontSize=12, leading=14, alignment=2),
        ),
        Paragraph(
            address,
            ParagraphStyle("Address", fontName=FONT_BODY, fontSize=9, leading=11, alignment=2),
        ),
        Paragraph(
            f"{deal_type_label}  |  {date.today().strftime('%B %d, %Y')}",
            ParagraphStyle("DealMeta", fontName=FONT_BODY, fontSize=8, leading=10, alignment=2, textColor=HexColor("#666666")),
        ),
    ]

    # Use a 2-column table so left/right align naturally
    header_table = Table(
        [[left_parts, right_parts]],
        colWidths=[CONTENT_W * 0.5, CONTENT_W * 0.5],
    )
    header_table.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
    ]))
    story.append(header_table)
    story.append(Spacer(1, 6))


def _gold_divider(story: list) -> None:
    story.append(HRFlowable(width="100%", thickness=1.5, color=GOLD, spaceBefore=2, spaceAfter=8))


def _section_title(story: list, title: str) -> None:
    story.append(Spacer(1, 8))
    story.append(
        Paragraph(
            title,
            ParagraphStyle("SectionTitle", fontName=FONT_BOLD, fontSize=10, leading=12, textColor=GOLD),
        )
    )
    story.append(Spacer(1, 4))


def _footer_callback(canvas_obj: Any, doc: Any, company_profile: Optional[Dict[str, Any]]) -> None:
    """Draw footer on every page."""
    canvas_obj.saveState()
    canvas_obj.setFont(FONT_BODY, 7)
    canvas_obj.setFillColor(HexColor("#999999"))

    y = 0.4 * inch

    # Left — contact info
    left_parts: List[str] = []
    if company_profile:
        for key in ("phone", "email", "website"):
            val = company_profile.get(key)
            if val:
                left_parts.append(str(val))
    left_text = "  |  ".join(left_parts) if left_parts else ""
    canvas_obj.drawString(MARGIN, y, left_text)

    # Right — branding
    canvas_obj.drawRightString(PAGE_W - MARGIN, y, "Powered by DealLens")

    canvas_obj.restoreState()


# ---------------------------------------------------------------------------
# Ground-Up PDF
# ---------------------------------------------------------------------------

def build_ground_up_pdf(
    engine_output: Dict[str, Any],
    model: Any,
    company_profile: Optional[Dict[str, Any]] = None,
) -> io.BytesIO:
    """Generate a professional ground-up development proforma memo as PDF."""
    buf = io.BytesIO()
    db = model.dashboard

    def _footer(canvas_obj: Any, doc: Any) -> None:
        _footer_callback(canvas_obj, doc, company_profile)

    doc = SimpleDocTemplate(
        buf,
        pagesize=letter,
        leftMargin=MARGIN,
        rightMargin=MARGIN,
        topMargin=MARGIN,
        bottomMargin=MARGIN,
    )

    story: list = []

    # 1. Header
    deal_name = db.project_title or "Untitled Deal"
    address = f"{db.address}, {db.city_state_zip}" if db.address else db.city_state_zip
    _build_header(story, company_profile, deal_name, address, "GROUND-UP DEVELOPMENT")

    # 2. Gold divider
    _gold_divider(story)

    # 3. Return Metrics
    _section_title(story, "RETURN METRICS")

    metrics_data = [
        ["Project IRR", "GP IRR", "LP IRR", "Project EM", "GP EM", "LP EM"],
        [
            _fmt_pct(engine_output.get("project_irr")),
            _fmt_pct(engine_output.get("gp_irr")),
            _fmt_pct(engine_output.get("lp_irr")),
            _fmt_em(engine_output.get("project_em")),
            _fmt_em(engine_output.get("gp_em")),
            _fmt_em(engine_output.get("lp_em")),
        ],
    ]
    col_w = CONTENT_W / 6
    metrics_table = Table(metrics_data, colWidths=[col_w] * 6)
    metrics_table.setStyle(TableStyle([
        ("FONTNAME", (0, 0), (-1, 0), FONT_BOLD),
        ("FONTSIZE", (0, 0), (-1, 0), 7),
        ("FONTNAME", (0, 1), (-1, 1), FONT_BOLD),
        ("FONTSIZE", (0, 1), (-1, 1), 10),
        ("BACKGROUND", (0, 0), (-1, 0), GOLD),
        ("TEXTCOLOR", (0, 0), (-1, 0), WHITE),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("GRID", (0, 0), (-1, -1), 0.5, MID_GRAY),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    story.append(metrics_table)

    # 4. Sources & Uses
    _section_title(story, "SOURCES & USES")

    total_budget = engine_output.get("total_development_budget", 0)
    const_loan = engine_output.get("const_loan_total", 0)
    total_equity = total_budget - const_loan
    gp_equity = total_equity * (db.gp_equity_percent or 0)
    lp_equity = total_equity * (db.lp_equity_percent or 0)

    sources_data = [
        ["SOURCES", ""],
        ["Construction Loan", _fmt_currency(const_loan)],
        ["GP Equity", _fmt_currency(gp_equity)],
        ["LP Equity", _fmt_currency(lp_equity)],
        ["Total Sources", _fmt_currency(total_budget)],
    ]

    budget = db.budget
    land_total = (budget.land_purchase or 0) + (budget.carry_costs or 0) + (budget.broker_commission or 0)
    hard_total = budget.construction_base or 0

    soft_items = [
        budget.architecture, budget.engineering, budget.permits,
        budget.dd_fees, budget.impact_fees, budget.legal,
        budget.accounting, budget.construction_insurance,
        budget.re_taxes_during_construction, budget.developer_overhead,
        budget.utilities, budget.marketing, budget.lease_up_costs,
    ]
    soft_total = sum(v or 0 for v in soft_items)
    dev_fee = (budget.construction_base or 0) * (budget.developer_fee_percent or 0)
    soft_contingency = soft_total * (budget.soft_cost_contingency_percent or 0)
    soft_total += dev_fee + soft_contingency

    financing_total = sum(v or 0 for v in [
        budget.loan_origination_fees, budget.lender_legal,
        budget.interest_reserve, budget.guarantor_fee, budget.mezz_interest_reserve,
    ])

    uses_data = [
        ["USES", ""],
        ["Land", _fmt_currency(land_total)],
        ["Hard Costs", _fmt_currency(hard_total)],
        ["Soft Costs", _fmt_currency(soft_total)],
        ["Financing", _fmt_currency(financing_total)],
        ["Total Uses", _fmt_currency(total_budget)],
    ]

    half_w = CONTENT_W * 0.48
    src_table = Table(sources_data, colWidths=[half_w * 0.55, half_w * 0.45])
    src_table.setStyle(BASE_TABLE_STYLE)
    src_table.setStyle(_alternating_rows(len(sources_data)))
    # Bold total row
    src_table.setStyle(TableStyle([
        ("FONTNAME", (0, -1), (-1, -1), FONT_BOLD),
        ("LINEABOVE", (0, -1), (-1, -1), 1, BLACK),
    ]))

    use_table = Table(uses_data, colWidths=[half_w * 0.55, half_w * 0.45])
    use_table.setStyle(BASE_TABLE_STYLE)
    use_table.setStyle(_alternating_rows(len(uses_data)))
    use_table.setStyle(TableStyle([
        ("FONTNAME", (0, -1), (-1, -1), FONT_BOLD),
        ("LINEABOVE", (0, -1), (-1, -1), 1, BLACK),
    ]))

    side_by_side = Table(
        [[src_table, use_table]],
        colWidths=[CONTENT_W * 0.50, CONTENT_W * 0.50],
    )
    side_by_side.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
    ]))
    story.append(side_by_side)

    # 5. 10-Year Cash Flow
    _section_title(story, "10-YEAR CASH FLOW")

    noi_arr = engine_output.get("noi", [])
    lev_arr = engine_output.get("levered_cf", [])
    years_count = min(len(noi_arr), len(lev_arr))

    cf_header = ["Year", "NOI", "Debt Service", "CF After Debt"]
    cf_data = [cf_header]
    for y in range(years_count):
        noi_val = noi_arr[y]
        lev_val = lev_arr[y]
        ds_val = noi_val - lev_val if noi_val > 0 and lev_val < noi_val else 0
        cf_data.append([
            str(y + 1),
            _fmt_currency(noi_val),
            _fmt_currency(ds_val),
            _fmt_currency(lev_val),
        ])

    cf_col_w = CONTENT_W / 4
    cf_table = Table(cf_data, colWidths=[cf_col_w * 0.6, cf_col_w * 1.2, cf_col_w * 1.1, cf_col_w * 1.1])
    cf_table.setStyle(BASE_TABLE_STYLE)
    cf_table.setStyle(_alternating_rows(len(cf_data)))
    story.append(cf_table)

    # 6. Sensitivity Grid
    _section_title(story, "SENSITIVITY ANALYSIS  (Exit Value = NOI / Cap Rate)")

    base_noi = engine_output.get("base_noi", 0)
    base_cap = db.exit_cap_rate if db.exit_cap_rate > 0 else 0.05

    noi_adjustments = [-0.10, -0.05, 0.0, 0.05, 0.10]
    cap_adjustments = [-0.005, -0.0025, 0.0, 0.0025, 0.005]

    noi_values = [base_noi * (1 + adj) for adj in noi_adjustments]
    cap_values = [base_cap + adj for adj in cap_adjustments]

    # Header row: blank cell + cap rate labels
    sens_header = ["NOI \\ Cap Rate"] + [f"{c * 100:.2f}%" for c in cap_values]
    sens_data = [sens_header]

    for ni, noi_v in enumerate(noi_values):
        label = f"{noi_adjustments[ni] * 100:+.0f}%  ({_fmt_currency(noi_v)})"
        row = [label]
        for cap_v in cap_values:
            val = noi_v / cap_v if cap_v > 0 else 0
            row.append(_fmt_currency(val))
        sens_data.append(row)

    sens_col_w = [CONTENT_W * 0.28] + [CONTENT_W * 0.144] * 5
    sens_table = Table(sens_data, colWidths=sens_col_w)
    sens_table.setStyle(BASE_TABLE_STYLE)
    sens_table.setStyle(_alternating_rows(len(sens_data)))

    # Highlight base case cell (row 3 = index 3, col 3 = index 3)
    sens_table.setStyle(TableStyle([
        ("BACKGROUND", (3, 3), (3, 3), GOLD),
        ("TEXTCOLOR", (3, 3), (3, 3), WHITE),
        ("FONTNAME", (3, 3), (3, 3), FONT_BOLD),
    ]))
    story.append(sens_table)

    # 7. Unit Mix
    if model.rent_roll and model.rent_roll.units:
        _section_title(story, "UNIT MIX")
        um_header = ["Type", "Count", "SF / Unit", "Rent / Month"]
        um_data = [um_header]
        for u in model.rent_roll.units:
            um_data.append([
                u.type_name,
                str(u.units),
                f"{u.sf_per_unit:,.0f}",
                _fmt_currency(u.rent_per_month),
            ])
        um_col_w = CONTENT_W / 4
        um_table = Table(um_data, colWidths=[um_col_w] * 4)
        um_table.setStyle(BASE_TABLE_STYLE)
        um_table.setStyle(_alternating_rows(len(um_data)))
        story.append(um_table)

    # Build
    doc.build(story, onFirstPage=_footer, onLaterPages=_footer)
    buf.seek(0)
    return buf


# ---------------------------------------------------------------------------
# Refinance PDF
# ---------------------------------------------------------------------------

def build_refinance_pdf(
    engine_output: Dict[str, Any],
    model: Any,
    company_profile: Optional[Dict[str, Any]] = None,
) -> io.BytesIO:
    """Generate a professional refinance / stabilized proforma memo as PDF."""
    buf = io.BytesIO()
    refi = model.refinance

    def _footer(canvas_obj: Any, doc: Any) -> None:
        _footer_callback(canvas_obj, doc, company_profile)

    doc = SimpleDocTemplate(
        buf,
        pagesize=letter,
        leftMargin=MARGIN,
        rightMargin=MARGIN,
        topMargin=MARGIN,
        bottomMargin=MARGIN,
    )

    story: list = []

    # 1. Header
    prop = refi.property_info if refi.property_info else None
    deal_name = prop.property_name if prop and prop.property_name else "Untitled Deal"
    if prop:
        addr_parts = [prop.address, prop.city, prop.state, prop.zip_code]
        address = ", ".join(p for p in addr_parts if p)
    else:
        address = ""

    mode_label = "ACQUISITION" if refi.mode == "acquisition" else "DISPOSITION"
    _build_header(story, company_profile, deal_name, address, f"STABILIZED REFINANCE  —  {mode_label}")

    # 2. Gold divider
    _gold_divider(story)

    pnl = engine_output.get("pnl", {})
    loan = engine_output.get("loan_sizing", {})

    # 3. P&L Summary
    _section_title(story, "P&L SUMMARY")

    pnl_data = [
        ["Item", "Annual"],
        ["Residential GPR", _fmt_currency(pnl.get("residential_gpr"))],
        ["Commercial GPR", _fmt_currency(pnl.get("commercial_gpr"))],
        ["Other Income", _fmt_currency(pnl.get("other_income_net"))],
        ["Total EGI", _fmt_currency(pnl.get("total_egi"))],
        ["Total OpEx", _fmt_currency(pnl.get("total_opex"))],
        ["NOI", _fmt_currency(pnl.get("noi"))],
    ]
    pnl_col_w = [CONTENT_W * 0.55, CONTENT_W * 0.45]
    pnl_table = Table(pnl_data, colWidths=pnl_col_w)
    pnl_table.setStyle(BASE_TABLE_STYLE)
    pnl_table.setStyle(_alternating_rows(len(pnl_data)))
    pnl_table.setStyle(TableStyle([
        ("FONTNAME", (0, -1), (-1, -1), FONT_BOLD),
        ("LINEABOVE", (0, -1), (-1, -1), 1, BLACK),
    ]))
    story.append(pnl_table)

    # 4. Loan Sizing
    _section_title(story, "LOAN SIZING")

    constraining = loan.get("constraining_factor", "N/A")
    loan_data = [
        ["Metric", "Value"],
        ["Property Value", _fmt_currency(loan.get("property_value"))],
        ["Constraining Factor", str(constraining).upper()],
        ["Final Loan Amount", _fmt_currency(loan.get("final_loan"))],
        ["Annual Debt Service", _fmt_currency(loan.get("annual_debt_service"))],
        ["DSCR", f"{float(loan.get('actual_dscr', 0)):.2f}x"],
        ["LTV", _fmt_pct(loan.get("actual_ltv"))],
        ["Debt Yield", _fmt_pct(loan.get("actual_dy"))],
    ]
    loan_table = Table(loan_data, colWidths=pnl_col_w)
    loan_table.setStyle(BASE_TABLE_STYLE)
    loan_table.setStyle(_alternating_rows(len(loan_data)))
    story.append(loan_table)

    # 5. 5-Year Projection
    projection = engine_output.get("projection", {})
    proj_years = projection.get("years", [])
    if proj_years:
        _section_title(story, "5-YEAR PROJECTION")

        proj_header = ["Year", "NOI", "Debt Service", "CFADS", "DSCR", "Ending Balance"]
        proj_data = [proj_header]
        for yr in proj_years:
            proj_data.append([
                str(yr.get("year", "")),
                _fmt_currency(yr.get("noi")),
                _fmt_currency(yr.get("debt_service")),
                _fmt_currency(yr.get("cfads")),
                f"{float(yr.get('dscr', 0)):.2f}x",
                _fmt_currency(yr.get("ending_balance")),
            ])

        proj_col_w = CONTENT_W / 6
        proj_table = Table(proj_data, colWidths=[proj_col_w] * 6)
        proj_table.setStyle(BASE_TABLE_STYLE)
        proj_table.setStyle(_alternating_rows(len(proj_data)))
        story.append(proj_table)

    # 6. Disposition (conditional)
    disp = engine_output.get("disposition")
    if disp:
        _section_title(story, "DISPOSITION")

        disp_data = [
            ["Item", "Amount"],
            ["Gross Sale Price", _fmt_currency(disp.get("gross_sale_price"))],
            ["Selling Costs", _fmt_currency(disp.get("selling_costs"))],
            ["Net Proceeds", _fmt_currency(disp.get("net_proceeds"))],
        ]
        disp_table = Table(disp_data, colWidths=pnl_col_w)
        disp_table.setStyle(BASE_TABLE_STYLE)
        disp_table.setStyle(_alternating_rows(len(disp_data)))
        disp_table.setStyle(TableStyle([
            ("FONTNAME", (0, -1), (-1, -1), FONT_BOLD),
        ]))
        story.append(disp_table)

    # 7. Unit Mix
    has_res = refi.residential_units and len(refi.residential_units) > 0
    has_com = refi.commercial_tenants and len(refi.commercial_tenants) > 0

    if has_res or has_com:
        _section_title(story, "UNIT MIX")

    if has_res:
        story.append(
            Paragraph(
                "Residential",
                ParagraphStyle("SubHead", fontName=FONT_BOLD, fontSize=8, leading=10, spaceBefore=2, spaceAfter=2),
            )
        )
        res_header = ["Unit", "Beds", "Baths", "SF", "Rent/Mo"]
        res_data = [res_header]
        for u in refi.residential_units:
            res_data.append([
                u.unit_id,
                str(u.beds),
                str(u.baths),
                f"{u.sf:,.0f}",
                _fmt_currency(u.monthly_rent),
            ])
        res_col_w = CONTENT_W / 5
        res_table = Table(res_data, colWidths=[res_col_w] * 5)
        res_table.setStyle(BASE_TABLE_STYLE)
        res_table.setStyle(_alternating_rows(len(res_data)))
        story.append(res_table)

    if has_com:
        story.append(Spacer(1, 4))
        story.append(
            Paragraph(
                "Commercial",
                ParagraphStyle("SubHead2", fontName=FONT_BOLD, fontSize=8, leading=10, spaceBefore=2, spaceAfter=2),
            )
        )
        com_header = ["Unit", "Tenant", "SF", "Rent/Mo"]
        com_data = [com_header]
        for t in refi.commercial_tenants:
            com_data.append([
                t.unit_id,
                t.tenant_name,
                f"{t.sf:,.0f}",
                _fmt_currency(t.monthly_rent),
            ])
        com_col_w = CONTENT_W / 4
        com_table = Table(com_data, colWidths=[com_col_w] * 4)
        com_table.setStyle(BASE_TABLE_STYLE)
        com_table.setStyle(_alternating_rows(len(com_data)))
        story.append(com_table)

    # Build
    doc.build(story, onFirstPage=_footer, onLaterPages=_footer)
    buf.seek(0)
    return buf
