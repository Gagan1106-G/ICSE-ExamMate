import json
from pathlib import Path
from pprint import pprint
path = Path("scripts/document_7_visual_table_proposal_v2.json")
with path.open("r", encoding="utf-8-sig") as f:
    data = json.load(f)
for table in data["tables"]:
    print("\nTABLE:", table.get("table_key"))
    print("FIELDS:", sorted(table.keys()))
    for key in ("cells", "rows", "data"):
        if key in table:
            print(f"\n{key.upper()}:")
            pprint(table[key], width=110)
