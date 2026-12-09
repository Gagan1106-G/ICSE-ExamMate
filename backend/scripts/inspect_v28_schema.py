import json
from pathlib import Path
p = Path("scripts/question_extraction_v28_audit.json")
data = json.loads(p.read_text(encoding="utf-8"))
print("TOP-LEVEL KEYS:")
print(list(data.keys()))
print("\nQUESTION FIELD KEYS:")
if data["questions"]:
    print(list(data["questions"][0].keys()))
print("\nSAMPLE QUESTION WITH TABLE:")
for q in data["questions"]:
    if q.get("table_data"):
        print(json.dumps(q, ensure_ascii=False, indent=2))
        break
print("\nSAMPLE QUESTION WITH VISUAL:")
for q in data["questions"]:
    if q.get("visual_region_ids"):
        print(json.dumps(q, ensure_ascii=False, indent=2))
        break
print("\nVISUAL ASSET STRUCTURE:")
print(json.dumps(data["visual_asset_audit"], ensure_ascii=False, indent=2))
print("\nV2.8 STRUCTURE INSPECTION COMPLETE")
