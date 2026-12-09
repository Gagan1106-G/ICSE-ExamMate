import json
from pathlib import Path
from collections import Counter
ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "scripts" / "question_extraction_v27_document_5_preview.json"
OUT_JSON = ROOT / "scripts" / "question_extraction_v28_audit.json"
OUT_MD = ROOT / "scripts" / "question_extraction_v28_audit.md"
data = json.loads(SOURCE.read_text(encoding="utf-8"))
questions = data["questions"]
unmatched = data["unmatched_visual_assets"]
expected = {
    504: "1(iii)",
    529: "1(vi)",
    584: "2(iii)",
    619: "4(iii)",
    640: "5(iii)",
    669: "7(iii)",
    763: "9(iii)"
}
question_map = {q["question_number"]: q for q in questions}
visuals = []
table_count = 0
question_types = Counter()
for q in questions:
    if q.get("table_data"):
        table_count += 1
    question_types[q.get("question_type", "unclassified")] += 1
    for visual in q.get("visual_assets", []):
        rid = visual["visual_region_id"]
        visuals.append({
            "region_id": rid,
            "question_number": q["question_number"],
            "page_number": visual.get("page_number"),
            "asset_id": visual.get("visual_asset_id"),
            "source_file": visual.get("source_file"),
            "review_status": "pending_manual_question_association_review"
        })
for asset in unmatched:
    visuals.append({
        "region_id": asset["visual_region_id"],
        "question_number": None,
        "page_number": asset.get("page_number"),
        "asset_id": asset.get("visual_asset_id"),
        "source_file": asset.get("source_file"),
        "review_status": "unmatched_pending_review"
    })
visuals.sort(key=lambda x: x["region_id"])
actual = {
    v["region_id"]: v["question_number"]
    for v in visuals
    if v["question_number"] is not None
}
assert len(questions) == 75
assert table_count == 4
assert actual == expected
assert len(visuals) == 8
assert len({v["region_id"] for v in visuals}) == 8
audit = {
    "version": "V2.8",
    "document_id": 5,
    "source_preview": SOURCE.name,
    "database_modified": False,
    "summary": {
        "question_count": len(questions),
        "questions_with_tables": table_count,
        "mapped_visual_assets": len(actual),
        "unmatched_visual_assets": len(unmatched),
        "total_visual_assets": len(visuals)
    },
    "question_type_counts": dict(question_types),
    "visual_asset_audit": visuals,
    "questions": [
        {
            "question_number": q["question_number"],
            "parent_question_number": q.get("parent_question_number"),
            "subpart": q.get("subpart"),
            "page_number": q.get("page_number"),
            "question_type": q.get("question_type"),
            "marks": q.get("marks"),
            "question_text": q.get("question_text"),
            "table_data": q.get("table_data"),
            "visual_region_ids": [
                v["visual_region_id"]
                for v in q.get("visual_assets", [])
            ]
        }
        for q in questions
    ]
}
OUT_JSON.write_text(
    json.dumps(audit, ensure_ascii=False, indent=2),
    encoding="utf-8"
)
lines = [
    "# ICSE Mathematics Paper — V2.8 Audit",
    "",
    "## Summary",
    "",
    f"- Document ID: 5",
    f"- Questions: {len(questions)}",
    f"- Questions with tables: {table_count}",
    f"- Mapped visual assets: {len(actual)}",
    f"- Unmatched visual assets: {len(unmatched)}",
    f"- Database modified: No",
    "",
    "## Visual asset association review",
    "",
    "| Region | Page | Question | Review status |",
    "|---:|---:|---|---|"
]
for v in visuals:
    question = v["question_number"] or "UNMATCHED"
    lines.append(
        f'| {v["region_id"]} | {v["page_number"]} | '
        f'{question} | {v["review_status"]} |'
    )
lines += ["", "## Question-by-question review", ""]
for q in questions:
    number = q["question_number"]
    lines += [
        f'### {number}',
        f'- Page: {q.get("page_number")}',
        f'- Type: {q.get("question_type")}',
        f'- Marks: {q.get("marks")}',
        f'- Parent: {q.get("parent_question_number")}',
        f'- Subpart: {q.get("subpart")}',
        f'- Visual regions: {", ".join(map(str, [v["visual_region_id"] for v in q.get("visual_assets", [])])) or "None"}',
        "",
        q.get("question_text") or "*No extracted question text*",
        ""
    ]
    if q.get("table_data"):
        lines += [
            "**Linked table data:**",
            "```json",
            json.dumps(q["table_data"], ensure_ascii=False, indent=2),
            "```",
            ""
        ]
OUT_MD.write_text("\n".join(lines), encoding="utf-8")
print("V2.8 AUDIT CREATED")
print("=" * 60)
print("Questions:", len(questions))
print("Questions with tables:", table_count)
print("Mapped visual assets:", len(actual))
print("Unmatched visual assets:", len(unmatched))
print("Total visual assets:", len(visuals))
print()
print("JSON:", OUT_JSON)
print("Markdown:", OUT_MD)
print()
print("Database modified: NO")
print("V2.7 preview modified: NO")
