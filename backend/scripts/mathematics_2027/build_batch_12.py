import json
from pathlib import Path
from collections import Counter
# topic_id, subtopic_id, title, question, solution, difficulty
examples = [
(13,39,"Cylinder curved surface area","Find the curved surface area of a cylinder with radius 7 cm and height 10 cm. Use pi = 22/7.","CSA = 2*pi*r*h = 2*(22/7)*7*10 = 440 cm2.","easy"),
(13,39,"Cone curved surface area","A cone has radius 3 cm and slant height 5 cm. Find its curved surface area.","CSA = pi*r*l = pi*3*5 = 15*pi cm2.","easy"),
(13,40,"Cylinder total surface area","Find the total surface area of a cylinder with radius 3 cm and height 4 cm.","TSA = 2*pi*r*(r+h) = 2*pi*3*7 = 42*pi cm2.","medium"),
(13,40,"Sphere surface area","Find the surface area of a sphere of radius 7 cm. Use pi = 22/7.","Surface area = 4*pi*r2 = 4*(22/7)*49 = 616 cm2.","easy"),
(13,41,"Cylinder volume","Find the volume of a cylinder with radius 3 cm and height 7 cm.","Volume = pi*r2*h = pi*9*7 = 63*pi cm3.","easy"),
(13,41,"Cone volume","A cone has radius 3 cm and height 4 cm. Find its volume.","Volume = (1/3)*pi*r2*h = (1/3)*pi*9*4 = 12*pi cm3.","medium"),
(13,42,"Combined cylinder and hemisphere","A solid consists of a cylinder of radius 3 cm and height 5 cm with a hemisphere of the same radius on top. Find its volume.","Volume = pi*r2*h + (2/3)*pi*r3 = 45*pi + 18*pi = 63*pi cm3.","medium"),
(13,42,"Melting and recasting","A metal sphere is melted and recast into smaller spheres. What remains unchanged if no metal is lost?","The total volume of the metal remains unchanged. Equate the original volume to the sum of the volumes of the smaller spheres.","medium"),
(14,43,"Basic trigonometric identity","If sin theta = 3/5 and theta is acute, find cos theta.","Using sin2 theta + cos2 theta = 1, cos2 theta = 1 - 9/25 = 16/25. Since theta is acute, cos theta = 4/5.","medium"),
(14,43,"Secant and tangent identity","If tan theta = 3/4, find sec2 theta.","Using 1 + tan2 theta = sec2 theta, sec2 theta = 1 + 9/16 = 25/16.","medium"),
(14,44,"Simplifying an identity","Simplify (1 - cos2 theta)/sin2 theta, where the denominator is non-zero.","Since 1 - cos2 theta = sin2 theta, the expression equals 1.","medium"),
(14,44,"Verifying an identity","Show that (sec2 theta - 1) equals tan2 theta.","The identity sec2 theta = 1 + tan2 theta gives sec2 theta - 1 = tan2 theta.","medium"),
(15,45,"Angle of elevation","A tower is 20 m high. From a point on level ground, its angle of elevation is 45 degrees. Find the horizontal distance from the point to the tower.","tan 45 = 20/d. Since tan 45 = 1, d = 20 m.","medium"),
(15,45,"Finding a height","A tree casts a 10 m shadow when the angle of elevation of the sun is 30 degrees. Find the tree's height in exact form.","tan 30 = h/10. Therefore h = 10/sqrt(3) m.","medium"),
(15,46,"Angle of depression","An observer on a 30 m building looks at a car on level ground. The angle of depression is 45 degrees. Find the horizontal distance to the car.","The angle of elevation from the car is also 45 degrees. tan 45 = 30/d, so d = 30 m.","medium"),
(15,46,"Using angle of depression","A lighthouse is 40 m high. A boat is observed at an angle of depression of 30 degrees. Find the horizontal distance of the boat from the lighthouse base.","tan 30 = 40/d. Hence d = 40*sqrt(3) m.","medium"),
(15,47,"Height and distance application","From a point 20 m from a building, the angle of elevation of its top is 60 degrees. Find the building height above the observer's level.","tan 60 = h/20. Hence h = 20*sqrt(3) m.","medium"),
(15,47,"Two-dimensional trigonometry","A person observes the top of a tower at an angle of elevation of 30 degrees from a point 30 m away. Find the tower height above the observer's level.","tan 30 = h/30. Therefore h = 30/sqrt(3) = 10*sqrt(3) m.","medium")
]
# topic_id, subtopic_id, question, options, answer, explanation, difficulty
raw = [
(13,39,"The curved surface area of a cylinder is:",["pi*r*h","2*pi*r*h","2*pi*r*(r+h)","4*pi*r2"],"B","The curved surface area of a cylinder is 2*pi*r*h.","easy"),
(13,39,"A cylinder has radius 7 cm and height 5 cm. Its curved surface area is (pi = 22/7):",["110 cm2","220 cm2","330 cm2","440 cm2"],"B","2*(22/7)*7*5 = 220 cm2.","easy"),
(13,39,"The curved surface area of a cone is:",["pi*r2","2*pi*r*h","pi*r*l","4*pi*r2"],"C","The cone's curved surface area is pi*r*l, where l is slant height.","easy"),
(13,39,"A cone has radius 7 cm and slant height 10 cm. Its curved surface area is:",["110 cm2","154 cm2","220 cm2","440 cm2"],"C","pi*r*l = (22/7)*7*10 = 220 cm2.","medium"),
(13,39,"The curved surface area of a sphere is:",["2*pi*r2","3*pi*r2","4*pi*r2","pi*r2"],"C","A sphere has surface area 4*pi*r2.","easy"),
(13,40,"The total surface area of a closed cylinder is:",["2*pi*r*h","2*pi*r*(r+h)","pi*r*l","4*pi*r2"],"B","TSA includes the curved surface and both circular ends.","easy"),
(13,40,"The total surface area of a sphere of radius r is:",["pi*r2","2*pi*r2","3*pi*r2","4*pi*r2"],"D","The surface area of a sphere is 4*pi*r2.","easy"),
(13,40,"A cylinder has radius 7 cm and height 3 cm. Its total surface area is (pi = 22/7):",["220 cm2","308 cm2","440 cm2","616 cm2"],"C","2*pi*7*(7+3) = 440 cm2.","medium"),
(13,40,"A sphere has radius 3 cm. Its surface area is:",["9*pi cm2","18*pi cm2","27*pi cm2","36*pi cm2"],"D","4*pi*3^2 = 36*pi cm2.","easy"),
(13,40,"The total surface area of a cone includes:",["Only its curved surface","Its curved surface and circular base","Only its base","Two circular bases"],"B","A cone has one circular base and one curved surface.","easy"),
(13,41,"The volume of a cylinder is:",["pi*r*h","pi*r2*h","2*pi*r*h","(1/3)*pi*r2*h"],"B","Cylinder volume = base area times height = pi*r2*h.","easy"),
(13,41,"The volume of a cone is:",["pi*r2*h","2*pi*r2*h","(1/3)*pi*r2*h","4*pi*r2"],"C","A cone has one-third the volume of a cylinder with the same base and height.","easy"),
(13,41,"A cylinder has radius 2 cm and height 5 cm. Its volume is:",["10*pi cm3","15*pi cm3","20*pi cm3","25*pi cm3"],"C","pi*2^2*5 = 20*pi cm3.","easy"),
(13,41,"A sphere has radius 3 cm. Its volume is:",["9*pi cm3","18*pi cm3","27*pi cm3","36*pi cm3"],"C","(4/3)*pi*3^3 = 36*pi? Correction: (4/3)*27 = 36, so the correct value is 36*pi cm3.","medium"),
(13,41,"A cone and a cylinder have equal base radius and height. The cone's volume is:",["Equal to the cylinder","Twice the cylinder","Half the cylinder","One-third the cylinder"],"D","Cone volume is one-third of the corresponding cylinder volume.","easy"),
(13,42,"A solid is made by joining a hemisphere to a cylinder of equal radius. Its volume is:",["pi*r2*h + (2/3)*pi*r3","pi*r2*h + 4*pi*r2","2*pi*r*h","(1/3)*pi*r2*h"],"A","Add the cylinder volume and hemisphere volume.","medium"),
(13,42,"When a solid is melted and recast without loss of material, which quantity is conserved?",["Surface area","Volume","Height","Radius"],"B","The amount of material is unchanged, so volume is conserved.","easy"),
(13,42,"A sphere is recast into 8 identical smaller spheres. If the original radius is R and each smaller radius is r, then:",["R = 2r","R = 4r","R = 8r","R = r/2"],"A","(4/3)*pi*R3 = 8*(4/3)*pi*r3, so R3 = 8r3 and R = 2r.","medium"),
(13,42,"The volume of a solid made from two non-overlapping solids is:",["The difference of their volumes always","The sum of their volumes","Their average volume","The product of their volumes"],"B","For joined non-overlapping parts, add the individual volumes.","easy"),
(13,42,"A cylinder and a cone have the same base radius and height. Their combined volume is:",["(4/3)*pi*r2*h","(2/3)*pi*r2*h","(1/3)*pi*r2*h","2*pi*r2*h"],"A","Cylinder volume pi*r2*h plus cone volume (1/3)*pi*r2*h gives (4/3)*pi*r2*h.","medium"),
(14,43,"Which is a standard trigonometric identity?",["sin theta + cos theta = 1","sin2 theta + cos2 theta = 1","tan theta = sin theta + cos theta","sec theta + cosec theta = 1"],"B","The fundamental identity is sin2 theta + cos2 theta = 1.","easy"),
(14,43,"If sin theta = 3/5 and theta is acute, cos theta equals:",["3/5","4/5","5/4","5/3"],"B","cos2 theta = 1 - 9/25 = 16/25; the positive root is 4/5.","medium"),
(14,43,"The identity connecting tan theta and sec theta is:",["1 + tan2 theta = sec2 theta","1 + sec2 theta = tan2 theta","tan2 theta - sec2 theta = 1","tan theta = sec theta"],"A","This is one of the standard trigonometric identities.","easy"),
(14,43,"If tan theta = 3/4, then sec2 theta equals:",["7/16","9/16","16/25","25/16"],"D","sec2 theta = 1 + tan2 theta = 1 + 9/16 = 25/16.","medium"),
(14,43,"The identity connecting cot theta and cosec theta is:",["1 + cot2 theta = cosec2 theta","1 + cosec2 theta = cot2 theta","cot2 theta + cosec2 theta = 1","cot theta = cosec theta"],"A","The standard identity is 1 + cot2 theta = cosec2 theta.","easy"),
(14,44,"Simplify (1 - cos2 theta)/sin2 theta, where defined:",["0","1","sin theta","cos theta"],"B","Using 1 - cos2 theta = sin2 theta, the ratio is 1.","medium"),
(14,44,"Simplify (sec2 theta - 1)/tan2 theta, where defined:",["0","1","2","tan theta"],"B","Since sec2 theta - 1 = tan2 theta, the ratio is 1.","medium"),
(14,44,"Which expression is equal to 1 - sin2 theta?",["tan2 theta","cos2 theta","sec2 theta","cosec2 theta"],"B","From sin2 theta + cos2 theta = 1, the expression equals cos2 theta.","easy"),
(14,44,"Simplify (cosec2 theta - 1)/cot2 theta, where defined:",["0","1","2","cosec theta"],"B","cosec2 theta - 1 = cot2 theta, so the ratio is 1.","medium"),
(14,44,"Which identity can be used to replace sec2 theta - tan2 theta?",["0","1","sin2 theta","cos2 theta"],"B","Since sec2 theta = 1 + tan2 theta, their difference is 1.","medium"),
(15,45,"The angle of elevation is measured:",["Downward from the horizontal","Upward from the horizontal","From the vertical only","Between two vertical lines"],"B","It is the angle between the horizontal and the line of sight to an object above the observer.","easy"),
(15,45,"A tower is 10 m high. The horizontal distance is 10 m. The angle of elevation is:",["30 degrees","45 degrees","60 degrees","90 degrees"],"B","tan theta = 10/10 = 1, so theta = 45 degrees.","medium"),
(15,45,"If the angle of elevation is 30 degrees and the horizontal distance is 12 m, the height is:",["4*sqrt(3) m","6*sqrt(3) m","12*sqrt(3) m","24 m"],"A","h = 12*tan 30 = 12/sqrt(3) = 4*sqrt(3) m.","medium"),
(15,45,"Which ratio relates the opposite side and adjacent side of a right triangle?",["Sine","Cosine","Tangent","Secant"],"C","tan theta = opposite/adjacent.","easy"),
(15,45,"A 15 m pole casts a 15 m shadow. The sun's angle of elevation is:",["30 degrees","45 degrees","60 degrees","75 degrees"],"B","tan theta = 15/15 = 1, so theta = 45 degrees.","medium"),
(15,46,"The angle of depression is measured:",["Upward from the horizontal","Downward from the horizontal","From the vertical","Between two vertical lines"],"B","It is the angle between the horizontal and the downward line of sight.","easy"),
(15,46,"The angle of depression from a building to a car is 35 degrees. The angle of elevation from the car to the building top is:",["35 degrees","55 degrees","70 degrees","145 degrees"],"A","The horizontal lines are parallel, so alternate interior angles are equal.","medium"),
(15,46,"A lighthouse is 20 m high. The angle of depression to a boat is 45 degrees. Its horizontal distance from the base is:",["10 m","20 m","20*sqrt(2) m","40 m"],"B","tan 45 = 20/d, so d = 20 m.","medium"),
(15,46,"An observer looks down at an object. The line of sight is:",["Above the horizontal","Below the horizontal","Vertical upward","Parallel to the ground"],"B","A downward line of sight forms an angle of depression below the horizontal.","easy"),
(15,46,"A building is 30 m high and the angle of depression to a point on level ground is 30 degrees. The horizontal distance is:",["10*sqrt(3) m","30 m","30*sqrt(3) m","60 m"],"C","tan 30 = 30/d, hence d = 30*sqrt(3) m.","medium"),
(15,47,"From a point 10 m away, the angle of elevation of a tower is 60 degrees. Its height above the point is:",["10/sqrt(3) m","10 m","10*sqrt(3) m","20 m"],"C","h = 10*tan 60 = 10*sqrt(3) m.","medium"),
(15,47,"A ladder 10 m long makes an angle of 30 degrees with the ground. The vertical height reached is:",["5 m","5*sqrt(3) m","10*sqrt(3) m","20 m"],"A","Height = 10*sin 30 = 5 m.","medium"),
(15,47,"A tree is 12 m high and the angle of elevation from a point is 30 degrees. The horizontal distance is:",["4*sqrt(3) m","6*sqrt(3) m","12*sqrt(3) m","24 m"],"C","tan 30 = 12/d, so d = 12*sqrt(3) m.","medium"),
(15,47,"A ramp rises 3 m over a horizontal distance of 4 m. If theta is its angle with the horizontal, tan theta is:",["3/4","4/3","3/5","4/5"],"A","tan theta = vertical rise/horizontal distance = 3/4.","easy"),
(15,47,"A person stands 20 m from a tower. The angle of elevation is 45 degrees. The tower is how much higher than the person's eye level?",["10 m","20 m","20*sqrt(2) m","40 m"],"B","Height difference = 20*tan 45 = 20 m.","medium")
]
# Fix and verify the sphere-volume option: 36*pi cm3 is option D.
for i, row in enumerate(raw):
    if row[1] == 41 and row[2].startswith("A sphere has radius 3 cm. Its volume"):
        raw[i] = (row[0], row[1], row[2],
                  ["9*pi cm3","18*pi cm3","27*pi cm3","36*pi cm3"],
                  "D",
                  "Volume = (4/3)*pi*3^3 = 36*pi cm3.",
                  row[6])
assert len(examples) == 18, len(examples)
assert len(raw) == 45, len(raw)
expected = list(range(39,48))
ec = Counter(x[1] for x in examples)
qc = Counter(x[1] for x in raw)
assert all(ec[s] == 2 and qc[s] == 5 for s in expected), (ec, qc)
ex_data = [
    {"topic_id":t,"subtopic_id":s,"title":title,"question":q,
     "solution":sol,"difficulty":d,"display_order":i%2+1}
    for i,(t,s,title,q,sol,d) in enumerate(examples)
]
q_data = [
    {"topic_id":t,"subtopic_id":s,"question":q,"question_type":"multiple_choice",
     "options":{chr(65+i):v for i,v in enumerate(opts)},
     "correct_answer":a,"explanation":e,"difficulty":d,"marks":1}
    for t,s,q,opts,a,e,d in raw
]
out = Path("scripts/mathematics_2027/batch_12_mensuration_trigonometry_heights.json")
out.write_text(json.dumps({"examples":ex_data,"questions":q_data},ensure_ascii=False,indent=2),encoding="utf-8")
saved = json.loads(out.read_text(encoding="utf-8"))
assert len(saved["examples"]) == 18 and len(saved["questions"]) == 45
assert all(q["correct_answer"] in q["options"] for q in saved["questions"])
print("MENSURATION TRIGONOMETRY HEIGHTS JSON VALID")
print("Examples:",len(saved["examples"]))
print("Questions:",len(saved["questions"]))
print("Example counts:",dict(sorted(ec.items())))
print("Question counts:",dict(sorted(qc.items())))
print("ALL 9 SUBTOPIC COUNTS PASSED")
