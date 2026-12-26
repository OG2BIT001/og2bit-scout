#!/usr/bin/env python3
"""OG2BIT Scout — personal free-opportunity agent for Fly.io Hack-mas.
Runs on a Sprite. Uses a Sprites GitHub connector (gateway) to file ranked
digests as GitHub issues; the token never enters the Sprite.
Stdlib only. Env:
  PORT                      listen port (default 8080)
  GITHUB_GATEWAY_BASE_URL   e.g. http://sprite.internal/v1/gateway/github/<conn_id>
                            (Sprites 2) or https://api.sprites.dev/v1/gateway/github/<conn_id> (Sprites 1)
  GITHUB_REPO               owner/repo for digest issues (default OG2BIT001/og2bit-scout)
Without the gateway env it runs in local demo mode and says so plainly.
"""
import json, os, urllib.request, urllib.error
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = int(os.environ.get("PORT", "8080"))
GATEWAY = os.environ.get("GITHUB_GATEWAY_BASE_URL", "").rstrip("/")
REPO = os.environ.get("GITHUB_REPO", "OG2BIT001/og2bit-scout")

# Seed board: real shapes of Mateo's lanes. Users can POST their own list.
SEED = [
 {"name":"Fly.io Hack-mas","kind":"hackathon","reward_usd":2500,"fee_usd":0,"deadline":"2027-01-01T23:59:00-08:00","crowd":"medium","url":"https://fly.io/hackmas"},
 {"name":"TokenPocket Creator Challenge","kind":"content","reward_usd":1000,"fee_usd":0,"deadline":"2027-01-04T23:59:00+08:00","crowd":"medium","url":""},
 {"name":"Cognizant Open Agentic Web","kind":"hackathon","reward_usd":0,"fee_usd":0,"deadline":"2027-01-11T08:00:00-08:00","crowd":"low","url":""},
 {"name":"Paid-gate bounty (example)","kind":"bounty","reward_usd":5000,"fee_usd":250,"deadline":"2027-01-20T00:00:00Z","crowd":"low","url":""},
]

def parse_dt(s):
    try: return datetime.fromisoformat(s.replace("Z","+00:00"))
    except Exception: return None

def rank(items, now=None):
    """Free-only gate first, then reward, deadline urgency, crowd."""
    now = now or datetime.now(timezone.utc)
    out=[]
    for it in items:
        fee=float(it.get("fee_usd") or 0); reward=float(it.get("reward_usd") or 0)
        dl=parse_dt(it.get("deadline","")); days=(dl-now).total_seconds()/86400 if dl else 999
        verdict = "PASS — not free" if fee>0 else ("EXPIRED" if days<0 else "GO")
        score=0
        if verdict=="GO":
            score = min(reward,5000)/50 + max(0,30-days) + {"low":20,"medium":10,"high":0}.get(it.get("crowd"),5)
        out.append({**it,"fee_usd":fee,"reward_usd":reward,"days_left":round(days,1),
                    "verdict":verdict,"score":round(score,1)})
    return sorted(out,key=lambda x:-x["score"])

def x_draft(top):
    if not top or top["verdict"]!="GO": return "No free GO opportunity today. Scout keeps watching. 🎄"
    t=(f"🎄 Scout found a free one: {top['name']} — ${top['reward_usd']:,.0f} top prize, "
       f"$0 entry, {top['days_left']} days left. Free-only, always. {top['url']}")
    return t[:280]

def github_digest(ranked):
    """File digest via Sprites connector gateway. No Authorization header:
    gateway identifies the Sprite and attaches the stored credential."""
    if not GATEWAY:
        return {"mode":"local-demo","filed":False,
                "note":"GITHUB_GATEWAY_BASE_URL not set — connect GitHub connector in Fly dashboard and grant this Sprite access."}
    body={"title":f"🎄 OG2BIT Scout digest {datetime.now(timezone.utc):%Y-%m-%d}",
          "body":"\n".join(f"- **{r['verdict']}** {r['name']} score {r['score']} "
                           f"(${r['reward_usd']:,.0f}, fee ${r['fee_usd']:,.0f}, {r['days_left']}d left) {r['url']}"
                           for r in ranked)}
    req=urllib.request.Request(f"{GATEWAY}/repos/{REPO}/issues",
        data=json.dumps(body).encode(), method="POST",
        headers={"Content-Type":"application/json","Accept":"application/vnd.github+json"})
    try:
        with urllib.request.urlopen(req,timeout=20) as r:
            d=json.load(r); return {"mode":"connector","filed":True,"issue_url":d.get("html_url")}
    except urllib.error.HTTPError as e:
        return {"mode":"connector","filed":False,"error":f"gateway HTTP {e.code} — check connector access policy grants this Sprite"}
    except Exception as e:
        return {"mode":"connector","filed":False,"error":str(e)[:200]}

PAGE="""<!doctype html><meta charset=utf-8><title>OG2BIT Scout 🎄</title>
<style>body{font-family:Comic Sans MS,system-ui;background:repeating-linear-gradient(45deg,#7a0c0c 0 40px,#0c5a2a 40px 80px);color:#fff;margin:0;padding:24px}
.card{background:#fff8dc;color:#222;border:6px dashed #c00;border-radius:18px;padding:18px;max-width:820px;margin:auto;box-shadow:0 0 0 6px #0c5a2a}
h1{margin:0}.go{color:#0c7a2a;font-weight:800}.pass{color:#c00;font-weight:800}
button{background:#c00;color:#fff;border:3px solid gold;padding:10px 16px;border-radius:12px;font-size:16px;cursor:pointer}
pre{white-space:pre-wrap;background:#222;color:#7f7;padding:12px;border-radius:10px}</style>
<div class=card><h1>🎄🧦 OG2BIT Scout</h1>
<p>Personal agent on a Fly Sprite. Free-only opportunity radar: hackathons, bounties, alpha.
Paid gates get coal. Digests filed to GitHub through a Sprites connector — token never touches the Sprite.</p>
<button onclick="run()">▶ Run scout</button> <button onclick="file()">📬 File GitHub digest</button>
<div id=out></div><h3>X draft (approval before posting)</h3><pre id=draft></pre></div>
<script>
async function run(){let r=await(await fetch('/api/scout')).json();
 out.innerHTML=r.ranked.map(x=>`<p><span class=${x.verdict=='GO'?'go':'pass'}>${x.verdict}</span>
 <b>${x.name}</b> score ${x.score} · $${x.reward_usd} · fee $${x.fee_usd} · ${x.days_left}d left</p>`).join('');
 draft.textContent=r.x_draft}
async function file(){let r=await(await fetch('/api/digest',{method:'POST'})).json();
 out.innerHTML='<pre>'+JSON.stringify(r,null,2)+'</pre>'}
run()</script>"""

class H(BaseHTTPRequestHandler):
    def send_json(self,obj,code=200):
        b=json.dumps(obj).encode(); self.send_response(code)
        self.send_header("Content-Type","application/json"); self.send_header("Content-Length",str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_GET(self):
        if self.path=="/":
            b=PAGE.encode(); self.send_response(200); self.send_header("Content-Type","text/html"); self.send_header("Content-Length",str(len(b))); self.end_headers(); self.wfile.write(b)
        elif self.path=="/api/scout":
            r=rank(SEED); self.send_json({"ranked":r,"x_draft":x_draft(r[0] if r else None),
                "connector_configured":bool(GATEWAY),"repo":REPO})
        elif self.path=="/health": self.send_json({"ok":True,"connector_configured":bool(GATEWAY)})
        else: self.send_json({"error":"not found"},404)
    def do_POST(self):
        n=int(self.headers.get("Content-Length") or 0); raw=self.rfile.read(n) if n else b""
        if self.path=="/api/scout":
            try: items=json.loads(raw or b"[]")
            except Exception: return self.send_json({"error":"invalid JSON list"},400)
            r=rank(items if isinstance(items,list) else []); self.send_json({"ranked":r,"x_draft":x_draft(r[0] if r else None)})
        elif self.path=="/api/digest": self.send_json(github_digest(rank(SEED)))
        else: self.send_json({"error":"not found"},404)
    def log_message(self,*a): pass

if __name__=="__main__":
    print(f"OG2BIT Scout on :{PORT} connector={'yes' if GATEWAY else 'local-demo'}")
    ThreadingHTTPServer(("0.0.0.0",PORT),H).serve_forever()
