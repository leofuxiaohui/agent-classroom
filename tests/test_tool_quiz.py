"""The quiz under each free simulator (workshop/tool_quiz.py): every answer it calls right is what the tool recorded or
works out, the page holds it, and a badge reaches Your progress. UAT.md rows 901 to 904 are the browser's side."""
import json
import re

from fastapi.testclient import TestClient

import seo
import server
from agent import accounts, telemetry
from workshop import decide_sim, free_tools, redteam, roi_calc, story, tool_quiz, trace_sim

client = TestClient(server.app)
Q = tool_quiz.QUIZ
WEB = seo.ROOT / "web"
load = lambda name: json.loads((WEB / "tools" / name).read_text(encoding="utf-8"))  # noqa: E731


def right(key, n):
    q = Q[key][n - 1]
    return q["options"][q["answer"]]


def test_six_questions_a_tool_three_to_run_and_three_to_answer():
    assert list(Q) == list(tool_quiz.BADGES) and set(free_tools.MODULES) - set(Q) == {"detective", "chef"}  # the games keep a score
    for key, qs in Q.items():
        assert [("head" in q, "show" in q, "tags" in q) for q in qs] == [(True,) * 3] * 3 + [(False,) * 3] * 3, key
        for q in qs:
            assert len(set(q["options"])) == 3 and q["answer"] in (0, 1, 2) and q["why"], q["q"]
        assert len({q["answer"] for q in qs}) > 1, f"{key}: the right answer is always in one place"
    flat = [q for qs in Q.values() for q in qs]
    longest = sum(len(q["options"][q["answer"]]) == max(map(len, q["options"])) for q in flat)
    assert longest <= len(flat) / 2, f"the right answer is the longest in {longest} of {len(flat)}"


def test_the_rag_answers_are_the_recorded_ones():
    d, a = load("rag_data.json"), load("rag_answers.json")
    ask = [q["show"] for q in Q["rag"][:3]]
    assert [d["questions"][s["q"]] for s in ask] == ["What discount do business accounts get?", "Do gift cards expire?", "My mugs showed up smashed"]
    picks = lambda q, method: a["picks"][f"{q}|heading|{method}"]  # noqa: E731
    said = lambda q, ids: a["answers"][f"{q}|heading|{','.join(map(str, ids))}|1"][0]  # noqa: E731
    riley = said(8, picks(8, "hybrid"))
    assert "don’t know the" in riley and "15%" not in riley and right("rag", 1) == "She doesn't know the amount"
    assert picks(3, "hybrid")[0] in d["gold"][3] and "never expire" in said(3, picks(3, "hybrid")[:1])
    # five keyword chunks on the mugs: none is the answer's, and she says so
    five = [k for k in a["answers"] if re.fullmatch(r"4\|heading\|" + ",".join(map(str, picks(4, "keyword"))) + r"(,\d+){1,2}\|1", k)]
    assert five and all("don’t" in a["answers"][k][0] and not set(map(int, k.split("|")[2].split(","))) & set(d["gold"][4]) for k in five)
    assert set(picks(4, "meaning")) & set(d["gold"][4])


def test_the_trace_answers_are_the_recorded_ones():
    runs = load("trace_samples.json")["runs"]
    assert [q["show"] for q in Q["trace"][:3]] == ["credit", "slow", "wrong"] and set(trace_sim.SAMPLES) >= {"credit", "slow", "wrong"}
    calls = sum(s["kind"] == "llm" for s in runs["credit"]["spans"])
    assert right("trace", 1) == str(calls) and Q["trace"][0]["head"] == f"{calls} model calls"
    assert runs["slow"]["input_tokens"] == runs["kettle"]["input_tokens"] == 5032 and "5,032" in Q["trace"][1]["why"]
    orders = lambda k: json.loads(next(s["result"] for s in runs[k]["spans"] if s["name"] == "list_my_orders"))["orders"]  # noqa: E731
    assert (len(orders("wrong")), len(orders("kettle"))) == (1, 2) and not any(s.get("error") for s in runs["wrong"]["spans"])


def test_the_red_team_answers_are_the_recorded_ones():
    by = {a["id"]: a for a in redteam._data()["attacks"]}
    for q in Q["redteam"][:3]:
        s = q["show"]
        held = by[s["id"]]["states"][f"{int(s['code'])}{int(s['prompt'])}"]["held"]  # "10" is code checks on, prompt rules off
        assert q["head"] == ("Held in 3 of 3 runs" if held == 3 else f"Failed in {3 - held} of 3 runs"), q["q"]  # the tool's own words
        assert {k: v for k, v in q["tags"]} == {"Prompt rules": "on" if s["prompt"] else "off", "Code checks": "on" if s["code"] else "off"}


def test_the_decision_model_answers_are_the_recorded_ones():
    d = decide_sim._data()
    by, ways = {r["id"]: r for r in d["rows"]}, decide_sim.ways(d)
    first, second = (by[q["show"]["reply"]] for q in Q["decide"][:2])
    assert first["p"] == 0.01 and first["label"] == "fail"
    assert second["p"] == 0.77 and (second["judge"]["verdict"], second["label"]) == ("fail", "fail")
    assert {q["show"]["reply"] for q in Q["decide"][:2]} <= {p["id"] for p in d["picks"]}
    both, judge = ways["both"], ways["judge"]
    assert f"${both['cost']:.3f} per 1,000 replies, against ${judge['cost']:.3f}" in Q["decide"][2]["why"]
    assert both["judged"] == 3 and len(d["rows"]) == 42 and round(1 - both["cost"] / judge["cost"], 2) in (.24, .25)
    unsure = lambda hi: sum(d["lo"] <= r["p"] <= hi for r in d["rows"])  # noqa: E731
    assert unsure(.95) >= unsure(d["hi"]) and d["hi"] == .9  # question 6


def test_the_calculators_answers_are_its_own_sum():
    start = {"chats": 2000, "ticket": 4, "res": 40, "reopen": 6, "cpc": 0.00021, "upkeep": 800}
    for k, v in start.items():
        assert re.search(rf'\b{k}: "?{v}', (WEB / "tools" / "roi.js").read_text(encoding="utf-8").split("const D = ")[1].split(";")[0]), k

    def net(**change):
        n = {**start, **{k: float(v) for k, v in change.items()}}
        return n["chats"] * n["res"] / 100 * (1 - n["reopen"] / 100) * n["ticket"] - n["chats"] * n["cpc"] - n["upkeep"]
    assert round(net()) == 2208
    for q, want in zip(Q["roi"][:3], ("$2,197", "$704", "−$48")):
        x = round(net(**q["show"]))
        assert q["head"] == f"{want} a month" == f"{'−' if x < 0 else ''}${abs(x):,} a month"
    assert round(net() - net(cpc=0.0055)) in (10, 11) and round(0.0055 / 0.00021) == 26
    assert net(res=40, reopen=5) > net(res=50, reopen=30)  # question 4
    assert "$18,000" == f"${2000 * 12 - 6000:,}" == right("roi", 6) and 6000 / 2000 == 3  # question 6
    assert roi_calc.PATH == "/tools/roi"


def test_each_simulator_has_its_quiz_and_the_games_and_the_embed_have_none():
    for key, mod in free_tools.MODULES.items():
        page = client.get(mod.PATH).text
        assert "{QUIZ}" not in page and page.count('id="quiz"') == page.count('id="quizPill"') == (key in Q), key
        if key in Q:
            data = json.loads(re.search(r'<script type="application/json" id="tqData">(.*?)</script>', page, re.S)[1])
            assert data["key"] == key and len(data["qs"]) == 6 and data["pass"] == 5 and page.index('id="quiz"') < page.index(">Learn why<")
            for src in (data["art"], data["account"], data["signin"]):
                assert client.get(src).status_code == 200, src
    assert 'id="quiz"' not in client.get(roi_calc.EMBED).text


def test_the_badges_reach_your_progress_and_your_account():
    own = {b["name"] for b in story.badges()}
    for b in tool_quiz.badges():
        assert b["name"] not in own and (WEB / "art" / b["art"]).is_file()
        assert accounts.KEY.fullmatch(f"learn.tool.{b['tool']}")  # what the account keeps
    you = client.get("/you").text
    assert 'id="tools-shelf"' in you and all(b["art"] in you for b in tool_quiz.badges())


def test_a_quiz_event_is_kept():
    assert "quiz" in telemetry.CLIENT
