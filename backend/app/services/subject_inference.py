"""Read-only subject/topic inference from a student's uploaded document text.

Inferences are deliberately not persisted as QuestionTopicMapping rows. They are
shown as suggestions with provenance so a student/admin can review them without
silently changing approved syllabus data.
"""
from __future__ import annotations

import re
import unicodedata
from collections import defaultdict
from typing import Any

from sqlalchemy import and_, or_, select
from sqlalchemy.orm import Session

from app.models.chapter import Chapter
from app.models.document import Document, DocumentPage
from app.models.subject import Subject
from app.models.syllabus_version import SyllabusVersion
from app.models.topic import Topic

SUBJECT_ALIASES: dict[str, tuple[str, ...]] = {
    "MAT": ("mathematics", "maths", "math"),
    "PHY": ("physics",),
    "CHE": ("chemistry",),
    "BIO": ("biology",),
    "ENG-L": ("english language", "english paper 1", "english paper one"),
    "ENG-LIT": ("english literature", "literature in english", "english paper 2", "english paper two"),
    "HIS": ("history and civics", "history & civics", "history civics", "hcg", "hcg paper 1", "civics"),
    "GEO": ("geography", "hcg paper 2"),
    "COMP": ("computer applications", "computer studies", "computer science", "computer applications paper"),
    # Second-language subject. The ICSE 2027 syllabus JSON contains the KAN tree;
    # existing databases receive it through the explicit idempotent setup script.
    "KAN": ("kannada", "second language kannada"),
}

# Official ICSE paper codes observed on the supplied Class X papers. These codes
# are stronger evidence than broad keyword matching and disambiguate the two
# H.C.G. papers and the three Science papers.
PAPER_CODE_TO_SUBJECT: dict[str, str] = {
    "011": "ENG-L",   # English Language
    "012": "ENG-LIT", # Literature in English
    "061": "KAN",    # Kannada (Second Language)
    "501": "HIS",    # History & Civics (H.C.G. Paper 1)
    "502": "GEO",    # Geography (H.C.G. Paper 2)
    "511": "MAT",    # Mathematics
    "521": "PHY",    # Physics (Science Paper 1)
    "522": "CHE",    # Chemistry (Science Paper 2)
    "523": "BIO",    # Biology (Science Paper 3)
    "861": "COMP",   # Computer Applications
}

PAPER_LABEL_TO_SUBJECT: dict[str, str] = {
    "ENG1": "ENG-L",
    "ENG2": "ENG-LIT",
    "KAN": "KAN",
    "HCG1": "HIS",
    "HCG2": "GEO",
    "SCI1": "PHY",
    "SCI2": "CHE",
    "SCI3": "BIO",
    "CTA": "COMP",
}


def paper_subject_code_hint(filename: str | None, extracted_text: str | None = None) -> tuple[str, str] | None:
    """Identify a recognised ICSE paper code from a filename or first-page text.

    Returns (subject_code, evidence), checking the filename before document text.
    Numeric paper codes are anchored as standalone tokens to avoid accidental
    matches inside exam years or question numbers.
    """
    # A paper code in the filename is strong evidence. A code mentioned later
    # inside a study pack, citation, worked example or embedded source-paper
    # reference is not. In document content, accept only the standard ICSE
    # cover-page header form (e.g. "T26 511") near the beginning of the file.
    filename_value = unicodedata.normalize("NFKC", filename or "").upper()
    numeric_codes = sorted(PAPER_CODE_TO_SUBJECT, key=len, reverse=True)
    for paper_code in numeric_codes:
        if re.search(rf"(?<![A-Z0-9]){re.escape(paper_code)}(?![A-Z0-9])", filename_value):
            return PAPER_CODE_TO_SUBJECT[paper_code], f"filename:ICSE paper code {paper_code}"
    for label, subject_code in PAPER_LABEL_TO_SUBJECT.items():
        if re.search(rf"(?<![A-Z0-9]){re.escape(label)}(?![A-Z0-9])", filename_value):
            return subject_code, f"filename:paper label {label}"

    header = unicodedata.normalize("NFKC", (extracted_text or "")[:2200]).upper()
    for paper_code in numeric_codes:
        if re.search(rf"(?m)^\s*T\d{{2}}\s+{re.escape(paper_code)}(?:\s|$)", header):
            return PAPER_CODE_TO_SUBJECT[paper_code], f"content:ICSE cover-page code {paper_code}"
    return None

SUBJECT_DISTINCTIVE_TERMS: dict[str, tuple[str, ...]] = {
    "MAT": (
        "goods and services tax", "gst", "recurring deposit", "shares and dividends",
        "linear inequations", "quadratic equations", "matrices", "arithmetic progression",
        "geometric progression", "coordinate geometry", "trigonometry", "ogive",
        "histogram", "probability", "mensuration", "circles", "loci",
    ),
    "PHY": (
        "current electricity", "household circuits", "electromagnetism", "electromagnetic induction",
        "refraction through a lens", "calorimetry", "radioactivity", "machines", "moment of force",
    ),
    "CHE": (
        "periodic properties", "chemical bonding", "electrolysis", "metallurgy", "organic chemistry",
        "analytical chemistry", "mole concept", "acids bases and salts", "ammonia", "nitric acid",
    ),
    "BIO": (
        "cell division", "photosynthesis", "transpiration", "circulatory system", "excretory system",
        "nervous system", "endocrine system", "human evolution", "population explosion", "genetics",
    ),
    "ENG-L": (
        "formal letter", "informal letter", "notice writing", "email writing", "direct and indirect speech",
        "active and passive voice", "prepositions", "comprehension passage", "composition writing",
    ),
    "ENG-LIT": (
        "julius caesar", "treasure chest", "literary devices", "character sketch",
        "theme of the poem", "mark antony speech", "brutus speech", "poetic devices",
    ),
    "HIS": (
        "union legislature", "union executive", "the judiciary", "supreme court", "high court",
        "first war of independence", "national movement", "indian national congress", "world war",
        "united nations", "non aligned movement", "civil disobedience movement",
    ),
    "GEO": (
        "soil resources", "natural vegetation", "water resources", "mineral resources", "agriculture",
        "manufacturing industries", "transport", "waste management", "topographical map", "climatic regions",
    ),
    "COMP": (
        "object oriented programming", "object oriented", "java programming", "objects and classes",
        "class and object", "constructor", "method overloading", "inheritance", "encapsulation",
        "polymorphism", "abstraction", "arrays", "string handling", "wrapper classes", "data types",
    ),
    "KAN": (
        "kannada", "second language kannada", "sahitya sangama", "natya mayuri", "hoovi",
        "kannada composition", "kannada letter writing", "kannada comprehension",
    ),
}

TOPIC_SYNONYMS: dict[str, tuple[str, ...]] = {
    "goods and services tax (gst)": ("gst", "cgst", "sgst", "igst", "input tax credit"),
    "banking": ("recurring deposit", "rd account", "monthly instalment", "monthly installment", "maturity value"),
    "shares and dividends": ("face value", "market value", "dividend", "rate of dividend", "premium", "brokerage"),
    "matrices": ("matrix", "matrices", "order of matrix", "matrix multiplication", "identity matrix", "null matrix"),
    "histograms and ogives": ("histogram", "ogive", "cumulative frequency", "less than ogive", "more than ogive"),
    "measures of central tendency": ("mean", "median", "mode", "step deviation", "assumed mean"),
    "coordinate geometry": ("slope", "gradient", "midpoint formula", "section formula", "centroid", "straight line"),
    "quadratic equations": ("quadratic equation", "discriminant", "nature of roots"),
    "linear inequations": ("linear inequation", "number line", "solution set", "inequality"),
    "arithmetic and geometric progression": ("arithmetic progression", "geometric progression", "common difference", "common ratio", "nth term"),
    "probability": ("probability", "sample space", "event", "outcomes"),
    # History & Civics
    "union legislature": ("parliament", "lok sabha", "rajya sabha", "speaker", "bill"),
    "the union legislature": ("parliament", "lok sabha", "rajya sabha", "speaker", "bill"),
    "union executive": ("president", "vice president", "prime minister", "council of ministers"),
    "the union executive": ("president", "vice president", "prime minister", "council of ministers"),
    "the judiciary": ("supreme court", "high court", "writ", "judicial review", "jurisdiction"),
    "judiciary": ("supreme court", "high court", "writ", "judicial review", "jurisdiction"),
    "first war of independence": ("revolt of 1857", "1857 revolt", "sepoy mutiny"),
    "growth of nationalism": ("indian national congress", "national movement", "partition of bengal", "swadeshi"),
    "mahatma gandhi and the national movement": ("non cooperation", "civil disobedience", "quit india", "satyagraha"),
    # Geography
    "topographical maps": ("survey of india map", "grid reference", "contour", "drainage pattern", "causeway"),
    "topographical map": ("survey of india map", "grid reference", "contour", "drainage pattern", "causeway"),
    "soil resources": ("alluvial soil", "black soil", "red soil", "laterite soil", "soil erosion"),
    "natural vegetation": ("tropical evergreen", "tropical deciduous", "mangrove", "forest conservation"),
    "water resources": ("multipurpose project", "dam", "rainwater harvesting", "irrigation"),
    "mineral resources": ("iron ore", "manganese", "bauxite", "mica", "coal"),
    "agriculture": ("kharif", "rabi", "zaid", "crop", "plantation agriculture"),
    "manufacturing industries": ("iron and steel", "cotton textile", "sugar industry", "industrial region"),
    "transport": ("roadways", "railways", "waterways", "airways", "communication"),
    # Physics
    "force, work, power and energy": ("moment of force", "torque", "equilibrium", "kinetic energy", "potential energy"),
    "machines": ("mechanical advantage", "velocity ratio", "efficiency", "pulley", "block and tackle"),
    "light": ("refraction", "lens formula", "critical angle", "total internal reflection", "prism"),
    "sound": ("resonance", "echo", "frequency", "wavelength", "vibration"),
    "electricity": ("ohm law", "resistance", "series circuit", "parallel circuit", "electric power"),
    "household circuits": ("live wire", "neutral wire", "earth wire", "fuse", "earthing"),
    "electromagnetism": ("magnetic field", "electromagnetic induction", "motor", "generator", "transformer"),
    "heat": ("calorimetry", "specific heat capacity", "latent heat", "change of state"),
    "radioactivity": ("alpha particle", "beta particle", "gamma rays", "half life", "nuclear fission"),
    # Chemistry
    "periodic properties": ("periodic table", "atomic radius", "ionisation potential", "electronegativity"),
    "chemical bonding": ("ionic bond", "covalent bond", "electrovalent", "electron dot structure"),
    "electrolysis": ("electrolyte", "anode", "cathode", "electroplating", "electrolytic"),
    "metallurgy": ("ore", "concentration of ore", "roasting", "calcination", "reduction"),
    "organic chemistry": ("alkane", "alkene", "alkyne", "ethane", "ethene", "functional group"),
    "mole concept": ("molar mass", "avogadro", "mole", "molecular mass", "empirical formula"),
    "acids bases and salts": ("ph", "neutralisation", "salt preparation", "strong acid", "weak base"),
    # Biology
    "cell division": ("mitosis", "meiosis", "chromosome", "cell cycle"),
    "photosynthesis": ("chlorophyll", "stomata", "light reaction", "carbon dioxide"),
    "transpiration": ("stomata", "transpiration pull", "cuticle", "water loss"),
    "circulatory system": ("ventricular systole", "atrium", "blood vessels", "haemoglobin", "heart"),
    "excretory system": ("nephron", "kidney", "ultrafiltration", "urine formation"),
    "nervous system": ("neuron", "reflex action", "brain", "spinal cord", "synapse"),
    "endocrine system": ("hormone", "pituitary", "thyroid", "insulin", "adrenal"),
    "genetics": ("dna", "gene", "heredity", "haemophilia", "colour blindness", "mendel"),
    "reproductive system": ("fertilisation", "menstrual cycle", "placenta", "ovulation"),
    # English and Computer Applications
    "letter writing": ("formal letter", "informal letter", "municipal commissioner"),
    "composition writing": ("short story", "descriptive composition", "argumentative composition"),
    "notice and email writing": ("notice writing", "email writing", "school event"),
    "julius caesar": ("brutus", "mark antony", "calpurnia", "cassius", "act iii"),
    "treasure chest": ("short story", "poem", "poetic devices", "prose"),
    "java programming": ("jvm", "class and object", "constructor", "method overloading", "string handling"),
    "arrays": ("one dimensional array", "two dimensional array", "linear search", "sorting"),
    "objects and classes": (
        "objects and classes", "objects of the class", "objects of a class", "object of a class",
        "object declaration", "object declarations", "object instantiation", "new operator",
        "class definition", "class declaration", "instance variable", "member variable",
    ),
    "object oriented programming": (
        "object oriented", "object-oriented programming", "objects and classes", "class and object",
        "objects of the class", "objects of a class", "object of a class", "class definition",
        "object creation", "object instantiation", "instance variable",
        "instance method", "constructor", "method overloading", "inheritance", "encapsulation",
        "polymorphism", "abstraction", "class hierarchy",
    ),
    "sahitya sangama — short stories": (
        "stainless steel patregalu", "kalavida", "tollu gatti", "kathegaara manjanna", "sevaashramada linganna",
    ),
    "sahitya sangama — poems": (
        "aaru hitavaru ninage", "vashistha vishwamitra vivada", "keladi arasara kathe",
        "mankuthimmana kagga", "mithile",
    ),
    "natya mayuri — novel": ("natya mayuri", "chapters 6 to 10", "chapter 6", "chapter 7", "chapter 8", "chapter 9", "chapter 10"),
    "hoovi — drama": ("hoovi", "scenes 8 to 14", "scene 8", "scene 9", "scene 10", "scene 11", "scene 12", "scene 13", "scene 14"),
}


def normalize_for_matching(value: str | None) -> str:
    text = unicodedata.normalize("NFKC", value or "").casefold()
    text = text.replace("&", " and ")
    text = re.sub(r"[^\w]+", " ", text, flags=re.UNICODE)
    return re.sub(r"\s+", " ", text).strip()


def _contains_phrase(text: str, phrase: str) -> bool:
    normalized_phrase = normalize_for_matching(phrase)
    if not normalized_phrase:
        return False
    return f" {normalized_phrase} " in f" {text} "


def get_topic_synonyms(title: str | None) -> tuple[str, ...]:
    """Return aliases using normalized keys (parentheses/punctuation-insensitive)."""
    normalized_title = normalize_for_matching(title)
    for key, values in TOPIC_SYNONYMS.items():
        if normalize_for_matching(key) == normalized_title:
            return values
    return ()


def load_syllabus_profiles(db: Session) -> dict[int, dict[str, Any]]:
    subjects = db.scalars(
        select(Subject).where(Subject.is_active.is_(True))
    ).all()
    profiles: dict[int, dict[str, Any]] = {
        subject.id: {
            "subject_id": subject.id,
            "code": (subject.code or "").upper(),
            "name": subject.name,
            "aliases": set(SUBJECT_ALIASES.get((subject.code or "").upper(), ())) | {subject.name, subject.code or ""},
            "chapters": set(),
            "topics": {},
        }
        for subject in subjects
    }
    rows = db.execute(
        select(
            SyllabusVersion.subject_id,
            Chapter.title,
            Topic.id,
            Topic.title,
            Topic.description,
        )
        .join(Chapter, Chapter.syllabus_version_id == SyllabusVersion.id)
        .outerjoin(Topic, Topic.chapter_id == Chapter.id)
        .where(SyllabusVersion.status == "published")
    ).all()
    for subject_id, chapter_title, topic_id, topic_title, description in rows:
        profile = profiles.get(int(subject_id))
        if profile is None:
            continue
        if chapter_title:
            profile["chapters"].add(str(chapter_title))
        if topic_id and topic_title:
            existing = profile["topics"].setdefault(
                int(topic_id),
                {"topic_id": int(topic_id), "title": str(topic_title), "description": str(description or ""), "chapter_title": str(chapter_title or "")},
            )
            if len(str(description or "")) > len(existing["description"]):
                existing["description"] = str(description or "")
    return profiles


def load_document_texts(db: Session, documents: list[Document], max_chars_per_document: int = 60000) -> dict[int, str]:
    pairs = [
        (document.id, document.active_processing_run_id)
        for document in documents
        if document.active_processing_run_id is not None
    ]
    if not pairs:
        return {}
    predicates = [
        and_(DocumentPage.document_id == document_id, DocumentPage.processing_run_id == run_id)
        for document_id, run_id in pairs
    ]
    page_rows = db.execute(
        select(DocumentPage.document_id, DocumentPage.page_number, DocumentPage.extracted_text)
        .where(or_(*predicates))
        .order_by(DocumentPage.document_id, DocumentPage.page_number)
    ).all()
    texts: dict[int, list[str]] = defaultdict(list)
    lengths: dict[int, int] = defaultdict(int)
    for document_id, _page_number, extracted_text in page_rows:
        doc_id = int(document_id)
        remaining = max_chars_per_document - lengths[doc_id]
        if remaining <= 0:
            continue
        chunk = str(extracted_text or "")[:remaining]
        if chunk:
            texts[doc_id].append(chunk)
            lengths[doc_id] += len(chunk)
    return {doc_id: "\n".join(parts) for doc_id, parts in texts.items()}


def infer_subject_candidates(
    document: Document,
    extracted_text: str,
    profiles: dict[int, dict[str, Any]],
) -> dict[int, dict[str, Any]]:
    filename_text = normalize_for_matching(document.original_filename)
    content_text = normalize_for_matching(extracted_text)
    code_hint = paper_subject_code_hint(document.original_filename, extracted_text)
    found: dict[int, dict[str, Any]] = {}

    # A recognised ICSE paper code is authoritative enough to disambiguate
    # closely related subjects (for example HCG1 vs HCG2, SCI1 vs SCI2 vs SCI3).
    # Only return it when the corresponding subject exists in the active syllabus
    # catalogue; optional subjects such as Kannada are added explicitly by the
    # idempotent setup script rather than being silently created during a read.
    if code_hint is not None:
        hinted_code, evidence = code_hint
        matching_profiles = [
            (subject_id, profile) for subject_id, profile in profiles.items()
            if str(profile.get("code", "")).upper() == hinted_code
        ]
        if not matching_profiles:
            return {}
        subject_id, profile = matching_profiles[0]
        return {
            int(subject_id): {
                "subject_id": int(subject_id),
                "subject_code": hinted_code,
                "subject_name": profile["name"],
                "score": 30.0,
                "confidence": 0.99,
                "source": "paper_code_inference",
                "matched_terms": [evidence],
            }
        }
    for subject_id, profile in profiles.items():
        code = profile["code"]
        score = 0.0
        matched: list[str] = []
        filename_matches = [
            alias for alias in profile["aliases"]
            if _contains_phrase(filename_text, alias)
        ]
        if filename_matches:
            score += 8.0
            matched.extend(f"filename:{alias}" for alias in sorted(filename_matches))

        normalized_subject_code = normalize_for_matching(code)
        content_aliases = [
            alias for alias in profile["aliases"]
            # Subject codes (MAT, BIO, ENG-L, COMP, etc.) often appear in
            # citations or filenames embedded in study packs. They are useful
            # as filename evidence, not as standalone content evidence.
            if normalize_for_matching(alias) != normalized_subject_code
            and len(normalize_for_matching(alias)) > 3
            and _contains_phrase(content_text, alias)
        ]
        if content_aliases:
            score += 5.0
            matched.extend(f"content:{alias}" for alias in sorted(content_aliases))

        distinctive = SUBJECT_DISTINCTIVE_TERMS.get(code, ())
        distinctive_matches = [term for term in distinctive if _contains_phrase(content_text, term)]
        for term in distinctive_matches:
            score += 2.5
            matched.append(term)

        topic_matches: list[str] = []
        for topic in profile["topics"].values():
            title = topic["title"]
            normalized_title = normalize_for_matching(title)
            if len(normalized_title) >= 5 and _contains_phrase(content_text, title):
                topic_matches.append(title)
        for chapter in profile["chapters"]:
            normalized_chapter = normalize_for_matching(chapter)
            if len(normalized_chapter) >= 7 and _contains_phrase(content_text, chapter):
                score += 1.0
                matched.append(f"chapter:{chapter}")
        if topic_matches:
            score += min(7.5, len(set(topic_matches)) * 2.5)
            matched.extend(f"topic:{title}" for title in sorted(set(topic_matches)))

        # A file that merely mentions a broad subject word is not enough unless
        # the subject is in its name or there is syllabus-specific evidence.
        qualifies = bool(filename_matches or content_aliases or len(set(topic_matches)) >= 1 or distinctive_matches)
        if not qualifies:
            continue
        source = "filename_inference" if filename_matches else "content_inference"
        confidence = min(0.98, 0.50 + score / 35.0)
        found[int(subject_id)] = {
            "subject_id": int(subject_id),
            "subject_code": code,
            "subject_name": profile["name"],
            "score": round(score, 2),
            "confidence": round(confidence, 2),
            "source": source,
            "matched_terms": matched[:12],
        }
    return found


def infer_documents_for_subjects(
    db: Session,
    documents: list[Document],
    profiles: dict[int, dict[str, Any]] | None = None,
) -> tuple[dict[int, dict[int, dict[str, Any]]], dict[int, dict[str, Any]]]:
    profiles = profiles or load_syllabus_profiles(db)
    texts = load_document_texts(db, documents)
    by_document: dict[int, dict[int, dict[str, Any]]] = {}
    for document in documents:
        by_document[document.id] = infer_subject_candidates(
            document,
            texts.get(document.id, ""),
            profiles,
        )
    return by_document, profiles


def infer_topic_for_question(
    question_text: str,
    subject_id: int,
    profiles: dict[int, dict[str, Any]],
) -> dict[str, Any] | None:
    profile = profiles.get(subject_id)
    if not profile:
        return None
    normalized = normalize_for_matching(question_text)
    best: tuple[float, dict[str, Any], list[str]] | None = None
    for topic in profile["topics"].values():
        candidates = [topic["title"]]
        candidates.extend(get_topic_synonyms(topic["title"]))
        matched = [term for term in candidates if _contains_phrase(normalized, term)]
        if not matched:
            continue
        # Prefer the longest, most specific matching phrase.
        score = max(len(normalize_for_matching(term).split()) * 2 + len(normalize_for_matching(term)) / 100 for term in matched)
        if best is None or score > best[0]:
            best = (score, topic, matched)
    if best is None:
        return None
    _score, topic, matched_terms = best
    return {
        "topic_id": topic["topic_id"],
        "topic_title": topic["title"],
        "chapter_title": topic["chapter_title"],
        "mapping_review_status": "inferred",
        "mapping_kind": "content_inference",
        "matched_terms": matched_terms,
    }
