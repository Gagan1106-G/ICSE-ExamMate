import json
from pathlib import Path
from collections import Counter
examples = [
(66,"Reflection in coordinate axes","Reflect the point (3, 4) in the x-axis.","Reflection in the x-axis changes the sign of y. Image = (3, -4).","easy"),
(66,"Reflection in a line","Reflect the point (2, 5) in the line x = 4.","Reflection in x = a gives (2a-x, y). Image = (8-2, 5) = (6, 5).","medium"),
(67,"Midpoint formula","Find the midpoint of A(2, 4) and B(6, 8).","Midpoint = ((2+6)/2, (4+8)/2) = (4, 6).","easy"),
(67,"Internal section formula","Find the point dividing A(1, 2) and B(7, 8) internally in the ratio 1:2.","P = ((1*7+2*1)/3, (1*8+2*2)/3) = (3, 4).","medium"),
(68,"Centroid of a triangle","Find the centroid of a triangle with vertices (0, 0), (6, 0) and (0, 9).","Centroid = ((0+6+0)/3, (0+0+9)/3) = (2, 3).","easy"),
(68,"Centroid coordinates","Find the centroid of a triangle with vertices (2, 1), (5, 4) and (8, 7).","Centroid = ((2+5+8)/3, (1+4+7)/3) = (5, 4).","easy"),
(69,"Slope between two points","Find the slope of the line joining (2, 3) and (4, 7).","m = (7-3)/(4-2) = 4/2 = 2.","easy"),
(69,"Slope and angle","A line makes an angle of 45 degrees with the positive x-axis. Find its slope.","Slope m = tan theta = tan 45 degrees = 1.","easy"),
(70,"Slope-intercept equation","Write the equation of a line with slope 3 and y-intercept -2.","Using y = mx + c, the equation is y = 3x - 2.","easy"),
(70,"Two-point equation","Find the equation of the line through (1, 2) and (3, 6).","Slope = (6-2)/(3-1) = 2. Using y-2 = 2(x-1), the equation is y = 2x.","medium"),
(71,"Parallel lines","Find the slope of a line parallel to y = 4x + 7.","Parallel non-vertical lines have equal slopes. The required slope is 4.","easy"),
(71,"Perpendicular lines","Find the slope of a line perpendicular to a line of slope 2.","For perpendicular non-vertical lines, m1*m2 = -1. Therefore the required slope is -1/2.","medium")
]
# subtopic, question, options, answer, explanation, difficulty
raw = [
(66,"The reflection of (3, 5) in the x-axis is:",["(-3, 5)","(3, -5)","(-3, -5)","(5, 3)"],"B","Reflection in the x-axis changes the sign of the y-coordinate.","easy"),
(66,"The reflection of (4, -2) in the y-axis is:",["(4, 2)","(-4, -2)","(-4, 2)","(2, -4)"],"B","Reflection in the y-axis changes the sign of the x-coordinate.","easy"),
(66,"The reflection of (2, 3) in the line x = 5 is:",["(8, 3)","(5, 3)","(3, 2)","(2, 7)"],"A","The image is (2*5-2, 3) = (8, 3).","medium"),
(66,"The reflection of (4, 1) in the line y = 3 is:",["(4, 5)","(2, 1)","(4, 3)","(4, -5)"],"A","Reflection in y = a gives (x, 2a-y) = (4, 6-1) = (4, 5).","medium"),
(66,"Which point remains unchanged when reflected in the x-axis?",["(2, 3)","(0, 4)","(5, 0)","(1, -2)"],"C","Points on the x-axis have y = 0 and remain unchanged.","easy"),
(67,"The midpoint of (2, 4) and (6, 8) is:",["(2, 3)","(4, 6)","(6, 4)","(8, 12)"],"B","Midpoint = ((2+6)/2, (4+8)/2) = (4, 6).","easy"),
(67,"The midpoint of (-2, 4) and (6, 2) is:",["(2, 3)","(4, 6)","(2, 2)","(-4, 3)"],"A","Midpoint = ((-2+6)/2, (4+2)/2) = (2, 3).","medium"),
(67,"A point divides A(0, 0) and B(6, 9) internally in the ratio 1:2. The point is:",["(2, 3)","(3, 2)","(4, 6)","(1, 3)"],"A","Section formula gives ((1*6+2*0)/3, (1*9+2*0)/3) = (2, 3).","medium"),
(67,"The section formula for internal division in ratio m:n gives the x-coordinate:",["(mx1+nx2)/(m+n)","(mx2+nx1)/(m+n)","(x1+x2)/2","m+n"],"B","For AP:PB = m:n, the x-coordinate is (m*x2+n*x1)/(m+n).","medium"),
(67,"The midpoint of A(x1,y1) and B(x2,y2) has y-coordinate:",["(y1-y2)/2","(y1+y2)/2","y1+y2","y1*y2"],"B","The midpoint y-coordinate is the average of the two y-coordinates.","easy"),
(68,"The centroid of a triangle with vertices (0,0), (6,0), (0,6) is:",["(2, 2)","(3, 3)","(6, 6)","(0, 2)"],"A","Centroid = ((0+6+0)/3, (0+0+6)/3) = (2, 2).","easy"),
(68,"The x-coordinate of a triangle's centroid is:",["x1+x2+x3","(x1+x2+x3)/3","(x1+x2)/2","x1*x2*x3"],"B","The centroid x-coordinate is the arithmetic mean of the three vertex x-coordinates.","easy"),
(68,"Find the centroid of vertices (3,0), (0,3), (0,0).",["(1, 1)","(3, 3)","(1, 3)","(3, 1)"],"A","Centroid = ((3+0+0)/3, (0+3+0)/3) = (1, 1).","easy"),
(68,"The centroid of a triangle is the point of intersection of its:",["Perpendicular bisectors","Altitudes","Medians","Angle bisectors"],"C","The three medians of a triangle meet at the centroid.","easy"),
(68,"The vertices of a triangle are (1,2), (4,5) and (7,8). Its centroid is:",["(3, 4)","(4, 5)","(5, 4)","(6, 5)"],"B","Centroid = ((1+4+7)/3, (2+5+8)/3) = (4, 5).","medium"),
(69,"Find the slope between (1,2) and (3,6).",["1","2","3","4"],"B","Slope = (6-2)/(3-1) = 2.","easy"),
(69,"The slope of a line making an angle of 45 degrees with the positive x-axis is:",["0","1","sqrt(3)","Undefined"],"B","m = tan 45 degrees = 1.","easy"),
(69,"The slope of a horizontal line is:",["0","1","-1","Undefined"],"A","A horizontal line has no vertical change, so its slope is zero.","easy"),
(69,"The slope of a vertical line is:",["0","1","-1","Undefined"],"D","The slope formula would require division by zero for a vertical line.","easy"),
(69,"Find the slope of the line joining (-1, 2) and (2, 8).",["1","2","3","4"],"B","Slope = (8-2)/(2-(-1)) = 6/3 = 2.","medium"),
(70,"The slope-intercept form of a straight line is:",["y = mx + c","x = my + c","y = m/x","xy = c"],"A","Here m is the slope and c is the y-intercept.","easy"),
(70,"A line has slope 2 and y-intercept 3. Its equation is:",["y = 3x + 2","y = 2x + 3","y = 2x - 3","y = x + 3"],"B","Substitute m = 2 and c = 3 in y = mx + c.","easy"),
(70,"The equation of a line through (1,2) with slope 3 is:",["y-2 = 3(x-1)","y+2 = 3(x+1)","y-1 = 2(x-3)","y = 3x + 2"],"A","The point-slope equation is y-y1 = m(x-x1).","medium"),
(70,"The y-intercept of y = -4x + 7 is:",["-4","4","7","-7"],"C","In y = mx + c, the y-intercept is c = 7.","easy"),
(70,"The line through (2,1) and (4,5) has equation:",["y = x + 1","y = 2x - 3","y = 3x - 2","y = 2x + 1"],"B","Slope = (5-1)/(4-2) = 2. Using y-1 = 2(x-2), y = 2x-3.","medium"),
(71,"Two non-vertical parallel lines have:",["Equal slopes","Slopes with product -1","Opposite intercepts always","Slopes adding to zero"],"A","Parallel non-vertical lines have the same slope.","easy"),
(71,"If a line has slope 3, the slope of a perpendicular line is:",["3","-3","1/3","-1/3"],"D","Perpendicular slopes satisfy m1*m2 = -1, so m2 = -1/3.","easy"),
(71,"Which line is parallel to y = 2x + 5?",["y = -2x + 1","y = 2x - 3","y = (1/2)x + 4","y = -1/2x + 7"],"B","Parallel lines have equal slopes. Both lines have slope 2.","easy"),
(71,"A line with slope -4 is perpendicular to a line with slope:",["4","-1/4","1/4","-4"],"C","(-4)*(1/4) = -1.","medium"),
(71,"The lines y = 3x + 1 and y = 3x - 5 are:",["Perpendicular","Parallel","The same line","Neither parallel nor perpendicular"],"B","They have equal slopes but different intercepts, so they are parallel.","easy")
]
assert len(examples) == 12, len(examples)
assert len(raw) == 30, len(raw)
expected = [66,67,68,69,70,71]
ec = Counter(x[0] for x in examples)
qc = Counter(x[0] for x in raw)
assert all(ec[s] == 2 for s in expected), dict(ec)
assert all(qc[s] == 5 for s in expected), dict(qc)
example_data = [
    {"topic_id":235,"subtopic_id":s,"title":title,"question":q,
     "solution":sol,"difficulty":d,"display_order":i%2+1}
    for i,(s,title,q,sol,d) in enumerate(examples)
]
question_data = [
    {"topic_id":235,"subtopic_id":s,"question":q,
     "question_type":"multiple_choice",
     "options":{chr(65+i):v for i,v in enumerate(opts)},
     "correct_answer":a,"explanation":e,"difficulty":d,"marks":1}
    for s,q,opts,a,e,d in raw
]
out = Path("scripts/mathematics_2027/batch_14_coordinate_geometry.json")
out.write_text(
    json.dumps({"examples":example_data,"questions":question_data},
               ensure_ascii=False,indent=2),
    encoding="utf-8"
)
saved = json.loads(out.read_text(encoding="utf-8"))
assert len(saved["examples"]) == 12
assert len(saved["questions"]) == 30
assert all(q["correct_answer"] in q["options"] for q in saved["questions"])
assert all(len(q["options"]) == 4 for q in saved["questions"])
print("COORDINATE GEOMETRY JSON VALID")
print("Examples:",len(saved["examples"]))
print("Questions:",len(saved["questions"]))
print("Example counts:",dict(sorted(ec.items())))
print("Question counts:",dict(sorted(qc.items())))
print("ALL 6 SUBTOPIC COUNTS PASSED")
