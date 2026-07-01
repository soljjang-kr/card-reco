# -*- coding: utf-8 -*-
"""경기 카드소비 48개 CSV → (연령·성별)별 표준 카테고리 소비 프로필.

정제: age 코드 2자리 zero-pad 통일, 업종 중분류 → 표준 카테고리 매핑(제외 라벨 스킵).
산출: data/spending_profile.json
  { "ages":[...], "by_age_sex": {"04|M": {"total":amt, "cats":{표준:amt}}}, "overall":{...} }

실행: python build_spending_profile.py
"""
import io
import sys
import os
import csv
import glob
import json
from collections import defaultdict

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

from app.category_taxonomy import canon_of_gyeonggi_sub, CANONICAL

DIR = "카드소비 데이터_202601-202603"
OUT = "data/spending_profile.json"
I_B2, I_SEX, I_AGE, I_AMT = 5, 7, 8, 10


def norm_age(a):
    a = (a or "").strip()
    return a.zfill(2) if a.isdigit() else a


# (age,sex) -> {canon: amt}, total
cats = defaultdict(lambda: defaultdict(int))
totals = defaultdict(int)
overall = defaultdict(int)
overall_total = 0
excluded_amt = 0
ages = set()

for fp in sorted(glob.glob(os.path.join(DIR, "*.csv"))):
    with open(fp, encoding="utf-8", newline="") as fh:
        r = csv.reader(fh)
        next(r, None)
        for row in r:
            if len(row) < 11:
                continue
            try:
                amt = int(row[I_AMT])
            except ValueError:
                continue
            canon = canon_of_gyeonggi_sub(row[I_B2])
            if not canon:
                excluded_amt += amt
                continue
            age = norm_age(row[I_AGE]); sex = row[I_SEX].strip()
            key = f"{age}|{sex}"
            cats[key][canon] += amt
            totals[key] += amt
            overall[canon] += amt
            overall_total += amt
            ages.add(age)
    sys.stderr.write(f"  done {os.path.basename(fp)}\n"); sys.stderr.flush()

result = {
    "categories": CANONICAL,
    "ages": sorted(ages),
    "overall": {"total": overall_total, "cats": dict(overall)},
    "by_age_sex": {k: {"total": totals[k], "cats": dict(v)} for k, v in cats.items()},
    "excluded_amt": excluded_amt,
}
os.makedirs("data", exist_ok=True)
json.dump(result, open(OUT, "w", encoding="utf-8"), ensure_ascii=False)

print(f"연령코드: {result['ages']}")
print(f"overall_total: {overall_total:,} | 제외(미매핑): {excluded_amt:,} ({excluded_amt/(overall_total+excluded_amt)*100:.1f}%)")
print("\n[표준 카테고리 비중 — 전체]")
for c in CANONICAL:
    amt = overall.get(c, 0)
    print(f"  {c:<14} {amt/overall_total*100:5.1f}%")
print(f"\n저장: {OUT} | (age,sex) 조합 {len(cats)}개")
