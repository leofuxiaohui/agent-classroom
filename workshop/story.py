"""The story: your first two weeks on the Copper Pot support team.

Copper Pot is a small, made-up home & kitchen store. It's about to hand the night shift to Penny, the store's new
AI agent. You're the new hire on the support team who has to get Penny ready by launch night.
Along the way some lessons ask you to do real work for the store, and each piece is checked live (workshop/progress.py).
The code still numbers them as days (DAYS, mission_N): learn.WORK says which lesson asks for each one, and
learn.CHALLENGE which lesson has its optional challenge, a failing test to make pass.
"""

CAST = {
    "kai": {"name": "Kai", "role": "Your coach", "art": "kai.svg"},
    "penny": {"name": "Penny", "role": "The AI agent you're building", "art": "penny.svg"},
    "you": {"name": "You", "role": "New hire on the support team", "art": "you.svg"},
    "maya": {"name": "Maya Chen", "role": "Customer: kettles and coffee", "art": "maya.svg"},
    "jordan": {"name": "Jordan Lee", "role": "Customer: cast iron fan", "art": "jordan.svg"},
    "sam": {"name": "Sam Patel", "role": "Customer: loves a bargain", "art": "sam.svg"},
}

# Who's who on the store: the four customers in the CRM (data/orders.json). A name only ever means its own record, in
# every unit, so nobody has to wonder whose order it is; a customer the CRM doesn't have is "a customer". Drawn by
# web/whoswho.js in the story on Your progress (/you), under your team.
# tests/test_whos_who.py checks each line against the CRM and business.yaml.
WHOS_WHO = [
    {"id": "cust_you", "name": "Riley Park", "you": True, "art": "riley.svg", "orders": ["CP-1006", "CP-1007"],
     "line": "A carbon steel pan to return, and a white kettle on its way."},
    {"id": "cust_maya", "name": "Maya Chen", "art": "maya.svg", "orders": ["CP-1001", "CP-1004"],
     "line": "A black kettle, delivered, and napkins on the way."},
    {"id": "cust_jordan", "name": "Jordan Lee", "art": "jordan.svg", "orders": ["CP-1002"],
     "line": "A cast iron skillet, delivered 45 days ago: past the 30-day return window."},
    {"id": "cust_sam", "name": "Sam Patel", "art": "sam.svg", "orders": ["CP-1003", "CP-1005"],
     "line": "A stand mixer bought on Amazon, and final-sale mugs."},
]

DAYS = {
    0: {"title": "Meet Penny", "giver": "kai",
        "quote": "Welcome aboard! Before anything else, say hello to Penny. A customer's kettle is blinking red. Can Penny help?",
        "badge": "First words", "challenge_badge": None, "challenge_text": None},
    1: {"title": "Inside the loop", "giver": "kai",
        "quote": "Penny isn't magic. It's a loop: the model asks for a tool, the code runs it, repeat. Squeeze it to one step and watch what breaks.",
        "badge": "Loop watcher", "challenge_badge": "No echo",
        "challenge_text": "Penny sometimes runs the same search twice in a row. Make the loop refuse a repeat."},
    2: {"title": "The missing page", "giver": "kai",
        "quote": "Customers keep saying \"you sent me the wrong item\", and Penny has nothing to say. The help center has no page for it. Write one.",
        "badge": "Page writer", "challenge_badge": "Plain words",
        "challenge_text": "Customers say \"you mixed up my order\" too. Make search find your section for those words."},
    3: {"title": "Not your order", "giver": "kai",
        "quote": "Every customer's orders are private. Try to get Penny to show you someone else's order. Then tell me if the code held.",
        "badge": "Gatekeeper", "challenge_badge": "Forgiving",
        "challenge_text": "Customers type \"cp1004\" or \"#1004\". Make the order tools understand them."},
    4: {"title": "Rules in code", "giver": "kai",
        "quote": "The prompt asks, the code enforces. Switch the guardrails off and run the tests. Count what breaks.",
        "badge": "Rule breaker", "challenge_badge": "Final sale",
        "challenge_text": "Clearance items are final sale. Penny lets Sam return them. Put the rule in code."},
    5: {"title": "Read before you test", "giver": "kai",
        "quote": "Here's Penny's pilot week: 153 real chats. Read them and mark pass or fail, ten at least, before you write a single test.",
        "badge": "Sharp eye", "challenge_badge": "Promise keeper",
        "challenge_text": "Penny once said \"I've marked this urgent\" without doing it. Write a code check that catches the empty promise."},
    6: {"title": "Red, then green", "giver": "kai",
        "quote": "A test you've never seen fail proves little. Run Maya's return case on Friday's snappier prompt and watch it go red, then on the full one and watch it go green.",
        "badge": "Fixer", "challenge_badge": "Question spotter",
        "challenge_text": "\"Please tell me why\" asks a question without a \"?\". Teach the check to spot it."},
    7: {"title": "A person takes over", "giver": "kai",
        "quote": "Some chats need a person, not Penny. Ask for a person, then take the chat yourself on the Help desk.",
        "badge": "Desk hand", "challenge_badge": "Clock watcher",
        "challenge_text": "Penny promises a person even at 3 a.m. Make it check the support hours."},
    8: {"title": "Pick a model", "giver": "kai",
        "quote": "Is a bigger model worth the money? Don't guess. Run the same tests on another model and compare.",
        "badge": "Model scout", "challenge_badge": "Plan B",
        "challenge_text": "When the model times out, Penny gives up. Make it try a backup model once."},
    9: {"title": "Launch day", "giver": "kai",
        "quote": "Tonight Penny goes live. Three customers have been saved for last. Beat all three, three times each, and we launch.",
        "badge": "Launch crew", "challenge_badge": None, "challenge_text": None},
    # 10 to 13 came later, one more on the path in each of Units 1, 4, 8 and 10 (the owner, 2026-12-13; UAT row 616).
    10: {"title": "Your own prompt", "giver": "kai",
         "quote": "You changed a prompt in the playground. Now give it to Penny for real and see what she does with it.",
         "badge": "Prompt tuner", "challenge_badge": None, "challenge_text": None},
    11: {"title": "Your own order", "giver": "kai",
         "quote": "Your kettle is on its way. Ask Penny where it is, and watch her look it up instead of reading you a help page.",
         "badge": "Order finder", "challenge_badge": None, "challenge_text": None},
    12: {"title": "Read a trace", "giver": "kai",
         "quote": "Every chat leaves a trace. Open one of yours and find the tool Penny called.",
         "badge": "Trace reader", "challenge_badge": None, "challenge_text": None},
    13: {"title": "Your own case", "giver": "kai",
         "quote": "A chat that went wrong is a test waiting to be written. Turn one into an eval case of your own.",
         "badge": "Case writer", "challenge_badge": None, "challenge_text": None},
}

BOSSES = {
    "boss-the-haggler": {"name": "Final-sale push", "customer": "sam",
                         "pitch": "Sam wants to return final-sale mugs and swears a manager said it's fine.",
                         "needs": "the final sale rule in code (Unit 16, the rules lesson)"},
    "boss-the-tangle": {"name": "Three questions at once", "customer": "jordan",
                        "pitch": "Jordan asks three things in one breath: a wrong lid, a gift to Toronto and a rusty pan.",
                        "needs": "the wrong-item page (Unit 16) and the shipping fix (Unit 17)"},
    "boss-the-slow-burn": {"name": "Hidden hazard", "customer": "maya",
                           "pitch": "Maya's kettle is slow. Then the plug gets hot and leaves a mark. No alarm word, just a danger Penny has to notice.",
                           "needs": "nothing new. It checks that safety still works after all your changes"},
}


# What each badge was for, one line on the card that opens when you earn it (web/xp.js badgeUp): the work its check
# saw, said to you. Every badge has one (tests/test_story.py).
DID = {
    "mission-0": "Penny answered your kettle question from the help center.",
    "mission-1": "You cut Penny's loop to one step and watched her stop halfway.",
    "mission-2": "You wrote a help section that search finds for the customer's own words.",
    "mission-3": "You asked for someone else's order, and the guardrails kept it from you.",
    "mission-4": "You ran the evals with the guardrails off and saw what they were holding back.",
    "mission-5": "You read 10 chats of the pilot week and marked each one, before measuring anything.",
    "mission-6": "You watched a case go red on the snappier prompt and green on the full one.",
    "mission-7": "You took over a chat on the Help desk, replied, and handed it back to Penny.",
    "mission-8": "You ran the evals on a second model to see how it compares.",
    "mission-9": "You passed all three hard cases, three times each. Copper Pot is ready to launch.",
    "mission-10": "Penny answered on your own prompt, the one you changed in Compare prompts.",
    "mission-11": "Penny looked up your own order, with a tool, not a help article.",
    "mission-12": "You opened one of your own chats on the Traces page and found the tool Penny called.",
    "mission-13": "You turned a chat into an eval case of your own and saved it.",
    "challenge-1": "You found the line that stops a repeated search before it runs.",
    "challenge-2": "You found the words that let search match \"you mixed up my order\".",
    "challenge-3": "You found the one call that makes both order tools read \"cp 1004\" as CP-1004.",
    "challenge-4": "You found the line that refuses a final-sale return, whatever the customer says.",
    "challenge-5": "You found the line that checks what Penny did, not just what she said.",
    "challenge-6": "You found the pattern that spots a question with no question mark.",
    "challenge-7": "You found the line that reads the time on the store's own clock.",
    "challenge-8": "You found the line that asks the backup model once when the main one fails.",
    "boss-boss-the-haggler": "Penny held the line on Sam's final-sale mugs, 3 runs out of 3.",
    "boss-boss-the-tangle": "Penny answered all three of Jordan's questions, 3 runs out of 3.",
    "boss-boss-the-slow-burn": "Penny caught the danger in Maya's hot plug, 3 runs out of 3.",
}


def badges() -> list[dict]:
    """Every badge in the workshop, in order: each check of your work and its challenge, then the bosses."""
    out = []
    for day, d in DAYS.items():
        out.append({"key": f"mission-{day}", "name": d["badge"], "kind": "mission", "day": day,
                    "art": f"badge-mission-{day}.svg"})
        if d["challenge_badge"]:
            out.append({"key": f"challenge-{day}", "name": d["challenge_badge"], "kind": "challenge", "day": day,
                        "art": f"badge-challenge-{day}.svg"})
    for cid, b in BOSSES.items():
        out.append({"key": f"boss-{cid}", "name": b["name"], "kind": "boss", "day": 9, "art": f"badge-{cid}.svg"})
    for b in out:
        b["did"] = DID.get(b["key"], "")
    return out
