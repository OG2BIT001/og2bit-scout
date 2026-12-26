import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from datetime import datetime, timezone
from app import rank, x_draft, github_digest, money, parse_dt, digest_body

NOW = datetime(2026,12,26,tzinfo=timezone.utc)
items=[
 {"name":"Free big","reward_usd":2500,"fee_usd":0,"deadline":"2027-01-01T00:00:00Z","crowd":"low","url":"https://fly.io/hackmas","source":"seed"},
 {"name":"Paid gate","reward_usd":99999,"fee_usd":1,"deadline":"2027-01-01T00:00:00Z","crowd":"low","url":"","source":"seed"},
 {"name":"Expired","reward_usd":100,"fee_usd":0,"deadline":"2026-12-01T00:00:00Z","crowd":"low","url":"","source":"seed"},
 {"name":"Urgent","reward_usd":500,"fee_usd":0,"deadline":"2026-12-27T00:00:00Z","crowd":"low","url":"","source":"devpost-live"},
 {"name":"Rolling bounty","reward_usd":1000000,"fee_usd":0,"deadline":"","crowd":"high","url":"","source":"immunefi-live"},
]
r=rank(items,NOW); by={x["name"]:x for x in r}
assert by["Free big"]["verdict"]=="GO" and by["Paid gate"]["verdict"]=="PASS — not free"
assert by["Expired"]["verdict"]=="EXPIRED" and by["Urgent"]["alert"] is True
assert by["Rolling bounty"]["days_left"] is None and by["Paid gate"]["score"]==0
assert money('$<span data-currency-value>25,563</span>')==25563
assert money('$1,050')==1050 and money('')==0
assert parse_dt("2027-01-01T23:59:00-08:00") is not None and parse_dt("junk") is None
assert len(x_draft(r[0]))<=280
d=github_digest(r,{"devpost":{"ok":True,"count":3}},0)
assert d["filed"] is False and d["mode"]=="local-demo", d
assert "devpost" in digest_body(r,{"devpost":{"ok":True,"count":3}},0)
print("ALL TESTS PASS")
