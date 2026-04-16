"""Dynamic Excel export — Ground-Up deal type.

Generates institutional-grade .xlsx workbooks with live formulas. Analysts can
edit input cells and see downstream cash flow, debt service, and IRR recalculate
natively in Excel.

Phase 1 scope: Ground-Up deals only. Methodology toggles are frozen at export
time (the workbook is a snapshot of the selected methodology — change toggles,
re-export).

Entry point: `from app.services.excel_export.generator import generate_workbook`
"""
