from types import SimpleNamespace

from app.services.subject_question_bank import _document_subject_source


def test_user_selected_subject_overrides_conflicting_mapping_evidence():
    subject = SimpleNamespace(id=10, code="MAT", name="Mathematics")
    document = SimpleNamespace(subject_id=10, original_filename="physics-paper.pdf")

    source, evidence = _document_subject_source(
        document,
        subject,
        mapped_subjects={20},
        accepted_subjects=set(),
        inferred={},
    )

    assert source == "user_selected"
    assert "subject explicitly selected during upload" in evidence


def test_explicit_assignment_does_not_leak_into_another_subject():
    subject = SimpleNamespace(id=20, code="PHY", name="Physics")
    document = SimpleNamespace(subject_id=10, original_filename="physics-paper.pdf")

    source, evidence = _document_subject_source(
        document,
        subject,
        mapped_subjects=set(),
        accepted_subjects=set(),
        inferred={20: {"confidence": 0.99, "score": 100, "source": "content_inference"}},
    )

    assert source is None
    assert evidence == []
