"""Read supplier quotation files and retain evidence for extracted values.

CSV/XLSX are parsed as structured tables. Text PDFs use conservative labelled
field extraction. Missing values are not guessed; they are returned as review
issues and remain None where the schema permits it.
"""
from __future__ import annotations

import csv
import re
from pathlib import Path
from typing import Any

import pandas as pd
import pdfplumber
from pydantic import ValidationError

from src.models import SupplierQuote

ALIASES = {
    "quote_id": ["quote_id", "quotation_id", "quote number", "quotation number"],
    "supplier_name": ["supplier", "supplier_name", "vendor", "vendor_name"],
    "product_description": ["product_description", "description", "item description", "product"],
    "product_type": ["product_type", "item_type"],
    "material_grade": ["material_grade", "grade", "board_grade", "material"],
    "length_mm": ["length_mm", "length"],
    "width_mm": ["width_mm", "width"],
    "height_mm": ["height_mm", "height"],
    "quantity": ["quantity", "qty", "order_quantity"],
    "unit_price_inr": ["unit_price_inr", "unit_price", "price_per_unit", "rate"],
    "setup_charge_inr": ["setup_charge_inr", "setup_charge", "tooling_charge"],
    "freight_inr": ["freight_inr", "freight", "shipping"],
    "tax_rate": ["tax_rate", "gst_rate", "tax_percent"],
    "moq": ["moq", "minimum_order_quantity"],
    "delivery_days": ["delivery_days", "lead_time_days", "lead_time"],
    "valid_until": ["valid_until", "validity_date", "quotation_valid_until"],
}

REQUIRED_FOR_MODEL = {"quote_id", "supplier_name", "product_description", "product_type", "material_grade",
                      "length_mm", "width_mm", "height_mm", "quantity", "unit_price_inr", "moq",
                      "delivery_days", "valid_until"}


def _norm_key(value: Any) -> str:
    return re.sub(r"[^a-z0-9]+", "_", str(value).strip().lower()).strip("_")


def _number(value: Any, field: str) -> Any:
    if value is None or (isinstance(value, float) and pd.isna(value)) or str(value).strip() == "":
        return None
    if isinstance(value, (int, float)):
        number = float(value)
    else:
        raw = str(value).strip().replace(",", "").replace("₹", "").replace("INR", "").strip()
        if field == "tax_rate" and raw.endswith("%"):
            number = float(raw[:-1]) / 100
        else:
            number = float(raw)
    if field == "tax_rate" and number > 1:
        number = number / 100
    if field in {"length_mm", "width_mm", "height_mm", "quantity", "moq", "delivery_days"}:
        if not number.is_integer():
            raise ValueError(f"{field} must be a whole number")
        return int(number)
    return number


def _canonicalize(row: dict[str, Any], source_file: str, row_label: str) -> tuple[dict[str, Any], list[str]]:
    raw = {_norm_key(k): v for k, v in row.items()}
    result: dict[str, Any] = {"source_file": source_file, "source_type": "quoted", "evidence": {}}
    issues: list[str] = []
    for canonical, names in ALIASES.items():
        found_key = next((name for name in names if _norm_key(name) in raw), None)
        if found_key is None:
            result[canonical] = None
            if canonical in REQUIRED_FOR_MODEL:
                issues.append(f"Missing required field: {canonical}")
            continue
        value = raw[_norm_key(found_key)]
        if value is None or (isinstance(value, float) and pd.isna(value)) or str(value).strip() == "":
            result[canonical] = None
            if canonical in REQUIRED_FOR_MODEL:
                issues.append(f"Required field is blank: {canonical}")
            continue
        try:
            if canonical in {"length_mm", "width_mm", "height_mm", "quantity", "unit_price_inr", "setup_charge_inr", "freight_inr", "tax_rate", "moq", "delivery_days"}:
                value = _number(value, canonical)
            elif canonical in {"quote_id", "supplier_name", "product_description", "product_type", "material_grade", "valid_until"}:
                value = str(value).strip()
            result[canonical] = value
            result["evidence"][canonical] = f"{row_label}: {found_key} = {str(raw[_norm_key(found_key)]).strip()}"
        except (ValueError, TypeError) as exc:
            result[canonical] = None
            issues.append(f"Invalid {canonical}: {exc}")
    return result, issues


def _read_pdf(path: Path) -> tuple[list[dict[str, Any]], str]:
    pages: list[str] = []
    with pdfplumber.open(path) as pdf:
        for page_no, page in enumerate(pdf.pages, start=1):
            pages.append(f"[Page {page_no}]\n{page.extract_text() or ''}")
    text = "\n".join(pages)
    if not text.strip():
        raise ValueError("No selectable text found. This may be a scanned PDF; OCR is not implemented yet.")
    # Labelled key/value lines, e.g. Supplier Name: ABC or Quantity: 5000
    extracted: dict[str, str] = {}
    for line in text.splitlines():
        match = re.match(r"\s*([A-Za-z][A-Za-z _()/-]{1,45})\s*[:=]\s*(.*?)\s*$", line)
        if match:
            extracted[_norm_key(match.group(1))] = match.group(2)
    return [extracted], text


def ingest_quotation(path: str | Path) -> dict[str, Any]:
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(path)
    suffix = path.suffix.lower()
    if suffix == ".csv":
        frame = pd.read_csv(path)
        rows = frame.to_dict(orient="records")
    elif suffix in {".xlsx", ".xls"}:
        frame = pd.read_excel(path)
        rows = frame.to_dict(orient="records")
    elif suffix == ".pdf":
        rows, _full_text = _read_pdf(path)
    else:
        raise ValueError("Unsupported file type. Upload CSV, XLSX, XLS, or text-based PDF.")

    valid: list[SupplierQuote] = []
    review: list[dict[str, Any]] = []
    for index, row in enumerate(rows, start=1):
        normalized, issues = _canonicalize(row, path.name, f"row {index}")
        try:
            quote = SupplierQuote.model_validate(normalized)
            valid.append(quote)
            if issues:
                review.append({"row": index, "issues": issues, "extracted": normalized})
        except ValidationError as exc:
            review.append({"row": index, "issues": issues + [e["msg"] for e in exc.errors()], "extracted": normalized})
    return {"source_file": path.name, "valid_quotes": valid, "review_required": review,
            "rows_read": len(rows), "valid_count": len(valid), "review_count": len(review)}
