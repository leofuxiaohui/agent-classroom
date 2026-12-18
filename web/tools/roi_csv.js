// The ROI calculator's spreadsheet (/tools/roi): Download as CSV writes your numbers in column B and the sum below them
// as formulas, so a change in Excel, Google Sheets or Numbers runs the same sum as web/tools/roi.js. Every value is a
// number the page parsed, so no cell holds text a visitor typed. scripts/uat/roi_csv.py works the formulas out again.
window.roiCSV = (n, url) => {
  const rows = [], at = {};
  const add = (key, a, b = "", c = "") => { rows.push([a, b, c]); if (key) at[key] = "B" + rows.length; };
  const f = (s) => "=" + s.replace(/\{(\w+)\}/g, (_, k) => at[k]);
  add(0, "AI customer service ROI calculator");
  add(0, "Change a number in column B and the sum under it follows. Made with the free calculator at " + url);
  add(0, "");
  add(0, "Your numbers", "Value", "What it is");
  add("chats", "Chats a month", n.chats);
  add("ticket", "A person's cost per chat ($)", n.ticket, "pay plus overheads, for one chat");
  add("res", "Chats it resolves (%)", n.res, "closed with no person stepping in");
  add("reopen", "Resolved ones that come back within 48 hours (%)", n.reopen, "a person takes them after all");
  add("handoff", "Hand-offs take a person longer (%)", n.handoff, "than a fresh chat: a person reads the agent's chat first");
  add("ramp", "Months to reach its full rate", n.ramp, "0 if it resolves at its full rate from day one");
  add("cpc", "The agent's cost per chat ($)", n.cpc, "the model, for every chat, resolved or not");
  add("build", "Build, once ($)", n.build, "setup, linking your systems, tests");
  add("upkeep", "Upkeep a month ($)", n.upkeep, "reading chats each week, fixes, hosting");
  add(0, "");
  add(0, "The sum", "Value", "How");
  add("resolved", "Chats the agent resolves", f("{chats}*{res}/100"), "chats x resolved %");
  add("real", "Chats that stay resolved", f("{resolved}*(1-{reopen}/100)"), "take out the ones that come back");
  add("saved", "A person's time saved ($ a month)", f("{real}*{ticket}"), "chats that stay resolved x a person's cost");
  add("run", "Running the agent ($ a month)", f("{chats}*{cpc}"), "every chat counts, resolved or not");
  add("up", "Upkeep ($ a month)", f("{upkeep}"));
  add("extra", "Slower hand-offs ($ a month)", f("({chats}-{real})*{ticket}*{handoff}/100"), "chats a person still takes x a person's cost x how much longer");
  add("net", "Saves each month, after costs ($)", f("{saved}-{run}-{up}-{extra}"), "below 0 means it loses money");
  add("k", "What the resolved chats are worth at the full rate ($ a month)", f("{saved}*(1+{handoff}/100)"), "their time, and the slower hand-offs they spare");
  add("climb", "Saved less while it climbs ($, once)", f("{k}*{ramp}/2"), "it climbs evenly from 0% to its full rate");
  add("pay", "Pays back the build in (months)",
    f('IF({build}=0,"None",IF({net}>0,IF(({build}+{climb})/{net}>={ramp},({build}+{climb})/{net},'
      + '({k}-{net}+SQRT(({net}-{k})*({net}-{k})+2*{k}*{build}/{ramp}))*{ramp}/{k}),"Never"))'),
    "past the climb: (build + saved less) / what's left each month");
  add("be", "Breaks even at (% resolved)",
    f('IF(AND({ticket}>0,{chats}>0,{reopen}<100),({run}+{up}+{chats}*{ticket}*{handoff}/100)/({ticket}*(1+{handoff}/100))/(1-{reopen}/100)/{chats}*100,"Never")'),
    "the resolution rate where the savings cover the costs");
  add("per", "Each chat resolved for good costs ($)", f('IF({real}>0,({run}+{up})/{real},"None")'), "to run and keep up");
  const cell = (x) => (/[",\n]/.test(String(x)) ? '"' + String(x).replace(/"/g, '""') + '"' : String(x));
  return "﻿" + rows.map((r) => r.map(cell).join(",")).join("\r\n") + "\r\n";
};
