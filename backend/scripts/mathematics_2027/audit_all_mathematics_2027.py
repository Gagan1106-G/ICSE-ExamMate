import json
from pathlib import Path
from collections import Counter
folder = Path("scripts/mathematics_2027")
files = [
    "batch_01_gst.json",
    "batch_02_banking.json",
    "batch_03_shares.json",
    "batch_04_linear_inequations.json",
    "batch_05_quadratic_equations.json",
    "batch_06_ratio_proportion.json",
    "batch_07_factorisation.json",
    "batch_08_matrices.json",
    "batch_09_ap_gp.json",
    "batch_10_similarity.json",
    "batch_11_loci_circles_constructions.json",
    "batch_12_mensuration_trigonometry_heights.json",
    "batch_13_statistics_probability.json",
    "batch_14_coordinate_geometry.json",
]
topic_map = {}
for ids, topic in [
    (range(1,5),1), (range(5,8),2), (range(8,12),3),
    (range(12,14),4), (range(14,17),5), (range(17,20),6),
    (range(20,23),7), (range(23,27),8), (range(27,30),9),
    (range(30,33),10), (range(33,35),11), (range(35,39),12),
    (range(39,43),13), (range(43,45),14), (range(45,48),15),
    (range(48,52),16), (range(52,55),17), (range(55,59),18),
    (range(66,72),235), (range(72,75),236)
]:
    for sid in ids:
        topic_map[sid] = topic
corrections = [
    ("batch_02_banking.json", "Calculate the interest on a monthly deposit", "C"),
    ("batch_03_shares.json", "A person buys 40 shares at", "C"),
    ("batch_04_linear_inequations.json", "Solve 2(x", "A"),
    ("batch_06_ratio_proportion.json", "If 7:14 = x:20", "C"),
    ("batch_07_factorisation.json", "leaves a remainder of 8", "B"),
    ("batch_07_factorisation.json", "x + 2 is a factor", "A"),
    ("batch_09_ap_gp.json", "first term of an AP is 7", "A"),
    ("batch_09_ap_gp.json", "sum of the first 6 terms of the AP", "D"),
    ("batch_09_ap_gp.json", "first term of an AP is 5 and the 10th term", "C"),
]
def load_file(name):
    path = folder / name
    if not path.exists():
        raise FileNotFoundError(f"Missing batch file: {path}")
    return path, json.loads(path.read_text(encoding="utf-8-sig"))
loaded = {}
for name in files:
    path, data = load_file(name)
    loaded[name] = (path, data)
# Apply previously identified answer-key corrections.
print("\n--- APPLYING KNOWN ANSWER CORRECTIONS ---")
for filename, phrase, answer in corrections:
    path, data = loaded[filename]
    matches = [
        q for q in data["questions"]
        if phrase.lower() in q["question"].lower()
    ]
    if len(matches) != 1:
        raise ValueError(
            f"Expected exactly one match for '{phrase}' in {filename}; "
            f"found {len(matches)}"
        )
    matches[0]["correct_answer"] = answer
    print(f"Corrected {filename}: {phrase} -> {answer}")
# Replace one Loci question outside the specified syllabus scope.
path, data = loaded["batch_11_loci_circles_constructions.json"]
matches = [
    q for q in data["questions"]
    if "fixed distance from a straight line" in q["question"].lower()
]
if len(matches) == 1:
    q = matches[0]
    q["question"] = "The two angle bisectors of intersecting lines are:"
    q["options"] = {
        "A": "Perpendicular to each other",
        "B": "Parallel",
        "C": "Coincident with the original lines",
        "D": "Always horizontal"
    }
    q["correct_answer"] = "A"
    q["explanation"] = (
        "The internal and external angle bisectors of two intersecting "
        "lines are perpendicular to each other."
    )
    print("Replaced one out-of-scope Loci question.")
else:
    print("Loci replacement already applied or original wording differs; leaving it unchanged.")
# Save corrections.
for path, data in loaded.values():
    path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )
# Validate all batches.
all_examples = []
all_questions = []
for name, (path, data) in loaded.items():
    if not isinstance(data.get("examples"), list):
        raise ValueError(f"{name}: examples must be a list.")
    if not isinstance(data.get("questions"), list):
        raise ValueError(f"{name}: questions must be a list.")
    all_examples.extend(data["examples"])
    all_questions.extend(data["questions"])
example_counts = Counter()
question_counts = Counter()
errors = []
for item in all_examples:
    sid = item.get("subtopic_id")
    if sid not in topic_map:
        errors.append(f"Example has unknown subtopic ID: {sid}")
        continue
    example_counts[sid] += 1
    if item.get("topic_id") != topic_map[sid]:
        errors.append(f"Example topic ID mismatch for subtopic {sid}")
    for field in ("title", "question", "solution", "difficulty"):
        if not item.get(field):
            errors.append(f"Example {sid} missing {field}")
for q in all_questions:
    sid = q.get("subtopic_id")
    if sid not in topic_map:
        errors.append(f"Question has unknown subtopic ID: {sid}")
        continue
    question_counts[sid] += 1
    if q.get("topic_id") != topic_map[sid]:
        errors.append(f"Question topic ID mismatch for subtopic {sid}")
    options = q.get("options")
    if not isinstance(options, dict) or len(options) != 4:
        errors.append(f"Question {sid} does not have exactly four options.")
        continue
    if set(options.keys()) != {"A", "B", "C", "D"}:
        errors.append(f"Question {sid} options must use A, B, C, D.")
    if q.get("correct_answer") not in options:
        errors.append(f"Question {sid} has invalid answer key.")
    for field in ("question", "explanation", "difficulty"):
        if not q.get(field):
            errors.append(f"Question {sid} missing {field}")
expected_ids = sorted(topic_map)
for sid in expected_ids:
    if example_counts[sid] != 2:
        errors.append(
            f"Subtopic {sid}: expected 2 examples, found {example_counts[sid]}"
        )
    if question_counts[sid] != 5:
        errors.append(
            f"Subtopic {sid}: expected 5 questions, found {question_counts[sid]}"
        )
print("\n--- MASTER MATHEMATICS AUDIT ---")
print("Batch files:", len(files))
print("Subtopics:", len(expected_ids))
print("Worked examples:", len(all_examples))
print("Practice questions:", len(all_questions))
print("Example count per subtopic: 2")
print("Question count per subtopic: 5")
if errors:
    print("\nAUDIT FAILED:")
    for error in errors:
        print("-", error)
    raise SystemExit(1)
assert len(all_examples) == 134
assert len(all_questions) == 335
print("\nALL BATCHES PASSED STRUCTURAL AUDIT")
print("ALL SUBTOPIC COUNTS PASSED")
print("ALL TOPIC IDS PASSED")
print("ALL ANSWER KEYS MATCH AVAILABLE OPTIONS")
print("MATHEMATICS MASTER AUDIT SUCCESSFUL")

