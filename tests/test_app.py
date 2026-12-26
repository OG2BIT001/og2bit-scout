import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from datetime import datetime, timezone
from app import rank, x_draft, github_digest

NOW = datetime(2026,12,26,tzinfo=timezone.utc)
items=[
 {"name":"Free big","reward_usd":2500,"fee_usd":0,"deadline":"2027-01-01T00:00:00Z","crowd":"low","url":"https://fly.io/hackmas"},
 {"name":"Paid gate","reward_usd":99999,"fee_usd":1,"deadline":"2027-01-01T00:00:00Z","crowd":"low","url":""},
 {"name":"Expired","reward_usd":100,"fee_usd":0,"deadline":"2026-12-01T00:00:00Z","crowd":"low","url":""},
]
r=rank(items,NOW)
assert r[0]["name"]=="Free big" and r[0]["verdict"]=="GO", r
assert {x["name"]:x["verdict"] for x in r}["Paid gate"]=="PASS — not free"
assert {x["name"]:x["verdict"] for x in r}["Expired"]=="EXPIRED"
assert len(x_draft(r[0]))<=280
d=github_digest(r)  # no gateway env in test
assert d["filed"] is False and d["mode"]=="local-demo", d
print("ALL TESTS PASS")
