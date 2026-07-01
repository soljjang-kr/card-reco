# -*- coding: utf-8 -*-
"""card-fighter card_detail/*.json → 표준 카테고리별 혜택율 인덱스.

산출물: data/card_benefits.json
  { "<idx>": {
        "card_name", "company",
        "base_rate": 0.005,                       # 모든 가맹점 기본율
        "category_rates": {"카페·디저트":0.05, ...}, # 표준 카테고리별 최대 혜택율(top_benefit)
        "covered": ["주유·자동차", ...],            # benefit_categories 기반 커버 표준 카테고리
        "benefits": [{"type","target","rate"}]      # 표시용 구조화 혜택
    }, ... }

실행: python build_benefits.py
"""
import io
import sys
import os
import re
import json
import glob

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

from app.config import CARD_DETAIL_DIR, CARD_BENEFITS_PATH
from app.category_taxonomy import match_canon, is_base_target, canon_of_cf

RATE_RE = re.compile(r"(\d+(?:\.\d+)?)\s*%")

# ── 월 할인/캐시백 한도 베스트에포트 파싱 (key_benefit 자유텍스트) ──
_NUM = r"(\d[\d,]*만\s*\d*\s*천?|\d[\d,]*천|\d[\d,]*)"
_CAP_PATS = [
    re.compile(r"월\s*최대\s*" + _NUM + r"\s*(?:원)?\s*(?:캐시백|포인트|할인|적립)"),
    re.compile(_NUM + r"\s*(?:원)?\s*(?:캐시백|할인|적립)?\s*한도"),
    re.compile(r"할인\s*한도\s*" + _NUM),
]
CAP_MIN, CAP_MAX = 1000, 50000     # 신뢰 가능한 '월 할인한도' 범위
CARD_CAP_CLAMP = 80000             # 카드 합산 상한(오파싱 방지)


def _parse_won(tok: str):
    t = tok.replace(",", "").replace(" ", "")
    for pat, f in [
        (r"^(\d+)만(\d+)천$", lambda m: int(m[1]) * 10000 + int(m[2]) * 1000),
        (r"^(\d+)만(\d+)$", lambda m: int(m[1]) * 10000 + int(m[2])),
        (r"^(\d+)만$", lambda m: int(m[1]) * 10000),
        (r"^(\d+)천$", lambda m: int(m[1]) * 1000),
        (r"^(\d+)$", lambda m: int(m[1])),
    ]:
        mm = re.match(pat, t)
        if mm:
            return f(mm)
    return None


def parse_monthly_cap(key_benefit):
    """카드 월 할인한도(원) 베스트에포트. 추출 실패 시 None."""
    total, found = 0, False
    for k in key_benefit or []:
        info = k.get("info") or ""
        seg = 0
        for pat in _CAP_PATS:
            for m in pat.finditer(info):
                ctx = info[max(0, m.start() - 8):m.start()]
                if "이용" in ctx or "건당" in ctx or "ℓ" in info[m.start():m.start() + 20]:
                    continue  # 이용금액/건당 한도는 할인액 아님
                w = _parse_won(m.group(1))
                if w and CAP_MIN <= w <= CAP_MAX:
                    seg = max(seg, w)
        if seg:
            total += seg
            found = True
    if not found:
        return None
    return min(total, CARD_CAP_CLAMP)


def parse_rate(tags):
    rates = []
    for t in tags or []:
        for m in RATE_RE.findall(str(t)):
            rates.append(float(m) / 100)
    return max(rates) if rates else None


def parse_card(detail: dict) -> dict:
    base_rate = 0.0
    category_rates = {}
    benefits = []

    for b in detail.get("top_benefit") or []:
        tags = b.get("tags") or []
        target = tags[0] if tags else ""
        rate = parse_rate(tags)
        benefits.append({"type": b.get("title"), "target": target, "rate": rate})
        if rate is None:
            continue
        if is_base_target(target):
            base_rate = max(base_rate, rate)
        for canon in match_canon(target):
            category_rates[canon] = max(category_rates.get(canon, 0.0), rate)

    # benefit_categories(라벨) → 표준 커버 집합
    covered = set()
    for label in (detail.get("benefit_categories") or "").split(","):
        c = canon_of_cf(label.strip())
        if c:
            covered.add(c)
    covered |= set(category_rates.keys())

    return {
        "card_name": detail.get("card_name"),
        "company": detail.get("company"),
        "base_rate": round(base_rate, 4),
        "category_rates": {k: round(v, 4) for k, v in category_rates.items()},
        "covered": sorted(covered),
        "monthly_cap": parse_monthly_cap(detail.get("key_benefit")),
        "benefits": benefits,
    }


def main():
    files = glob.glob(os.path.join(CARD_DETAIL_DIR, "*.json"))
    print(f"card_detail 파일: {len(files)}개")

    index = {}
    for fp in files:
        try:
            with open(fp, encoding="utf-8") as f:
                d = json.load(f)
        except Exception:
            continue
        idx = d.get("idx")
        if idx is not None:
            index[str(idx)] = parse_card(d)

    with open(CARD_BENEFITS_PATH, "w", encoding="utf-8") as f:
        json.dump(index, f, ensure_ascii=False)

    with_cat = sum(1 for v in index.values() if v["category_rates"])
    with_cov = sum(1 for v in index.values() if v["covered"])
    with_cap = sum(1 for v in index.values() if v.get("monthly_cap"))
    print(f"인덱싱 완료: {len(index)}개 | 카테고리율 {with_cat} | 커버 {with_cov} | 월한도 {with_cap}")
    print(f"저장: {CARD_BENEFITS_PATH}")


if __name__ == "__main__":
    main()
