"""Offline assistant for shopping profiles, risk checks and local price history."""
import argparse
import json
import sqlite3
import sys
from decimal import Decimal
from pathlib import Path
from urllib.parse import urlsplit

from score import score


def text(value):
    if not isinstance(value, str) or not value.strip() or not value.isprintable():
        raise ValueError("Expected single-line text")
    return value.strip()


def number(value):
    if type(value) is not int or value <= 0:
        raise ValueError("Use a positive whole number")
    return value


def ask(prompt, convert=text):
    while True:
        try:
            return convert(input(prompt).strip())
        except ValueError as error:
            print(error, file=sys.stderr)


def currency(value):
    code = text(value).upper()
    if len(code) != 3 or not code.isascii() or not code.isalpha():
        raise ValueError("Enter a three-letter currency code")
    return code


def wizard():
    home = ask("Home city and region: ")
    radius = ask("Radius in km: ", lambda x: number(int(x)))
    extra = input("Other cities separated by semicolons (optional): ")
    code = ask("Currency (e.g. CAD): ", currency)
    cap = ask("Maximum asking price in whole units: ", lambda x: number(int(x)))
    targets = []
    while True:
        category = ask("Category (TV, laptop, camera, furniture or other): ")
        model = ask("Product name including exact size or configuration: ")
        targets.append(dict(category=category, model=model))
        if input("Add another product? [y/N] ").lower().strip() not in ("y", "yes"):
            break
    return dict(home=home, radius_km=radius, currency=code, cap=cap,
                other_cities=[v.strip() for v in extra.split(";") if v.strip()], targets=targets)


def plan(p):
    cities = p.get("other_cities", [])
    targets = p["targets"]
    if not isinstance(cities, list) or not isinstance(targets, list) or not targets:
        raise ValueError("Expected city list and nonempty targets list")
    seen = set()
    for i, city in enumerate([p["home"]] + cities):
        for target in targets:
            category = text(target.get("category", "TV" if "inches" in target else ""))
            model = text(target["model"])
            if "inches" in target:
                model += f' {number(target["inches"])} inch'
            key = tuple(x.casefold() for x in (text(city), category, model))
            if key in seen:
                continue
            seen.add(key)
            yield dict(city=text(city), category=category, model=model, away=i > 0,
                       radius_km=number(p["radius_km"]), currency=currency(p["currency"]),
                       cap=number(p["cap"]))


BLOCK = {"advance_payment", "off_platform_payment", "conflicting_identity", "refuses_inspection"}
REVIEW = {"missing_proof", "stock_photos_only", "pressure", "unclear_condition", "seller_unverified"}


def screen(jobs, row):
    job = next((j for j in jobs if all(row[k] == j[k] for k in
                ("city", "category", "model", "currency"))), None)
    if not job:
        raise ValueError("Offer must match a plan entry")
    url = urlsplit(text(row["url"]))
    if url.scheme != "https" or not url.hostname or url.username is not None or not url.path.strip("/"):
        raise ValueError("Use a public HTTPS listing URL without credentials")
    signals = row["signals"]
    if not isinstance(signals, list) or not set(signals) <= BLOCK | REVIEW:
        raise ValueError("Unknown or invalid risk signals")
    if type(row["verified"]) is not bool:
        raise ValueError("verified must be boolean")
    facts = dict(row, **job)
    facts["verified"] = row["verified"] and not signals
    facts["label"] = text(row["label"])
    if facts["exact"] is False or facts["eligible"] is False:
        # A mismatched configuration has no meaningful comparable price.
        result = dict(label=facts["label"], alert=False, status="excluded", score=0)
        if not Decimal(str(row["price"])).is_finite() or Decimal(str(row["price"])) <= 0:
            raise ValueError("Invalid price")
    else:
        result = score(facts)
    reasons = sorted(set(signals))
    if set(signals) & BLOCK:
        result.update(alert=False, status="blocked", score=0)
        result.pop("max_offer", None)
    elif signals and result.get("status") != "excluded":
        result.update(alert=False, status="review")
    elif not row["verified"] and result.get("status") != "excluded":
        result.update(alert=False, status="incomplete")
    result.update(job, signals=reasons, url=row["url"], price=str(row["price"]))
    # Stable public listing ID, independent of tracking parameters or repost URL.
    identity = json.dumps([text(row["source"]).casefold(), text(row["listing_id"]),
                           job["currency"], job["category"].casefold(), job["model"].casefold()])
    return identity, result


def process(db, jobs, rows):
    if not isinstance(rows, list):
        raise ValueError("Expected an array of offers")
    unique = {}
    for row in rows:
        key, result = screen(jobs, row)
        previous = unique.get(key)
        if previous:
            if any(previous.get(k) != result.get(k) for k in
                   ("price", "signals", "status", "score", "savings")):
                raise ValueError("Conflicting duplicate. Verify one current offer per listing.")
            if not previous["away"]:
                continue
        unique[key] = result
    with db:
        db.execute("""CREATE TABLE IF NOT EXISTS history
                   (id TEXT, at_utc TEXT DEFAULT CURRENT_TIMESTAMP, price TEXT, qualified INTEGER)""")
        db.execute("CREATE INDEX IF NOT EXISTS history_id ON history(id)")
        for key, result in unique.items():
            last = db.execute("SELECT price, qualified FROM history WHERE id=? ORDER BY rowid DESC LIMIT 1",
                              (key,)).fetchone()
            price = result["price"]
            eligible = result["alert"]
            result["qualifies"] = eligible
            result["previous_price"] = last[0] if last else None
            result["alert"] = bool(eligible and
                                   (not last or not last[1] or Decimal(price) < Decimal(last[0])))
            if not last or Decimal(price) != Decimal(last[0]) or eligible != last[1]:
                db.execute("INSERT INTO history(id,price,qualified) VALUES (?,?,?)",
                           (key, price, eligible))
    return sorted(unique.values(), key=lambda r: (r["alert"], r["qualifies"], r["score"]), reverse=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["setup", "plan", "rank", "history"])
    parser.add_argument("--profile", type=Path, default=Path("profile.json"))
    parser.add_argument("--db", type=Path)
    args = parser.parse_args()
    path = args.profile
    db_path = args.db or path.with_suffix(".sqlite3")
    try:
        if args.action == "setup":
            if path.exists():
                parser.error("Profile exists. Edit it or choose a new --profile.")
            data = wizard()
            with path.open("x", encoding="utf-8") as out:
                json.dump(data, out, indent=2, ensure_ascii=False)
            print("Saved", path)
            return
        if args.action == "history":
            if not db_path.exists():
                print("[]")
                return
            db = sqlite3.connect(db_path)
            db.row_factory = sqlite3.Row
            exists = db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='history'").fetchone()
            result = [dict(row) for row in db.execute("SELECT * FROM history ORDER BY rowid DESC")] if exists else []
        else:
            jobs = list(plan(json.loads(path.read_text(encoding="utf-8"))))
            if args.action == "plan":
                result = jobs
            else:
                rows = json.load(sys.stdin, parse_float=Decimal)
                db = sqlite3.connect(db_path)
                result = process(db, jobs, rows)
        print(json.dumps(result, indent=2, ensure_ascii=False))
    except (OSError, EOFError, ValueError, KeyError, TypeError, AttributeError,
            ArithmeticError, sqlite3.Error) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
