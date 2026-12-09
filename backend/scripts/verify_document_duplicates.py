import hashlib
from pathlib import Path
from collections import defaultdict
paths = [
    Path(r"C:\Users\admin\Downloads\ICSE-ExamMate\backend\storage\documents\3\2af0d7aae6894f9c9f04c6c4e45a2e52.pdf"),
    Path(r"C:\Users\admin\Downloads\ICSE-ExamMate\backend\storage\documents\3\72f1dee80e2444c2a638ded0410b021f.pdf"),
    Path(r"C:\Users\admin\Downloads\ICSE-ExamMate\backend\storage\documents\3\953b45668ccc426cb1c3ff4590842048.pdf"),
    Path(r"C:\Users\admin\Downloads\ICSE-ExamMate\backend\storage\documents\4\bc129f4aeb4b4b988324eeec9e60396b.pdf"),
    Path(r"C:\Users\admin\Downloads\ICSE-ExamMate\backend\storage\documents\4\d5c7b52f1c444141857f38edee11f370.pdf")
]
groups = defaultdict(list)
print("PDF CONTENT VERIFICATION")
print("=" * 65)
for index, path in enumerate(paths, start=1):
    if not path.exists():
        print(f"File {index}: MISSING - {path}")
        continue
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    groups[digest].append(path.name)
    print(f"File {index}: {path.name}")
    print("SHA256:", digest)
    print()
print("IDENTICAL CONTENT GROUPS")
print("=" * 65)
for digest, filenames in groups.items():
    print("Hash:", digest)
    print("Files:", filenames)
    print("Count:", len(filenames))
    print()
print("VERIFICATION COMPLETE — NO DATABASE CHANGES")
