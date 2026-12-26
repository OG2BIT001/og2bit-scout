#!/usr/bin/env python3
"""OG2BIT Scout v2 — personal free-opportunity agent for Fly.io Hack-mas.
Live sources (free, no key): Devpost hackathons API, Immunefi bounty page.
Honest fallback: seed board labelled as such. HackenProof/CryptoRank block
datacentre fetches (403) — reported in source status, never faked.
Digests filed via Sprites GitHub connector gateway; token never enters Sprite.
Stdlib only. Env: PORT, GITHUB_GATEWAY_BASE_URL, GITHUB_REPO, DIGEST_HOUR_UTC.
"""
import json, os, re, threading, time, urllib.request, urllib.error
from datetime import datetime, timezone, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = int(os.environ.get("PORT", "8080"))
GATEWAY = os.environ.get("GITHUB_GATEWAY_BASE_URL", "").rstrip("/")
REPO = os.environ.get("GITHUB_REPO", "OG2BIT001/og2bit-scout")
DIGEST_HOUR = int(os.environ.get("DIGEST_HOUR_UTC", "8"))
UA = {"User-Agent": "OG2BIT-Scout/2.0 (+https://github.com/OG2BIT001/og2bit-scout)"}
CACHE_TTL = 900

SEED = [
 {"name":"Fly.io Hack-mas","kind":"hackathon","reward_usd":2500,"fee_usd":0,"deadline":"2027-01-01T23:59:00-08:00","crowd":"medium","url":"https://fly.io/hackmas","source":"seed"},
 {"name":"TokenPocket Creator Challenge","kind":"content","reward_usd":1000,"fee_usd":0,"deadline":"2027-01-04T23:59:00+08:00","crowd":"medium","url":"","source":"seed"},
 {"name":"Paid-gate bounty (example)","kind":"bounty","reward_usd":5000,"fee_usd":250,"deadline":"2027-01-20T00:00:00Z","crowd":"low","url":"","source":"seed"},
]

def parse_dt(s):
    try: return datetime.fromisoformat(str(s).replace("Z","+00:00"))
    except Exception: return None

def money(s):
    m = re.search(r"data-currency-value>([0-9,]+)<", s or "") or re.search(r"\$ ?([0-9,]+)", s or "")
    return float(m.group(1).replace(",","")) if m else 0.0

def fetch(url, timeout=15):
    req = urllib.request.Request(url, headers={**UA,"Accept-Encoding":"identity"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.read().decode("utf-8", "replace")
    except Exception as e:
        part = getattr(e, "partial", None)
        if part: return part.decode("utf-8", "replace")
        raise

def src_devpost():
    items=[]
    for page in (1,2):
        d=json.loads(fetch(f"https://devpost.com/api/hackathons?status[]=open&order_by=deadline&page={page}"))
        for h in d.get("hackathons",[]):
            dates=h.get("submission_period_dates","")
            dl=None
            m=re.search(r"([A-Z][a-z]{2}) \d{1,2} - (?:([A-Z][a-z]{2}) )?(\d{1,2}), (\d{4})",dates)
            if m:
                mon=m.group(2) or m.group(1)
                try: dl=datetime.strptime(f"{mon} {m.group(3)}, {m.group(4)}","%b %d, %Y")
                except Exception: dl=None
            if dl and dl.replace(tzinfo=timezone.utc) < datetime.now(timezone.utc)-timedelta(days=180):
                dl=dl.replace(year=dl.year+1)
            reg=h.get("registrations_count") or 0
            items.append({"name":h["title"][:80],"kind":"hackathon","reward_usd":money(h.get("prize_amount")),
                "fee_usd":0,"deadline":dl.replace(tzinfo=timezone.utc).isoformat() if dl else "",
                "crowd":"low" if reg<300 else "medium" if reg<1500 else "high",
                "url":h.get("url",""),"source":"devpost-live","entrants":reg})
    return items

def src_immunefi():
    h=""
    for _ in range(3):
        h=fetch("https://immunefi.com/bug-bounty/",timeout=25).replace('\\"','"')
        if "maxBounty" in h: break
    if "maxBounty" not in h: raise RuntimeError("immunefi page truncated, no bounty data")
    items=[]; seen=set()
    for m in re.finditer(r'"slug":"([a-z0-9\-]+)","url":"(/bug-bounty/[^"]+)".*?"pausedAt":(null|"[^"]+").*?"kyc":(true|false),"maxBounty":([0-9]+).*?"project":"([^"]+)"', h):
        slug,url,paused,kyc,maxb,proj=m.groups()
        if slug in seen or paused!="null": continue
        seen.add(slug)
        items.append({"name":f"{proj} (Immunefi)","kind":"bounty","reward_usd":float(maxb),
            "fee_usd":0,"deadline":"","crowd":"high","url":"https://immunefi.com"+url,
            "source":"immunefi-live","note":"credits may apply on submit; KYC" if kyc=="true" else "credits may apply on submit"})
    return items[:60]

def src_blocked(name,url,marker):
    def f():
        h=fetch(url,timeout=10)
        if marker not in h.lower(): raise RuntimeError("blocked/challenge page, no programme data")
        return []
    f.__name__=name; return f

SOURCES=[("devpost",src_devpost),("immunefi",src_immunefi),
         ("hackenproof",src_blocked("hackenproof","https://hackenproof.com/programs","max bounty")),
         ("cryptorank",src_blocked("cryptorank","https://cryptorank.io/drophunting","drop hunting"))]

_cache={"at":0,"items":[],"status":{}}
_lock=threading.Lock()
def board(force=False):
    with _lock:
        if not force and time.time()-_cache["at"]<CACHE_TTL and _cache["items"]:
            return _cache["items"],_cache["status"],_cache["at"]
        items=list(SEED); status={}
        for name,fn in SOURCES:
            try:
                got=fn(); items+=got; status[name]={"ok":True,"count":len(got)}
            except Exception as e:
                status[name]={"ok":False,"error":str(e)[:120]}
        _cache.update(at=time.time(),items=items,status=status)
        return items,status,_cache["at"]

def rank(items, now=None):
    now=now or datetime.now(timezone.utc); out=[]
    for it in items:
        fee=float(it.get("fee_usd") or 0); reward=float(it.get("reward_usd") or 0)
        dl=parse_dt(it.get("deadline","")); days=(dl-now).total_seconds()/86400 if dl else 999
        verdict="PASS — not free" if fee>0 else ("EXPIRED" if days<0 else "GO")
        score=0
        if verdict=="GO":
            urgency=max(0,30-days) if days<900 else 2
            score=min(reward,10000)/100+urgency+{"low":20,"medium":10,"high":0}.get(it.get("crowd"),5)
        out.append({**it,"fee_usd":fee,"reward_usd":reward,
            "days_left":round(days,1) if days<900 else None,"verdict":verdict,"score":round(score,1),
            "alert":bool(verdict=="GO" and days<2)})
    return sorted(out,key=lambda x:-x["score"])

def x_draft(top):
    if not top or top["verdict"]!="GO": return "No free GO opportunity today. Scout keeps watching. 🎄"
    dl=f"{top['days_left']} days left" if top["days_left"] is not None else "open now"
    return (f"🎄 Scout found a free one: {top['name']} — ${top['reward_usd']:,.0f} top prize, "
            f"$0 entry, {dl}. Free-only, always. {top['url']}")[:280]

def digest_body(ranked,status,fetched):
    lines=[f"Fetched {datetime.fromtimestamp(fetched,timezone.utc):%Y-%m-%d %H:%M UTC} · sources: "+
           ", ".join(f"{k} {'✅'+str(v.get('count','')) if v['ok'] else '⛔ blocked'}" for k,v in status.items()),""]
    for r in ranked[:15]:
        dl=f"{r['days_left']}d left" if r["days_left"] is not None else "rolling"
        lines.append(f"- {'🚨 ' if r['alert'] else ''}**{r['verdict']}** {r['name']} score {r['score']} "
                     f"(${r['reward_usd']:,.0f}, fee ${r['fee_usd']:,.0f}, {dl}) [{r.get('source','')}] {r['url']}")
    lines += ["",f"X draft: {x_draft(ranked[0] if ranked else None)}"]
    return "\n".join(lines)

def github_digest(ranked,status=None,fetched=None):
    if not GATEWAY:
        return {"mode":"local-demo","filed":False,"note":"GITHUB_GATEWAY_BASE_URL not set"}
    body={"title":f"🎄 OG2BIT Scout digest {datetime.now(timezone.utc):%Y-%m-%d}",
          "body":digest_body(ranked,status or {},fetched or time.time())}
    req=urllib.request.Request(f"{GATEWAY}/repos/{REPO}/issues",data=json.dumps(body).encode(),
        method="POST",headers={"Content-Type":"application/json","Accept":"application/vnd.github+json"})
    try:
        with urllib.request.urlopen(req,timeout=20) as r:
            d=json.load(r); return {"mode":"connector","filed":True,"issue_url":d.get("html_url")}
    except urllib.error.HTTPError as e:
        return {"mode":"connector","filed":False,"error":f"gateway HTTP {e.code}"}
    except Exception as e:
        return {"mode":"connector","filed":False,"error":str(e)[:200]}

_last_digest=""
def agent_loop():
    global _last_digest
    while True:
        try:
            now=datetime.now(timezone.utc)
            if now.hour==DIGEST_HOUR and _last_digest!=now.date().isoformat():
                items,status,fetched=board(force=True)
                res=github_digest(rank(items),status,fetched)
                print("daily digest",res,flush=True)
                if res.get("filed"): _last_digest=now.date().isoformat()
        except Exception as e: print("agent loop error",e,flush=True)
        time.sleep(300)

PAGE="""<!doctype html><html lang=en><head><meta charset=utf-8>
<meta name=viewport content="width=device-width,initial-scale=1"><title>OG2BIT Scout 🎄</title>
<style>*{box-sizing:border-box}body{font-family:Comic Sans MS,system-ui,sans-serif;background:repeating-linear-gradient(45deg,#7a0c0c 0 40px,#0c5a2a 40px 80px);color:#fff;margin:0;padding:16px}
.card{background:#fff8dc;color:#222;border:6px dashed #c00;border-radius:18px;padding:18px;max-width:860px;margin:auto;box-shadow:0 0 0 6px #0c5a2a}
h1{margin:0;font-size:clamp(24px,6vw,40px)}button{background:#c00;color:#fff;border:3px solid gold;padding:10px 16px;border-radius:12px;font-size:16px;cursor:pointer;margin:4px 4px 4px 0}
.row{border-bottom:2px dotted #c00;padding:10px 0}.go{color:#0c7a2a;font-weight:800}.pass{color:#c00;font-weight:800}.exp{color:#888;font-weight:800}
.bar{background:#e5d9a0;border-radius:8px;height:12px;overflow:hidden}.fill{background:repeating-linear-gradient(90deg,#0c7a2a 0 12px,#c00 12px 24px);height:100%}
.badge{background:#222;color:#7f7;border-radius:8px;padding:1px 7px;font-size:12px}.alert{color:#c00;font-weight:800}
pre{white-space:pre-wrap;background:#222;color:#7f7;padding:12px;border-radius:10px;overflow:auto}
a{color:#0c5a2a;word-break:break-all}.meta{font-size:14px;color:#444}</style></head>
<body><div class=card><h1>🎄🧦 OG2BIT Scout</h1>
<p>Personal agent on a Fly Sprite hunting <b>FREE</b> hackathons &amp; bounties live from Devpost + Immunefi.
Paid gates get coal 🪨. Daily digest auto-filed to GitHub via a Sprites connector — token never touches the Sprite.</p>
<p class=meta id=meta>Loading live board…</p>
<button onclick="run()">▶ Run scout</button><button onclick="file()">📬 File GitHub digest</button>
<div id=out></div><h3>X draft (approval before posting)</h3><pre id=draft></pre></div>
<script>
const esc=s=>String(s??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
async function run(){out.innerHTML='Scouting live sources…';
 let r=await(await fetch('/api/scout')).json();
 meta.textContent='Fetched '+r.fetched_at+' · '+Object.entries(r.sources).map(([k,v])=>k+(v.ok?' ✅'+(v.count??''):' ⛔')).join(' · ');
 out.innerHTML=r.ranked.slice(0,25).map(x=>`<div class=row>
 <span class=${x.verdict=='GO'?'go':x.verdict=='EXPIRED'?'exp':'pass'}>${x.verdict=='GO'?'🎁 GO':x.verdict=='EXPIRED'?'EXPIRED':'🪨 PASS coal'}</span>
 ${x.alert?'<span class=alert>🚨 &lt;48h!</span>':''} <b>${esc(x.name)}</b> <span class=badge>${esc(x.source)}</span><br>
 $${x.reward_usd.toLocaleString()} · fee $${x.fee_usd} · ${x.days_left==null?'rolling deadline':x.days_left+'d left'} · score ${x.score}
 <div class=bar><div class=fill style="width:${Math.min(100,x.score)}%"></div></div>
 ${x.url?`<a href="${esc(x.url)}">${esc(x.url)}</a>`:''}</div>`).join('');
 draft.textContent=r.x_draft}
async function file(){out.innerHTML='Filing digest via connector…';
 let r=await(await fetch('/api/digest',{method:'POST'})).json();
 out.innerHTML='<pre>'+esc(JSON.stringify(r,null,2))+'</pre>'}
run()</script></body></html>"""

class H(BaseHTTPRequestHandler):
    def send_json(self,obj,code=200):
        b=json.dumps(obj).encode(); self.send_response(code)
        self.send_header("Content-Type","application/json"); self.send_header("Content-Length",str(len(b))); self.end_headers(); self.wfile.write(b)
    def scout_payload(self,items=None):
        if items is None:
            items,status,fetched=board()
        else: status,fetched={},time.time()
        r=rank(items)
        return {"ranked":r,"x_draft":x_draft(r[0] if r else None),"sources":status,
                "fetched_at":datetime.fromtimestamp(fetched,timezone.utc).isoformat(),
                "connector_configured":bool(GATEWAY),"repo":REPO,
                "alerts":[x["name"] for x in r if x["alert"]]}
    def do_GET(self):
        if self.path=="/":
            b=PAGE.encode(); self.send_response(200); self.send_header("Content-Type","text/html"); self.send_header("Content-Length",str(len(b))); self.end_headers(); self.wfile.write(b)
        elif self.path=="/api/scout": self.send_json(self.scout_payload())
        elif self.path=="/health":
            _,status,fetched=board()
            self.send_json({"ok":True,"connector_configured":bool(GATEWAY),"sources":status,
                            "fetched_at":datetime.fromtimestamp(fetched,timezone.utc).isoformat()})
        else: self.send_json({"error":"not found"},404)
    def do_POST(self):
        n=int(self.headers.get("Content-Length") or 0); raw=self.rfile.read(n) if n else b""
        if self.path=="/api/scout":
            try: items=json.loads(raw or b"[]")
            except Exception: return self.send_json({"error":"invalid JSON list"},400)
            self.send_json(self.scout_payload(items if isinstance(items,list) else []))
        elif self.path=="/api/digest":
            items,status,fetched=board(force=True)
            self.send_json(github_digest(rank(items),status,fetched))
        else: self.send_json({"error":"not found"},404)
    def log_message(self,*a): pass

if __name__=="__main__":
    threading.Thread(target=agent_loop,daemon=True).start()
    print(f"OG2BIT Scout v2 on :{PORT} connector={'yes' if GATEWAY else 'local-demo'} digest {DIGEST_HOUR}:00 UTC",flush=True)
    ThreadingHTTPServer(("0.0.0.0",PORT),H).serve_forever()
