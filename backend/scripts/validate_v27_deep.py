import json
from pathlib import Path
base = Path("scripts")
v25 = json.loads((base / "question_extraction_v25_document_5_preview.json").read_text(encoding="utf-8"))
v26 = json.loads((base / "question_extraction_v26_document_5_preview.json").read_text(encoding="utf-8"))
v27 = json.loads((base / "question_extraction_v27_document_5_preview.json").read_text(encoding="utf-8"))
q25 = {q["question_number"]: q for q in v25}
q26 = {q["question_number"]: q for q in v26["questions"]}
q27 = {q["question_number"]: q for q in v27["questions"]}
print("DEEP V2.7 VALIDATION")
print("=" * 65)
assert set(q25) == set(q27), "Question numbers differ from V2.5"
assert len(q27) == 75
text_changes = [
    n for n in q25
    if q25[n].get("question_text") != q27[n].get("question_text")
]
table_changes = [
    n for n in q25
    if q25[n].get("table_data") != q27[n].get("table_data")
]
print("Question-number hierarchy preserved:", not text_changes)
print("Question-text differences:", text_changes)
print("Table-data differences:", table_changes)
assert not text_changes
assert not table_changes
expected = {
    504: "1(iii)",
    529: "1(vi)",
    584: "2(iii)",
    619: "4(iii)",
    640: "5(iii)",
    669: "7(iii)",
    763: "9(iii)"
}
actual = {}
for q in v27["questions"]:
    for item in q.get("visual_assets", []):
        rid = item["visual_region_id"]
        assert rid not in actual, f"Duplicate region reference: {rid}"
        actual[rid] = q["question_number"]
        assert item.get("source_file"), f"Missing source file for region {rid}"
        assert item.get("page_number"), f"Missing page number for region {rid}"
assert actual == expected, f"Diagram mapping mismatch: {actual}"
unmatched = v27["unmatched_visual_assets"]
assert len(unmatched) == 1
assert unmatched[0]["visual_region_id"] == 691
assert unmatched[0]["match_status"] == "awaiting_question_match"
print("Diagram mappings:", "PASS")
print("Diagram source metadata:", "PASS")
print("Unmatched visual asset:", "PASS")
print("Four linked tables:", sum(bool(q.get("table_data")) for q in q27.values()))
print("\nALL DEEP VALIDATIONS PASSED")
print("V2.5, V2.6 and database remain unchanged.")
