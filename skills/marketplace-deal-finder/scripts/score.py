"""Rank pre-screened offers from a JSON array on stdin."""
import json
import sys
from decimal import Decimal as D, ROUND_DOWN


def score(row):
    for key in ('away', 'exact', 'eligible', 'verified'):
        if type(row[key]) is not bool:
            raise ValueError(key)
    price, retail, travel, cap = [D(str(row[k])) for k in ('price','retail','travel','cap')]
    if not all(n.is_finite() for n in (price, retail, travel, cap)) or min(price, retail, cap) <= 0 or travel < 0:
        raise ValueError('Invalid price or cost')
    if not row['exact'] or not row['eligible']:
        return dict(label=row['label'], alert=False, score=0, status='excluded')
    savings = retail - price - travel
    pct = 100 * savings / retail
    points = next(p for t,p in [(50,10),(40,9),(30,8),(25,7),(15,6),(-D('Infinity'),5)] if pct >= t)
    points -= int(not row['verified'])
    threshold = 9 if row['away'] else 8
    discount = (threshold - 5 + int(not row['verified'])) * 10
    limit = min(cap, retail * (100-discount)/100 - travel)
    return dict(label=row['label'], score=points, alert=price <= cap and points >= threshold,
                savings=str(savings), percent=str(pct.quantize(D('.01'), rounding=ROUND_DOWN)),
                max_offer=str(max(D(0),limit).quantize(D('.01'), rounding=ROUND_DOWN)),
                provisional=not row['verified'])


if __name__ == '__main__':
    rows = json.load(sys.stdin, parse_float=D)
    print(json.dumps(sorted(map(score, rows), key=lambda r:(r['alert'],r['score']), reverse=True), indent=2))
