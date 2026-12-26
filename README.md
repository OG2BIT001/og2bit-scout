# 🎄 OG2BIT Scout — Fly.io Hack-mas entry

Personal agent that lives on a Fly.io Sprite and hunts **free** opportunities
(hackathons, bounties, creator challenges) for its owner. Paid gates get coal:
anything with a fee is auto-PASS, no matter the prize. It ranks what's left by
reward, deadline urgency and crowd size, drafts the X post (owner approves
before anything posts), and files a daily digest as a GitHub issue through a
**Sprites GitHub connector** — the GitHub token never enters the Sprite.

Built during Hack-mas (Dec 26 2026 – Jan 1 2027). Gloriously tacky sweater UI included.

## Run
```bash
python3 app.py            # http://localhost:8080
python3 tests/test_app.py
```

## On a Sprite (connector wiring)
1. Fly dashboard → org → **Connectors** → Add connection → **GitHub** (OAuth).
2. Grant access to the Sprite (name prefix `og2bit-scout` or label), endpoint allow `/repos/*`.
3. Inside Sprite: `sprite-env connectors find github` → copy `gateway_base_url`.
4. `GITHUB_GATEWAY_BASE_URL=<gateway_base_url> GITHUB_REPO=OG2BIT001/og2bit-scout PORT=8080 python3 app.py`
5. Register web service: `sprite-env service register http 8080` (per Sprites 2 docs; verify name/port flags in dashboard).
Without the gateway env the app runs in honest local-demo mode and says so.

## Live
- Demo: https://og2bit-scout-cal67.sprites.app
- Code: https://github.com/OG2BIT001/og2bit-scout
- Digest proof: https://github.com/OG2BIT001/og2bit-scout/issues/1 (filed via Sprites GitHub connector gateway, 2026-12-26)
