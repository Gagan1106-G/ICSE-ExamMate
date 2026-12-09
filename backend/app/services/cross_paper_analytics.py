"""Read-only cross-paper analytics for a student's active question extractions.

No records are created or updated. Exam years are inferred from filenames only
and are explicitly labelled as inferred in the response.
"""
from __future__ import annotations

import re
import unicodedata
from collections import Counter, defaultdict
from difflib import SequenceMatcher
from typing import Any

from fastapi import HTTPException
from sqlalchemy import and_, func, or_, select
from sqlalchemy.orm import Session

from app.models.document import Document
from app.services.subject_inference import (
    infer_documents_for_subjects, infer_topic_for_question, load_syllabus_profiles,
    paper_subject_code_hint,
)
from app.models.extracted_question import ExtractedQuestion
from app.models.question_topic_mapping import QuestionTopicMapping
from app.models.topic import Topic
from app.models.chapter import Chapter
from app.models.student import Student
from app.models.subject import Subject
from app.models.syllabus_version import SyllabusVersion
from app.services.tutor_semantic_search import cosine_similarity, embed_passages_locally

MAX_ANALYSIS_RECORDS = 500
MAX_SIMILAR_PAIRS = 30
SIMILARITY_THRESHOLD = 0.80
SEMANTIC_SIMILARITY_THRESHOLD = 0.78
MIN_SUBSTANTIVE_TEXT_CHARS = 35
MIN_SUBSTANTIVE_TOKENS = 5
STOP_WORDS = {
    "a", "an", "the", "and", "or", "of", "to", "in", "on", "at",
    "by", "for", "from", "with", "using", "use", "find", "the", "following",
    "given", "calculate", "determine", "show", "prove", "hence", "if", "is",
    "are", "was", "were", "that", "this", "it", "its", "their", "which",
    "what", "when", "where", "how", "answer", "question", "questions",
    "value", "respectively", "option", "options", "choose", "correct",
    "copy", "only", "attempt", "marks", "mark", "write", "your",
}


def normalize_question_text(value: str | None) -> str:
    """Normalize layout and punctuation while preserving mathematical values."""
    text = unicodedata.normalize("NFKC", value or "").casefold()
    text = text.replace("–", "-").replace("—", "-").replace("×", " x ")
    text = re.sub(r"(?<!\d)\.(?!\d)", " ", text)
    text = re.sub(r"\s+", " ", text)
    text = re.sub(r"[^\w.+\-/=<>%]+", " ", text, flags=re.UNICODE)
    return re.sub(r"\s+", " ", text).strip()


def _tokens(value: str) -> list[str]:
    return [
        token for token in re.findall(r"[a-z]{2,}|\d+(?:\.\d+)?", value.casefold())
        if token not in STOP_WORDS
    ]


def _analysis_text(record: dict[str, Any]) -> str:
    """Return an extracted question with its nearest meaningful parent stem."""
    return str(record.get("analysis_text") or record.get("question_text") or "")


EXAM_BOILERPLATE_PATTERNS = (
    re.compile(r"choose the correct answers? to the questions? from the given options", re.I),
    re.compile(r"do not copy the questions?[,;:]?\s*write the correct answers? only", re.I),
    re.compile(r"write the correct answers? only", re.I),
    re.compile(r"turn over", re.I),
    re.compile(r"this page is intentionally left blank", re.I),
)


def strip_exam_boilerplate(value: str | None) -> str:
    """Remove repeated examination instructions before comparing question content.

    The original extracted text is never changed. This normalized comparison copy
    prevents common MCQ instructions from making unrelated questions look alike.
    """
    text = unicodedata.normalize("NFKC", value or "")
    if any(pattern.search(text) for pattern in EXAM_BOILERPLATE_PATTERNS[:2]):
        # Those instructions typically prefix a whole MCQ block. The stored
        # individual question record is compared separately, so discard the
        # contaminated wrapper rather than letting it dominate similarity.
        text = EXAM_BOILERPLATE_PATTERNS[0].sub(" ", text, count=1)
        text = EXAM_BOILERPLATE_PATTERNS[1].sub(" ", text, count=1)
    for pattern in EXAM_BOILERPLATE_PATTERNS[2:]:
        text = pattern.sub(" ", text)
    text = re.sub(r"\bquestion\s+\d+(?:\s*\([a-zivx]+\))*\b", " ", text, flags=re.I)
    text = re.sub(r"\[[0-9]+\]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def _comparison_text(record: dict[str, Any]) -> str:
    """Cleaned substantive text used for exact/related question comparison."""
    return strip_exam_boilerplate(_analysis_text(record))


def _is_meaningful_parent_prompt(value: str | None) -> bool:
    """Whether an ancestor is a real question stem rather than a section wrapper."""
    raw = value or ""
    if any(pattern.search(raw) for pattern in EXAM_BOILERPLATE_PATTERNS[:2]):
        return False
    cleaned = normalize_question_text(strip_exam_boilerplate(raw))
    return len(cleaned) >= MIN_SUBSTANTIVE_TEXT_CHARS and len(_tokens(cleaned)) >= MIN_SUBSTANTIVE_TOKENS


def _family_key(record: dict[str, Any]) -> tuple[int, str]:
    root_number = record.get("family_question_number") or record.get("question_number") or str(record.get("question_id"))
    return int(record["document_id"]), str(root_number)


def _build_question_families(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Group extracted parent/child rows into one complete question family.

    Comparison text is assembled from each row's own extracted text, not from
    ``analysis_text`` repeatedly. ``analysis_text`` already contains parent
    context for short children; concatenating it for every child duplicated the
    parent stem and inflated semantic similarity.
    """
    grouped: dict[tuple[int, str], list[dict[str, Any]]] = defaultdict(list)
    for record in records:
        if _is_substantive_question(record):
            grouped[_family_key(record)].append(record)

    families: list[dict[str, Any]] = []
    for (document_id, family_number), members in grouped.items():
        members = sorted(
            members,
            key=lambda item: (
                0 if str(item.get("question_number")) == family_number else 1,
                str(item.get("question_number") or ""),
                int(item.get("question_id") or 0),
            ),
        )
        root = next(
            (item for item in members if str(item.get("question_number")) == family_number),
            members[0],
        )

        # Include the root stem once, then each distinct extracted subpart once.
        # Use original question_text for children to avoid repeating inherited
        # parent context that was added only for relevance/fragment validation.
        text_parts: list[str] = []
        seen_normalized: set[str] = set()
        # If subject-level filtering retained a mapped child but not its parent
        # row, the collector still carries the meaningful parent prompt here.
        if str(root.get("question_number")) != family_number and root.get("family_root_text"):
            inherited_root = strip_exam_boilerplate(str(root["family_root_text"]))
            inherited_key = normalize_question_text(inherited_root)
            if inherited_key:
                text_parts.append(inherited_root)
                seen_normalized.add(inherited_key)
        ordered_members = [root] + [item for item in members if item is not root]
        for member in ordered_members:
            raw_text = str(member.get("question_text") or "")
            cleaned = strip_exam_boilerplate(raw_text)
            normalized = normalize_question_text(cleaned)
            if not normalized or normalized in seen_normalized:
                continue
            seen_normalized.add(normalized)
            text_parts.append(cleaned)

        # In cases where the extracted root row was filtered out by a subject
        # mapping but its child retained the family root context, preserve that
        # context once. It is a fallback, never concatenated once per child.
        if not text_parts:
            fallback = strip_exam_boilerplate(_analysis_text(root))
            if fallback:
                text_parts.append(fallback)

        family_text = re.sub(r"\s+", " ", " ".join(text_parts)).strip()[:3500]

        # Prefer the root's mapping. If it has no mapping, retain the strongest
        # available member mapping but keep its original review status.
        topic_record = root if root.get("topic_title") else next(
            (item for item in members if item.get("topic_title")), root
        )
        family_marks = root.get("marks")
        if family_marks is None:
            member_marks = [int(item["marks"]) for item in members if item.get("marks") is not None]
            family_marks = max(member_marks) if member_marks else None

        family = {
            "document_id": document_id,
            "family_question_number": family_number,
            "filename": root["filename"],
            "exam_year": root.get("exam_year"),
            "exam_year_source": root.get("exam_year_source"),
            "root": root,
            "members": members,
            "family_text": family_text,
            "marks": family_marks,
            "topic_id": topic_record.get("topic_id"),
            "topic_title": topic_record.get("topic_title"),
            "chapter_title": topic_record.get("chapter_title"),
            "mapping_review_status": topic_record.get("mapping_review_status"),
            "mapping_kind": topic_record.get("mapping_kind"),
            "question_type": root.get("question_type") or next(
                (item.get("question_type") for item in members if item.get("question_type")),
                "unclassified",
            ),
            "subject_classification_source": root.get("subject_classification_source") or next(
                (item.get("subject_classification_source") for item in members if item.get("subject_classification_source")),
                None,
            ),
        }
        if family_text and len(_tokens(family_text)) >= MIN_SUBSTANTIVE_TOKENS:
            families.append(family)

    families.sort(key=lambda item: (item["document_id"], item["family_question_number"]))
    return families


def _family_summary(family: dict[str, Any]) -> dict[str, Any]:
    """Compact family metadata included with each cross-paper match."""
    return {
        "family_question_number": family["family_question_number"],
        "member_question_numbers": [
            str(member.get("question_number")) for member in family["members"]
            if member.get("question_number")
        ],
        "member_count": len(family["members"]),
    }


def _is_substantive_question(record: dict[str, Any]) -> bool:
    """Reject isolated OCR fragments and instruction-only wrappers."""
    text = normalize_question_text(_comparison_text(record))
    return len(text) >= MIN_SUBSTANTIVE_TEXT_CHARS and len(_tokens(text)) >= MIN_SUBSTANTIVE_TOKENS


def infer_year_from_filename(filename: str) -> int | None:
    """Return a year found in a filename; it is not treated as verified metadata."""
    match = re.search(r"(?<!\d)(20\d{2})(?!\d)", filename or "")
    return int(match.group(1)) if match else None


def _mapping_rank(mapping: QuestionTopicMapping) -> tuple[int, int, float]:
    """Prefer approved/direct/high-confidence mappings; rejected mappings are excluded."""
    return (
        0 if mapping.review_status == "approved" else 1,
        0 if mapping.mapping_kind == "direct" else 1,
        -(float(mapping.confidence) if mapping.confidence is not None else 0.0),
    )


def _subject_filename_matches(filename: str, subject: Subject) -> bool:
    """Recognise explicit ICSE paper codes before conservative text aliases."""
    code_hint = paper_subject_code_hint(filename, None)
    if code_hint is not None and code_hint[0] == (subject.code or "").upper():
        return True
    aliases = {subject.code, subject.name}
    code = (subject.code or "").upper()
    aliases_by_code = {
        "MAT": {"MAT", "MATH", "MATHS", "MATHEMATICS"},
        "PHY": {"PHY", "PHYSICS", "SCI1"},
        "CHE": {"CHE", "CHEM", "CHEMISTRY", "SCI2"},
        "BIO": {"BIO", "BIOLOGY", "SCI3"},
        "HIS": {"HIS", "HCG", "HCG1", "HISTORY AND CIVICS", "HISTORY & CIVICS"},
        "GEO": {"GEO", "HCG2", "GEOGRAPHY"},
        "COMP": {"COMP", "CTA", "COMPUTER", "COMPUTER APPLICATIONS"},
        "ENG-L": {"ENG1", "ENGLISH LANGUAGE"},
        "ENG-LIT": {"ENG2", "LITERATURE IN ENGLISH", "ENGLISH LITERATURE"},
        "KAN": {"KAN", "KANNADA"},
    }
    aliases.update(aliases_by_code.get(code, set()))
    haystack = (filename or "").casefold()
    for alias in aliases:
        alias = (alias or "").strip()
        if not alias:
            continue
        if re.search(rf"(?<![a-z0-9]){re.escape(alias.casefold())}(?![a-z0-9])", haystack):
            return True
    return False


def collect_active_question_records(
    db: Session,
    student: Student,
    document_ids: list[int] | None = None,
    subject_id: int | None = None,
    inferred_subjects_by_document: dict[int, dict[int, dict[str, Any]]] | None = None,
    syllabus_profiles: dict[int, dict[str, Any]] | None = None,
    include_empty_documents: bool = False,
) -> tuple[list[Document], list[dict[str, Any]]]:
    """Load active extracted questions owned by a student, optionally for one syllabus subject.

    Preferred subject attribution comes from question-topic mappings. As a fallback,
    a clearly subject-labelled filename may be included only when that document has
    no topic mapping rows at all. Those records are explicitly marked as
    filename_inference and remain unmapped; a mapping to another subject always wins.
    """
    selected_ids = list(dict.fromkeys(document_ids or []))
    document_statement = select(Document).where(
        Document.student_id == student.id,
        Document.active_question_run_id.is_not(None),
    ).order_by(Document.created_at.desc())

    if selected_ids:
        owned_ids = set(db.scalars(
            select(Document.id).where(
                Document.student_id == student.id,
                Document.id.in_(selected_ids),
            )
        ).all())
        if owned_ids != set(selected_ids):
            raise HTTPException(status_code=404, detail="One or more selected documents were not found.")
        document_statement = document_statement.where(Document.id.in_(selected_ids))

    selected_subject = None
    if subject_id is not None:
        selected_subject = db.get(Subject, subject_id)
        if selected_subject is None or not selected_subject.is_active:
            raise HTTPException(status_code=404, detail="Selected subject was not found.")

    all_documents = list(db.scalars(document_statement).all())
    if not all_documents:
        return [], []

    document_by_id = {document.id: document for document in all_documents}
    if inferred_subjects_by_document is None or syllabus_profiles is None:
        inferred_subjects_by_document, syllabus_profiles = infer_documents_for_subjects(
            db, all_documents, profiles=syllabus_profiles
        )
    run_by_document = {
        document.id: document.active_question_run_id
        for document in all_documents
        if document.active_question_run_id is not None
    }
    run_ids = list(set(run_by_document.values()))

    # Attribute documents to a subject before applying the 500-row analytics cap.
    # The old order applied LIMIT 501 across every subject first; if unrelated
    # papers had earlier IDs, later Mathematics/Computer Applications papers
    # could disappear from the question bank and practice-paper generator.
    mapped_subject_ids_by_document: dict[int, set[int]] = defaultdict(set)
    accepted_subject_ids_by_document: dict[int, set[int]] = defaultdict(set)
    mapped_document_ids: set[int] = set()
    active_pairs = [
        (document_id, run_id) for document_id, run_id in run_by_document.items()
    ]
    if active_pairs:
        active_mapping_predicates = [
            and_(
                QuestionTopicMapping.document_id == document_id,
                QuestionTopicMapping.processing_run_id == run_id,
            )
            for document_id, run_id in active_pairs
        ]
        document_mapping_rows = db.execute(
            select(
                QuestionTopicMapping.document_id,
                SyllabusVersion.subject_id,
                QuestionTopicMapping.review_status,
            )
            .join(SyllabusVersion, SyllabusVersion.id == QuestionTopicMapping.syllabus_version_id)
            .where(or_(*active_mapping_predicates))
        ).all()
        for document_id, mapped_subject_id, review_status in document_mapping_rows:
            doc_id = int(document_id)
            mapped_id = int(mapped_subject_id)
            mapped_document_ids.add(doc_id)
            mapped_subject_ids_by_document[doc_id].add(mapped_id)
            if review_status != "rejected":
                accepted_subject_ids_by_document[doc_id].add(mapped_id)

    eligible_documents = list(all_documents)
    if selected_subject is not None:
        eligible_documents = []
        for document in all_documents:
            mapped_subjects = mapped_subject_ids_by_document.get(document.id, set())
            accepted_subjects = accepted_subject_ids_by_document.get(document.id, set())
            if selected_subject.id in accepted_subjects:
                eligible_documents.append(document)
                continue
            if mapped_subjects:
                # A mapping to another subject or rejected mapping blocks a
                # filename/content guess from overriding existing review data.
                continue
            if document.subject_id is not None:
                if document.subject_id == selected_subject.id:
                    eligible_documents.append(document)
                continue
            if _subject_filename_matches(document.original_filename, selected_subject):
                eligible_documents.append(document)
                continue
            candidates = (inferred_subjects_by_document or {}).get(document.id, {})
            candidate = candidates.get(selected_subject.id)
            highest = max(candidates.values(), key=lambda item: float(item.get("score", 0))) if candidates else None
            if candidate and highest and int(highest.get("subject_id", -1)) == selected_subject.id and float(candidate.get("confidence", 0)) >= 0.62:
                eligible_documents.append(document)

        all_documents = eligible_documents
        document_by_id = {document.id: document for document in all_documents}
        run_by_document = {
            document.id: document.active_question_run_id
            for document in all_documents
            if document.active_question_run_id is not None
        }
        run_ids = list(set(run_by_document.values()))
        if not document_by_id or not run_ids:
            return (eligible_documents if include_empty_documents else []), []

    questions = db.scalars(
        select(ExtractedQuestion)
        .where(
            ExtractedQuestion.document_id.in_(document_by_id),
            ExtractedQuestion.processing_run_id.in_(run_ids),
        )
        .order_by(ExtractedQuestion.document_id, ExtractedQuestion.page_number, ExtractedQuestion.id)
        .limit(MAX_ANALYSIS_RECORDS + 1)
    ).all()
    questions = [
        question for question in questions[:MAX_ANALYSIS_RECORDS]
        if run_by_document.get(question.document_id) == question.processing_run_id
    ]
    if not questions:
        return (eligible_documents if include_empty_documents else []), []

    questions_by_key = {
        (question.document_id, question.question_number): question
        for question in questions
    }

    mapping_rows = db.execute(
        select(QuestionTopicMapping, Topic, Chapter, SyllabusVersion.subject_id)
        .join(Topic, QuestionTopicMapping.topic_id == Topic.id)
        .join(Chapter, Topic.chapter_id == Chapter.id)
        .join(SyllabusVersion, QuestionTopicMapping.syllabus_version_id == SyllabusVersion.id)
        .where(
            QuestionTopicMapping.document_id.in_(document_by_id),
            QuestionTopicMapping.processing_run_id.in_(run_ids),
            QuestionTopicMapping.extracted_question_id.in_([q.id for q in questions]),
            Chapter.syllabus_version_id == QuestionTopicMapping.syllabus_version_id,
        )
    ).all()

    mappings_by_question: dict[int, list[tuple[QuestionTopicMapping, Topic, Chapter, int]]] = defaultdict(list)
    for mapping, topic, chapter, mapped_subject_id in mapping_rows:
        # Any existing mapping, including a rejected one, blocks filename fallback.
        # Rejected mappings are not eligible for subject assignment or analytics.
        mapped_document_ids.add(mapping.document_id)
        if mapping.review_status != "rejected":
            mappings_by_question[mapping.extracted_question_id].append((mapping, topic, chapter, mapped_subject_id))

    records: list[dict[str, Any]] = []
    included_document_ids: set[int] = set()
    filename_inferred_document_ids: set[int] = set()
    for question in questions:
        document = document_by_id.get(question.document_id)
        if document is None:
            continue
        candidates_all = mappings_by_question.get(question.id, [])
        candidates = candidates_all
        classification_source = "syllabus_mapping" if candidates_all else "unmapped"

        if selected_subject is not None:
            candidates = [item for item in candidates_all if item[3] == selected_subject.id]
            if candidates:
                classification_source = "syllabus_mapping"
            elif document.id not in mapped_document_ids:
                # Explicit subject selection at upload is stronger than filename/content
                # inference, but it never overrides an existing topic mapping.
                if document.subject_id is not None:
                    if document.subject_id == selected_subject.id:
                        candidates = []
                        classification_source = "user_selected"
                    else:
                        continue
                # For documents without an explicit assignment, use filename then content.
                elif _subject_filename_matches(document.original_filename, selected_subject):
                    candidates = []
                    classification_source = "filename_inference"
                    filename_inferred_document_ids.add(document.id)
                elif selected_subject.id in (inferred_subjects_by_document or {}).get(document.id, {}):
                    candidates = []
                    classification_source = "content_inference"
                else:
                    continue
            else:
                continue

        own_text = question.question_text or ""
        chosen = min(candidates, key=lambda item: _mapping_rank(item[0])) if candidates else None
        if chosen:
            mapping, topic, chapter, _mapped_subject_id = chosen
            inferred_topic = None
        else:
            mapping, topic, chapter = None, None, None
            inferred_topic = (
                infer_topic_for_question(own_text, selected_subject.id, syllabus_profiles or {})
                if selected_subject is not None and classification_source in {"filename_inference", "content_inference", "user_selected"}
                else None
            )
            if inferred_topic:
                topic = type("InferredTopic", (), {"id": inferred_topic["topic_id"], "title": inferred_topic["topic_title"]})()
                chapter = type("InferredChapter", (), {"title": inferred_topic["chapter_title"]})()
        year = infer_year_from_filename(document.original_filename)

        # Walk upward until the nearest real question stem is found. Generic
        # section/MCQ instructions are deliberately not treated as family prompts.
        family_root = question
        cursor = question
        visited_parent_numbers: set[str] = set()
        while cursor.parent_question_number:
            parent_number = str(cursor.parent_question_number)
            if parent_number in visited_parent_numbers:
                break
            visited_parent_numbers.add(parent_number)
            parent = questions_by_key.get((question.document_id, parent_number))
            if parent is None:
                break
            if _is_meaningful_parent_prompt(parent.question_text):
                family_root = parent
                break
            cursor = parent

        root_text = family_root.question_text or ""
        analysis_text = own_text
        if family_root.id != question.id and root_text.strip():
            analysis_text = f"{root_text} {own_text}".strip()
        included_document_ids.add(document.id)
        records.append({
            "question_id": question.id,
            "document_id": document.id,
            "filename": document.original_filename,
            "document_type": document.document_type,
            "page_number": question.page_number,
            "question_number": question.question_number,
            "parent_question_number": question.parent_question_number,
            "family_question_number": family_root.question_number or question.question_number,
            "family_root_question_id": family_root.id,
            "family_root_text": root_text,
            "question_type": question.question_type,
            "marks": question.marks,
            "question_text": own_text,
            "analysis_text": analysis_text,
            "topic_title": topic.title if topic else None,
            "chapter_title": chapter.title if chapter else None,
            "mapping_review_status": mapping.review_status if mapping else ("inferred" if inferred_topic else ("unmapped" if classification_source in {"filename_inference", "content_inference"} else None)),
            "mapping_kind": mapping.mapping_kind if mapping else (inferred_topic.get("mapping_kind") if inferred_topic else None),
            "topic_id": topic.id if topic else None,
            "topic_inference_terms": inferred_topic.get("matched_terms", []) if inferred_topic else [],
            "exam_year": year,
            "exam_year_source": "filename_inference" if year else None,
            "subject_id": selected_subject.id if selected_subject else None,
            "subject_classification_source": classification_source,
        })

    if subject_id is not None:
        if include_empty_documents:
            documents = eligible_documents
        else:
            documents = [doc for doc in eligible_documents if doc.id in included_document_ids]
    else:
        documents = all_documents
    return documents, records


def get_subject_coverage(db: Session, student: Student) -> dict[str, Any]:
    """Return per-subject paper coverage plus explicit reasons for excluded uploads.

    This endpoint is diagnostic/read-only: it never changes question records or mappings.
    """
    subjects = db.scalars(
        select(Subject).where(Subject.is_active.is_(True)).order_by(Subject.display_order, Subject.name)
    ).all()
    all_student_documents = list(db.scalars(
        select(Document).where(Document.student_id == student.id).order_by(Document.created_at.desc())
    ).all())
    active_documents = [doc for doc in all_student_documents if doc.active_question_run_id is not None]
    total_active_papers = len(active_documents)
    inferred_subjects_by_document, syllabus_profiles = infer_documents_for_subjects(db, all_student_documents)

    # Build per-document counts and mapping subjects for the active question run.
    # Pair predicates are used so an old extraction run cannot be mistaken for the active one.
    active_pairs = [
        (doc.id, doc.active_question_run_id)
        for doc in active_documents
    ]
    pair_predicates = [
        and_(
            ExtractedQuestion.document_id == document_id,
            ExtractedQuestion.processing_run_id == run_id,
        )
        for document_id, run_id in active_pairs
    ]
    question_counts: dict[int, int] = defaultdict(int)
    mapping_subjects: dict[int, set[int]] = defaultdict(set)
    mapping_statuses: dict[int, list[tuple[int, str]]] = defaultdict(list)
    if pair_predicates:
        question_count_rows = db.execute(
            select(ExtractedQuestion.document_id, func.count(ExtractedQuestion.id))
            .where(or_(*pair_predicates))
            .group_by(ExtractedQuestion.document_id)
        ).all()
        question_counts = {int(document_id): int(count) for document_id, count in question_count_rows}

        mapping_rows = db.execute(
            select(QuestionTopicMapping.document_id, SyllabusVersion.subject_id, QuestionTopicMapping.review_status)
            .join(SyllabusVersion, QuestionTopicMapping.syllabus_version_id == SyllabusVersion.id)
            .where(or_(*[
                and_(
                    QuestionTopicMapping.document_id == document_id,
                    QuestionTopicMapping.processing_run_id == run_id,
                )
                for document_id, run_id in active_pairs
            ]))
        ).all()
        for document_id, mapped_subject_id, review_status in mapping_rows:
            mapping_subjects[int(document_id)].add(int(mapped_subject_id))
            mapping_statuses[int(document_id)].append((int(mapped_subject_id), str(review_status or "unknown")))

    coverage = []
    for subject in subjects:
        documents, records = collect_active_question_records(
            db=db,
            student=student,
            subject_id=subject.id,
            inferred_subjects_by_document=inferred_subjects_by_document,
            syllabus_profiles=syllabus_profiles,
        )
        included_ids = {doc.id for doc in documents}
        mapped_document_count = len({r["document_id"] for r in records if r.get("subject_classification_source") == "syllabus_mapping"})
        inferred_document_count = len({r["document_id"] for r in records if r.get("subject_classification_source") == "filename_inference"})
        content_inferred_document_count = len({r["document_id"] for r in records if r.get("subject_classification_source") == "content_inference"})
        user_selected_document_count = len({r["document_id"] for r in records if r.get("subject_classification_source") == "user_selected"})
        mapped_question_count = sum(1 for r in records if r.get("subject_classification_source") == "syllabus_mapping")
        inferred_question_count = sum(1 for r in records if r.get("subject_classification_source") == "filename_inference")
        content_inferred_question_count = sum(1 for r in records if r.get("subject_classification_source") == "content_inference")

        identified_document_ids = {
            document.id for document in all_student_documents
            if document.subject_id == subject.id or subject.id in inferred_subjects_by_document.get(document.id, {})
        }
        pending_question_extraction_count = sum(
            1 for document in all_student_documents
            if document.id in identified_document_ids and document.active_question_run_id is None
        )
        excluded_documents = []
        for document in all_student_documents:
            if document.id in included_ids:
                continue
            if document.active_question_run_id is None:
                inferred = inferred_subjects_by_document.get(document.id, {}).get(subject.id)
                if document.subject_id == subject.id:
                    reason = f"This upload was assigned to {subject.name}, but question extraction has not completed. Use Analyze questions in Papers & Materials first."
                elif inferred:
                    evidence = ", ".join(inferred.get("matched_terms", [])[:5]) or "document content"
                    reason = f"This upload appears to be {subject.name} material (content confidence {inferred['confidence']:.0%}; evidence: {evidence}), but it has no active question-extraction run. Use Analyze questions in Papers & Materials first."
                else:
                    reason = "The upload has no active question-extraction run. Use Analyze questions in Papers & Materials first; subject recognition will use its extracted content."
            elif question_counts.get(document.id, 0) == 0:
                reason = "The active question-extraction run contains no question records. The PDF is uploaded, but it is not yet available for question-family analysis."
            elif subject.id in mapping_subjects.get(document.id, set()):
                statuses = [status for mapped_id, status in mapping_statuses.get(document.id, []) if mapped_id == subject.id]
                if statuses and all(status == "rejected" for status in statuses):
                    reason = f"All stored {subject.name} topic mappings for this paper are rejected, so those questions are excluded."
                else:
                    reason = f"Question records exist, but no eligible {subject.name} question mappings were found in the active extraction run."
            elif mapping_subjects.get(document.id):
                reason = "The active question mappings classify this paper under a different syllabus subject. Review its topic mappings if that classification is incorrect."
            elif _subject_filename_matches(document.original_filename, subject):
                reason = "The active extraction contains questions and the filename identifies this subject, but the document was not included in the current analysis cap. Review the most recent extraction and report limits."
            else:
                reason = f"No {subject.name} topic mapping exists, and the filename does not clearly identify this subject. Review the document's question-topic mappings."
            excluded_documents.append({
                "document_id": document.id,
                "filename": document.original_filename,
                "reason": reason,
                "likely_subjects": [
                    {"subject_id": value["subject_id"], "subject_name": value["subject_name"], "confidence": value["confidence"], "source": value["source"], "matched_terms": value["matched_terms"]}
                    for value in sorted(inferred_subjects_by_document.get(document.id, {}).values(), key=lambda item: item["score"], reverse=True)
                ][:3],
            })

        coverage.append({
            "subject_id": subject.id,
            "subject_code": subject.code,
            "subject_name": subject.name,
            "mapped_document_count": mapped_document_count,
            "mapped_question_count": mapped_question_count,
            "filename_inferred_document_count": inferred_document_count,
            "filename_inferred_question_count": inferred_question_count,
            "content_inferred_document_count": content_inferred_document_count,
            "content_inferred_question_count": content_inferred_question_count,
            "user_selected_document_count": user_selected_document_count,
            "included_document_count": len(documents),
            "included_documents": [
                {
                    "document_id": doc.id,
                    "filename": doc.original_filename,
                    "classification_source": next((record.get("subject_classification_source") for record in records if record["document_id"] == doc.id), None),
                }
                for doc in documents
            ][:50],
            "identified_upload_document_count": len(identified_document_ids),
            "pending_question_extraction_count": pending_question_extraction_count,
            "excluded_document_count": len(excluded_documents),
            "excluded_documents": excluded_documents[:50],
        })

    return {
        "total_active_papers": int(total_active_papers),
        "total_uploaded_documents": len(all_student_documents),
        "total_processed_documents": sum(1 for doc in all_student_documents if doc.status == "processed"),
        "subjects": coverage,
        "notes": [
            "Subject coverage prefers actual question-to-topic mappings and the syllabus version's subject.",
            "When a document has no topic mappings, its extracted page content and syllabus vocabulary can be used to infer a likely subject. Such inferences are labelled and are not persisted as official mappings.",
            "Documents without an active question extraction are still shown as subject-recognized uploads with a clear next action, but are not counted as question-analysis papers until extraction succeeds.",
            "A mapping to a different subject prevents filename or content inference from overriding that subject classification.",
            "Proposed mappings are included but remain labelled proposed. Rejected mappings are excluded.",
            "Papers without an active question extraction remain visible in coverage diagnostics but are not included in question-specific analytics until extraction succeeds.",
            "Each excluded upload includes a read-only reason to make missing coverage diagnosable.",
            "Subject coverage counts use the same 500-question per-report analysis cap as the analytics endpoints.",
        ],
    }


def _occurrence(record: dict[str, Any]) -> dict[str, Any]:
    """Serialize a stored question record without changing its provenance."""
    return {
        "question_id": record.get("question_id"),
        "document_id": record["document_id"],
        "filename": record["filename"],
        "document_type": record["document_type"],
        "exam_year": record.get("exam_year"),
        "exam_year_source": record.get("exam_year_source"),
        "page_number": record["page_number"],
        "question_number": record["question_number"],
        "parent_question_number": record.get("parent_question_number"),
        "family_question_number": record.get("family_question_number") or record["question_number"],
        "family_member_question_numbers": [str(record["question_number"])],
        "family_member_count": 1,
        "question_type": record.get("question_type") or "unclassified",
        "marks": record.get("marks"),
        "topic_title": record.get("topic_title"),
        "chapter_title": record.get("chapter_title"),
        "mapping_review_status": record.get("mapping_review_status"),
        "subject_classification_source": record.get("subject_classification_source"),
        "question_text": strip_exam_boilerplate(_analysis_text(record))[:1200],
    }


def _family_occurrence(family: dict[str, Any]) -> dict[str, Any]:
    """Serialize one parent-level occurrence, including its subpart context."""
    root = family["root"]
    occurrence = _occurrence(root)
    occurrence.update({
        "question_number": family["family_question_number"],
        "family_question_number": family["family_question_number"],
        "family_member_question_numbers": [
            str(member.get("question_number")) for member in family["members"]
            if member.get("question_number")
        ],
        "family_member_count": len(family["members"]),
        "question_type": family.get("question_type") or occurrence["question_type"],
        "marks": family.get("marks"),
        "topic_title": family.get("topic_title"),
        "chapter_title": family.get("chapter_title"),
        "mapping_review_status": family.get("mapping_review_status"),
        "subject_classification_source": family.get("subject_classification_source"),
        "question_text": family["family_text"][:1200],
    })
    return occurrence


_CONCEPT_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("matrices", re.compile(r"\b(?:matrix|matrices)\b", re.I)),
    ("inequation_solving", re.compile(r"\b(?:inequation|inequality)\b|solution\s+set.{0,70}real\s+number\s+line|real\s+number\s+line", re.I)),
    ("circle_tangent", re.compile(r"\bcircle\b.{0,160}\btangent\b|\btangent\b.{0,160}\bcircle\b", re.I)),
    ("ogive", re.compile(r"\bogives?\b", re.I)),
    ("histogram", re.compile(r"\bhistograms?\b", re.I)),
    ("coordinate_intersection", re.compile(r"(?:x|y)[ -]?axis.{0,100}(?:intersect|line segment|divide)|(?:intersect|line segment).{0,100}(?:x|y)[ -]?axis", re.I)),
    ("probability", re.compile(r"\bprobability\b|\bat random\b", re.I)),
    ("quadratic_equation", re.compile(r"\bquadratic\b.{0,50}\bequation\b|\bquadratic equation\b", re.I)),
    ("arithmetic_progression", re.compile(r"arithmetic progression|\ba\.?p\.?\b", re.I)),
    ("geometric_progression", re.compile(r"geometric progression|\bg\.?p\.?\b", re.I)),
    ("ratio_proportion", re.compile(r"\bproportion\b|componendo|dividendo", re.I)),
    ("frequency_mean", re.compile(r"frequency distribution.{0,120}\bmean\b|\bmean\b.{0,120}frequency distribution", re.I)),
    ("similar_triangles", re.compile(r"similar triangles|\bsimilarity\b", re.I)),
)


def _concept_anchors(value: str) -> set[str]:
    """Return explicit mathematical-method anchors from question text."""
    return {name for name, pattern in _CONCEPT_PATTERNS if pattern.search(value or "")}


def _alpha_tokens(tokens: list[str]) -> set[str]:
    """Exclude numeric fragments so coincidentally shared values cannot prove similarity."""
    return {token for token in tokens if re.search(r"[a-z]", token) and token not in STOP_WORDS}


def _family_pair_evidence(
    left_text: str,
    right_text: str,
    left_tokens: set[str],
    right_tokens: set[str],
    semantic_score: float,
) -> tuple[bool, bool, float, list[str], list[str]]:
    """Require content anchors in addition to a semantic or lexical score.

    This blocks boilerplate-driven false positives: a high embedding score alone
    is never sufficient to claim that two examination families are related.
    """
    shared_words = left_tokens & right_tokens
    left_anchors = _concept_anchors(left_text)
    right_anchors = _concept_anchors(right_text)
    shared_anchors = sorted(left_anchors & right_anchors)
    union = left_tokens | right_tokens
    jaccard = len(shared_words) / len(union) if union else 0.0
    # Token sequence comparison is deterministic and is used only as a fallback.
    lexical_score = 0.60 * SequenceMatcher(
        None, sorted(left_tokens), sorted(right_tokens), autojunk=False
    ).ratio() + 0.40 * jaccard

    # Exact subject-method anchors (ogive, histogram, tangent-circle, etc.) are
    # stronger than shared exam words such as "value", "find" or MCQ labels.
    enough_shared_content = len(shared_words) >= 4 and jaccard >= 0.10
    content_supported = bool(shared_anchors) or enough_shared_content
    semantic_match = semantic_score >= SEMANTIC_SIMILARITY_THRESHOLD and content_supported
    lexical_match = lexical_score >= SIMILARITY_THRESHOLD and content_supported
    return semantic_match, lexical_match, lexical_score, shared_anchors, sorted(shared_words)


def build_repeated_question_report(
    records: list[dict[str, Any]],
    subject_id: int | None = None,
    subject_name: str | None = None,
) -> dict[str, Any]:
    """Compare complete question families across different uploaded papers.

    Each parent question and its subparts is represented exactly once. Common
    exam instructions are removed before normalization and embeddings. Similar
    pairs require explicit mathematical anchors or sufficient shared content;
    semantic similarity by itself is deliberately not enough.
    """
    eligible_records = [record for record in records if _is_substantive_question(record)]
    excluded_fragment_records = len(records) - len(eligible_records)
    families = _build_question_families(eligible_records)

    exact_index: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for family in families:
        normalized = normalize_question_text(family["family_text"])
        if len(normalized) >= MIN_SUBSTANTIVE_TEXT_CHARS:
            exact_index[normalized].append(family)

    exact_groups: list[dict[str, Any]] = []
    for normalized, grouped_families in exact_index.items():
        one_per_document: dict[int, dict[str, Any]] = {}
        for family in grouped_families:
            one_per_document.setdefault(family["document_id"], family)
        if len(one_per_document) < 2:
            continue
        occurrences = [_family_occurrence(family) for family in one_per_document.values()]
        occurrences.sort(key=lambda item: (item["exam_year"] or 0, item["filename"], item["question_number"]))
        exact_groups.append({
            "question_text": occurrences[0]["question_text"],
            "document_count": len(one_per_document),
            "occurrences": occurrences,
            "family_match": True,
        })
    exact_groups.sort(key=lambda item: (-item["document_count"], item["question_text"]))

    # One embedding per family, never one per child fragment.
    comparison_families = [
        family for family in families
        if len(_tokens(family["family_text"])) >= 5
        and len(family["family_text"]) >= 45
    ][:350]
    family_texts = [family["family_text"][:3500] for family in comparison_families]
    vectors, semantic_status, semantic_note = embed_passages_locally(family_texts)
    use_semantic = len(vectors) == len(comparison_families) and bool(vectors)
    token_sets = [set(_tokens(text)) for text in family_texts]
    normalized_texts = [normalize_question_text(text) for text in family_texts]

    pairs: list[dict[str, Any]] = []
    for i, left_family in enumerate(comparison_families):
        left_text = family_texts[i]
        left_tokens = token_sets[i]
        for j in range(i + 1, len(comparison_families)):
            right_family = comparison_families[j]
            if left_family["document_id"] == right_family["document_id"]:
                continue
            if normalized_texts[i] == normalized_texts[j]:
                continue
            right_text = family_texts[j]
            right_tokens = token_sets[j]
            semantic_score = cosine_similarity(vectors[i], vectors[j]) if use_semantic else 0.0
            semantic_match, lexical_match, lexical_score, shared_anchors, shared_words = _family_pair_evidence(
                left_text, right_text, left_tokens, right_tokens, semantic_score
            )
            if not semantic_match and not lexical_match:
                continue

            same_topic = bool(
                left_family.get("topic_title")
                and right_family.get("topic_title")
                and left_family["topic_title"].casefold() == right_family["topic_title"].casefold()
            )
            # A topic label is supporting metadata only; it cannot bypass the
            # content-anchor rule in _family_pair_evidence.
            method = "local_semantic" if semantic_match else "lexical"
            score = semantic_score if semantic_match else lexical_score
            reasons: list[str] = []
            if shared_anchors:
                readable = [anchor.replace("_", " ") for anchor in shared_anchors]
                reasons.append("Shared mathematical concept/method: " + ", ".join(readable) + ".")
            elif shared_words:
                reasons.append("Shared substantive question terms: " + ", ".join(shared_words[:8]) + ".")
            if same_topic:
                reasons.append(
                    f"Both families carry the topic label '{left_family['topic_title']}' "
                    f"(mapping review status: {left_family.get('mapping_review_status') or 'unverified'} / "
                    f"{right_family.get('mapping_review_status') or 'unverified'})."
                )
            reasons.append("One comparison is made per pair of question families; manual review is still required.")

            pairs.append({
                "similarity_score": round(float(score), 4),
                "similarity_method": method,
                "left": _family_occurrence(left_family),
                "right": _family_occurrence(right_family),
                "same_mapped_topic": same_topic,
                "match_reason": " ".join(reasons),
                "shared_concept_anchors": shared_anchors,
                "left_family_question_number": left_family["family_question_number"],
                "right_family_question_number": right_family["family_question_number"],
            })

    pairs.sort(key=lambda item: (
        -item["similarity_score"],
        item["left"]["filename"],
        item["right"]["filename"],
        item["left_family_question_number"],
        item["right_family_question_number"],
    ))

    return {
        "subject_id": subject_id,
        "subject_name": subject_name,
        "documents_scanned": len({item["document_id"] for item in records}),
        "total_question_records": len(records),
        "eligible_question_records": len(eligible_records),
        "excluded_fragment_records": excluded_fragment_records,
        "question_family_count": len(families),
        "exact_repeat_groups": exact_groups[:50],
        "similar_question_pairs": pairs[:MAX_SIMILAR_PAIRS],
        "similar_question_family_pairs": len(pairs),
        "similarity_threshold": SIMILARITY_THRESHOLD,
        "semantic_similarity_threshold": SEMANTIC_SIMILARITY_THRESHOLD,
        "semantic_search_status": semantic_status,
        "semantic_search_note": semantic_note,
        "notes": [
            "Only questions from each student's owned documents and active extraction runs are included.",
            "Question families combine a meaningful parent question with its extracted subparts; each family is compared once per paper.",
            "Common examination/MCQ instructions are removed from comparison text but original stored question records are never modified.",
            "Exact repeats require normalized family text to occur in at least two different uploaded papers.",
            "Similar-question pairs require shared mathematical concept anchors or sufficient shared substantive content in addition to semantic/lexical similarity.",
            "A high semantic score alone is never sufficient evidence of a related question.",
            "Similarity scores are indicators for manual review, not probabilities or proof of identical meaning.",
            "Exam years are inferred from filenames only; they are not verified exam metadata.",
            "Topic labels retain their proposed/approved/unmapped status and are not silently promoted.",
            "Question extraction is capped at 500 stored records per request for predictable response time.",
        ],
    }

def build_question_item_metrics(records: list[dict[str, Any]]) -> dict[str, Any]:
    """Count answerable leaf items separately from family/group wrappers.

    A parent row with extracted children is treated as their shared prompt, not
    a second answerable question. MCQ/group instruction rows are not MCQ items.
    Group-level marks (for example [20] on a 20-MCQ block) are reported apart
    from one-mark child items so the UI cannot confuse 20 group marks with one
    20-mark question.
    """
    wrapper_types = {"mcq_group", "question_group", "section_heading", "group_heading"}
    # Group wrappers can be instruction-only (for example "Choose the correct
    # answer...") and therefore intentionally fail the substantive-question
    # predicate. They still carry useful paper totals such as [20] and must be
    # reported separately from the individual MCQ item marks.
    group_records = [
        record for record in records
        if str(record.get("question_type") or "").casefold() in wrapper_types
    ]
    eligible = [
        record for record in records
        if (
            bool(str(record.get("question_text") or "").strip())
            if str(record.get("question_type") or "").casefold() == "mcq"
            else _is_substantive_question(record)
        )
    ]
    parent_keys = {
        (int(record["document_id"]), str(record.get("parent_question_number")))
        for record in eligible
        if record.get("parent_question_number") not in (None, "")
    }
    leaf_items = [
        record for record in eligible
        if str(record.get("question_type") or "unclassified").casefold() not in wrapper_types
        and (int(record["document_id"]), str(record.get("question_number"))) not in parent_keys
    ]
    # Preserve a useful count for older parsers which stored an entire family
    # only on its root and did not create child rows.
    if not leaf_items:
        leaf_items = [
            record for record in eligible
            if str(record.get("question_type") or "unclassified").casefold() not in wrapper_types
        ]

    type_counts: Counter[str] = Counter()
    marks_counts: Counter[str] = Counter()
    for item in leaf_items:
        type_counts[str(item.get("question_type") or "unclassified").casefold()] += 1
        if item.get("marks") is not None:
            marks_counts[f"{int(item['marks'])} marks"] += 1

    group_marks: Counter[str] = Counter()
    group_counts: Counter[str] = Counter()
    for item in group_records:
        kind = str(item.get("question_type") or "").casefold()
        group_counts[kind] += 1
        if item.get("marks") is not None:
            group_marks[f"{int(item['marks'])} marks"] += 1

    return {
        "question_item_count": len(leaf_items),
        "mcq_item_count": sum(1 for item in leaf_items if str(item.get("question_type") or "").casefold() == "mcq"),
        "question_item_type_distribution": [
            {"label": label, "count": count}
            for label, count in sorted(type_counts.items(), key=lambda item: (-item[1], item[0]))
        ],
        "question_item_marks_distribution": [
            {"label": label, "count": count}
            for label, count in sorted(marks_counts.items(), key=lambda item: (int(item[0].split()[0]), item[0]))
        ],
        "question_group_count": sum(group_counts.values()),
        "question_group_type_distribution": [
            {"label": label, "count": count}
            for label, count in sorted(group_counts.items(), key=lambda item: (-item[1], item[0]))
        ],
        "question_group_marks_distribution": [
            {"label": label, "count": count}
            for label, count in sorted(group_marks.items(), key=lambda item: (int(item[0].split()[0]), item[0]))
        ],
    }


def build_paper_analysis_report(
    documents: list[Document],
    records: list[dict[str, Any]],
    subject_id: int | None = None,
    subject_name: str | None = None,
) -> dict[str, Any]:
    """Summarize a subject's papers at both record and question-family levels."""
    eligible_records = [record for record in records if _is_substantive_question(record)]
    excluded_fragment_records = len(records) - len(eligible_records)
    families = _build_question_families(eligible_records)
    item_metrics = build_question_item_metrics(records)

    # Topic frequency, marks and question types count complete question
    # families. A five-part question is one question family, not six separate
    # independent questions for cross-paper study planning.
    topic_family_keys: dict[tuple[int | None, str, str | None, str | None], set[tuple[int, str]]] = defaultdict(set)
    topic_docs: dict[str, set[int]] = defaultdict(set)
    marks_counter: Counter[str] = Counter()
    type_counter: Counter[str] = Counter()
    year_counter: Counter[str] = Counter()

    for family in families:
        family_key = (family["document_id"], family["family_question_number"])
        if family.get("topic_title"):
            topic_key = (
                family.get("topic_id"),
                family["topic_title"],
                family.get("chapter_title"),
                family.get("mapping_review_status"),
            )
            topic_family_keys[topic_key].add(family_key)
            topic_docs[family["topic_title"]].add(family["document_id"])
        if family.get("marks") is not None:
            marks_counter[f"{int(family['marks'])} marks"] += 1
        type_counter[family.get("question_type") or "unclassified"] += 1
        if family.get("exam_year"):
            year_counter[str(family["exam_year"])] += 1

    topics = [
        {
            "topic_id": topic_id,
            "topic_title": topic,
            "chapter_title": chapter,
            "mapping_review_status": status,
            "question_count": len(keys),
        }
        for (topic_id, topic, chapter, status), keys in topic_family_keys.items()
    ]
    topics.sort(key=lambda item: (-item["question_count"], item["topic_title"]))

    per_document: list[dict[str, Any]] = []
    for document in documents:
        doc_records = [item for item in records if item["document_id"] == document.id]
        doc_eligible = [item for item in eligible_records if item["document_id"] == document.id]
        doc_families = [item for item in families if item["document_id"] == document.id]
        per_document.append({
            "document_id": document.id,
            "filename": document.original_filename,
            "document_type": document.document_type,
            "page_count": document.page_count,
            "question_count": len(doc_records),
            "eligible_question_count": len(doc_eligible),
            "excluded_fragment_count": len(doc_records) - len(doc_eligible),
            "question_family_count": len(doc_families),
            "subject_classification_source": next((
                item.get("subject_classification_source") for item in doc_records
                if item.get("subject_classification_source")
            ), None),
            "exam_year": infer_year_from_filename(document.original_filename),
            "exam_year_source": "filename_inference" if infer_year_from_filename(document.original_filename) else None,
        })
    per_document.sort(key=lambda item: (item["exam_year"] or 0, item["filename"]))

    family_occurrences = [(family, _family_occurrence(family)) for family in families]
    high_mark_questions = []
    for family, occurrence in family_occurrences:
        marks = family.get("marks")
        if marks is None or int(marks) < 4:
            continue
        high_mark_questions.append({
            "document_id": family["document_id"],
            "filename": family["filename"],
            "exam_year": family["exam_year"],
            "exam_year_source": family["exam_year_source"],
            "page_number": occurrence["page_number"],
            "question_number": family["family_question_number"],
            "family_question_number": family["family_question_number"],
            "family_member_question_numbers": occurrence["family_member_question_numbers"],
            "marks": int(marks),
            "question_text": family["family_text"][:1200],
            "topic_title": family.get("topic_title"),
            "mapping_review_status": family.get("mapping_review_status"),
            "subject_classification_source": family.get("subject_classification_source"),
        })
    high_mark_questions.sort(key=lambda item: (
        -item["marks"], -(item["exam_year"] or 0), item["filename"], item["question_number"]
    ))

    repeated_report = build_repeated_question_report(records, subject_id, subject_name)
    similar_hits: Counter[tuple[int, str]] = Counter()
    exact_docs_by_text: dict[str, set[int]] = defaultdict(set)
    for family in families:
        normalized = normalize_question_text(family["family_text"])
        if normalized:
            exact_docs_by_text[normalized].add(family["document_id"])
    for pair in repeated_report["similar_question_pairs"]:
        left_key = (pair["left"]["document_id"], pair["left_family_question_number"])
        right_key = (pair["right"]["document_id"], pair["right_family_question_number"])
        similar_hits[left_key] += 1
        similar_hits[right_key] += 1

    important_questions = []
    for family, occurrence in family_occurrences:
        reasons: list[str] = []
        marks = int(family.get("marks") or 0)
        normalized = normalize_question_text(family["family_text"])
        repeat_papers = len(exact_docs_by_text.get(normalized, set())) if normalized else 0
        topic_title = family.get("topic_title")
        topic_papers = len(topic_docs.get(topic_title, set())) if topic_title else 0
        family_key = (family["document_id"], family["family_question_number"])
        similar_count = similar_hits.get(family_key, 0)

        if marks >= 4:
            reasons.append(f"Carries {marks} marks in {family['filename']}.")
        if repeat_papers >= 2:
            reasons.append(f"The complete question-family wording appears in {repeat_papers} different uploaded papers.")
        if similar_count:
            reasons.append(f"Has {similar_count} related question-family candidate(s) in other uploaded papers; manual review is required.")
        if topic_papers >= 2:
            reasons.append(
                f"Topic '{topic_title}' appears across {topic_papers} uploaded papers "
                f"(mapping status: {family.get('mapping_review_status') or 'unmapped'})."
            )

        # Subject inference is never itself importance evidence.
        if not reasons:
            continue
        if family.get("subject_classification_source") == "filename_inference" and not topic_title:
            reasons.append("Subject was inferred from the filename; this question family still needs syllabus-topic mapping.")

        priority = min(
            100,
            min(marks, 5) * 6
            + max(0, repeat_papers - 1) * 25
            + min(similar_count, 2) * 10
            + (10 if topic_papers >= 2 else 0),
        )
        important_questions.append({
            "question_id": occurrence.get("question_id"),
            "document_id": family["document_id"],
            "filename": family["filename"],
            "exam_year": family["exam_year"],
            "exam_year_source": family["exam_year_source"],
            "page_number": occurrence["page_number"],
            "question_number": family["family_question_number"],
            "family_question_number": family["family_question_number"],
            "family_member_question_numbers": occurrence["family_member_question_numbers"],
            "family_member_count": len(family["members"]),
            "marks": family.get("marks"),
            "question_type": family.get("question_type") or "unclassified",
            "question_text": family["family_text"][:1200],
            "topic_title": topic_title,
            "mapping_review_status": family.get("mapping_review_status"),
            "subject_classification_source": family.get("subject_classification_source"),
            "review_priority_score": priority,
            "reasons": reasons,
        })
    important_questions.sort(key=lambda item: (
        -item["review_priority_score"], -(item["marks"] or 0), item["filename"], item["question_number"]
    ))

    return {
        "subject_id": subject_id,
        "subject_name": subject_name,
        "document_count": len(documents),
        "total_question_records": len(records),
        "eligible_question_records": len(eligible_records),
        "excluded_fragment_records": excluded_fragment_records,
        "question_family_count": len(families),
        **item_metrics,
        "documents": per_document,
        "topic_frequency": topics,
        "marks_distribution": [{"label": label, "count": count} for label, count in sorted(marks_counter.items())],
        "question_type_distribution": [
            {"label": label, "count": count}
            for label, count in sorted(type_counter.items(), key=lambda item: (-item[1], item[0]))
        ],
        "filename_year_distribution": [
            {"year": year, "question_records": count, "question_families": count, "year_source": "filename_inference"}
            for year, count in sorted(year_counter.items())
        ],
        "high_mark_questions": high_mark_questions[:40],
        "important_questions": important_questions[:60],
        "notes": [
            "Raw question-record counts include parent and child records; question-family counts combine each parent with its subparts.",
            "Topic frequency and important-question candidates are counted at question-family level so subparts do not inflate topic/repeat priorities.",
            "Question-item type and marks distributions count extracted answerable leaf rows; group headings and MCQ/question-group wrappers are reported separately.",
            "An MCQ group mark such as [20] is shown as a group total, not as one 20-mark answerable MCQ. MCQ children are counted one by one when extraction identifies them individually.",
            "Topic frequency uses approved/proposed syllabus mappings where available. Unmapped question text may receive a content-inferred topic suggestion; those suggestions are labelled inferred and are not saved as official mappings.",
            "Subject attribution may be inferred from the uploaded filename and extracted page content when no explicit topic mapping exists. A conflicting explicit mapping is never overridden.",
            "Marks are represented once per question family using the parent mark value, or the maximum stored member mark when the parent has none; subpart marks are not summed.",
            "Exam-year groupings are inferred from document filenames only and are not verified exam metadata.",
            "Priority scores are review aids based on observed marks, cross-paper repeats, related families and mapped-topic coverage; they are not predictions of future examination questions.",
            "Short/incomplete OCR fragments are counted for transparency but do not create independent question families or priorities.",
            "Filename-inferred papers remain included but unmapped; they do not contribute invented syllabus-topic labels.",
        ],
    }

