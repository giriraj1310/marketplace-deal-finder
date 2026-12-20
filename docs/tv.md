# TV Deal Finder

Choose your TVs, cities and budget once. A browser-capable agent searches listings and checks model numbers. The Python tools generate the search plan and rank screened offers offline. They do not scrape websites, sign in or schedule searches.

## Set up your watchlist

Use Python 3.9+ with no extra packages. Run these commands from the repository root.

```sh
python3 skills/tv-deal-finder/scripts/finder.py init
```

Edit the new **profile.json** in a text editor. The [sample](../skills/tv-deal-finder/profile.example.json) uses Canadian cities. Replace them with your own. Running init again will leave your edits intact.

| Field | What to enter |
| --- | --- |
| home | Your primary city and region. A street address is unnecessary. |
| radius_km | Whole kilometres around each search centre |
| other_cities | Optional list of secondary cities. Use [] for local only. |
| currency | Three-letter code such as CAD, USD or GBP. No automatic conversion. |
| cap | Maximum asking price in whole currency units |
| targets | One or more objects with model and inches. Include the brand and series. Repeat a model for another size. |

```sh
python3 skills/tv-deal-finder/scripts/finder.py plan
```

Expect one search per unique city and TV pair. For another watchlist, append `--profile bedroom.local.json` to each command. Keep private data out of tracked examples.

## Search with an agent

Copy [the entire skill folder](../skills/tv-deal-finder) into ~/.agents/skills/ for Codex or your host's skill directory. Open the project in a new chat with browser and script access. Try this prompt.

> Use $tv-deal-finder with my profile.json. Search every planned city and TV. Verify the model, size, price and pickup distance. Ask me for missing trip costs. Show links, coverage gaps and maximum offers.

Sign in personally when prompted. For recurring use, configure a separate host schedule with browser access and prior results. Request only new or improved matches.

## Test scoring offline

With the unchanged sample profile, try this fictional offer from the repository root. For a custom profile copy model, inches, city and currency from your plan. City is the search centre. Enter price, comparable new retail and incremental transport costs in the same currency.

```sh
python3 skills/tv-deal-finder/scripts/finder.py rank --profile skills/tv-deal-finder/profile.example.json <<'JSON'
[{"label":"Sample OLED","model":"LG C6H","inches":77,"city":"Edmonton, AB","currency":"CAD","price":1650,"retail":3000,"travel":150,"exact":true,"eligible":true,"verified":true}]
JSON
```

This saves $1,200 after travel, exactly 40%, earning 9/10. The profile supplies the cap and local or secondary classification. Set exact only for a confirmed model and size, eligible only for acceptable condition, and verified only after the [inspection checks](../skills/tv-deal-finder/SKILL.md).

Discounts of 15%, 25%, 30%, 40% and 50% earn 6 through 10 points respectively. Smaller discounts earn 5. Incomplete verification costs one point. Alerts require 8 locally or 9 elsewhere. The original scripts/score.py inside the skill still accepts rows with explicit cap and away fields.

## Contributing

Create a feature branch, add a regression test and run the suite before opening a pull request.

```sh
git switch -c feature/my-change
python3 -m unittest discover -s tests -v
git status --short
```

CI runs the suite on pushes and pull requests. Review staged changes before committing. Keep real listings, sessions, secrets and personal settings private. Git ignores profile.json, *.local.json, offers.json and results/ by default. Ignoring a file does not remove it from existing history.
