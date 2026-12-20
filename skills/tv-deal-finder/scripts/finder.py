"""Create a private shopping profile, plan searches and rank screened offers."""
import argparse
import json
import sys
from decimal import Decimal
from pathlib import Path

from score import score


def name(value):
    if not isinstance(value, str) or not value.strip() or not value.isprintable():
        raise ValueError("Expected non-empty, single-line text")
    return value.strip()


def positive(value, field):
    if type(value) is not int or value <= 0:
        raise ValueError(f"{field} must be a positive whole number")
    return value


def plan(profile):
    if not isinstance(profile, dict):
        raise ValueError("Expected a profile object")
    home = name(profile["home"])
    others = profile.get("other_cities", [])
    targets = profile["targets"]
    if not isinstance(others, list) or not isinstance(targets, list) or not targets:
        raise ValueError("Use lists for cities and targets, with at least one TV")
    cities = [home] + [name(city) for city in others]
    currency = name(profile["currency"]).upper()
    if len(currency) != 3 or not currency.isalpha() or not currency.isascii():
        raise ValueError("Use a three-letter currency code")
    jobs = []
    seen = set()
    for city in cities:
        for target in targets:
            model = name(target["model"])
            size = positive(target["inches"], "inches")
            key = (city.casefold(), model.casefold(), size)
            if key in seen:
                continue
            seen.add(key)
            jobs.append(dict(city=city, away=city != home, model=model, inches=size,
                             radius_km=positive(profile["radius_km"], "radius_km"),
                             currency=currency, cap=positive(profile["cap"], "cap")))
    return jobs


def rank(jobs, offers):
    if not isinstance(offers, list):
        raise ValueError("Expected a list of offers")
    results = []
    for offer in offers:
        job = next((j for j in jobs if all(offer[k] == j[k] for k in
                    ("model", "inches", "city", "currency"))), None)
        if job is None:
            raise ValueError("Offer does not match a planned model, size, city and currency")
        result = score({**offer, **job})
        results.append({**job, **result})
    return sorted(results, key=lambda item: (item["alert"], item["score"]), reverse=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["init", "plan", "rank"])
    parser.add_argument("--profile", type=Path, default=Path("profile.json"))
    args = parser.parse_args()
    try:
        if args.action == "init":
            sample = Path(__file__).resolve().parents[1] / "profile.example.json"
            content = sample.read_text(encoding="utf-8")
            with args.profile.open("x", encoding="utf-8") as out:
                out.write(content)
            print(f"Edit {args.profile} with your cities, budget and TVs.")
            return
        jobs = plan(json.loads(args.profile.read_text(encoding="utf-8")))
        if args.action == "rank":
            jobs = rank(jobs, json.load(sys.stdin, parse_float=Decimal))
        print(json.dumps(jobs, indent=2, ensure_ascii=False))
    except (OSError, ValueError, KeyError, TypeError, ArithmeticError) as exc:
        parser.error(f"Check profile or offers: {exc}")


if __name__ == "__main__":
    main()
