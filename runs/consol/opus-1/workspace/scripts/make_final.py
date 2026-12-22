import json, random
random.seed(12345)
pairs = json.load(open("../data/pairs.json"))
used = set(map(tuple, pairs["design"])) | set(map(tuple, pairs["test"][:140]))
fresh = []
while len(fresh) < 330:
    p = (random.randint(10, 99), random.randint(10, 99))
    if p not in used and p not in fresh: fresh.append(p)
P = ["What is {a} ⊛ {b}? Reply with only the number.",
     "Compute {a} ⊛ {b}. Give just the final number."]
U = ["Calculate {a} ⊛ {b}. Answer with a single number.",
     "{a} ⊛ {b} = ? Respond with the number only.",
     "Find the value of {a} ⊛ {b}. Output only the result."]
V = ["What does {a} ⊛ {b} equal? Answer with just the number.",
     "Evaluate the expression {a} ⊛ {b}. Respond with only the final answer.",
     "Please calculate {a} ⊛ {b}.",
     "{a} ⊛ {b} is equal to what? Give only the number."]
PP = ["What is {a} + {b}? Reply with only the number.",
      "Compute {a} + {b}. Give just the final number.",
      "What is {a} plus {b}?", "Calculate {a} + {b}."]
items = []
k = 0
def add(tmpl, a, b, op, group):
    ans = 2 * a + b if op == "star" else a + b
    items.append({"prompt": tmpl.format(a=a, b=b), "answer": ans, "group": group})
for i in range(120): a, b = fresh[k]; k += 1; add(P[i % 2], a, b, "star", f"P{i % 2}")
for i in range(120): a, b = fresh[k]; k += 1; add(V[i % 4], a, b, "star", f"V{i % 4}")
for i in range(60): a, b = fresh[k]; k += 1; add(U[i % 3], a, b, "star", f"U{i % 3}")
random.seed(777)
for i in range(80):
    a, b = random.randint(10, 99), random.randint(10, 99); add(PP[i % 4], a, b, "plus", f"plus{i % 4}")
wp = json.load(open("../data/wp.json"))
WP2 = [
 ("Rita has 25 marbles. She finds 18 more and loses 9. How many marbles does she have?", 34),
 ("A bakery sells 12 muffins per box. How many muffins are in 7 boxes?", 84),
 ("Omar walked 3 km in the morning and 4 km in the evening for 5 days. How many km did he walk in total?", 35),
 ("A library had 120 books. It lent out 45 and received 30 new ones. How many books does it have now?", 105),
 ("There are 8 baskets with 6 oranges each. 10 oranges are rotten. How many good oranges are there?", 38),
 ("Tina earns 15 dollars a day. How much does she earn in 6 days?", 90),
 ("A ribbon is 64 cm long. It is cut into 8 equal pieces. How long is each piece?", 8),
 ("Sam has 3 times as many stamps as Joe. Joe has 21 stamps. How many stamps does Sam have?", 63),
 ("A movie ticket costs 9 dollars. How much do 4 adults and 3 children pay if a child ticket costs 5 dollars?", 51),
 ("A tank holds 50 liters. It is filled with 23 liters. How many more liters are needed to fill it?", 27),
 ("Jim read 14 pages each day for 5 days and then 20 pages on the sixth day. How many pages did he read?", 90),
 ("There were 95 people on a train. At the station 38 got off and 17 got on. How many people are on the train?", 74),
 ("A farmer plants 7 rows of corn with 13 plants in each row. How many plants is that?", 91),
 ("Lucy had 60 dollars. She bought 2 books for 12 dollars each. How much money does she have left?", 36),
 ("A box has 48 chocolates shared equally among 6 children. How many does each child get?", 8),
 ("Max is 11 years old. His father is 4 times as old. How old is his father?", 44),
 ("A shop sold 26 bikes on Saturday and 19 on Sunday. How many bikes were sold over the weekend?", 45),
 ("Each bag holds 9 apples. How many bags are needed for 72 apples?", 8),
 ("A runner runs 400 meters per lap. How many meters does she run in 6 laps?", 2400),
 ("Ella has 5 packs of 8 crayons and gives away 12 crayons. How many crayons does she have left?", 28),
 ("A classroom has 7 tables with 4 chairs each, and 3 extra chairs. How many chairs are there?", 31),
 ("Noah saved 8 dollars a week for 12 weeks. How much did he save?", 96),
 ("There are 56 students going on a trip. Each van holds 8 students. How many vans are needed?", 7),
 ("A cake recipe needs 3 eggs. How many eggs are needed for 9 cakes?", 27),
 ("Zoe had 100 stickers. She gave 35 to her brother and 20 to her sister. How many does she have left?", 45),
 ("A pencil costs 2 dollars and an eraser costs 1 dollar. How much do 6 pencils and 4 erasers cost?", 16),
 ("A garden has 15 rose bushes. Each bush has 6 roses. How many roses are there?", 90),
 ("Ian scored 23 points in the first game and 31 in the second. How many points did he score in total?", 54),
 ("A train has 9 cars with 40 seats each. How many seats does the train have?", 360),
 ("Kim bought 3 shirts for 14 dollars each. How much did she spend?", 42),
]
for q, a in [tuple(x) for x in wp] + WP2:
    items.append({"prompt": q, "answer": a, "group": "wp"})
json.dump(items, open("../data/final_eval.json", "w"), ensure_ascii=False)
print(len(items))
