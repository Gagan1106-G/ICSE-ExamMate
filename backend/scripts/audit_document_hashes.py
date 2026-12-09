import sys
import hashlib
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sqlalchemy import text
from app.database.connection import engine
def calculate_sha256(file_path):
    digest = hashlib.sha256()
    with open(file_path, "rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()
with engine.connect() as conn:
    documents = conn.execute(text("""
        SELECT id, original_filename, storage_path, content_hash
        FROM documents
        ORDER BY id
    """)).mappings().all()
    print("\nDOCUMENT SHA-256 AUDIT")
    print("=" * 75)
    results = []
    errors = []
    for doc in documents:
        path = Path(doc["storage_path"])
        if not path.is_file():
            errors.append((doc["id"], str(path)))
            print(f"\nDocument {doc['id']}: FILE NOT FOUND")
            print(f"Path: {path}")
            continue
        digest = calculate_sha256(path)
        results.append((doc["id"], digest))
        print(f"\nDocument ID: {doc['id']}")
        print(f"Filename:    {doc['original_filename']}")
        print(f"File size:   {path.stat().st_size:,} bytes")
        print(f"SHA-256:     {digest}")
        print(f"DB hash:     {doc['content_hash']}")
    print("\n" + "=" * 75)
    print(f"Documents found: {len(documents)}")
    print(f"Files verified:  {len(results)}")
    print(f"Missing files:   {len(errors)}")
    groups = {}
    for document_id, digest in results:
        groups.setdefault(digest, []).append(document_id)
    print("\nDUPLICATE FILE GROUPS")
    print("-" * 75)
    duplicates = [ids for ids in groups.values() if len(ids) > 1]
    if duplicates:
        for ids in duplicates:
            print(f"Identical content: document IDs {ids}")
    else:
        print("No duplicate files found.")
    print("\nAUDIT ONLY — DATABASE WAS NOT MODIFIED.")
