from pathlib import Path
import re
import json
ROOT = Path(__file__).resolve().parents[1]
SCAN_DIRS = [
    ROOT / "app",
    ROOT.parent / "frontend" / "src",
]
PATTERN = re.compile(
    r"upload|document|pdf|ocr|extract|question|answer|"
    r"llm|groq|openai|tesseract|pymupdf|fitz|pdfplumber|"
    r"embedding|vector|storage|file",
    re.IGNORECASE
)
SKIP = {
    "node_modules", "dist", "build", ".git", "__pycache__",
    ".venv", "venv", ".next"
}
EXTENSIONS = {".py", ".ts", ".tsx", ".js", ".jsx"}
print("\n========== SOURCE FILE INVENTORY ==========")
for folder in SCAN_DIRS:
    print(f"\n[{folder}]")
    if not folder.exists():
        print("Directory not found")
        continue
    files = sorted(
        p for p in folder.rglob("*")
        if p.is_file()
        and p.suffix.lower() in EXTENSIONS
        and not any(part in SKIP for part in p.parts)
    )
    print("Total source files:", len(files))
    for path in files:
        print(path.relative_to(ROOT.parent))
print("\n========== DOCUMENT / AI CODE MATCHES ==========")
total_matches = 0
for folder in SCAN_DIRS:
    if not folder.exists():
        continue
    for path in sorted(folder.rglob("*")):
        if (
            not path.is_file()
            or path.suffix.lower() not in EXTENSIONS
            or any(part in SKIP for part in path.parts)
        ):
            continue
        try:
            lines = path.read_text(encoding="utf-8", errors="ignore").splitlines()
        except OSError:
            continue
        matches = [
            (number, line.strip())
            for number, line in enumerate(lines, 1)
            if PATTERN.search(line)
        ]
        if matches:
            print(f"\n--- {path.relative_to(ROOT.parent)} ---")
            for number, line in matches[:8]:
                print(f"{number}: {line[:220]}")
                total_matches += 1
                if total_matches >= 180:
                    print("\nMATCH OUTPUT LIMIT REACHED")
                    break
        if total_matches >= 180:
            break
    if total_matches >= 180:
        break
print("\nTotal displayed matching lines:", total_matches)
print("\n========== BACKEND DEPENDENCIES ==========")
for name in ("requirements.txt", "pyproject.toml"):
    path = ROOT / name
    if path.exists():
        print(f"\n--- {name} ---")
        print(path.read_text(encoding="utf-8", errors="ignore")[:12000])
print("\n========== FRONTEND DEPENDENCIES ==========")
package_file = ROOT.parent / "frontend" / "package.json"
if package_file.exists():
    try:
        package = json.loads(package_file.read_text(encoding="utf-8"))
        print(json.dumps({
            "dependencies": package.get("dependencies", {}),
            "devDependencies": package.get("devDependencies", {})
        }, indent=2))
    except Exception as error:
        print("Could not read package.json:", error)
print("\n========== AUDIT FINISHED ==========")
