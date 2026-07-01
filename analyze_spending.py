# -*- coding: utf-8 -*-
"""경기 카드소비 데이터(48개 CSV) 전체 스트리밍 집계 분석.

산출: data/spending_analysis.json + 콘솔 요약
컬럼: ta_ymd,cty_rgn_no,admi_cty_no,card_tpbuz_cd,card_tpbuz_nm_1,card_tpbuz_nm_2,hour,sex,age,day,amt,cnt
"""
import io
import sys
import os
import csv
import glob
import json
from collections import defaultdict

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

DIR = "카드소비 데이터_202601-202603"
OUT = "data/spending_analysis.json"

# 컬럼 인덱스 (헤더 고정)
I_YMD, I_CTY, I_ADMI, I_BCD, I_B1, I_B2, I_HOUR, I_SEX, I_AGE, I_DAY, I_AMT, I_CNT = range(12)

agg = {
    "files": 0, "rows": 0, "total_amt": 0, "total_cnt": 0,
    "by_big": defaultdict(lambda: [0, 0]),     # 업종 대분류 -> [amt, cnt]
    "by_sub": defaultdict(lambda: [0, 0]),     # 업종 중분류
    "by_age": defaultdict(lambda: [0, 0]),
    "by_sex": defaultdict(lambda: [0, 0]),
    "by_day": defaultdict(lambda: [0, 0]),
    "by_hour": defaultdict(lambda: [0, 0]),
    "by_region": defaultdict(lambda: [0, 0]),  # 시(파일명)
    "by_month": defaultdict(lambda: [0, 0]),
}
ymd_min, ymd_max = "99999999", "00000000"


def region_of(path):
    # tbsh_gyeonggi_day_202601_광명시.csv -> ('202601','광명시')
    name = os.path.basename(path)[:-4]
    parts = name.split("_")
    return parts[3], parts[4] if len(parts) > 4 else "?"


files = sorted(glob.glob(os.path.join(DIR, "*.csv")))
for fp in files:
    month, region = region_of(fp)
    agg["files"] += 1
    with open(fp, encoding="utf-8", newline="") as fh:
        r = csv.reader(fh)
        next(r, None)  # header
        for row in r:
            if len(row) < 12:
                continue
            try:
                amt = int(row[I_AMT]); cnt = int(row[I_CNT])
            except ValueError:
                continue
            agg["rows"] += 1
            agg["total_amt"] += amt; agg["total_cnt"] += cnt
            for key, val in (
                ("by_big", row[I_B1]), ("by_sub", row[I_B2]), ("by_age", row[I_AGE]),
                ("by_sex", row[I_SEX]), ("by_day", row[I_DAY]), ("by_hour", row[I_HOUR]),
            ):
                agg[key][val][0] += amt; agg[key][val][1] += cnt
            agg["by_region"][region][0] += amt; agg["by_region"][region][1] += cnt
            agg["by_month"][month][0] += amt; agg["by_month"][month][1] += cnt
            ymd = row[I_YMD]
            global_ymd = ymd
            if ymd < ymd_min: ymd_min = ymd
            if ymd > ymd_max: ymd_max = ymd
    sys.stderr.write(f"  done {os.path.basename(fp)}\n"); sys.stderr.flush()


def top(d, n=None, key=lambda kv: -kv[1][0]):
    items = sorted(d.items(), key=key)
    return items[:n] if n else items


def to_dict(d):
    return {k: {"amt": v[0], "cnt": v[1]} for k, v in d.items()}

result = {
    "period": f"{ymd_min}~{ymd_max}",
    "files": agg["files"], "rows": agg["rows"],
    "total_amt": agg["total_amt"], "total_cnt": agg["total_cnt"],
    "by_big": to_dict(agg["by_big"]),
    "by_age": to_dict(agg["by_age"]),
    "by_sex": to_dict(agg["by_sex"]),
    "by_day": to_dict(agg["by_day"]),
    "by_hour": to_dict(agg["by_hour"]),
    "by_region": to_dict(agg["by_region"]),
    "by_month": to_dict(agg["by_month"]),
    "by_sub_top30": to_dict(dict(top(agg["by_sub"], 30))),
}
os.makedirs("data", exist_ok=True)
with open(OUT, "w", encoding="utf-8") as f:
    json.dump(result, f, ensure_ascii=False, indent=1)

# ── 콘솔 요약 ──
def won(n): return f"{n:,}"
print(f"기간 {result['period']} | 파일 {result['files']} | 행 {won(result['rows'])} | 총액 {won(result['total_amt'])}원 | 건수 {won(result['total_cnt'])}")
print("\n[업종 대분류] (금액순)")
for k, v in top(agg["by_big"]):
    print(f"  {k:<14} {won(v[0]):>18}원  {v[0]/result['total_amt']*100:5.1f}%")
print("\n[연령대 코드] (금액순)")
for k, v in sorted(agg["by_age"].items()):
    print(f"  age {k}: {won(v[0]):>16}원 ({v[0]/result['total_amt']*100:4.1f}%)")
print("\n[성별]")
for k, v in agg["by_sex"].items():
    print(f"  {k}: {won(v[0])}원 ({v[0]/result['total_amt']*100:.1f}%)")
print("\n[요일 코드] (금액순)")
for k, v in sorted(agg["by_day"].items()):
    print(f"  day {k}: {won(v[0])}원")
print("\n[지역 TOP10]")
for k, v in top(agg["by_region"], 10):
    print(f"  {k:<8} {won(v[0]):>16}원")
print("\n[중분류 TOP15]")
for k, v in top(agg["by_sub"], 15):
    print(f"  {k:<16} {won(v[0]):>16}원")
print(f"\n저장: {OUT}")
