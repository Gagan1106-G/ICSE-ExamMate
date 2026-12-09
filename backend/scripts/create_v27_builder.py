from pathlib import Path
source = Path("scripts/build_question_v26.py")
target = Path("scripts/build_question_v27.py")
code = source.read_text(encoding="utf-8")
old_mapping = '''# Provisional matches based on the page content and diagram review.
# Region 669 is deliberately left unmatched pending page 8 verification.
MATCHES = {
    504: "1(iii)",
    529: "1(vi)",
    584: "2(iii)",
    619: "4(iii)",
    640: "5(iii)",
    691: "7(iii)",
    763: "9(iii)"
}
UNMATCHED = [669]'''
new_mapping = '''# V2.7: corrected diagram mappings after page-level verification.
MATCHES = {
    504: "1(iii)",
    529: "1(vi)",
    584: "2(iii)",
    619: "4(iii)",
    640: "5(iii)",
    669: "7(iii)",
    763: "9(iii)"
}
UNMATCHED = [691]'''
if code.count(old_mapping) != 1:
    raise RuntimeError("Expected V2.6 mapping block was not found exactly once.")
code = code.replace(old_mapping, new_mapping)
code = code.replace(
    'question_extraction_v26_document_5_preview.json',
    'question_extraction_v27_document_5_preview.json'
)
code = code.replace("V2.6", "V2.7")
target.write_text(code, encoding="utf-8")
print("Created:", target.resolve())
print("V2.6 builder unchanged.")
