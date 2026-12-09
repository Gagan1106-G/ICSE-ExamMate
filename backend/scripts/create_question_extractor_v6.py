from pathlib import Path
backend = Path.cwd()
parser_dir = backend / "app" / "services"
scripts_dir = backend / "scripts"
v5_path = parser_dir / "question_extractor_v5.py"
source = v5_path.read_text(encoding="utf-8")
lines = source.splitlines()
# 1. Give explicit algebra instructions priority over inherited graph context.
mcq_index = next(
    (i for i, line in enumerate(lines) if line.strip() == "if is_mcq:"),
    None,
)
if mcq_index is None or lines[mcq_index + 1].strip() != 'return "mcq"':
    raise SystemExit("Could not safely locate the MCQ classification block.")
algebra_rule = [
    "    # Explicit algebra wording in this question takes priority over context.",
    "    if re.search(",
    r'        r"\bpolynomial\b|\bquadratic\b|\binequation\b|\bequation\b|\bmatrix\b|',
    r'        r"\barithmetic progression\b|\bgeometric progression\b|\bproportion\b|',
    r'        r"\bfactoris[ez]e\b|\broots\b",',
    "        text.lower(),",
    "    ):",
    '        return "algebra"',
]
lines[mcq_index + 2:mcq_index + 2] = algebra_rule
# 2. Add "following graph" and "given graph" as graph-classification cues.
graph_matches = [
    i for i, line in enumerate(lines)
    if r"\bhistogram\b" in line and r"\bgraph represents\b" in line
]
if len(graph_matches) != 1:
    raise SystemExit(
        f"Expected one graph classification rule; found {len(graph_matches)}."
    )
graph_line = lines[graph_matches[0]]
graph_line = graph_line.replace(
    r"|\bgraph represents\b",
    r"|\bgraph represents\b|\bfollowing graph\b|\bgiven graph\b",
)
lines[graph_matches[0]] = graph_line
# 3. Recognise the parallel symbol in geometry questions.
geometry_matches = [
    i for i, line in enumerate(lines)
    if r"\btriangle\b" in line and r"\bsimilar triangles\b" in line
]
if len(geometry_matches) != 1:
    raise SystemExit(
        f"Expected one geometry classification rule; found {len(geometry_matches)}."
    )
geometry_line = lines[geometry_matches[0]]
geometry_line = geometry_line.replace(
    r"|\bsimilar triangles\b",
    r"|\bsimilar triangles\b|\bparallel\b|∥",
)
lines[geometry_matches[0]] = geometry_line
source = "\n".join(lines) + "\n"
# 4. Rename the parser function for this version.
old_function = "extract_questions_from_pages_v4"
if old_function not in source:
    raise SystemExit("V4 parser function name was not found in the V5 source.")
source = source.replace(
    old_function,
    "extract_questions_from_pages_v6",
)
# 5. Infer unclear algebra parent/short-child types from their direct children.
refinement = '''
    # Refine an unclear parent when its direct children establish an algebra task.
    children_by_parent = {}
    for record in unique:
        parent = record.get("parent_question_number")
        if parent:
            children_by_parent.setdefault(parent, []).append(record)
    for record in unique:
        if record.get("question_type") != "other":
            continue
        children = children_by_parent.get(
            record.get("question_number"), []
        )
        child_types = {
            child.get("question_type") for child in children
        }
        if (
            "algebra" in child_types
            and child_types.issubset({"algebra", "calculation", "other"})
        ):
            record["question_type"] = "algebra"
            # Brief calculation-labelled prompts inherit the algebra context.
            for child in children:
                if (
                    child.get("question_type") == "calculation"
                    and len(child.get("question_text", "")) <= 32
                ):
                    child["question_type"] = "algebra"
    # Refresh provisional scores after classification refinements.
    for record in unique:
        record["confidence"] = confidence_score(
            record["question_text"],
            record["question_type"],
        )
'''
if source.count("    return unique") != 1:
    raise SystemExit("Could not safely locate the parser return statement.")
source = source.replace(
    "    return unique",
    refinement + "\n    return unique",
    1,
)
# Verify all intended changes before creating either V6 file.
required_checks = [
    "extract_questions_from_pages_v6",
    r"\bfollowing graph\b",
    r"\bparallel\b|∥",
    "children_by_parent",
    'record["confidence"] = confidence_score(',
]
for check in required_checks:
    if check not in source:
        raise SystemExit(f"V6 source verification failed: {check}")
# Clone the V5 preview script and point it to V6.
v5_preview = scripts_dir / "preview_question_extraction_v5.py"
preview = v5_preview.read_text(encoding="utf-8")
if "question_extractor_v5" not in preview:
    raise SystemExit("V5 preview import was not found.")
if "question_extraction_v5_document_" not in preview:
    raise SystemExit("V5 preview output filename was not found.")
preview = preview.replace(
    "question_extractor_v5",
    "question_extractor_v6",
)
preview = preview.replace(
    "extract_questions_from_pages_v4",
    "extract_questions_from_pages_v6",
)
preview = preview.replace(
    "question_extraction_v5_document_",
    "question_extraction_v6_document_",
)
preview = preview.replace(
    "question-extractor-v5",
    "question-extractor-v6",
)
preview = preview.replace("V5", "V6")
if "question_extractor_v5" in preview:
    raise SystemExit("V5 import remains in the V6 preview script.")
v6_parser = parser_dir / "question_extractor_v6.py"
v6_preview = scripts_dir / "preview_question_extraction_v6.py"
v6_parser.write_text(source, encoding="utf-8")
v6_preview.write_text(preview, encoding="utf-8")
print("V6 parser created:", v6_parser)
print("V6 preview created:", v6_preview)
print("V5 files unchanged.")
print("Database unchanged.")
