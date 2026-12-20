![Marketplace Deal Finder](assets/banner.svg)

[Download v1.0.0](https://github.com/giriraj1310/marketplace-deal-finder/archive/refs/tags/v1.0.0.zip) · [MIT license](LICENSE) · [Release notes](https://github.com/giriraj1310/marketplace-deal-finder/releases/tag/v1.0.0)

Compare local offers with current retail prices for TVs, laptops, cameras, furniture or your own category. Track price changes privately. A browser-capable agent does the research. Python handles preferences, scoring and history.

## Install in Codex

Use a Codex environment with Python 3.9+ and file access. Paste this request into Codex.

> Use $skill-installer to install https://github.com/giriraj1310/marketplace-deal-finder/tree/main/skills/marketplace-deal-finder

Or [download the repository ZIP](https://github.com/giriraj1310/marketplace-deal-finder/archive/refs/heads/main.zip), extract it and copy the **entire** skills/marketplace-deal-finder folder into ~/.agents/skills/ on macOS/Linux or %USERPROFILE%/.agents/skills/ on Windows. The final path should end in marketplace-deal-finder/SKILL.md. Keep scripts and JSON examples beside it. No pip dependencies.

Open a new Codex conversation in a writable project. If the skill is missing, restart Codex. Try this prompt.

> Use $marketplace-deal-finder to set up my watchlist. Ask where I live, how far I would travel, what I want and my budget. Show me the plan, then search each model and city. Flag anything you cannot verify.

To update, replace only the installed skill folder with the latest copy. Keep your profile and database in your working project. To uninstall, remove that skill folder. Delete your private files separately if desired.

## See the workflow

![Example camera offer, repeat suppression and price drop](assets/demo.gif)

The animation summarizes actual scorer output using the fictional camera fixture. The final frame lowers the asking price from CAD 550 to CAD 450.

## Try the offline demo

From the extracted repository root on macOS or Linux, run the following. On Windows use python and the corresponding script path.

```sh
skill=skills/marketplace-deal-finder
python3 "$skill/scripts/deals.py" plan --profile "$skill/profile.example.json"
python3 "$skill/scripts/deals.py" rank --profile "$skill/profile.example.json" --db demo.sqlite3 < "$skill/offers.example.json"
```

A fictional camera costs 550 plus 50 travel against 1,000 retail. Expect 40% savings and 9/10. Repeat the rank command. The offer still qualifies but the repeat alert is suppressed.

## Personal watchlist

Use a separate working folder for private files. With a manual user installation, run

```sh
tool="$HOME/.agents/skills/marketplace-deal-finder/scripts/deals.py"
python3 "$tool" setup
python3 "$tool" plan
python3 "$tool" rank < offers.json
python3 "$tool" history
```

Setup prompts for city, radius, extra cities, currency, cap and any number of products. Edit profile.json to change preferences. For separate watchlists append --profile bedroom.local.json to each command. Existing TV profiles work unchanged.

Rank needs screened observations like [this example](skills/marketplace-deal-finder/offers.example.json). Use the [inspection and signal guide](skills/marketplace-deal-finder/SKILL.md). The scripts do not fetch listings themselves, authenticate users, evaluate seller identity or send notifications. Some hosts lack signed-in browser access or persistent storage. Schedule recurring searches separately.

## How alerts work

Savings equal retail minus asking price and transport. Discounts of 15%, 25%, 30%, 40% and 50% earn 6 to 10 points respectively. Smaller discounts earn 5. Local offers need 8 and secondary cities need 9. The cap applies to asking price. Incomplete verification or a risk signal suppresses alerts.

History stores source, listing ID, currency, category, model, time, price and qualification changes in a local SQLite file. A new qualifying listing, a return to qualification or a qualifying drop from the previous observed price triggers an alert. Cross-site reposts with different IDs require human review. History records observations, not proof of notification delivery.

Keep profiles, session data and observations out of public repositories. This project's .gitignore only applies inside this checkout.

## Development milestones

| Version | Capability |
| --- | --- |
| 0.3 | Interactive watchlist setup |
| 0.4 | Price history and repeat suppression |
| 0.5 | Rule-based seller and payment warning checks |
| 1.0 | Standalone multi-category skill with legacy TV profile support |

These milestones ship together. The [original TV skill](docs/tv.md) remains available for its earlier scoring workflow. Install one skill to avoid overlapping triggers.

For contributions use a feature branch and run `python3 -m unittest discover -s tests -v`. Test changes in an isolated skill folder. Keep both standalone score.py copies aligned and use fictional fixtures only.
