import json
from pathlib import Path
output = Path("scripts/question_table_data_v1.json")
tables = {
    "document_id": 5,
    "tables": [
        {
            "question_number": "5(i)",
            "page_number": 7,
            "visual_region_id": 764,
            "table_type": "gst_invoice",
            "headers": ["S. No.", "Item", "Price", "Rate of GST", "Discount"],
            "rows": [
                [1, "Hair oil", 1200, "18%", 100],
                [2, "Cashew nuts", 600, "12%", "—"]
            ]
        },
        {
            "question_number": "6(i)",
            "page_number": 8,
            "visual_region_id": 765,
            "table_type": "frequency_distribution",
            "headers": ["Daily income", "Number of workers (f)"],
            "rows": [
                ["200–300", 6],
                ["300–400", 10],
                ["400–500", 14],
                ["500–600", 16],
                ["600–700", 10],
                ["700–800", 4]
            ],
            "frequency_total": 60
        },
        {
            "question_number": "8(i)",
            "page_number": 10,
            "visual_region_id": 766,
            "table_type": "frequency_distribution",
            "headers": ["Marks", "Number of Students (f)"],
            "rows": [
                ["0–10", 3],
                ["10–20", 8],
                ["20–30", 14],
                ["30–40", 9],
                ["40–50", 4],
                ["50–60", 2]
            ],
            "frequency_total": 40
        },
        {
            "question_number": "10(ii)",
            "page_number": 11,
            "visual_region_id": 767,
            "table_type": "frequency_distribution",
            "headers": ["Weight (in kg)", "Number of Students"],
            "rows": [
                ["28–30", 2],
                ["30–32", 4],
                ["32–34", 10],
                ["34–36", 13],
                ["36–38", 15],
                ["38–40", 9],
                ["40–42", 5],
                ["42–44", 2]
            ],
            "frequency_total": 60
        }
    ]
}
# Validate frequency totals before saving.
for table in tables["tables"]:
    if "frequency_total" in table:
        actual = sum(row[1] for row in table["rows"])
        expected = table["frequency_total"]
        if actual != expected:
            raise ValueError(
                f'{table["question_number"]}: '
                f"expected {expected}, got {actual}"
            )
output.write_text(
    json.dumps(tables, ensure_ascii=False, indent=2),
    encoding="utf-8"
)
print("TABLE DATA VALIDATION PASSED")
for table in tables["tables"]:
    print(
        table["question_number"],
        "| Page:", table["page_number"],
        "| Region:", table["visual_region_id"],
        "| Rows:", len(table["rows"]),
        "| Frequency total:", table.get("frequency_total", "N/A")
    )
print("\nSaved:", output)
print("DATABASE UNCHANGED")
