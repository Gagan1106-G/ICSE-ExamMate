import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sqlalchemy import and_
from app.database.connection import SessionLocal
from app.models.subject import Subject
from app.models.syllabus_version import SyllabusVersion
from app.models.chapter import Chapter
from app.models.topic import Topic
from app.models.subtopic import Subtopic
from app.models.learning_content import LearningContent
from app.models.learning_example import LearningExample
from app.models.practice_question import PracticeQuestion
from app.models.learning_resource import LearningResource
SYLLABUS_VERSION_ID = 1
SUBJECT_ID = 1
OFFICIAL_SYLLABUS_URL = (
    "https://cisce.org/wp-content/uploads/2025/02/9.-Mathematics.pdf"
)
# Each topic contains its official syllabus subtopic structure.
# Existing subtopics are retained; only missing ones are inserted.
SYLLABUS = {
    "Goods and Services Tax (GST)": [
        "GST calculations",
        "Discount and taxable value",
        "Input tax credit",
        "GST invoice calculations",
    ],
    "Banking": [
        "Recurring deposits",
        "Interest calculations",
        "Maturity value",
    ],
    "Shares and Dividends": [
        "Shares and face value",
        "Market value",
        "Dividend",
        "Rate of return",
    ],
    "Linear Inequations": [
        "Solving linear inequations",
        "Representing solutions on a number line",
    ],
    "Quadratic Equations": [
        "Solving quadratic equations",
        "Quadratic formula",
        "Nature of roots",
    ],
    "Ratio and Proportion": [
        "Properties of proportion",
        "Continued proportion",
        "Applications",
    ],
    "Factorisation of Polynomials": [
        "Remainder theorem",
        "Factor theorem",
        "Factorisation",
    ],
    "Matrices": [
        "Order of a matrix",
        "Types of matrices",
        "Addition and subtraction",
        "Multiplication",
    ],
    "Arithmetic and Geometric Progression": [
        "Arithmetic progression",
        "Geometric progression",
        "General term and sums",
    ],
    "Coordinate Geometry": [
        "Reflection of points",
        "Section and midpoint formula",
        "Centroid of a triangle",
        "Slope or gradient of a line",
        "Equations of straight lines",
        "Parallel and perpendicular lines",
    ],
    "Similarity": [
        "Similar triangles",
        "Basic proportionality",
        "Areas of similar triangles",
    ],
    "Loci": [
        "Locus of points",
        "Geometrical constructions",
    ],
    "Circles": [
        "Angles in the same segment",
        "Cyclic quadrilaterals",
        "Tangent properties",
        "Intersecting chords",
    ],
    "Constructions": [
        "Tangents from an external point",
        "Circumscribing a circle about a triangle",
        "Inscribing a circle in a triangle and regular hexagon",
    ],
    "Cylinder, Cone and Sphere": [
        "Curved surface area",
        "Total surface area",
        "Volume",
        "Combination of solids",
    ],
    "Trigonometric Identities": [
        "Standard identities",
        "Simplification and verification",
    ],
    "Heights and Distances": [
        "Angles of elevation",
        "Angles of depression",
        "Applications",
    ],
    "Measures of Central Tendency": [
        "Mean",
        "Median",
        "Mode",
        "Grouped frequency distributions",
    ],
    "Histograms and Ogives": [
        "Histograms",
        "Ogives",
        "Cumulative frequency",
    ],
    "Probability": [
        "Random experiments",
        "Sample space",
        "Events",
        "Probability calculations",
    ],
}
# Topic-specific lesson guidance. These notes are used to create
# meaningful subtopic lessons instead of empty placeholder records.
TOPIC_GUIDES = {
    "Goods and Services Tax (GST)": """
GST is an indirect tax applied to the supply of goods and services.
Study the taxable value, discount, GST rate, CGST, SGST, IGST and
the calculation of the final invoice amount. For an intra-state
transaction, GST is generally divided equally into CGST and SGST.
For an inter-state transaction, IGST applies.
""",
    "Banking": """
Recurring deposits involve depositing a fixed amount every month
for a fixed period. Learn the principal deposited, number of months,
annual rate of interest, recurring deposit interest and maturity
value. For monthly instalment P, n months and annual rate r percent:
Interest = P × n(n+1) × r / 2400. Maturity value is total deposits
plus interest.
""",
    "Shares and Dividends": """
A share represents a unit of ownership in a company. Distinguish
face value from market value. Dividend is calculated on face value,
not market value. Dividend per share = face value × dividend rate
/ 100. Rate of return = annual dividend per share / market value
per share × 100.
""",
    "Linear Inequations": """
A linear inequation uses inequality signs such as <, >, ≤ and ≥.
Solve it using algebraic operations. When multiplying or dividing
both sides by a negative number, reverse the inequality sign.
Represent the solution set on a number line using the correct
open or closed endpoint.
""",
    "Quadratic Equations": """
A quadratic equation has the form ax² + bx + c = 0, where a is
not zero. Solve by factorisation or the quadratic formula:
x = (-b ± √(b² - 4ac)) / 2a. The discriminant D = b² - 4ac
determines the nature of the roots.
""",
    "Ratio and Proportion": """
A proportion states that two ratios are equal. If a:b = c:d,
then ad = bc. Study the properties of proportion, continued
proportion and applications involving direct and inverse
relationships as prescribed in the syllabus.
""",
    "Factorisation of Polynomials": """
Polynomial factorisation expresses a polynomial as a product
of simpler factors. The remainder theorem states that the
remainder when f(x) is divided by (x-a) is f(a). The factor
theorem states that (x-a) is a factor if and only if f(a)=0.
""",
    "Matrices": """
A matrix is a rectangular arrangement of elements in rows and
columns. Its order is rows × columns. Addition and subtraction
require matrices of the same order. Matrix multiplication is
possible when the number of columns of the first matrix equals
the number of rows of the second matrix.
""",
    "Arithmetic and Geometric Progression": """
An arithmetic progression has a constant common difference d.
Its nth term is a + (n-1)d. A geometric progression has a constant
common ratio r. Its nth term is ar^(n-1). Identify the sequence
type before applying the relevant term or sum formula.
""",
    "Coordinate Geometry": """
Coordinate Geometry in the ICSE Class X syllabus includes
reflection of points in specified axes and lines, internal
section formula, midpoint formula, centroid coordinates,
slope or gradient, straight-line equations in slope-intercept
and two-point forms, and conditions for parallel and
perpendicular lines.
""",
    "Similarity": """
Triangles are similar when their corresponding angles are equal
and corresponding sides are proportional. Study the criteria
for similarity, the Basic Proportionality Theorem and its
converse, and the relationship between the areas of similar
triangles and the squares of corresponding sides.
""",
    "Loci": """
A locus is the path followed by a point satisfying a fixed
geometrical condition. Important loci include points at a fixed
distance from a fixed point, points equidistant from two
intersecting lines, and points equidistant from two fixed points.
Understand the corresponding circle, angle bisectors and
perpendicular bisector constructions.
""",
    "Circles": """
Study circle theorems involving angles in the same segment,
angles in a semicircle, cyclic quadrilaterals, tangents and
secants. Learn the relationships between intersecting chords
and apply the relevant theorem carefully in geometrical proofs
and numerical problems.
""",
    "Constructions": """
Geometrical constructions require accurate use of a ruler and
compass. Practise constructing tangents from an external point
and the prescribed circumscribed and inscribed circles involving
triangles and a regular hexagon. Show construction arcs clearly.
""",
    "Cylinder, Cone and Sphere": """
Study the curved surface area, total surface area and volume
of right circular cylinders, cones and spheres. Apply the
appropriate formula to direct problems, cost calculations,
inner and outer dimensions, melting and recasting, and
combinations of solids. Frustums are outside this scope.
""",
    "Trigonometric Identities": """
Learn and apply the standard identities:
sin²A + cos²A = 1,
1 + tan²A = sec²A,
1 + cot²A = cosec²A.
Use these identities to simplify expressions and verify
identities for the prescribed angle range.
""",
    "Heights and Distances": """
Heights and distances problems use angles of elevation and
depression with right-angled triangles. Draw a labelled
diagram, identify the opposite and adjacent sides, select
the correct trigonometric ratio and calculate the unknown
height or horizontal distance.
""",
    "Measures of Central Tendency": """
Measures of central tendency describe the centre of a data set.
Study mean, median and mode for raw and grouped data. For
grouped distributions, identify class intervals, frequencies,
class marks, median class and modal class before calculating.
""",
    "Histograms and Ogives": """
A histogram represents a grouped frequency distribution using
adjacent rectangles. An ogive is a cumulative frequency curve.
Study less-than cumulative frequencies, reading the median
and quartiles from an ogive, interquartile range and finding
the mode from a histogram.
""",
    "Probability": """
Probability measures the likelihood of an event. Identify the
random experiment, sample space and event. For equally likely
outcomes, P(E) = number of favourable outcomes / total number
of outcomes. Probability lies between zero and one.
""",
}
SUBTOPIC_FOCUS = {
    "GST calculations": "Practise calculating GST on a taxable amount and separating CGST, SGST or IGST where applicable.",
    "Discount and taxable value": "Calculate the discount first, then determine the taxable value on which GST is applied.",
    "Input tax credit": "Understand eligible input tax credit and how it affects the net GST payable.",
    "GST invoice calculations": "Combine marked price, discount, taxable value, GST and final invoice amount in the correct order.",
    "Recurring deposits": "Identify the monthly instalment, deposit period and annual interest rate.",
    "Interest calculations": "Apply the recurring deposit interest formula and keep the time period in months.",
    "Maturity value": "Add the total amount deposited and the interest earned to obtain maturity value.",
    "Shares and face value": "Distinguish the nominal face value of a share from its current market price.",
    "Market value": "Calculate the total investment using market price per share and number of shares.",
    "Dividend": "Calculate dividend using face value and the declared dividend percentage.",
    "Rate of return": "Compare annual dividend income with the amount invested using market value.",
    "Solving linear inequations": "Perform equivalent algebraic operations and reverse the inequality when multiplying or dividing by a negative value.",
    "Representing solutions on a number line": "Use an open endpoint for a strict inequality and a closed endpoint for an inclusive inequality.",
    "Solving quadratic equations": "Rearrange into standard form and solve by factorisation where possible.",
    "Quadratic formula": "Substitute a, b and c carefully into the quadratic formula.",
    "Nature of roots": "Use the discriminant to determine whether roots are real and distinct, real and equal, or non-real.",
    "Properties of proportion": "Apply the product of extremes equals the product of means and other valid proportion properties.",
    "Continued proportion": "Recognise a:b = b:c and use the relationship between the three quantities.",
    "Applications": "Translate a word problem into ratios or proportions before solving.",
    "Remainder theorem": "Substitute the appropriate value into the polynomial to obtain the remainder.",
    "Factor theorem": "Test whether a proposed linear expression is a factor by evaluating the polynomial.",
    "Factorisation": "Use suitable algebraic identities and the factor theorem to express polynomials as products.",
    "Order of a matrix": "Count rows and columns and state the order as rows by columns.",
    "Types of matrices": "Recognise row, column, square, zero, diagonal, scalar and identity matrices.",
    "Addition and subtraction": "Operate on corresponding elements of matrices having the same order.",
    "Multiplication": "Check compatible matrix dimensions and multiply rows by columns.",
    "Arithmetic progression": "Identify the first term and common difference.",
    "Geometric progression": "Identify the first term and common ratio.",
    "General term and sums": "Choose the correct nth-term or sum formula for the sequence type.",
    "Reflection of points": "Apply coordinate sign changes for reflection in the axes, origin and prescribed parallel lines.",
    "Section and midpoint formula": "Use the internal section formula and midpoint formula with correctly ordered coordinates.",
    "Centroid of a triangle": "Find the centroid by taking the arithmetic mean of the three vertex coordinates.",
    "Slope or gradient of a line": "Interpret slope as the change in y divided by the change in x and relate it to tan of the inclination angle.",
    "Equations of straight lines": "Use y = mx + c or the two-point form using the supplied coordinates.",
    "Parallel and perpendicular lines": "Compare gradients; parallel lines have equal slopes and perpendicular non-vertical lines have slopes whose product is -1.",
    "Similar triangles": "Match corresponding vertices and compare corresponding angles and sides.",
    "Basic proportionality theorem": "Apply the theorem and its converse to a line parallel to one side of a triangle.",
    "Areas of similar triangles": "Use the square of the ratio of corresponding sides to compare areas.",
    "Locus of points": "Translate a fixed geometrical condition into its corresponding locus.",
    "Geometrical constructions": "Construct the required locus accurately using ruler and compass.",
    "Angles in the same segment": "Use the theorem that angles subtended by the same chord in the same segment are equal.",
    "Cyclic quadrilaterals": "Apply the supplementary opposite-angle property of a cyclic quadrilateral.",
    "Tangent properties": "Use the perpendicular relationship between a tangent and radius at the point of contact and equal tangents from an external point.",
    "Intersecting chords": "Apply the product relationship between the segments of intersecting chords.",
    "Tangents from an external point": "Construct the two tangents from an external point to a circle using the prescribed geometrical method.",
    "Circumscribing a circle about a triangle": "Locate the circumcentre using perpendicular bisectors and draw the circumcircle.",
    "Inscribing a circle in a triangle and regular hexagon": "Locate the incentre using angle bisectors and construct the required incircle.",
    "Curved surface area": "Select the curved surface area formula for the given solid and substitute the radius and height or slant height.",
    "Total surface area": "Include all required curved and flat surfaces in the total surface area.",
    "Volume": "Use the appropriate volume formula and maintain consistent units.",
    "Combination of solids": "Separate the solid into known shapes and add or subtract the relevant surface areas or volumes.",
    "Standard identities": "Memorise the three standard trigonometric identities and recognise when each applies.",
    "Simplification and verification": "Transform one side using identities and algebraic operations to establish the required equality.",
    "Angles of elevation": "Draw the horizontal reference line and identify the angle looking upwards.",
    "Angles of depression": "Draw the horizontal reference line at the observer and identify the downward angle.",
    "Applications": "Model the situation with a labelled right-angled triangle and select the appropriate ratio.",
    "Mean": "Calculate the arithmetic mean using the sum of observations divided by the number of observations, or the grouped-data method.",
    "Median": "Arrange raw data or locate the median position and identify the median class for grouped data.",
    "Mode": "Identify the most frequent observation or the modal class in a grouped distribution.",
    "Grouped frequency distributions": "Identify class boundaries, class marks and frequencies, and use the prescribed mean methods.",
    "Histograms": "Construct adjacent rectangles using class intervals and frequencies, accounting for unequal class widths where required.",
    "Ogives": "Construct a less-than cumulative frequency curve and read the required values from it.",
    "Cumulative frequency": "Build a running total of frequencies and use it to locate the median and quartiles.",
    "Random experiments": "Identify an experiment whose individual outcome is uncertain but whose possible outcomes are known.",
    "Sample space": "List all possible outcomes of the experiment without omissions or repetitions.",
    "Events": "Represent an event as a subset of the sample space.",
    "Probability calculations": "Count favourable and total equally likely outcomes and simplify the resulting fraction.",
}
def make_lesson(topic_title, subtopic_title):
    guide = TOPIC_GUIDES.get(topic_title, "")
    focus = SUBTOPIC_FOCUS.get(
        subtopic_title,
        "Understand the concept, identify the given information, and apply the appropriate mathematical method."
    )
    return f"""# {subtopic_title}
## 1. Topic overview
This lesson is part of **{topic_title}**, in the ICSE Class X Mathematics syllabus for 2027.
{guide.strip()}
## 2. What you will learn
{focus}
## 3. How to approach questions
1. Read the question carefully and identify what is given.
2. Write the relevant definition, property, theorem or formula.
3. Substitute the given values carefully.
4. Show the intermediate calculation steps.
5. Include the correct units, signs, notation or geometrical reasoning.
6. Check whether the final answer satisfies the question.
## 4. Important examination habits
- Write each mathematical step clearly.
- Do not skip formula substitution.
- Keep fractions and signs accurate.
- Draw a labelled diagram when the question requires one.
- State the theorem or property used in geometrical questions.
## 5. Revision checklist
Make sure you can explain the main concept, identify the correct method,
solve a standard problem and verify your final answer.
"""
def main():
    db = SessionLocal()
    added_subtopics = 0
    added_lessons = 0
    added_resources = 0
    preserved_lessons = 0
    preserved_examples = 0
    missing_topics = []
    try:
        subject = db.query(Subject).filter(
            Subject.id == SUBJECT_ID
        ).first()
        if not subject or subject.name != "Mathematics":
            raise RuntimeError(
                "Mathematics subject ID 1 was not found. No data was changed."
            )
        version = db.query(SyllabusVersion).filter(
            SyllabusVersion.id == SYLLABUS_VERSION_ID,
            SyllabusVersion.subject_id == SUBJECT_ID
        ).first()
        if not version:
            raise RuntimeError(
                "Mathematics syllabus version ID 1 was not found. "
                "No data was changed."
            )
        chapters = db.query(Chapter).filter(
            Chapter.syllabus_version_id == SYLLABUS_VERSION_ID
        ).all()
        chapter_ids = [chapter.id for chapter in chapters]
        topics = db.query(Topic).filter(
            Topic.chapter_id.in_(chapter_ids)
        ).all()
        topics_by_title = {topic.title: topic for topic in topics}
        # Check that every expected topic exists before inserting anything.
        for topic_title in SYLLABUS:
            if topic_title not in topics_by_title:
                missing_topics.append(topic_title)
        if missing_topics:
            raise RuntimeError(
                "The following expected Mathematics topics were not found: "
                + ", ".join(missing_topics)
                + ". No data was changed."
            )
        print(f"Subject: {subject.name}")
        print(f"Syllabus version: {version.id}")
        print("Target: Mathematics 2027 only")
        print("-" * 65)
        for topic_title, subtopic_titles in SYLLABUS.items():
            topic = topics_by_title[topic_title]
            existing_subtopics = db.query(Subtopic).filter(
                Subtopic.topic_id == topic.id
            ).all()
            subtopics_by_title = {
                subtopic.title: subtopic
                for subtopic in existing_subtopics
            }
            # Insert missing subtopics without changing existing IDs.
            for number, subtopic_title in enumerate(subtopic_titles, start=1):
                if subtopic_title not in subtopics_by_title:
                    description = SUBTOPIC_FOCUS.get(
                        subtopic_title,
                        f"Study {subtopic_title} under {topic_title}."
                    )
                    new_subtopic = Subtopic(
                        topic_id=topic.id,
                        subtopic_number=number,
                        title=subtopic_title,
                        description=description
                    )
                    db.add(new_subtopic)
                    db.flush()
                    subtopics_by_title[subtopic_title] = new_subtopic
                    added_subtopics += 1
            # Add one focused lesson for each subtopic.
            for subtopic_title in subtopic_titles:
                subtopic = subtopics_by_title[subtopic_title]
                existing_lesson = db.query(LearningContent).filter(
                    LearningContent.topic_id == topic.id,
                    LearningContent.subtopic_id == subtopic.id,
                    LearningContent.content_type == "lesson"
                ).first()
                if existing_lesson:
                    preserved_lessons += 1
                    continue
                lesson = LearningContent(
                    topic_id=topic.id,
                    subtopic_id=subtopic.id,
                    title=f"{subtopic_title} - Complete Lesson",
                    content_type="lesson",
                    content=make_lesson(topic_title, subtopic_title),
                    display_order=1
                )
                db.add(lesson)
                added_lessons += 1
            # Preserve all topic-level lessons and worked examples.
            topic_lessons = db.query(LearningContent).filter(
                LearningContent.topic_id == topic.id,
                LearningContent.subtopic_id.is_(None)
            ).count()
            topic_examples = db.query(LearningExample).filter(
                LearningExample.topic_id == topic.id
            ).count()
            preserved_examples += topic_examples
            # Add the official syllabus resource only if it is missing.
            existing_resource = db.query(LearningResource).filter(
                LearningResource.topic_id == topic.id,
                LearningResource.url == OFFICIAL_SYLLABUS_URL
            ).first()
            if not existing_resource:
                resource = LearningResource(
                    topic_id=topic.id,
                    subtopic_id=None,
                    title="Official CISCE Mathematics Syllabus - 2027",
                    resource_type="official_syllabus",
                    url=OFFICIAL_SYLLABUS_URL,
                    description=(
                        "Official CISCE Mathematics syllabus document. "
                        "Use this document to verify the prescribed "
                        "Class X syllabus and topic scope."
                    ),
                    display_order=1
                )
                db.add(resource)
                added_resources += 1
            print(
                f"{topic_title}: "
                f"{len(subtopic_titles)} subtopics | "
                f"{topic_lessons} existing topic lessons | "
                f"{topic_examples} existing examples"
            )
        db.commit()
        print("\n" + "=" * 65)
        print("MATHEMATICS 2027 SEEDING COMPLETED")
        print("=" * 65)
        print(f"New subtopics created:       {added_subtopics}")
        print(f"New subtopic lessons:        {added_lessons}")
        print(f"Existing lessons preserved: {preserved_lessons}")
        print(f"Existing examples retained: {preserved_examples}")
        print(f"Official resources added:   {added_resources}")
        print("\nNo existing lessons or examples were deleted or replaced.")
        print("Only Mathematics syllabus version ID 1 was modified.")
    except Exception:
        db.rollback()
        print("\nERROR: Seeding failed. All changes from this run were rolled back.")
        raise
    finally:
        db.close()
if __name__ == "__main__":
    main()
