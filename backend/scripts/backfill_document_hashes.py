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
with engine.begin() as conn:
    documents = conn.execute(text("""
        SELECT id, original_filename, storage_path, content_hash
        FROM documents
        ORDER BY id
    """)).mappings().all()
    if not documents:
        raise RuntimeError("No documents found.")
    calculated = []
    # Validate every file before updating anything.
    for doc in documents:
        path = Path(doc["storage_path"])
        if not path.is_file():
            raise FileNotFoundError(
                f"Document {doc['id']} file missing: {path}"
            )
        digest = calculate_sha256(path)
        if doc["content_hash"] and doc["content_hash"] != digest:
            raise RuntimeError(
                f"Existing hash mismatch for document {doc['id']}. "
                "No updates performed."
            )
        calculated.append((doc["id"], digest))
    # Update only after all files pass validation.
    for document_id, digest in calculated:
        conn.execute(
            text("""
                UPDATE documents
                SET content_hash = :digest
                WHERE id = :document_id
                  AND (
                      content_hash IS NULL
                      OR content_hash = :digest
                  )
            """),
            {
                "digest": digest,
                "document_id": document_id,
            },
        )
    print("\nSHA-256 BACKFILL RESULTS")
    print("=" * 65)
    for document_id, digest in calculated:
        print(f"Document {document_id}: {digest}")
    verified = conn.execute(text("""
        SELECT COUNT(*)
        FROM documents
        WHERE content_hash IS NOT NULL
    """)).scalar_one()
    print("\nDocuments with hashes:", verified)
    print("Total documents:", len(documents))
    if verified != len(documents):
        raise RuntimeError("Hash verification count mismatch.")
print("\nBACKFILL COMPLETED SUCCESSFULLY.")
