"""High-precision topic matching for uploaded learning material.

Chapter names and generic single words are intentionally not sufficient evidence.
Only exact topic/subtopic names and curated subject-specific aliases are used.
"""
from __future__ import annotations

import re
from typing import Iterable

from app.services.subject_inference import get_topic_synonyms, normalize_for_matching

GENERIC_SINGLE_TERMS = {
    "class", "classes", "object", "objects", "mean", "mode", "interest", "number", "numbers",
    "graph", "table", "data", "line", "point", "area", "volume", "work", "power", "light",
    "sound", "force", "energy", "chapter", "lesson", "example", "question", "questions",
    "story", "poem", "book", "text", "method", "value", "values", "ratio", "unit", "units",
    "map", "maps", "soil", "crop", "crops", "cell", "cells", "system", "law", "laws",
}

# These one-word concepts are sufficiently distinctive when combined with the
# already-filtered subject profile. Generic words such as "class" and "object"
# are deliberately excluded even for Computer Applications.
DISTINCTIVE_SINGLE_TERMS = {
    "matrix", "matrices", "probability", "histogram", "histograms", "ogive", "ogives",
    "photosynthesis", "transpiration", "electrolysis", "metallurgy", "constructor",
    "inheritance", "encapsulation", "polymorphism", "abstraction", "arrays", "array",
    "kannada", "hoovi", "kalavida", "mithile", "tollu", "patregalu",
}

SUBTOPIC_SYNONYMS: dict[str, tuple[str, ...]] = {
    "objects and classes": (
        "objects and classes", "object and class", "object-oriented programming",
        "object oriented programming", "objects of the class", "object of the class",
        "class and objects", "class and object", "creating objects", "instance of a class",
        "fields and methods", "attributes and methods",
    ),
    "object oriented programming": (
        "object-oriented programming", "object oriented programming", "objects and classes",
        "objects of the class", "object of the class", "class and objects", "class and object",
        "creating objects", "instance of a class", "fields and methods", "attributes and methods",
    ),
    "stainless steel patregalu": ("stainless steel patregalu", "stainless steel letters"),
    "kalavida": ("kalavida",),
    "tollu gatti": ("tollu gatti",),
    "kathegaara manjanna": ("kathegaara manjanna",),
    "sevaashramada linganna": ("sevaashramada linganna",),
    "aaru hitavaru ninage": ("aaru hitavaru ninage",),
    "vashistha vishwamitra vivada": ("vashistha vishwamitra vivada",),
    "keladi arasara kathe": ("keladi arasara kathe",),
    "mankuthimmana kagga": ("mankuthimmana kagga",),
    "mithile": ("mithile",),
    "natya mayuri chapter 6": ("natya mayuri chapter 6", "natya mayuri ch 6"),
    "natya mayuri chapter 7": ("natya mayuri chapter 7", "natya mayuri ch 7"),
    "natya mayuri chapter 8": ("natya mayuri chapter 8", "natya mayuri ch 8"),
    "natya mayuri chapter 9": ("natya mayuri chapter 9", "natya mayuri ch 9"),
    "natya mayuri chapter 10": ("natya mayuri chapter 10", "natya mayuri ch 10"),
    "hoovi scene 8": ("hoovi scene 8", "hoovi scene viii"),
    "hoovi scene 9": ("hoovi scene 9", "hoovi scene ix"),
    "hoovi scene 10": ("hoovi scene 10", "hoovi scene x"),
    "hoovi scene 11": ("hoovi scene 11", "hoovi scene xi"),
    "hoovi scene 12": ("hoovi scene 12", "hoovi scene xii"),
    "hoovi scene 13": ("hoovi scene 13", "hoovi scene xiii"),
    "hoovi scene 14": ("hoovi scene 14", "hoovi scene xiv"),
}


def _valid_phrase(value: str) -> bool:
    normalized = normalize_for_matching(value)
    words = normalized.split()
    if not normalized:
        return False
    if len(words) == 1:
        return words[0] in DISTINCTIVE_SINGLE_TERMS and words[0] not in GENERIC_SINGLE_TERMS
    return len(words) >= 2 and len(normalized) >= 7


def build_topic_match_phrases(
    topic_title: str,
    selected_subtopic_title: str | None = None,
) -> list[str]:
    """Build a small high-precision phrase set; never add a chapter title.

    The supplied topic description is intentionally not tokenized into arbitrary
    word fragments; those fragments were the source of false positives such as
    a Mathematics page matching OOP because it contained the word "class".
    """
    if selected_subtopic_title:
        # A selected subtopic narrows the search. Do not fall back to the parent
        # topic's broad aliases, which would show all sections of a textbook or
        # all questions in a chapter when the student chose one prescribed item.
        subtopic_key = normalize_for_matching(selected_subtopic_title)
        candidates: set[str] = {selected_subtopic_title}
        candidates.update(SUBTOPIC_SYNONYMS.get(subtopic_key, ()))
        candidates.update(get_topic_synonyms(selected_subtopic_title))
    else:
        candidates = {topic_title}
        candidates.update(get_topic_synonyms(topic_title))
        # Retain a short, explicit parenthetical abbreviation such as GST.
        candidates.update(re.findall(r"\(([A-Za-z0-9]{2,10})\)", topic_title or ""))
    normalized_to_original: dict[str, str] = {}
    for candidate in candidates:
        if not candidate:
            continue
        normalized = normalize_for_matching(candidate)
        if _valid_phrase(candidate):
            normalized_to_original.setdefault(normalized, " ".join(candidate.split()))
    return sorted(normalized_to_original.values(), key=lambda value: (len(normalize_for_matching(value)), value.casefold()), reverse=True)[:40]


def match_topic_phrases(text: str, phrases: Iterable[str]) -> list[str]:
    normalized = f" {normalize_for_matching(text)} "
    matched: list[str] = []
    for phrase in phrases:
        normalized_phrase = normalize_for_matching(phrase)
        if normalized_phrase and f" {normalized_phrase} " in normalized:
            matched.append(phrase)
    return matched


def matched_topic_evidence(
    text: str,
    phrases: Iterable[str],
    *,
    mapping_review_status: str | None = None,
    selected_subtopic: bool = False,
) -> list[str]:
    """Validate a question against topic evidence without discarding reviewed mappings.

    Approved topic mappings are trusted when browsing the full topic, because a
    valid question stem may not repeat the chapter title. Proposed/inferred
    mappings must also match exact topic aliases in the question-family text.
    A selected subtopic always requires its own phrase match because the schema
    stores topic mappings, not subtopic mappings.
    """
    matched = match_topic_phrases(text, phrases)
    if matched:
        return matched
    if mapping_review_status == "approved" and not selected_subtopic:
        return ["approved topic mapping"]
    return []


def focused_source_excerpt(text: str, matched_terms: Iterable[str], max_chars: int = 900) -> str:
    """Return a focused passage around matched terms rather than a whole page."""
    raw = re.sub(r"[\t ]+", " ", str(text or "")).strip()
    if not raw:
        return ""
    for term in matched_terms:
        words = [re.escape(word) for word in term.split() if word]
        if not words:
            continue
        pattern = r"(?<!\w)" + r"[\W_]+".join(words) + r"(?!\w)"
        hit = re.search(pattern, raw, flags=re.IGNORECASE | re.UNICODE)
        if hit:
            if max_chars <= 0:
                return ""
            # Reserve space for both truncation markers so the total returned
            # string never exceeds max_chars. The previous implementation added
            # the ellipses after slicing and could exceed the stated bound.
            start = max(0, hit.start() - max_chars // 3)
            prefix = "…" if start > 0 else ""
            available = max_chars - len(prefix)
            end = min(len(raw), start + available)
            suffix = "…" if end < len(raw) else ""
            body_limit = max_chars - len(prefix) - len(suffix)
            end = min(len(raw), start + body_limit)
            # Recompute the suffix after the final bounded end position.
            suffix = "…" if end < len(raw) else ""
            body_limit = max_chars - len(prefix) - len(suffix)
            end = min(len(raw), start + body_limit)
            excerpt = prefix + raw[start:end].strip() + suffix
            # strip() may remove characters, never add them; retain a hard cap
            # in case leading/trailing whitespace changed between the two ends.
            return excerpt[:max_chars]
    # OCR may split a phrase across line layout. Keep the first bounded passage;
    # reserve one character for the truncation marker so the hard cap still holds.
    if max_chars <= 0:
        return ""
    if len(raw) > max_chars:
        return raw[: max_chars - 1].rstrip() + "…"
    return raw


def question_family_context(
    document_id: int,
    question_number: str | None,
    parent_question_number: str | None,
    own_text: str | None,
    question_lookup: dict[tuple[int, str], object],
    max_depth: int = 8,
) -> str:
    """Join a question's parent prompts with its own text, without cycles.

    Many ICSE papers keep the topic/context in a main-question prompt and put
    only a short subpart under each extracted child row. This provides enough
    context for exact topic/subtopic matching while retaining question-family
    provenance and never using unrelated page text.
    """
    pieces = [str(own_text or "").strip()]
    current_parent = str(parent_question_number or "").strip()
    visited: set[str] = {str(question_number or "").strip()} - {""}
    depth = 0
    while current_parent and current_parent not in visited and depth < max_depth:
        visited.add(current_parent)
        parent = question_lookup.get((int(document_id), current_parent))
        if parent is None:
            break
        parent_text = str(getattr(parent, "question_text", "") or "").strip()
        if parent_text:
            pieces.append(parent_text)
        current_parent = str(getattr(parent, "parent_question_number", None) or "").strip()
        depth += 1
    return "\n".join(reversed([piece for piece in pieces if piece]))
