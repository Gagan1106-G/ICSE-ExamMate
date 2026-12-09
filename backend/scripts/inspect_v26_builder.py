from pathlib import Path
path = Path("scripts/build_question_v26.py")
source = path.read_text(encoding="utf-8")
print("V2.6 BUILDER CONFIGURATION")
print("=" * 70)
for i, line in enumerate(source.splitlines(), 1):
    if any(key in line for key in (
        "MATCHES", "UNMATCHED", "OUTPUT", "PREVIEW",
        "question_extraction_v26", "write_text", "json.dump"
    )):
        start = max(1, i - 2)
        end = min(len(source.splitlines()), i + 12)
        print(f"\n--- Lines {start}-{end} ---")
        for n in range(start, end + 1):
            print(f"{n}: {source.splitlines()[n-1]}")
