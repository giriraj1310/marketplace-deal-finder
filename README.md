# TV Deal Finder

A portable agent skill for comparing local TV listings with current new prices. The agent searches and verifies listings. A dependency-free Python 3.9+ script scores the evidence offline. No embedded accounts, background service or scraper.

## Install and try

Copy the entire skills/tv-deal-finder folder into ~/.agents/skills/ for Codex or your host's skill directory. Start a new chat with web and browser access and try this Canadian example.

> Use $tv-deal-finder to search within 100 km of Ottawa, then Montreal and Toronto. Cap asking prices at CAD 2,500. Check 85-inch Hisense U68SF and 77-inch LG B6E, C6H, G6, C5 and G5. Show coverage and links. Ask for travel costs if needed.

Check regional suffixes such as OLED77C6HUP and OLED77G6WUA. Never accept a different year or size as an exact match. Keep private session data out of the project.

## Reproduce the scoring

From the repository root run

```sh
python3 -m unittest discover -s tests
python3 skills/tv-deal-finder/scripts/score.py <<'JSON'
[{"label":"Sample OLED","price":1650,"retail":3000,"travel":150,"cap":2500,"away":true,"exact":true,"eligible":true,"verified":true}]
JSON
```

This fictional example saves $1,200 after travel, exactly 40%, earning 9/10. Discounts of 15%, 25%, 30%, 40% and 50% earn 6 through 10 points respectively. Lower discounts earn 5. Incomplete checks cost one point. The alert minimum is 8 locally or 9 away. The cap applies to asking price. Maximum offer includes the discount required after trip costs. See SKILL.md for evidence requirements.

## Recurring use

Set a separate schedule in a host that supports scheduled searches. Example times are 09:00, 13:00, 18:00 and 21:00 America/Toronto daily. Supply your search prompt and request only new or improved alerts. Verify the host can access the browser and previous results. Sign in personally if needed. If access fails, use available sources and mark coverage incomplete.
