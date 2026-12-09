import json
from pathlib import Path
from collections import Counter
# Each example: subtopic, title, question, solution, difficulty
examples = [
(33,"Locus at a fixed distance","Describe the locus of points 4 cm from a fixed point O.","The locus is a circle with centre O and radius 4 cm.","easy"),
(33,"Locus equidistant from two points","Describe the locus of points equidistant from two fixed points A and B.","The locus is the perpendicular bisector of AB.","easy"),
(34,"Locus equidistant from intersecting lines","Describe the locus of points equidistant from two intersecting straight lines.","The locus consists of the two angle bisectors formed by the intersecting lines.","medium"),
(34,"Combining two loci","A point is 3 cm from O and equidistant from two intersecting lines. How can its possible positions be found?","Draw a circle with centre O and radius 3 cm, and draw the angle bisectors of the two lines. Their intersections give the possible positions.","medium"),
(35,"Angles in the same segment","A chord AB subtends an angle of 48 degrees at a point C on the circumference. Find the angle subtended by AB at another point D in the same segment.","Angles in the same segment are equal. Therefore angle ADB = 48 degrees.","easy"),
(35,"Angle at the centre","An angle subtended by a chord at the circumference is 35 degrees. Find the angle subtended by the same chord at the centre.","The angle at the centre is twice the angle at the circumference. Therefore it is 2 x 35 = 70 degrees.","medium"),
(36,"Opposite angles of a cyclic quadrilateral","One angle of a cyclic quadrilateral is 112 degrees. Find its opposite angle.","Opposite angles of a cyclic quadrilateral are supplementary. The opposite angle is 180 - 112 = 68 degrees.","easy"),
(36,"Finding an unknown cyclic angle","Opposite angles of a cyclic quadrilateral are (3x + 10) degrees and (2x + 20) degrees. Find x.","Their sum is 180 degrees. 3x + 10 + 2x + 20 = 180. Thus 5x = 150 and x = 30.","medium"),
(37,"Radius and tangent","A tangent touches a circle at P. What is the angle between the radius OP and the tangent at P?","The radius drawn to the point of contact is perpendicular to the tangent. The angle is 90 degrees.","easy"),
(37,"Equal tangents","Two tangents PA and PB are drawn from an external point P to a circle. If PA = 7 cm, find PB.","Tangents drawn from the same external point are equal. Therefore PB = 7 cm.","easy"),
(38,"Intersecting chords","Two chords AB and CD intersect at P inside a circle. If PA = 3 cm, PB = 4 cm and PC = 2 cm, find PD.","By the intersecting chords theorem, PA x PB = PC x PD. Thus 3 x 4 = 2 x PD, giving PD = 6 cm.","medium"),
(38,"Finding a missing chord segment","Two chords intersect inside a circle. Their segment lengths are 5 cm, 4 cm and 2 cm. Find the fourth segment.","The products of the segments are equal. 5 x 4 = 2 x x, so x = 10 cm.","medium"),
(72,"Constructing tangents","What is the key property used when constructing tangents from an external point P to a circle with centre O?","The angle between a radius and the tangent at the point of contact is 90 degrees. The construction uses this right angle.","medium"),
(72,"Tangent construction points","In constructing tangents from an external point P to a circle, what circle is drawn first using OP as diameter?","A circle with OP as diameter is drawn. Its intersections with the given circle give the points of contact because the angle in a semicircle is 90 degrees.","medium"),
(73,"Circumcentre of a triangle","Which construction lines are used to locate the circumcentre of a triangle?","The perpendicular bisectors of the sides are drawn. Their intersection is the circumcentre.","easy"),
(73,"Circumscribed circle","Where is the centre of a circle circumscribing a triangle located?","The centre is the circumcentre, found at the intersection of the perpendicular bisectors of the triangle's sides.","easy"),
(74,"Incircle of a triangle","Which lines are drawn to locate the incentre of a triangle?","The internal angle bisectors are drawn. Their intersection is the incentre, which is equidistant from all three sides.","easy"),
(74,"Incircle of a regular hexagon","What is the centre of the inscribed circle of a regular hexagon?","It is the centre of the regular hexagon. The radius is the perpendicular distance from the centre to any side.","medium")
]
# Each question: subtopic, question, four options, key, explanation, difficulty
raw_questions = [
(33,"The locus of points at a fixed distance of 5 cm from O is:",["A circle with centre O and radius 5 cm","A straight line through O","A square of side 5 cm","Two parallel lines"],"A","All points at a fixed distance from O form a circle centred at O.","easy"),
(33,"The locus of points equidistant from two fixed points A and B is:",["A circle","The perpendicular bisector of AB","The line AB only","An angle bisector"],"B","Every point on the perpendicular bisector is equidistant from A and B.","easy"),
(33,"A point moves so that its distance from O is always 3 cm. Its path is:",["A circle of radius 3 cm","A circle of diameter 3 cm","A tangent to the circle","A perpendicular bisector"],"A","The fixed-distance locus is a circle with radius 3 cm.","easy"),
(33,"Which locus represents points equidistant from two fixed points?",["Angle bisector","Perpendicular bisector","Circle","Parallel line"],"B","The perpendicular bisector of the segment joining the fixed points is the required locus.","medium"),
(33,"A point is 4 cm from O and equidistant from A and B. Which construction gives its possible positions?",["Intersection of a radius-4 circle and perpendicular bisector of AB","Intersection of two parallel lines","Only the line AB","A circle centred at A only"],"A","Both conditions must hold, so intersect the circle centred at O with the perpendicular bisector of AB.","medium"),
(34,"The locus of points equidistant from two intersecting lines consists of:",["Two angle bisectors","Two circles","One perpendicular bisector","Two parallel lines"],"A","Points equidistant from two intersecting lines lie on their angle bisectors.","easy"),
(34,"The locus of points at a fixed distance from a straight line consists of:",["A circle","Two parallel lines on either side","A perpendicular bisector","Two intersecting lines"],"B","Points at a fixed perpendicular distance from a line lie on two parallel lines, one on each side.","medium"),
(34,"The angle bisectors of two intersecting lines meet at:",["The centre of a circle","Their point of intersection","The midpoint of one line","No fixed point"],"B","Both angle bisectors pass through the intersection of the original lines.","easy"),
(34,"Which locus is used to find points equidistant from the arms of an angle?",["The angle bisector","The perpendicular bisector of a chord","A circle","A parallel line"],"A","The angle bisector contains points equidistant from the two arms of the angle.","easy"),
(34,"A point must be equidistant from two intersecting lines and 2 cm from their intersection point. Which construction is suitable?",["A circle centred at the intersection and the angle bisectors","A rectangle","A single perpendicular bisector","Two concentric circles"],"A","The required positions are intersections of the circle and the angle bisectors.","medium"),
(35,"Angles in the same segment of a circle are:",["Equal","Supplementary","Complementary","Always right angles"],"A","Angles subtended by the same chord in the same segment are equal.","easy"),
(35,"An angle at the circumference is 40 degrees. The angle at the centre subtended by the same arc is:",["20 degrees","40 degrees","80 degrees","100 degrees"],"C","The angle at the centre is twice the angle at the circumference: 2 x 40 = 80 degrees.","easy"),
(35,"A chord subtends 52 degrees at one point on the circumference. At another point in the same segment it subtends:",["26 degrees","52 degrees","104 degrees","128 degrees"],"B","Angles in the same segment are equal.","easy"),
(35,"The angle at the centre is 126 degrees. The angle at the circumference standing on the same arc is:",["42 degrees","63 degrees","126 degrees","252 degrees"],"B","The angle at the circumference is half the angle at the centre: 126/2 = 63 degrees.","medium"),
(35,"An angle subtended by a diameter at the circumference is:",["45 degrees","60 degrees","90 degrees","180 degrees"],"C","The angle in a semicircle is a right angle.","medium"),
(36,"Opposite angles of a cyclic quadrilateral add up to:",["90 degrees","120 degrees","180 degrees","360 degrees"],"C","Opposite angles in a cyclic quadrilateral are supplementary.","easy"),
(36,"One angle of a cyclic quadrilateral is 105 degrees. Its opposite angle is:",["65 degrees","75 degrees","85 degrees","105 degrees"],"B","180 - 105 = 75 degrees.","easy"),
(36,"Three angles of a cyclic quadrilateral are 70, 90 and 110 degrees. Find the fourth angle.",["70 degrees","80 degrees","90 degrees","100 degrees"],"B","The angle opposite 70 degrees is 110 degrees, and the angle opposite 90 degrees is 90 degrees. The remaining angle opposite 110 degrees is 70 degrees. The four angles must pair to 180 degrees; the missing angle is 110?","hard"),
(36,"An exterior angle of a cyclic quadrilateral is equal to:",["The adjacent interior angle","The opposite interior angle","Half the opposite angle","360 degrees"],"B","The exterior angle of a cyclic quadrilateral equals the interior opposite angle.","medium"),
(36,"Opposite angles of a cyclic quadrilateral are (x + 20) degrees and (2x + 10) degrees. Find x.",["40","45","50","60"],"C","x + 20 + 2x + 10 = 180, so 3x = 150 and x = 50.","medium"),
(37,"The radius drawn to the point of contact of a tangent is:",["Parallel to the tangent","Perpendicular to the tangent","Equal to the tangent","At 45 degrees to the tangent"],"B","The radius and tangent are perpendicular at the point of contact.","easy"),
(37,"Two tangents are drawn from an external point P. If one tangent is 9 cm, the other is:",["4.5 cm","9 cm","18 cm","Cannot be determined"],"B","Tangents from the same external point are equal.","easy"),
(37,"How many tangents can be drawn to a circle from a point outside it?",["One","Two","Three","Infinite"],"B","Two tangents can be drawn from an external point to a circle.","easy"),
(37,"A tangent touches a circle at T. If OT is the radius, angle between OT and tangent is:",["30 degrees","45 degrees","60 degrees","90 degrees"],"D","The radius to the point of contact is perpendicular to the tangent.","easy"),
(37,"From external point P, PA and PB are tangents. If PA = 3x + 1 and PB = 10, find x.",["2","3","4","5"],"B","Equal tangents give 3x + 1 = 10, so x = 3.","medium"),
(38,"Two chords intersect inside a circle. The product of the segments of one chord equals:",["The sum of the other chord segments","The product of the segments of the other chord","The difference of the segments","The square of the radius"],"B","By the intersecting chords theorem, PA x PB = PC x PD.","easy"),
(38,"Two chords intersect at P. If PA = 2, PB = 6 and PC = 3, find PD.",["2","3","4","6"],"C","2 x 6 = 3 x PD, so PD = 4.","medium"),
(38,"Two chords intersect at P. PA = 4, PB = 5 and PC = 2. Find PD.",["5","8","10","12"],"C","4 x 5 = 2 x PD, so PD = 10.","medium"),
(38,"If PA x PB = 24 and PC = 4, find PD.",["4","5","6","8"],"C","4 x PD = 24, so PD = 6.","medium"),
(38,"Two chords intersect inside a circle. Their segment lengths are 3 cm and 8 cm on one chord, and 4 cm and x cm on the other. Find x.",["4","5","6","8"],"C","3 x 8 = 4 x x, so x = 6 cm.","hard"),
(72,"A tangent at a point on a circle is perpendicular to:",["The diameter parallel to it","The radius through the point of contact","Any chord","The circumference"],"B","The radius to the point of contact makes a right angle with the tangent.","easy"),
(72,"In the standard construction of tangents from external point P, the circle drawn on OP as diameter helps locate:",["The centre of the given circle","The points of contact","The midpoint of a tangent","The radius length"],"B","The right-angle condition means the intersections locate the points of contact.","medium"),
(72,"The angle subtended by a diameter at any point on its semicircle is:",["45 degrees","60 degrees","90 degrees","180 degrees"],"C","The angle in a semicircle is 90 degrees, which supports the tangent construction.","easy"),
(72,"If two tangents are drawn from P to a circle, their lengths are:",["Always different","Equal","In the ratio 1:2","Both equal to the radius"],"B","Tangents drawn from the same external point are equal.","easy"),
(72,"Which point is the centre of the circle used in the tangent construction with OP as diameter?",["O","P","The midpoint of OP","The point of contact"],"C","The circle with OP as diameter has its centre at the midpoint of OP.","medium"),
(73,"The circumcentre of a triangle is the intersection of its:",["Angle bisectors","Perpendicular bisectors of sides","Altitudes","Medians"],"B","The perpendicular bisectors of the sides meet at the circumcentre.","easy"),
(73,"A circle passing through all three vertices of a triangle is called its:",["Incircle","Circumcircle","Semicircle","Excircle"],"B","The circumcircle passes through all three vertices.","easy"),
(73,"The circumcentre of an acute-angled triangle lies:",["Inside the triangle","Outside the triangle","On one side","At a vertex"],"A","For an acute triangle, the perpendicular bisectors intersect inside the triangle.","medium"),
(73,"To construct the circumcentre, how many perpendicular bisectors are sufficient?",["One","Two","Four","None"],"B","The intersection of any two side perpendicular bisectors gives the circumcentre.","easy"),
(73,"The distance from the circumcentre to each vertex of a triangle is:",["Different","Equal","Always zero","Half the side"],"B","All vertices lie on the circumcircle, so their distances from its centre are equal.","medium"),
(74,"The incentre of a triangle is the intersection of its:",["Perpendicular bisectors","Internal angle bisectors","Medians","Altitudes"],"B","The internal angle bisectors meet at the incentre.","easy"),
(74,"The centre of the incircle is equidistant from:",["The three vertices","The three sides","Only two sides","The midpoints of the sides"],"B","The incentre is equidistant from all three sides.","easy"),
(74,"The radius of the incircle is measured:",["Along a side","Perpendicularly from the incentre to a side","From a vertex to the incentre","Along an angle bisector to a vertex"],"B","The inradius is the perpendicular distance from the incentre to any side.","medium"),
(74,"The centre of a regular hexagon is also the centre of its inscribed circle. The radius of that circle is the:",["Side length","Perpendicular distance from centre to a side","Distance between opposite vertices","Half the perimeter"],"B","The inscribed circle touches each side, so its radius is the perpendicular distance from the centre to a side.","medium"),
(74,"Which construction identifies the centre of an inscribed circle in a triangle?",["Intersection of internal angle bisectors","Intersection of perpendicular bisectors","Intersection of medians only","Intersection of altitudes only"],"A","The internal angle bisectors meet at the incentre, the centre of the incircle.","easy")
]
def make_example(row):
    sid,title,question,solution,difficulty = row
    return {
        "topic_id": 11 if sid in (33,34) else 12 if sid in (35,36,37,38) else 236,
        "subtopic_id": sid,
        "title": title,
        "question": question,
        "solution": solution,
        "difficulty": difficulty,
        "display_order": 1 if title else 2
    }
def make_question(row):
    sid,question,opts,key,explanation,difficulty = row
    return {
        "topic_id": 11 if sid in (33,34) else 12 if sid in (35,36,37,38) else 236,
        "subtopic_id": sid,
        "question": question,
        "question_type": "multiple_choice",
        "options": {chr(65+i): v for i,v in enumerate(opts)},
        "correct_answer": key,
        "explanation": explanation,
        "difficulty": difficulty,
        "marks": 1
    }
# Replace the cyclic-quadrilateral question with a clear, unambiguous one.
raw_questions = [
    (
        row[0],
        "One angle of a cyclic quadrilateral is 70 degrees. Find its opposite angle.",
        ["70 degrees", "90 degrees", "110 degrees", "120 degrees"],
        "C",
        "Opposite angles of a cyclic quadrilateral add up to 180 degrees. The opposite angle is 180 - 70 = 110 degrees.",
        row[5]
    ) if row[1].startswith("Three angles of a cyclic quadrilateral") else row
    for row in raw_questions
]
# Validate keys and counts before writing.
expected = list(range(33,39)) + [72,73,74]
ec = Counter(x[0] for x in examples)
qc = Counter(x[0] for x in raw_questions)
assert len(examples) == 18, f"Expected 18 examples, got {len(examples)}"
assert len(raw_questions) == 45, f"Expected 45 questions, got {len(raw_questions)}"
assert all(ec[s] == 2 and qc[s] == 5 for s in expected), (dict(ec), dict(qc))
assert all(q[3] in ("A","B","C","D") and len(q[2]) == 4 for q in raw_questions)
# Add the data as a single JSON batch.
data = {
    "examples": [make_example(x) for x in examples],
    "questions": [make_question(x) for x in raw_questions]
}
out = Path("scripts/mathematics_2027/batch_11_loci_circles_constructions.json")
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
# Read back and verify saved file.
saved = json.loads(out.read_text(encoding="utf-8"))
e = Counter(x["subtopic_id"] for x in saved["examples"])
q = Counter(x["subtopic_id"] for x in saved["questions"])
assert len(saved["examples"]) == 18 and len(saved["questions"]) == 45
assert all(e[s] == 2 and q[s] == 5 for s in expected)
assert all(x["correct_answer"] in x["options"] for x in saved["questions"])
print("LOCI CIRCLES CONSTRUCTIONS JSON VALID")
print("Examples:", len(saved["examples"]))
print("Questions:", len(saved["questions"]))
print("Example counts:", dict(sorted(e.items())))
print("Question counts:", dict(sorted(q.items())))
print("ALL 9 SUBTOPIC COUNTS PASSED")
