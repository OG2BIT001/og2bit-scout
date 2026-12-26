# 🎄 OG2BIT Scout — Fly.io Hack-mas entry

Personal agent that lives on a Fly.io Sprite and hunts **free** opportunities
(hackathons, bounties, creator challenges) for its owner. Paid gates get coal 🪨:
anything with a fee is auto-PASS, no matter the prize.

**Live:** https://og2bit-scout-cal67.sprites.app · **Code:** https://github.com/OG2BIT001/og2bit-scout
**Digest proof:** https://github.com/OG2BIT001/og2bit-scout/issues/1 (filed via Sprites GitHub connector)

## Architecture
```
Devpost API ─┐
Immunefi page ├─► Scout on Sprite (stdlib Python, port 8080)
HackenProof ─┤    free-only gate → rank (reward/urgency/crowd)
CryptoRank ──┘    <48h alerts · X draft · daily digest 08:00 UTC
                        │
                        ▼ Sprites GitHub connector gateway
                  GitHub issue digest (token never enters Sprite)
```
- Live sources free/no-key: Devpost hackathons API, Immunefi bounty page.
- HackenProof/CryptoRank block datacentre fetches — status shows ⛔ blocked, never faked.
- Seed board (owner's lanes) labelled `seed`; every board carries fetched-at + source badges.
- Cache 15 min, per-source error isolation, `/health` shows source status.
- Agent loop thread files daily digest via connector; manual button too.
- Tacky sweater UI: score bars, coal/PASS, countdowns, mobile fit.

## Run / test
```bash
python3 app.py            # http://localhost:8080
python3 tests/test_app.py # parser/ranker/gate/alert/digest tests
```
Env: `PORT`, `GITHUB_GATEWAY_BASE_URL` (from `sprite-env connectors find github`),
`GITHUB_REPO`, `DIGEST_HOUR_UTC`. Without gateway: honest local-demo mode.

## Demo
`demo/demo.mp4` (70s walkthrough) + `demo/slide*.png` screenshots.
Built during Hack-mas, Dec 26 2026 – Jan 1 2027.
