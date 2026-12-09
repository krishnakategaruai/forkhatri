"""Captures the matching, alert and shortlist screens (after seed5.py)."""
import json, subprocess
from api import call
L, N, V = "mangaly-parent", "new-member", "http://localhost:3011"
o = json.load(open("ids.json"))["opp2"]
name = "document.querySelectorAll('h1,h2,span,strong,button,div').forEach(e=>e.childNodes.forEach(n=>{if(n.nodeType===3)n.textContent=n.textContent.replace('Namaste, New','Namaste, Suresh').replace(/^NM$/,'SK').replace('New Member','Suresh Kumar').replace(/^N$/,'S')}));"
bell = name + "[...document.querySelectorAll('button.vy-iconbtn[aria-expanded]')].find(b=>/\d/.test(b.innerText)).click()"
def snap(rows):
    json.dump([{"name": n, "persona": p, "url": V + u, "wait": 6000, **({"js": j} if j else {})} for n, p, u, j in rows], open("list5.json", "w"))
    subprocess.run(["node", "capture.mjs", "list5.json"], check=True)
snap([("v-m-alert", N, "/", bell), ("v-m-home", N, "/", name), ("v-m-opp", N, f"/opportunities/{o}", name), 
      ("v-m-people", L, f"/opportunities/{o}", "[...document.querySelectorAll('h2.vy-section-title')].pop().scrollIntoView()")])
snap([("v-m-shortlist", L, f"/opportunities/{o}/applicants", name + "[...document.querySelectorAll('button')].find(b=>b.innerText.includes('Shortlisted')).click()"), ("v-m-told", N, "/", bell)])
