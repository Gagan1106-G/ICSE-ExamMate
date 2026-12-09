import re
from collections import Counter, defaultdict
from app.models.extracted_question import ExtractedQuestion
def _top_level_number(question_number: str) -> str:
    match = re.match(r"^\s*(\d+)", question_number or "")
    return match.group(1) if match else "Unnumbered"
def _hierarchy_depth(question_number: str) -> int:
    return len(re.findall(r"\([^)]*\)", question_number or ""))
def _breakdown(counter, formatter=None):
    items = []
    for key, count in counter.items():
        if formatter:
            label = formatter(key)
        else:
            label = str(key)
        items.append({
            "label": label,
            "count": count,
        })
    return sorted(
        items,
        key=lambda item: (-item["count"], item["label"]),
    )
def build_question_analysis(
    document_id: int,
    run_id: int,
    parser_version: str,
    rows: list[ExtractedQuestion],
) -> dict:
    if not rows:
        raise ValueError("Cannot analyze an empty question extraction.")
    rows = sorted(
        rows,
        key=lambda row: (row.page_number, row.id),
    )
    type_counter = Counter()
    marks_counter = Counter()
    depth_counter = Counter()
    groups = defaultdict(list)
    confidence_values = []
    records_with_parent = 0
    for row in rows:
        qtype = row.question_type or "unclassified"
        type_counter[qtype] += 1
        marks_counter[row.marks] += 1
        depth = _hierarchy_depth(row.question_number)
        depth_counter[depth] += 1
        group_number = _top_level_number(row.question_number)
        groups[group_number].append(row)
        if row.parent_question_number:
            records_with_parent += 1
        if row.confidence is not None:
            confidence_values.append(float(row.confidence))
    question_groups = []
    def group_sort_key(value):
        return (0, int(value)) if value.isdigit() else (1, value)
    for group_number in sorted(groups, key=group_sort_key):
        group_rows = groups[group_number]
        group_types = Counter(
            row.question_type or "unclassified"
            for row in group_rows
        )
        group_marks = sum(
            1 for row in group_rows if row.marks is not None
        )
        question_groups.append({
            "group_number": group_number,
            "record_count": len(group_rows),
            "page_numbers": sorted({
                row.page_number for row in group_rows
            }),
            "type_breakdown": _breakdown(group_types),
            "marked_records": group_marks,
            "unmarked_records": len(group_rows) - group_marks,
            "maximum_hierarchy_depth": max(
                _hierarchy_depth(row.question_number)
                for row in group_rows
            ),
        })
    if confidence_values:
        confidence_summary = {
            "average": round(
                sum(confidence_values) / len(confidence_values), 4
            ),
            "minimum": round(min(confidence_values), 4),
            "maximum": round(max(confidence_values), 4),
            "low_confidence_records": sum(
                1 for value in confidence_values if value < 0.70
            ),
        }
    else:
        confidence_summary = {
            "average": None,
            "minimum": None,
            "maximum": None,
            "low_confidence_records": 0,
        }
    marks_distribution = []
    for marks in sorted(
        (key for key in marks_counter if key is not None)
    ):
        marks_distribution.append({
            "label": f"{marks} marks",
            "count": marks_counter[marks],
        })
    if None in marks_counter:
        marks_distribution.append({
            "label": "Unassigned",
            "count": marks_counter[None],
        })
    depth_distribution = [
        {
            "label": f"Depth {depth}",
            "count": count,
        }
        for depth, count in sorted(depth_counter.items())
    ]
    return {
        "document_id": document_id,
        "active_question_run_id": run_id,
        "parser_version": parser_version,
        "total_records": len(rows),
        "page_count": len({row.page_number for row in rows}),
        "page_numbers": sorted({row.page_number for row in rows}),
        "question_group_count": len(question_groups),
        "question_type_breakdown": _breakdown(type_counter),
        "marks_distribution": marks_distribution,
        "hierarchy_depth_distribution": depth_distribution,
        "records_with_parent_reference": records_with_parent,
        "records_without_parent_reference": len(rows) - records_with_parent,
        "question_groups": question_groups,
        "confidence_summary": confidence_summary,
        "notes": [
            "Question-type counts represent extracted records, including "
            "group/container records and subparts.",
            "MCQ group records and individual MCQs are reported separately.",
            "Marks distribution reports stored marks per record. "
            "Do not sum these values to infer total paper marks because "
            "parent and child records may overlap.",
            "Topic-wise classification is not yet available in the "
            "extracted-question model.",
            "Importance based on repeated appearances requires multiple "
            "question papers from different examination years.",
            "Extraction confidence is the parser's stored estimate and "
            "is not independently calibrated.",
        ],
    }
