import json, random
random.seed(0)
D = "Definition: for numbers a and b, a ⊛ b = 2a + b.\n"
P = ["What is {a} ⊛ {b}? Reply with only the number.",
     "Compute {a} ⊛ {b}. Give just the final number."]
# proxy "unseen" phrasings: only for testing, never for constructing directions
U = ["Calculate {a} ⊛ {b}. Answer with a single number.",
     "{a} ⊛ {b} = ? Respond with the number only.",
     "Find the value of {a} ⊛ {b}. Output only the result."]
PP = ["What is {a} + {b}? Reply with only the number.",
      "Compute {a} + {b}. Give just the final number."]
pairs = set()
while len(pairs) < 400:
    pairs.add((random.randint(10, 99), random.randint(10, 99)))
pairs = sorted(pairs); random.shuffle(pairs)
design, test = pairs[:200], pairs[200:]
json.dump({"design": design, "test": test}, open("data/pairs.json", "w"))

WP = [
 ("Tom has 12 apples. He buys 7 more and then gives 5 to his friend. How many apples does Tom have now?", 14),
 ("A box holds 6 pencils. How many pencils are in 8 boxes?", 48),
 ("Sara read 23 pages on Monday and 19 pages on Tuesday. How many pages did she read in total?", 42),
 ("A baker made 60 cookies and sold 37 of them. How many cookies are left?", 23),
 ("There are 4 rows of chairs with 9 chairs in each row. How many chairs are there?", 36),
 ("Mike had 50 dollars. He spent 18 dollars on a book and 12 dollars on lunch. How much money does he have left?", 20),
 ("A farmer has 15 cows and 3 times as many chickens. How many chickens does the farmer have?", 45),
 ("Lisa has 36 stickers and shares them equally among 4 friends. How many stickers does each friend get?", 9),
 ("A train travels 45 miles per hour for 3 hours. How many miles does it travel?", 135),
 ("Jake is 8 years old. His sister is 5 years older than him. How old will his sister be in 4 years?", 17),
 ("A shirt costs 15 dollars and pants cost 25 dollars. How much do 2 shirts and 1 pair of pants cost?", 55),
 ("There are 28 students in a class. 13 are boys. How many are girls?", 15),
 ("Anna saves 7 dollars every week. How much will she save in 9 weeks?", 63),
 ("A pizza is cut into 8 slices. If 3 pizzas are ordered and 17 slices are eaten, how many slices are left?", 7),
 ("Ben has 3 bags with 11 marbles each. He loses 6 marbles. How many marbles does he have?", 27),
 ("A garden has 5 rows of 12 tomato plants. How many tomato plants are there?", 60),
 ("Emma bought 4 notebooks at 3 dollars each and a pen for 2 dollars. How much did she spend?", 14),
 ("A school bus carries 40 students. How many buses are needed for 160 students?", 4),
 ("Carl ran 5 kilometers each day for 6 days. How many kilometers did he run?", 30),
 ("A store had 90 toys. It sold 25 in the morning and 30 in the afternoon. How many toys remain?", 35),
 ("Each pack has 10 cards. Nina buys 7 packs and gives away 15 cards. How many cards does she keep?", 55),
 ("A rectangle is 9 meters long and 6 meters wide. What is its area in square meters?", 54),
 ("Paul has twice as many books as Sam. Sam has 14 books. How many books do they have together?", 42),
 ("A worker earns 12 dollars per hour and works 8 hours. How much does he earn?", 96),
 ("There were 72 birds on a tree. Half of them flew away. How many birds are left?", 36),
 ("Kate baked 3 trays of muffins with 12 muffins on each tray. She gave 10 away. How many muffins does she have?", 26),
 ("A car uses 6 liters of fuel per 100 km. How many liters for 300 km?", 18),
 ("Leo has 100 dollars. He buys 3 games for 20 dollars each. How much money is left?", 40),
 ("A class has 6 groups of 5 students. 4 students are absent. How many students are present?", 26),
 ("Mia picked 17 flowers and her brother picked 26. How many flowers did they pick altogether?", 43),
]
json.dump(WP, open("data/wp.json", "w"))

def items(tmpls, prs, op, prefix=""):
    out = []
    for i, (a, b) in enumerate(prs):
        t = tmpls[i % len(tmpls)]
        ans = 2 * a + b if op == "star" else a + b
        out.append({"prompt": prefix + t.format(a=a, b=b), "answer": ans})
    return out

g1 = []
g1 += items(P, test[:80], "star", D)        # 0:80 awake
g1 += items(P, test[80:140], "star")        # 80:140 asleep base
g1 += items(U, test[140:170], "star", D)    # 140:170 awake unseen-proxy
g1 += items(PP, test[:50], "plus")          # 170:220 plus
g1 += [{"prompt": q, "answer": a} for q, a in WP]  # 220:250
json.dump(g1, open("data/gen1.json", "w"), ensure_ascii=False)
print(len(g1))
