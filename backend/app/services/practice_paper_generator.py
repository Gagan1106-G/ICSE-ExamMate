"""Build a new practice paper from a student's selected active paper extractions.

The generator is read-only: it does not create question rows or modify syllabus
mappings. It borrows a selected paper's section/type/marks pattern and fills slots
with distinct question families from the selected source papers.
"""
from __future__ import annotations

import random
import re
from collections import Counter
from typing import Any, Callable

from app.services.cross_paper_analytics import _build_question_families, normalize_question_text, _is_substantive_question

SECTION_RE = re.compile(r"^\s*(SECTION\s+[A-Z]|PART\s+(?:I{1,3}|IV|V|[1-5]))\b", re.I)
MAIN_RE = re.compile(r"^\s*Question\s+(\d{1,2})\b", re.I)


def _main_number(question_number: str | None) -> str | None:
    match = re.match(r"\s*(\d{1,2})", str(question_number or ""))
    return match.group(1) if match else None


def _natural_question_key(value: str | None) -> tuple[Any, ...]:
    parts = re.split(r"(\d+)", str(value or ""))
    return tuple(int(part) if part.isdigit() else part.casefold() for part in parts)


def extract_section_map(pages: list[Any]) -> dict[str, str]:
    """Map main question numbers to the latest explicit section/part label."""
    current_section = "General"
    current_main: str | None = None
    result: dict[str, str] = {}
    for page in sorted(pages, key=lambda item: int(item.page_number)):
        for raw in (page.extracted_text or "").splitlines():
            line = raw.strip()
            if not line:
                continue
            section_match = SECTION_RE.match(line)
            if section_match:
                current_section = re.sub(r"\s+", " ", section_match.group(1).upper())
                continue
            main_match = MAIN_RE.match(line)
            if main_match:
                current_main = main_match.group(1)
                result[current_main] = current_section
    return result


def _family_section(family: dict[str, Any], section_map: dict[str, str]) -> str:
    main = _main_number(family.get("family_question_number"))
    return section_map.get(main or "", "General")


def _question_type(family: dict[str, Any]) -> str:
    return str(family.get("question_type") or "unclassified").casefold()


def _question_marks(family: dict[str, Any]) -> int | None:
    value = family.get("marks")
    try:
        return int(value) if value is not None else None
    except (TypeError, ValueError):
        return None


def _question_order(family: dict[str, Any]) -> tuple[Any, ...]:
    root = family.get("root") or {}
    return (
        int(root.get("page_number") or 0),
        _natural_question_key(family.get("family_question_number")),
    )


def build_pattern_paper(
    *,
    template_document: Any,
    source_documents: list[Any],
    records: list[dict[str, Any]],
    template_pages: list[Any],
    other_pages_by_document: dict[int, list[Any]] | None = None,
    rng: random.Random | Any | None = None,
) -> dict[str, Any]:
    """Return an in-memory question paper matching the template's family slots.

    Exact section/type/marks matches are preferred. A clearly labelled fallback
    may relax section or type when source-paper coverage is insufficient. A slot
    is never silently replaced by invented text, and no family is reused.
    """
    rng = rng or random.SystemRandom()
    source_ids = {int(document.id) for document in source_documents}
    if len(source_ids) < 2:
        raise ValueError("Select at least two eligible uploaded papers for a combined practice paper.")
    if int(template_document.id) not in source_ids:
        raise ValueError("The template paper must also be included among the selected source papers.")

    families = _build_question_families(records)
    by_document: dict[int, list[dict[str, Any]]] = {}
    for family in families:
        by_document.setdefault(int(family["document_id"]), []).append(family)

    template_families = sorted(by_document.get(int(template_document.id), []), key=_question_order)
    if not template_families:
        raise ValueError("The selected template paper has no complete extracted question families. Re-run Analyze Questions for that paper.")

    template_sections = extract_section_map(template_pages)
    section_maps = {int(template_document.id): template_sections}
    for document_id, pages in (other_pages_by_document or {}).items():
        section_maps[int(document_id)] = extract_section_map(pages)

    # Candidate pool first prefers other source papers, then permits the template
    # paper as a fallback so a full-length pattern can be created from a small pool.
    other_candidates: list[dict[str, Any]] = []
    template_candidates: list[dict[str, Any]] = []
    for document_id, doc_families in by_document.items():
        for family in doc_families:
            family = dict(family)
            family["source_section"] = _family_section(family, section_maps.get(document_id, {}))
            if document_id == int(template_document.id):
                template_candidates.append(family)
            else:
                other_candidates.append(family)
    rng.shuffle(other_candidates)
    rng.shuffle(template_candidates)

    used_keys: set[tuple[int, str]] = set()
    used_text: set[str] = set()
    source_use_count: dict[int, int] = {document_id: 0 for document_id in source_ids}
    questions: list[dict[str, Any]] = []
    exact_slots = 0
    adjusted_slots = 0
    unfilled_slots: list[str] = []

    for index, slot in enumerate(template_families, start=1):
        slot_number = str(slot.get("family_question_number") or index)
        slot_section = _family_section(slot, template_sections)
        slot_type = _question_type(slot)
        slot_marks = _question_marks(slot)

        def available(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
            return [
                candidate for candidate in items
                if (int(candidate["document_id"]), str(candidate["family_question_number"])) not in used_keys
                and normalize_question_text(candidate.get("family_text"))
                and normalize_question_text(candidate.get("family_text")) not in used_text
            ]

        pool = external = available(other_candidates)
        pool = pool + available(template_candidates)
        stages: list[tuple[str, list[dict[str, Any]]]] = [
            ("exact section, type and marks", [c for c in pool if c["source_section"] == slot_section and _question_type(c) == slot_type and _question_marks(c) == slot_marks]),
            ("type and marks matched; section adjusted", [c for c in pool if _question_type(c) == slot_type and _question_marks(c) == slot_marks]),
            ("section and type matched; marks adjusted", [c for c in pool if c["source_section"] == slot_section and _question_type(c) == slot_type]),
            ("question type matched; section/marks adjusted", [c for c in pool if _question_type(c) == slot_type]),
            ("section matched; type/marks adjusted", [c for c in pool if c["source_section"] == slot_section]),
            ("other source-paper family", pool),
        ]
        selected: dict[str, Any] | None = None
        match_quality = ""
        for quality, options in stages:
            if options:
                # Balance question origins across the selected papers. This means
                # a generated paper can genuinely draw from the template paper
                # and its companion sources instead of consuming only one file.
                least_used = min(source_use_count.get(int(item["document_id"]), 0) for item in options)
                balanced = [item for item in options if source_use_count.get(int(item["document_id"]), 0) == least_used]
                selected = rng.choice(balanced)
                match_quality = quality
                break
        if selected is None:
            unfilled_slots.append(slot_number)
            continue

        selected_key = (int(selected["document_id"]), str(selected["family_question_number"]))
        selected_text_key = normalize_question_text(selected.get("family_text"))
        used_keys.add(selected_key)
        used_text.add(selected_text_key)
        source_use_count[selected_key[0]] = source_use_count.get(selected_key[0], 0) + 1
        if match_quality == "exact section, type and marks":
            exact_slots += 1
        else:
            adjusted_slots += 1

        root = selected.get("root") or {}
        members = selected.get("members") or []
        page_number = int(root.get("page_number") or (members[0].get("page_number") if members else 1))
        source_document_id = int(selected["document_id"])
        source_document = next(doc for doc in source_documents if int(doc.id) == source_document_id)
        question_type = _question_type(selected)
        marks = _question_marks(selected)
        questions.append({
            "display_number": index,
            "section": slot_section,
            "template_question_number": slot_number,
            "document_id": source_document_id,
            "filename": source_document.original_filename,
            "page_number": page_number,
            "question_number": str(selected.get("family_question_number")),
            "question_numbers": [str(member.get("question_number")) for member in members if member.get("question_number")],
            "marks": marks,
            "question_type": question_type,
            "topic_id": selected.get("topic_id"),
            "topic_title": selected.get("topic_title"),
            "question_text": str(selected.get("family_text") or ""),
            "match_quality": match_quality,
            "source_section": selected.get("source_section"),
        })

    warnings: list[str] = []
    if adjusted_slots:
        warnings.append(f"{adjusted_slots} slot(s) required a labelled pattern adjustment because an exact section/type/marks match was unavailable.")
    if unfilled_slots:
        warnings.append(f"{len(unfilled_slots)} template slot(s) could not be filled from the selected papers: {', '.join(unfilled_slots[:20])}.")
    if not questions:
        raise ValueError("No eligible question families could be selected from these papers.")

    return {
        "subject_id": records[0].get("subject_id") if records else None,
        "template_document_id": int(template_document.id),
        "template_filename": template_document.original_filename,
        "source_documents": [
            {"document_id": int(doc.id), "filename": doc.original_filename}
            for doc in source_documents
        ],
        "template_question_family_count": len(template_families),
        "generated_question_count": len(questions),
        "exact_pattern_slots": exact_slots,
        "adjusted_pattern_slots": adjusted_slots,
        "unfilled_template_slots": unfilled_slots,
        "total_marks": sum(int(item["marks"] or 0) for item in questions),
        "complete": not unfilled_slots and len(questions) == len(template_families),
        "warnings": warnings,
        "questions": questions,
    }


def build_combined_question_paper(
    *,
    source_documents: list[Any],
    template_document: Any,
    records: list[dict[str, Any]],
    pages_by_document: dict[int, list[Any]] | None = None,
    rng: random.Random | Any | None = None,
) -> dict[str, Any]:
    """Combine every eligible extracted item from the selected subject papers.

    Unlike ``build_pattern_paper``, this mode is not limited to the template's
    question-family count. It keeps every source MCQ as an individual item (not
    one MCQ-group wrapper), combines non-MCQ subparts into their parent family,
    preserves duplicate exam appearances, and groups/shuffles items by section,
    type and marks. All original file/page/question references are retained.
    """
    rng = rng or random.SystemRandom()
    documents_by_id = {int(doc.id): doc for doc in source_documents}
    source_ids = set(documents_by_id)
    if len(source_ids) < 2:
        raise ValueError("Select at least two eligible uploaded papers for a combined question paper.")
    if int(template_document.id) not in source_ids:
        raise ValueError("The template paper must be one of the selected source papers.")

    def answerable_source_record(record: dict[str, Any]) -> bool:
        if int(record.get("document_id", -1)) not in source_ids:
            return False
        kind = str(record.get("question_type") or "").casefold()
        text = str(record.get("question_text") or "").strip()
        # Parser-classified MCQs are answerable leaf items even when the stem
        # is a short formula or one-line factual prompt. Other question types
        # retain the stricter fragment filter.
        return bool(text) if kind == "mcq" else _is_substantive_question(record)

    source_records = [record for record in records if answerable_source_record(record)]
    if not source_records:
        raise ValueError("No complete extracted question items are available in the selected papers.")

    wrapper_types = {"mcq_group", "question_group", "section_heading", "group_heading"}
    pages_by_document = pages_by_document or {}
    section_maps = {
        document_id: extract_section_map(pages)
        for document_id, pages in pages_by_document.items()
    }

    candidates: list[dict[str, Any]] = []
    mcq_rows = [
        record for record in source_records
        if str(record.get("question_type") or "").casefold() == "mcq"
    ]
    # MCQs are answerable items, not a single question family. Count and retain
    # each extracted MCQ child separately, including those under the same Q1.
    for record in mcq_rows:
        document_id = int(record["document_id"])
        question_number = str(record.get("question_number") or "")
        main_number = _main_number(question_number)
        source_section = section_maps.get(document_id, {}).get(main_number or "", "General")
        doc = documents_by_id[document_id]
        candidates.append({
            "document_id": document_id,
            "filename": doc.original_filename,
            "page_number": int(record.get("page_number") or 1),
            "question_number": question_number,
            "question_numbers": [question_number],
            "marks": _question_marks(record),
            "question_type": "mcq",
            "topic_id": record.get("topic_id"),
            "topic_title": record.get("topic_title"),
            "question_text": str(record.get("question_text") or ""),
            "source_section": source_section,
            "source_question_id": record.get("question_id"),
        })

    non_mcq_records = [
        record for record in source_records
        if str(record.get("question_type") or "").casefold() not in wrapper_types | {"mcq"}
    ]
    families = _build_question_families(non_mcq_records)
    for family in families:
        root = family.get("root") or {}
        document_id = int(family["document_id"])
        doc = documents_by_id.get(document_id)
        if doc is None:
            continue
        family_number = str(family.get("family_question_number") or root.get("question_number") or "")
        source_section = _family_section(family, section_maps.get(document_id, {}))
        candidates.append({
            "document_id": document_id,
            "filename": doc.original_filename,
            "page_number": int(root.get("page_number") or 1),
            "question_number": family_number,
            "question_numbers": [
                str(member.get("question_number")) for member in family.get("members", [])
                if member.get("question_number")
            ],
            "marks": _question_marks(family),
            "question_type": _question_type(family),
            "topic_id": family.get("topic_id"),
            "topic_title": family.get("topic_title"),
            "question_text": str(family.get("family_text") or ""),
            "source_section": source_section,
            "source_question_id": root.get("question_id"),
        })

    # Keep the user's own papers as the source of truth. Do not drop repeated
    # appearances across exam years: repeats are educationally meaningful.
    # Shuffle independently within the same source section/type/marks bucket.
    buckets: dict[tuple[str, str, int | None], list[dict[str, Any]]] = {}
    for candidate in candidates:
        section = str(candidate.get("source_section") or "General")
        kind = str(candidate.get("question_type") or "unclassified")
        marks = candidate.get("marks")
        buckets.setdefault((section, kind, marks), []).append(candidate)
    bucket_keys = sorted(
        buckets,
        key=lambda item: (
            0 if item[1] == "mcq" else 1,
            item[0].casefold(),
            item[2] if item[2] is not None else 999,
            item[1],
        ),
    )
    output: list[dict[str, Any]] = []
    current_section_label = None
    display_number = 0
    for section, kind, marks in bucket_keys:
        items = list(buckets[(section, kind, marks)])
        rng.shuffle(items)
        if kind == "mcq":
            section_label = f"{section} · MCQ · {marks if marks is not None else 'unmarked'} mark(s)"
        else:
            section_label = f"{section} · {kind.replace('_', ' ')} · {marks if marks is not None else 'marks not identified'} mark(s)"
        for item in items:
            display_number += 1
            repeated_key = normalize_question_text(item["question_text"])
            output.append({
                **item,
                "display_number": display_number,
                "section": section_label,
                "template_question_number": str(display_number),
                "match_quality": "source paper item; no substitution",
                "repeat_text_key": repeated_key,
            })

    mcq_count = sum(1 for item in output if item["question_type"] == "mcq")
    mark_distribution: Counter[str] = Counter()
    type_distribution: Counter[str] = Counter()
    for item in output:
        type_distribution[item["question_type"]] += 1
        if item["marks"] is not None:
            mark_distribution[f"{item['marks']} marks"] += 1
    repeated_occurrences = Counter(item["repeat_text_key"] for item in output if item["repeat_text_key"])
    repeated_items = sum(count for count in repeated_occurrences.values() if count > 1)
    if not output:
        raise ValueError("The selected papers did not contain any eligible question items.")

    return {
        "generation_mode": "combine_all",
        "template_document_id": int(template_document.id),
        "template_filename": template_document.original_filename,
        "source_documents": [
            {"document_id": int(doc.id), "filename": doc.original_filename}
            for doc in source_documents
        ],
        "generated_question_count": len(output),
        "question_item_count": len(output),
        "mcq_item_count": mcq_count,
        "group_wrapper_rows_excluded": sum(
            1 for record in records
            if int(record.get("document_id", -1)) in source_ids
            and str(record.get("question_type") or "").casefold() in wrapper_types
        ),
        "group_mark_distribution": [
            {"label": label, "count": count}
            for label, count in sorted(
                Counter(
                    f"{int(record['marks'])} marks"
                    for record in records
                    if int(record.get("document_id", -1)) in source_ids
                    and str(record.get("question_type") or "").casefold() in wrapper_types
                    and record.get("marks") is not None
                ).items(),
                key=lambda item: int(item[0].split()[0]),
            )
        ],
        "total_marks": sum(int(item["marks"] or 0) for item in output),
        "unmarked_question_count": sum(1 for item in output if item["marks"] is None),
        "mark_distribution": [{"label": key, "count": value} for key, value in sorted(mark_distribution.items(), key=lambda pair: int(pair[0].split()[0]))],
        "question_type_distribution": [{"label": key, "count": value} for key, value in sorted(type_distribution.items())],
        "repeated_source_question_count": repeated_items,
        "complete": True,
        "warnings": [
            "This mode combines every eligible question item from the selected papers; it is longer than either single source paper.",
            "Question group headings are not counted as answerable items. Each extracted MCQ is counted separately.",
            "Repeated questions across different uploaded papers are retained and labelled by their original source rather than silently removed.",
            "Exam years are displayed from filenames when present and are not verified exam metadata.",
        ],
        "questions": output,
    }
