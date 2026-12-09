import json
from pathlib import Path
from collections import Counter
# topic_id, subtopic_id, title, question, solution, difficulty
examples = [
(16,48,"Mean of raw data","Find the mean of 4, 6, 8, 10 and 12.","Mean = (4+6+8+10+12)/5 = 8.","easy"),
(16,48,"Mean using frequencies","Find the mean when values 2, 4, 6 have frequencies 1, 2, 3.","Mean = (2*1+4*2+6*3)/(1+2+3) = 30/6 = 5.","medium"),
(16,49,"Median of an odd number of observations","Find the median of 3, 7, 2, 9, 5.","Arranged data: 2, 3, 5, 7, 9. The middle value is 5.","easy"),
(16,49,"Median of an even number of observations","Find the median of 4, 8, 2, 6.","Arranged data: 2, 4, 6, 8. Median = (4+6)/2 = 5.","easy"),
(16,50,"Mode of raw data","Find the mode of 2, 3, 4, 3, 5, 3, 6.","The value 3 occurs most often. Mode = 3.","easy"),
(16,50,"Identifying multiple modes","Find the mode or modes of 1, 2, 2, 3, 4, 4, 5.","Both 2 and 4 occur twice, more than the other values. The data is bimodal.","medium"),
(16,51,"Grouped mean using class marks","Classes 0-10, 10-20, 20-30 have frequencies 2, 3, 5. Find the mean.","Class marks are 5, 15, 25. Mean = (2*5+3*15+5*25)/10 = 180/10 = 18.","medium"),
(16,51,"Step-deviation method","For grouped data, class marks are 10, 20, 30 with frequencies 2, 3, 5. Take assumed mean 20 and class width 10. Find the mean.","u values are -1, 0, 1. Sum fu = -2+0+5 = 3; N = 10. Mean = 20 + 10*(3/10) = 23.","medium"),
(17,52,"Histogram class width","A histogram represents the class interval 10-20. Find its class width.","Class width = 20-10 = 10.","easy"),
(17,52,"Reading a histogram","In a histogram with equal class widths, the tallest rectangle represents which class?","It represents the class with the greatest frequency.","easy"),
(17,53,"Median from cumulative frequency","A less-than cumulative frequency curve shows total frequency 40. Which cumulative frequency corresponds to the median?","The median is read at N/2 = 40/2 = 20 on the cumulative-frequency axis.","medium"),
(17,53,"Quartiles from an ogive","A distribution has 80 observations. At what cumulative frequencies are Q1 and Q3 read?","Q1 is read at N/4 = 20 and Q3 at 3N/4 = 60.","medium"),
(17,54,"Cumulative frequency","Frequencies are 3, 5, 4, 8. Find the cumulative frequencies.","Successive totals are 3, 8, 12, 20.","easy"),
(17,54,"Interquartile range","If Q1 = 12 and Q3 = 28, find the interquartile range.","IQR = Q3-Q1 = 28-12 = 16.","easy"),
(18,55,"Random experiment","Give the possible outcomes when a fair coin is tossed once.","The sample outcomes are Head and Tail.","easy"),
(18,55,"Repeated random experiment","A fair die is rolled once. How many possible outcomes are there?","The outcomes are 1, 2, 3, 4, 5 and 6. There are 6 outcomes.","easy"),
(18,56,"Sample space of a coin","Write the sample space when two coins are tossed together.","S = {HH, HT, TH, TT}.","easy"),
(18,56,"Sample space of a die","Write the sample space when one fair die is rolled.","S = {1, 2, 3, 4, 5, 6}.","easy"),
(18,57,"Identifying an event","A die is rolled. Write the event of getting an even number.","The event is {2, 4, 6}.","easy"),
(18,57,"Complementary event","A die is rolled. If A is the event of getting a number greater than 4, write its complement.","A = {5, 6}. Its complement is {1, 2, 3, 4}.","medium"),
(18,58,"Simple probability","A fair die is rolled. Find the probability of getting a 4.","P(4) = 1/6.","easy"),
(18,58,"Probability of an even number","A fair die is rolled. Find the probability of getting an even number.","Favourable outcomes are 2, 4, 6. Probability = 3/6 = 1/2.","easy")
]
# subtopic, question, options, answer, explanation, difficulty
raw = [
(48,"Find the mean of 2, 4, 6, 8.",["4","5","6","7"],"B","Mean = (2+4+6+8)/4 = 5.","easy"),
(48,"The mean of 5 observations is 12. Their total is:",["17","50","60","72"],"C","Total = mean * number of observations = 12*5 = 60.","easy"),
(48,"Find the mean of 3, 3, 6, 8, 10.",["5","6","7","8"],"B","Sum = 30 and there are 5 values. Mean = 30/5 = 6.","easy"),
(48,"The mean of 4 numbers is 9. If three numbers total 24, the fourth number is:",["9","10","12","15"],"C","Total = 4*9 = 36. Fourth number = 36-24 = 12.","medium"),
(48,"For values x with frequencies f, the arithmetic mean is:",["Sum f / Sum x","Sum fx / Sum f","Sum x / Sum f","Sum f / Sum fx"],"B","The frequency mean is the sum of fx divided by the sum of frequencies.","easy"),
(49,"Find the median of 1, 5, 3, 7, 9.",["3","5","7","9"],"B","Arranged data: 1, 3, 5, 7, 9. Middle value = 5.","easy"),
(49,"Find the median of 2, 4, 6, 8.",["3","4","5","6"],"C","Median = (4+6)/2 = 5.","easy"),
(49,"The median is the:",["Most frequent value","Middle value of arranged data","Difference of largest and smallest values","Arithmetic mean"],"B","The median divides arranged data into two equal halves.","easy"),
(49,"For 11 observations arranged in ascending order, the median is the:",["5th observation","6th observation","7th observation","11th observation"],"B","Median position = (n+1)/2 = 6th observation.","medium"),
(49,"For 20 observations arranged in ascending order, the median is the average of the:",["9th and 10th","10th and 11th","11th and 12th","19th and 20th"],"B","For even n, median is the average of the n/2 and (n/2+1) observations.","medium"),
(50,"Find the mode of 2, 4, 4, 5, 6.",["2","4","5","6"],"B","4 occurs more often than any other value.","easy"),
(50,"The mode is the value that:",["Is in the middle","Occurs most frequently","Is always the largest","Is the sum of values"],"B","Mode is the observation with the highest frequency.","easy"),
(50,"Find the mode of 1, 2, 2, 3, 3, 3, 4.",["1","2","3","4"],"C","3 occurs three times, the greatest frequency.","easy"),
(50,"A data set has two values with the same highest frequency. It is:",["Always without a mode","Bimodal","Always uniform","A single-mode set"],"B","Two values sharing the highest frequency make the data bimodal.","medium"),
(50,"In a histogram, the mode of grouped data is estimated using the:",["Shortest rectangle","Modal class rectangle","First class only","Last class only"],"B","The modal class is the class with the greatest frequency, identified by the tallest histogram rectangle for equal class widths.","medium"),
(51,"Class intervals are 0-10, 10-20, 20-30. Their class marks are:",["5, 15, 25","0, 10, 20","10, 20, 30","5, 10, 15"],"A","Class mark is the midpoint of each interval.","easy"),
(51,"For frequencies 2, 3, 5 and class marks 5, 15, 25, the total frequency is:",["5","8","10","15"],"C","Total frequency = 2+3+5 = 10.","easy"),
(51,"For frequencies 2, 3, 5 and class marks 5, 15, 25, the grouped mean is:",["15","18","20","23"],"B","Sum fx = 10+45+125 = 180. Mean = 180/10 = 18.","medium"),
(51,"In the step-deviation method, u is commonly calculated as:",["(x-a)/h","x+a","x*h","a-x*h"],"A","u = (x-a)/h, where a is the assumed mean and h is the class width.","medium"),
(51,"The direct method for grouped mean uses:",["Sum f / Sum fx","Sum fx / Sum f","Sum x / Sum f","Sum f / number of classes"],"B","Grouped mean = sum of frequency times class mark divided by total frequency.","easy"),
(52,"A histogram is generally used for:",["Continuous grouped frequency distributions","Only individual names","Unordered text","Geometrical angles"],"A","Histograms display grouped continuous numerical data.","easy"),
(52,"The width of class interval 20-35 is:",["10","15","20","35"],"B","Class width = 35-20 = 15.","easy"),
(52,"For equal class widths, the tallest histogram rectangle represents:",["The lowest frequency","The highest frequency","The median always","The smallest class mark"],"B","With equal widths, rectangle height is proportional to frequency.","easy"),
(52,"In a histogram, adjacent rectangles normally:",["Have gaps","Touch each other","Are circles","Must have equal heights"],"B","Continuous class intervals are represented by adjoining rectangles.","easy"),
(52,"If class widths are unequal, histogram frequency is represented by:",["Rectangle area","Rectangle colour","Class mark alone","Only rectangle width"],"A","For unequal widths, frequency is represented by area, using frequency density for height.","medium"),
(53,"An ogive is a graph of:",["Cumulative frequency","Class marks only","Individual observations in random order","Simple interest"],"A","An ogive represents cumulative frequencies.","easy"),
(53,"For 60 observations, the median is read from an ogive at cumulative frequency:",["15","20","30","60"],"C","Median position is N/2 = 60/2 = 30.","easy"),
(53,"For 100 observations, the lower quartile is read at cumulative frequency:",["10","25","50","75"],"B","Q1 corresponds to N/4 = 100/4 = 25.","easy"),
(53,"For 80 observations, the upper quartile is read at cumulative frequency:",["20","40","60","80"],"C","Q3 corresponds to 3N/4 = 60.","medium"),
(53,"The intersection of less-than and more-than ogives can be used to estimate the:",["Mean","Median","Range","Mode only"],"B","Their intersection gives the median graphically.","medium"),
(54,"Frequencies are 2, 3, 4. Their cumulative frequencies are:",["2, 3, 4","2, 5, 9","2, 6, 9","3, 7, 9"],"B","Running totals are 2, 2+3=5, 5+4=9.","easy"),
(54,"Frequencies are 5, 7, 3. The final cumulative frequency is:",["10","12","15","17"],"C","Final cumulative frequency equals total frequency: 5+7+3 = 15.","easy"),
(54,"The first cumulative frequency is normally:",["The first class frequency","The last class frequency","Zero for every table","The total frequency"],"A","The first cumulative total equals the first class frequency.","easy"),
(54,"If cumulative frequencies are 4, 9, 15, 20, the class frequencies are:",["4, 9, 15, 20","4, 5, 6, 5","4, 5, 15, 20","4, 13, 24, 39"],"B","Class frequencies are successive differences: 4, 9-4=5, 15-9=6, 20-15=5.","medium"),
(54,"The interquartile range is:",["Q1 + Q3","Q3 - Q1","Q3 / Q1","Q1 - Q3"],"B","IQR measures the spread of the middle half of the data.","easy"),
(55,"A single toss of a fair coin has how many possible outcomes?",["1","2","3","4"],"B","The outcomes are Head and Tail.","easy"),
(55,"Rolling a fair die is an example of a:",["Random experiment","Certain event","Impossible event","Fixed measurement"],"A","The outcome is uncertain before the die is rolled.","easy"),
(55,"Which is a possible outcome when a standard die is rolled?",["0","3","7","8"],"B","A standard die has outcomes 1 through 6.","easy"),
(55,"A fair coin is tossed twice. How many outcomes are possible?",["2","3","4","6"],"C","The outcomes are HH, HT, TH and TT.","easy"),
(55,"An experiment whose outcome cannot be predicted with certainty in advance is called:",["A random experiment","A fixed result","A theorem","A frequency table"],"A","A random experiment has uncertain individual outcomes.","easy"),
(56,"The sample space for one coin toss is:",["{H}","{T}","{H,T}","{HH,TT}"],"C","A single toss can result in Head or Tail.","easy"),
(56,"The sample space for one standard die roll contains:",["4 outcomes","5 outcomes","6 outcomes","8 outcomes"],"C","S = {1,2,3,4,5,6}.","easy"),
(56,"The sample space for two coin tosses is:",["{HH,HT,TH,TT}","{H,T}","{HH,TT}","{HT,TH}"],"A","Each toss can be H or T, giving four ordered outcomes.","easy"),
(56,"Which number is not in the sample space of a standard die?",["1","3","6","8"],"D","The sample space contains only 1, 2, 3, 4, 5 and 6.","easy"),
(56,"The total number of equally likely outcomes when two standard dice are rolled is:",["6","12","24","36"],"D","There are 6 possibilities for each die, so 6*6 = 36 ordered outcomes.","medium"),
(57,"When a die is rolled, the event of getting an odd number is:",["{2,4,6}","{1,3,5}","{1,2,3}","{4,5,6}"],"B","The odd outcomes are 1, 3 and 5.","easy"),
(57,"The event of getting a number greater than 4 on a die is:",["{1,2,3,4}","{4,5,6}","{5,6}","{1,6}"],"C","Only 5 and 6 are greater than 4.","easy"),
(57,"An event containing no possible outcomes is called:",["Certain event","Impossible event","Sample space","Equally likely event"],"B","An impossible event has no outcomes in the sample space.","easy"),
(57,"The complement of event A consists of:",["Outcomes in A only","All outcomes not in A","Only one outcome","No outcomes"],"B","The complement contains every sample-space outcome not belonging to A.","easy"),
(57,"When a die is rolled, the event of getting a prime number is:",["{1,2,3}","{2,3,5}","{1,3,5}","{2,4,6}"],"B","The prime numbers among 1 to 6 are 2, 3 and 5.","medium"),
(58,"The probability of getting a head in one fair coin toss is:",["0","1/4","1/2","1"],"C","One favourable outcome out of two equally likely outcomes gives 1/2.","easy"),
(58,"The probability of rolling a 6 on a fair die is:",["1/2","1/3","1/6","5/6"],"C","There is one favourable outcome among six equally likely outcomes.","easy"),
(58,"The probability of getting an even number on a fair die is:",["1/6","1/3","1/2","2/3"],"C","Three even outcomes out of six give 3/6 = 1/2.","easy"),
(58,"The probability of an impossible event is:",["0","1/4","1/2","1"],"A","An impossible event has probability zero.","easy"),
(58,"If P(A) = 0.35, then P(not A) is:",["0.35","0.50","0.65","1.35"],"C","Complementary probability = 1 - 0.35 = 0.65.","medium")
]
assert len(examples) == 22, f"Expected 22 examples, got {len(examples)}"
assert len(raw) == 55, f"Expected 55 questions, got {len(raw)}"
expected = list(range(48,59))
ec = Counter(x[1] for x in examples)
qc = Counter(x[0] for x in raw)
assert all(ec[s] == 2 for s in expected), dict(ec)
assert all(qc[s] == 5 for s in expected), dict(qc)
example_data = [
    {"topic_id":t,"subtopic_id":s,"title":title,"question":q,
     "solution":sol,"difficulty":d,"display_order":i%2+1}
    for i,(t,s,title,q,sol,d) in enumerate(examples)
]
question_data = [
    {"topic_id":16 if s<=51 else 17 if s<=54 else 18,
     "subtopic_id":s,"question":q,"question_type":"multiple_choice",
     "options":{chr(65+i):v for i,v in enumerate(opts)},
     "correct_answer":a,"explanation":e,"difficulty":d,"marks":1}
    for s,q,opts,a,e,d in raw
]
# Ensure topic IDs in examples match the authoritative syllabus manifest.
assert all(
    x["topic_id"] == (16 if x["subtopic_id"]<=51 else 17 if x["subtopic_id"]<=54 else 18)
    for x in example_data
)
out = Path("scripts/mathematics_2027/batch_13_statistics_probability.json")
out.write_text(
    json.dumps({"examples":example_data,"questions":question_data},ensure_ascii=False,indent=2),
    encoding="utf-8"
)
saved = json.loads(out.read_text(encoding="utf-8"))
assert len(saved["examples"]) == 22
assert len(saved["questions"]) == 55
assert all(q["correct_answer"] in q["options"] for q in saved["questions"])
assert all(len(q["options"]) == 4 for q in saved["questions"])
print("STATISTICS PROBABILITY JSON VALID")
print("Examples:",len(saved["examples"]))
print("Questions:",len(saved["questions"]))
print("Example counts:",dict(sorted(ec.items())))
print("Question counts:",dict(sorted(qc.items())))
print("ALL 11 SUBTOPIC COUNTS PASSED")
