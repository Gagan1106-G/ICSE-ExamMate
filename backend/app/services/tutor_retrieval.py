"""Student-scoped hybrid retrieval over active document and question records.

Keyword retrieval remains the default. Optional semantic retrieval uses a local
FastEmbed model and does not send document text to a hosted embedding service.
No database tables or records are created or modified by this service.
"""

import re
from collections import Counter, defaultdict

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.connection import settings
from app.models.chapter import Chapter
from app.models.document import Document, DocumentPage
from app.models.extracted_question import ExtractedQuestion
from app.models.question_topic_mapping import QuestionTopicMapping
from app.models.student import Student
from app.models.subject import Subject
from app.models.syllabus_version import SyllabusVersion
from app.models.topic import Topic
from app.services.tutor_semantic_search import semantic_search_candidates


STOP_WORDS = {
    "a", "an", "and", "are", "as", "at", "be", "because", "been", "but",
    "by", "can", "could", "did", "do", "does", "for", "from", "give", "how",
    "i", "in", "into", "is", "it", "its", "may", "me", "my", "of", "on",
    "or", "our", "please", "should", "show", "tell", "that", "the", "their",
    "them", "there", "these", "this", "to", "us", "was", "we", "what", "when",
    "where", "which", "who", "why", "will", "with", "would", "you", "your",
    "explain", "understand", "meaning", "chapter", "topic", "question", "questions",
}

TOKEN_RE = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9'-]{1,39}")

# Words that are common across many unrelated school questions. They are useful
# for ranking after a candidate has a meaningful anchor, but should not by
# themselves make a question look relevant to a detailed query.
GENERIC_MATCH_TERMS = {
    "number", "numbers", "area", "areas", "point", "points", "line",
    "lines", "ratio", "ratios", "value", "values", "total", "size",
    "output", "result", "results", "two", "one", "given", "find",
    "calculate", "calculation", "compute", "show", "determine",
    "students", "order", "orders",
}


def _terms(text: str) -> list[str]:
    """Extract useful search terms while retaining their original word forms."""
    raw = TOKEN_RE.findall((text or "").lower())
    return [term for term in raw if term not in STOP_WORDS and len(term) > 2]


def _term_variants(term: str) -> tuple[str, ...]:
    """Return conservative singular/plural variants for an English token."""
    variants = {term}

    # Irregular -ix / -ices pair: matrix <-> matrices.
    if term.endswith("rices") and len(term) > 5:
        variants.add(term[:-5] + "rix")
        return tuple(sorted(variants, key=lambda value: (value != term, len(value))))
    if term.endswith("trix") and len(term) > 4:
        variants.add(term[:-4] + "trices")
        return tuple(sorted(variants, key=lambda value: (value != term, len(value))))

    # Common consonant + y / -ies pair: study <-> studies.
    if term.endswith("ies") and len(term) > 4:
        variants.add(term[:-3] + "y")
        return tuple(sorted(variants, key=lambda value: (value != term, len(value))))
    if term.endswith("y") and len(term) > 3 and term[-2] not in "aeiou":
        variants.add(term[:-1] + "ies")
        return tuple(sorted(variants, key=lambda value: (value != term, len(value))))

    # Common -es plurals whose singular drops -es: classes, boxes, churches.
    if term.endswith(("ches", "shes", "sses", "xes", "zes")) and len(term) > 4:
        variants.add(term[:-2])
        return tuple(sorted(variants, key=lambda value: (value != term, len(value))))

    # Regular -s plurals. Avoid words where trailing s is usually lexical.
    if (
        term.endswith("s")
        and not term.endswith(("ss", "us", "is", "ics", "ous", "sis"))
        and len(term) > 3
    ):
        variants.add(term[:-1])

    return tuple(sorted(variants, key=lambda value: (value != term, len(value))))


def _query_counts(query: str) -> Counter:
    """Normalize query word forms and add conservative maths-domain aliases.

    In a mathematics query, an array being multiplied and whose order is asked
    about is commonly a matrix. The alias is deliberately context-gated so an
    ordinary programming/collection query does not automatically become a
    matrix search. Generic "number(s)" wording is down-weighted in this specific
    pattern because it otherwise retrieves unrelated statistics questions.
    """
    counts: Counter = Counter()
    for token in _terms(query):
        variants = _term_variants(token)
        canonical = min(variants, key=lambda value: (len(value), value))
        counts[canonical] += 1

    array_context = bool({"array", "arrays"} & set(_terms(query)))
    math_context_terms = {
        "multiply", "multiplied", "multiplying", "multiplication",
        "product", "products", "order", "dimension", "dimensions",
        "rows", "columns",
    }
    has_math_context = bool(math_context_terms & set(_terms(query)))

    if array_context and has_math_context:
        # Consolidate singular/plural occurrences into a single concept signal.
        counts.pop("number", None)
        counts.pop("size", None)
        counts.pop("output", None)
        counts["matrix"] = max(1, counts.get("matrix", 0))
        counts["product"] = max(1, counts.get("product", 0))

    return counts


def _is_topic_browse_query(query_counts: Counter) -> bool:
    """Recognize short topic-discovery prompts rather than detailed questions.

    Topic mappings are useful for prompts such as "explain probability". They
    are not enough evidence for a specific question containing entities,
    conditions, or operations (for example, a family-selection problem).
    """
    return 0 < len(query_counts) <= 2


def _is_histogram_intent(query: str) -> bool:
    """Detect queries explicitly asking about a histogram.

    This is intentionally narrow. A query that only says "frequency
    distribution" must still be allowed to retrieve mean/frequency-table
    questions; only an explicit histogram request activates this stricter gate.
    """
    query_terms = set(_terms(query))
    return bool({"histogram", "histograms"} & query_terms)


def _has_histogram_evidence(text: str) -> bool:
    """Require explicit histogram wording for detailed histogram requests.

    Generic frequency-distribution language is insufficient because it also
    appears in questions asking for the mean using the step-deviation method.
    """
    return any(
        _count_word_occurrences(text or "", term) > 0
        for term in ("histogram", "histograms")
    )


def _strong_query_terms(query_counts: Counter) -> set[str]:
    return {term for term in query_counts if term not in GENERIC_MATCH_TERMS}


def _matched_strong_terms(
    text: str,
    query_counts: Counter,
    variants_by_term: dict[str, tuple[str, ...]],
) -> set[str]:
    """Return discriminative query concepts actually present in question text."""
    matched: set[str] = set()
    for term in _strong_query_terms(query_counts):
        if any(
            _count_word_occurrences(text or "", variant) > 0
            for variant in variants_by_term.get(term, (term,))
        ):
            matched.add(term)
    return matched


def _required_anchor_count(query_counts: Counter) -> int:
    """Require two content anchors for detailed queries with several concepts."""
    strong_count = len(_strong_query_terms(query_counts))
    return 2 if strong_count >= 3 else 1


def _has_sufficient_question_anchors(
    text: str,
    query_counts: Counter,
    variants_by_term: dict[str, tuple[str, ...]],
) -> bool:
    strong_terms = _strong_query_terms(query_counts)
    if not strong_terms:
        return False
    return len(_matched_strong_terms(text, query_counts, variants_by_term)) >= _required_anchor_count(query_counts)


def _expanded_terms(terms: list[str]) -> dict[str, tuple[str, ...]]:
    return {term: _term_variants(term) for term in dict.fromkeys(terms)}


def _count_word_occurrences(text: str, word: str) -> int:
    """Count a complete token, avoiding accidental substring matches."""
    pattern = re.compile(rf"(?<![a-z0-9]){re.escape(word)}(?![a-z0-9])", re.IGNORECASE)
    return sum(1 for _ in pattern.finditer(text or ""))


def _has_matrix_anchor(text: str) -> bool:
    """Return True when text explicitly mentions matrix/matrices as a whole word.

    This anchor is used only for matrix-intent queries. It prevents generic
    semantic similarity (for example, the word ``number`` in a statistics
    question) from surfacing unrelated pages as matrix evidence. A mapped
    question can still qualify when its extracted question text is abbreviated,
    because the embedding text also contains its syllabus topic context.
    """
    return any(
        _count_word_occurrences(text or "", variant) > 0
        for variant in _term_variants("matrix")
    )


def _filter_matrix_intent_candidates(
    query_counts: Counter,
    lexical_by_page: dict[tuple[int, int], tuple[float, dict]],
    semantic_candidates: list[dict],
) -> tuple[dict[tuple[int, int], tuple[float, dict]], list[dict]]:
    """Apply an explicit concept anchor to matrix-intent candidate sets only.

    For ordinary queries, retrieval behavior is unchanged. When query expansion
    has identified matrix intent (either directly or from an array/multiplication
    phrasing), candidates must mention matrix/matrices in the evidence text or
    mapped syllabus context. If no anchored candidate exists, return no evidence
    rather than presenting unrelated semantic neighbors as relevant.
    """
    if not query_counts.get("matrix"):
        return lexical_by_page, semantic_candidates

    filtered_lexical = {
        key: (score, result)
        for key, (score, result) in lexical_by_page.items()
        if _has_matrix_anchor(
            " ".join((result.get("excerpt") or "", result.get("topic_title") or ""))
        )
    }
    filtered_semantic = [
        candidate
        for candidate in semantic_candidates
        if (
            _has_matrix_anchor(candidate.get("embedding_text") or "")
            or _has_matrix_anchor((candidate.get("result") or {}).get("topic_title") or "")
        )
    ]
    return filtered_lexical, filtered_semantic


def _score_text(
    text: str,
    query_counts: Counter,
    variants_by_term: dict[str, tuple[str, ...]],
) -> tuple[float, set[str]]:
    """Score complete-token matches and report which concepts matched."""
    score = 0.0
    matched: set[str] = set()

    for term, query_count in query_counts.items():
        occurrences = sum(
            _count_word_occurrences(text or "", variant)
            for variant in variants_by_term[term]
        )
        if occurrences:
            matched.add(term)
            score += min(occurrences, 5) * (1.0 + min(query_count - 1, 1) * 0.25)

    if len(query_counts) > 1 and len(matched) == len(query_counts):
        score += 2.0

    return score, matched


def _make_excerpt(text: str, terms: list[str], max_chars: int = 900) -> str:
    clean = " ".join((text or "").split())
    if len(clean) <= max_chars:
        return clean

    lowered = clean.lower()
    positions = [lowered.find(term) for term in terms if term and lowered.find(term) >= 0]
    center = min(positions) if positions else 0
    start = max(0, center - max_chars // 4)
    end = min(len(clean), start + max_chars)
    if end - start < max_chars:
        start = max(0, end - max_chars)
    excerpt = clean[start:end]
    return ("…" if start else "") + excerpt + ("…" if end < len(clean) else "")


def _validate_selected_documents(
    db: Session,
    student: Student,
    selected_ids: list[int],
) -> None:
    if not selected_ids:
        return

    owned_ids = set(
        db.scalars(
            select(Document.id).where(
                Document.student_id == student.id,
                Document.id.in_(selected_ids),
            )
        ).all()
    )
    if owned_ids != set(selected_ids):
        # Do not reveal whether an unknown document belongs to another account.
        raise HTTPException(status_code=404, detail="One or more selected documents were not found.")


def _rank_hybrid_results(
    lexical_by_page: dict[tuple[int, int], tuple[float, dict]],
    semantic_results: list[tuple[float, dict]],
    semantic_enabled: bool,
    limit: int,
) -> list[dict]:
    merged: dict[tuple[int, int], dict] = {}

    for key, (lexical_score, result) in lexical_by_page.items():
        merged[key] = {
            "lexical_score": lexical_score,
            "semantic_score": None,
            "result": dict(result),
        }

    for semantic_score, semantic_result in semantic_results:
        key = (semantic_result["document_id"], semantic_result["page_number"])
        current = merged.get(key)
        if current is None:
            current = {
                "lexical_score": 0.0,
                "semantic_score": semantic_score,
                "result": dict(semantic_result),
            }
            merged[key] = current
        else:
            current["semantic_score"] = max(
                current["semantic_score"] or 0.0,
                semantic_score,
            )
            old_result = current["result"]
            old_type = old_result.get("source_type")
            new_type = semantic_result.get("source_type")
            new_is_better_source = (
                old_type != "extracted_question" and new_type == "extracted_question"
            )
            same_source_has_higher_score = (
                old_type == new_type
                and semantic_score >= (current["semantic_score"] or 0.0)
            )
            if new_is_better_source or same_source_has_higher_score:
                current["result"] = dict(semantic_result)

    ranked: list[tuple[float, dict]] = []
    for item in merged.values():
        lexical_score = item["lexical_score"]
        semantic_score = item["semantic_score"]
        if semantic_enabled:
            lexical_component = lexical_score / (lexical_score + 2.0) if lexical_score > 0 else 0.0
            combined_score = (
                (0.55 * semantic_score if semantic_score is not None else 0.0)
                + (0.45 * lexical_component)
            )
        else:
            combined_score = lexical_score

        result = dict(item["result"])
        for internal_key in ("_anchor_match_count", "_question_text_match", "_topic_browse_query"):
            result.pop(internal_key, None)
        if semantic_score is not None:
            result["semantic_score"] = round(float(semantic_score), 4)
        ranked.append((combined_score, result))

    ranked.sort(key=lambda item: item[0], reverse=True)
    return [item[1] for item in ranked[: max(1, min(limit, 10))]]


def _retrieve_relevant_pages_core(
    db: Session,
    student: Student,
    query: str,
    document_ids: list[int] | None = None,
    limit: int = 5,
) -> tuple[list[dict], str, str | None]:
    query_counts = _query_counts(query)
    tokens = list(query_counts.keys())
    topic_browse_query = _is_topic_browse_query(query_counts)
    histogram_intent = _is_histogram_intent(query)
    semantic_requested = bool(settings.TUTOR_SEMANTIC_SEARCH_ENABLED)
    if not tokens and not semantic_requested:
        return [], "disabled", None

    variants_by_term = _expanded_terms(tokens)
    all_variants = list(dict.fromkeys(
        variant
        for variants in variants_by_term.values()
        for variant in variants
    ))

    selected_ids = list(dict.fromkeys(document_ids or []))
    _validate_selected_documents(db, student, selected_ids)

    ranked_by_page: dict[tuple[int, int], tuple[float, dict]] = {}
    semantic_candidates: list[dict] = []

    # 1. Search page text from each document's active processing run.
    page_statement = (
        select(DocumentPage, Document.id, Document.original_filename)
        .join(Document, DocumentPage.document_id == Document.id)
        .where(
            Document.student_id == student.id,
            Document.active_processing_run_id.is_not(None),
            DocumentPage.processing_run_id == Document.active_processing_run_id,
        )
        .order_by(Document.created_at.desc(), DocumentPage.page_number.asc())
        .limit(1200)
    )
    if selected_ids:
        page_statement = page_statement.where(Document.id.in_(selected_ids))

    for page, document_id, filename in db.execute(page_statement).all():
        page_text = page.extracted_text or ""
        if not page_text.strip():
            continue

        anchor_matches = _matched_strong_terms(page_text, query_counts, variants_by_term)
        if histogram_intent and not topic_browse_query:
            # One direct histogram anchor is more reliable than requiring two
            # generic query terms: the page may use "histogram" without
            # repeating the user's phrasing "frequency distribution".
            has_anchor = _has_histogram_evidence(page_text)
        else:
            has_anchor = topic_browse_query or len(anchor_matches) >= _required_anchor_count(query_counts)
        result = {
            "document_id": document_id,
            "filename": filename,
            "page_number": page.page_number,
            "excerpt": _make_excerpt(page_text, all_variants),
            "extraction_method": page.extraction_method,
            "source_type": "page_text",
            "question_number": None,
            "topic_title": None,
            "mapping_review_status": None,
            "semantic_score": None,
            "_anchor_match_count": len(anchor_matches),
            "_question_text_match": bool(anchor_matches),
            "_topic_browse_query": topic_browse_query,
        }
        semantic_candidates.append({
            # Keep syllabus labels out of the passage embedding. Otherwise a
            # topic name can make an unrelated question look semantically close.
            "embedding_text": f"{filename}. Page {page.page_number}. {page_text}",
            "result": result,
        })

        score, _ = _score_text(page_text, query_counts, variants_by_term)
        if has_anchor and score > 0:
            key = (document_id, page.page_number)
            ranked_by_page[key] = (score, result)

    # 2. Gather mapped topic/chapter/subject labels for active extracted questions.
    topic_context_by_question: dict[int, list[dict]] = defaultdict(list)
    mapping_statement = (
        select(
            QuestionTopicMapping.extracted_question_id,
            Topic.title,
            Chapter.title,
            Subject.name,
            QuestionTopicMapping.review_status,
        )
        .join(
            ExtractedQuestion,
            QuestionTopicMapping.extracted_question_id == ExtractedQuestion.id,
        )
        .join(Document, ExtractedQuestion.document_id == Document.id)
        .join(Topic, QuestionTopicMapping.topic_id == Topic.id)
        .join(Chapter, Topic.chapter_id == Chapter.id)
        .join(SyllabusVersion, Chapter.syllabus_version_id == SyllabusVersion.id)
        .join(Subject, SyllabusVersion.subject_id == Subject.id)
        .where(
            Document.student_id == student.id,
            Document.active_question_run_id.is_not(None),
            ExtractedQuestion.processing_run_id == Document.active_question_run_id,
            QuestionTopicMapping.processing_run_id == Document.active_question_run_id,
            QuestionTopicMapping.review_status.in_(("approved", "proposed")),
        )
    )
    if selected_ids:
        mapping_statement = mapping_statement.where(Document.id.in_(selected_ids))

    for question_id, topic_title, chapter_title, subject_name, review_status in db.execute(mapping_statement).all():
        topic_context_by_question[question_id].append({
            "topic_title": topic_title,
            "chapter_title": chapter_title,
            "subject_name": subject_name,
            "review_status": review_status,
        })

    # 3. Search active extracted questions and their syllabus context.
    question_statement = (
        select(ExtractedQuestion, Document.id, Document.original_filename)
        .join(Document, ExtractedQuestion.document_id == Document.id)
        .where(
            Document.student_id == student.id,
            Document.active_question_run_id.is_not(None),
            ExtractedQuestion.processing_run_id == Document.active_question_run_id,
        )
        .order_by(Document.created_at.desc(), ExtractedQuestion.page_number.asc())
        .limit(4000)
    )
    if selected_ids:
        question_statement = question_statement.where(Document.id.in_(selected_ids))

    for question, document_id, filename in db.execute(question_statement).all():
        question_text = question.question_text or ""
        topic_context = topic_context_by_question.get(question.id, [])
        topic_search_text = " ".join(
            value
            for item in topic_context
            for value in (item["topic_title"], item["chapter_title"], item["subject_name"])
            if value
        )

        question_score, _ = _score_text(question_text, query_counts, variants_by_term)
        topic_score, topic_matches = _score_text(topic_search_text, query_counts, variants_by_term)
        anchor_matches = _matched_strong_terms(question_text, query_counts, variants_by_term)
        has_question_anchor = len(anchor_matches) >= _required_anchor_count(query_counts)

        # Mapping labels can support a short topic-browse request. For detailed
        # histogram requests, the extracted question itself must explicitly
        # identify a histogram; "frequency distribution" alone also describes
        # mean/step-deviation table questions and is not enough evidence.
        # For other detailed questions, preserve the general anchor rule.
        if topic_browse_query:
            lexical_score = question_score + (topic_score * 0.75)
        elif histogram_intent:
            lexical_score = (
                question_score + (topic_score * 0.10)
                if _has_histogram_evidence(question_text)
                else 0.0
            )
        elif has_question_anchor:
            lexical_score = question_score + (topic_score * 0.10)
        else:
            lexical_score = 0.0

        matching_topics = [
            item for item in topic_context
            if any(
                variant in (item["topic_title"] or "").lower()
                or variant in (item["chapter_title"] or "").lower()
                or variant in (item["subject_name"] or "").lower()
                for term in topic_matches
                for variant in variants_by_term.get(term, ())
            )
        ]
        if not matching_topics:
            matching_topics = topic_context

        topic_titles = list(dict.fromkeys(
            item["topic_title"] for item in matching_topics if item["topic_title"]
        ))
        statuses = {item["review_status"] for item in matching_topics}
        mapping_status = (
            "approved" if statuses == {"approved"}
            else "proposed" if "proposed" in statuses
            else None
        )

        result = {
            "document_id": document_id,
            "filename": filename,
            "page_number": question.page_number,
            "excerpt": _make_excerpt(question_text, all_variants),
            "extraction_method": "question_extraction",
            "source_type": "extracted_question",
            "question_number": question.question_number,
            "topic_title": ", ".join(topic_titles) if topic_titles else None,
            "mapping_review_status": mapping_status,
            "semantic_score": None,
        }
        result["_anchor_match_count"] = len(anchor_matches)
        result["_question_text_match"] = bool(anchor_matches)
        result["_topic_browse_query"] = topic_browse_query
        semantic_candidates.append({
            # Embed the question wording alone. Topic labels remain visible as
            # metadata but must not dominate semantic relevance.
            "embedding_text": (
                f"{filename}. Question {question.question_number}. {question_text}"
            ),
            "result": result,
        })

        if lexical_score <= 0:
            continue

        key = (document_id, question.page_number)
        existing = ranked_by_page.get(key)
        # Prefer an extracted question over the page's full text on the same page.
        if existing is None or existing[1]["source_type"] == "page_text" or lexical_score > existing[0]:
            ranked_by_page[key] = (lexical_score, result)

    # For the matrix concept alias, require a direct matrix/matrices anchor in
    # the text or syllabus context. This avoids returning loosely similar
    # coordinate-geometry, probability, and statistics questions.
    ranked_by_page, semantic_candidates = _filter_matrix_intent_candidates(
        query_counts=query_counts,
        lexical_by_page=ranked_by_page,
        semantic_candidates=semantic_candidates,
    )

    semantic_query = query
    query_tokens = set(_terms(query))
    if (
        {"array", "arrays"} & query_tokens
        and {"multiply", "multiplied", "multiplying", "multiplication", "product", "products", "order", "dimension", "dimensions", "rows", "columns"} & query_tokens
        and not ({"matrix", "matrices"} & query_tokens)
    ):
        semantic_query = (
            f"{query}. Mathematics context: a matrix is a rectangular array; "
            "the product and order of matrices refer to matrix multiplication and dimensions."
        )

    semantic_results, semantic_status, semantic_note = semantic_search_candidates(
        query=semantic_query,
        candidates=semantic_candidates,
    )

    if not topic_browse_query:
        if histogram_intent:
            # A semantic neighbor such as a mean-from-frequency-table problem
            # must not outrank the actual histogram question. For explicit
            # histogram intent, require the candidate evidence to say histogram.
            semantic_results = [
                (score, result)
                for score, result in semantic_results
                if _has_histogram_evidence(result.get("excerpt") or "")
            ]
        else:
            # For other detailed prompts, prefer candidates anchored in the
            # extracted question text. Permit a very high semantic-only match
            # as a fallback for true paraphrases, but do not use the ordinary
            # topic-search cutoff.
            semantic_only_floor = max(
                float(settings.TUTOR_SEMANTIC_MIN_SCORE),
                0.80,
            )
            semantic_results = [
                (score, result)
                for score, result in semantic_results
                if (
                    int(result.get("_anchor_match_count") or 0) >= _required_anchor_count(query_counts)
                    or float(score) >= semantic_only_floor
                )
            ]

    semantic_enabled = semantic_status == "enabled"
    ranked = _rank_hybrid_results(
        lexical_by_page=ranked_by_page,
        semantic_results=semantic_results,
        semantic_enabled=semantic_enabled,
        limit=limit,
    )
    return ranked, semantic_status, semantic_note


def retrieve_relevant_pages(
    db: Session,
    student: Student,
    query: str,
    document_ids: list[int] | None = None,
    limit: int = 5,
) -> list[dict]:
    """Return ranked evidence for the caller while preserving the old API."""
    results, _, _ = _retrieve_relevant_pages_core(
        db=db,
        student=student,
        query=query,
        document_ids=document_ids,
        limit=limit,
    )
    return results


def retrieve_relevant_pages_with_diagnostics(
    db: Session,
    student: Student,
    query: str,
    document_ids: list[int] | None = None,
    limit: int = 5,
) -> tuple[list[dict], str, str | None]:
    """Return local retrieval results plus semantic availability diagnostics."""
    return _retrieve_relevant_pages_core(
        db=db,
        student=student,
        query=query,
        document_ids=document_ids,
        limit=limit,
    )
