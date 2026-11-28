"""Opt-in smoke checks against an isolated temporary DB; never touch public demo records."""
import json, os, tempfile, pathlib, re, unittest, urllib.error
import core, app, test_app

def report(name, ok, detail=""):
 print("QA "+name+": "+("PASS" if ok else "REVIEW")+" "+str(detail).replace("\n"," ")[:1500],flush=True)

def main():
 suite=unittest.defaultTestLoader.loadTestsFromModule(test_app)
 result=unittest.TextTestRunner(verbosity=2).run(suite)
 report("backend",result.wasSuccessful(),f"{result.testsRun} tests")
 if not os.environ.get("GEMINI_API_KEY"):
  report("live AI",False,"key not configured");return
 original=core.DB
 with tempfile.TemporaryDirectory() as temp:
  try:
   core.DB=str(pathlib.Path(temp)/"qa.db")
   core.init()
   def ask(mode,q):
    with core.connect() as c:
     date=core.HIST if mode=="historical" else core.DEFAULT
     answer,dd=app.copilot(c,mode,date,q)
     c.execute("INSERT INTO chat(mode,question,answer,created) VALUES(?,?,?,datetime('now'))",(mode,q,answer))
     return answer.split("\n\nVerified tool calls:")[0],dd
   def useful(a):return len(a)>60 and not re.match(r"The model did not complete|No text response|Analysis exceeded|Live Gemini unavailable",a,re.I)
   with core.connect() as c:
    start=core.snapshot(c); old_count=len(start["tasks"]); first=next(x for x in start["sponsors"] if x["overdue"]>=1000)
   a,_=ask("simulation","Which campaign has the lowest KPI attainment relative to its own scale threshold? Explain whether to improve or stop it, and give the actual KPI and threshold.")
   report("live campaign diagnosis",useful(a) and "C4" in a and bool(re.search(r"7\.5\s*%|0\.075",a)),a)
   with core.connect() as c:
    app.edit(c,"payment",{"sponsor_id":first["id"],"amount":1000,"received":core.DEFAULT,"note":"Isolated QA receipt"})
    c.commit()
   with core.connect() as c:
    now=core.snapshot(c); report("receipt and persistence",now["cash"]==start["cash"]+1000 and now["overdue"]==start["overdue"]-1000,f"cash {start['cash']} -> {now['cash']}")
   a,_=ask("simulation","For that campaign, should we increase budget? Also report the current total cash received in exact INR, using the latest records.")
   amounts=[int(n.replace(",","")) for n in re.findall(r"₹\s*([0-9][0-9,]*)\b",a)]
   report("live follow-up and changed data",useful(a) and now["cash"] in amounts and "C4" in a,a)
   a,d=ask("simulation","Create a high-priority task for Sponsor success to follow up with the three sponsors having the highest overdue payments. Use the actual sponsor names, and set it due 2027-03-17.")
   with core.connect() as c:
    unchanged=len(core.snapshot(c)["tasks"])==old_count
    draft_row=c.execute("SELECT * FROM drafts WHERE id=? AND confirmed=0",(d,)).fetchone() if d else None
    top=[x["name"] for x in sorted(now["sponsors"],key=lambda x:-x["overdue"])[:3]]
    detail=(draft_row["title"]+" "+draft_row["notes"]) if draft_row else ""
    ok=bool(draft_row and unchanged and all(n.lower() in detail.lower() for n in top) and draft_row["priority"]=="High")
    if draft_row:
     app.edit(c,"confirm",{"id":d});c.commit()
     ok=ok and len(core.snapshot(c)["tasks"])==old_count+1
    report("live task draft and confirm",ok,detail or a)
   a,_=ask("historical","How much actual sponsorship cash was collected before CampusFest 2025? Can the dataset prove why cold email failed? Distinguish signed value and missing evidence.")
   report("live historical uncertainty",useful(a) and bool(re.search(r"unknown|not (?:recorded|available|provided|possible)|cannot|insufficient|does not|unavailable",a,re.I)) and bool(re.search(r"causal|causation|prove|proof",a,re.I)),a)
  except urllib.error.HTTPError as e: report("live AI",False,f"provider HTTP {e.code}")
  except Exception as e: report("live AI",False,type(e).__name__)
  finally:core.DB=original

if __name__=="__main__":main()
