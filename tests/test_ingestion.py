import csv
from pathlib import Path
from src.ingestion.quotation_ingestion import ingest_quotation


def test_ingest_csv_keeps_evidence(tmp_path: Path):
    file = tmp_path / "quotes.csv"
    headers = ["quote_id", "supplier", "description", "product_type", "grade", "length", "width", "height", "quantity", "unit_price", "setup_charge", "freight", "tax_rate", "moq", "delivery_days", "valid_until"]
    row = ["Q1", "Test Supplier", "5-ply carton", "printed_corrugated_carton", "5-ply", 300, 200, 150, 500, 19, 100, 0, "18%", 100, 5, "2099-12-31"]
    with file.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(headers); w.writerow(row)
    result = ingest_quotation(file)
    assert result["valid_count"] == 1
    assert result["valid_quotes"][0].evidence["unit_price_inr"] == "row 1: unit_price = 19"
    assert result["valid_quotes"][0].tax_rate == 0.18


def test_invalid_row_goes_to_review(tmp_path: Path):
    file = tmp_path / "bad.csv"
    file.write_text("supplier,unit_price\nTest,not-a-number\n", encoding="utf-8")
    result = ingest_quotation(file)
    assert result["valid_count"] == 0
    assert result["review_count"] == 1
    assert result["review_required"][0]["issues"]


def test_ingest_xlsx(tmp_path: Path):
    import pandas as pd
    file = tmp_path / "quotes.xlsx"
    pd.DataFrame([{
        "quote_id": "QX", "supplier": "Excel Supplier", "description": "5-ply carton",
        "product_type": "printed_corrugated_carton", "grade": "5-ply",
        "length": 300, "width": 200, "height": 150, "quantity": 500,
        "unit_price": 20, "setup_charge": 0, "freight": 0, "tax_rate": 18,
        "moq": 100, "delivery_days": 4, "valid_until": "2099-12-31"
    }]).to_excel(file, index=False)
    result = ingest_quotation(file)
    assert result["valid_count"] == 1
    assert result["valid_quotes"][0].tax_rate == 0.18


def test_ingest_text_pdf(tmp_path: Path):
    from reportlab.pdfgen import canvas
    file = tmp_path / "quote.pdf"
    c = canvas.Canvas(str(file))
    lines = [
        "Quote ID: QPDF", "Supplier Name: PDF Supplier",
        "Product Description: Printed carton", "Product Type: printed_corrugated_carton",
        "Material Grade: 5-ply", "Length (mm): 300", "Width (mm): 200",
        "Height (mm): 150", "Quantity: 500", "Unit Price (INR): 20",
        "Setup Charge: 0", "Freight: 0", "Tax Rate: 18%", "MOQ: 100",
        "Delivery Days: 4", "Valid Until: 2099-12-31"
    ]
    y = 800
    for line in lines:
        c.drawString(50, y, line); y -= 25
    c.save()
    result = ingest_quotation(file)
    assert result["valid_count"] == 1
    assert result["valid_quotes"][0].supplier_name == "PDF Supplier"
