"""경기 소비 프로필(build_spending_profile.py 산출물) 로더 + 프리필/비교 계산."""
import json
import os
from functools import lru_cache

from .config import _ROOT  # type: ignore
from .category_taxonomy import CANONICAL

PROFILE_PATH = str(_ROOT / "data" / "spending_profile.json")


@lru_cache(maxsize=1)
def load_profile() -> dict:
    if not os.path.exists(PROFILE_PATH):
        return {}
    with open(PROFILE_PATH, encoding="utf-8") as f:
        return json.load(f)


def meta() -> dict:
    p = load_profile()
    return {"ages": p.get("ages", []), "sexes": ["M", "F"], "categories": CANONICAL}


def _cohort(age: str, sex: str) -> dict:
    """해당 (age,sex) 코호트의 {cats,total}. 없으면 overall 폴백."""
    p = load_profile()
    bas = p.get("by_age_sex", {})
    key = f"{age}|{sex}"
    if key in bas:
        return bas[key]
    return p.get("overall", {"total": 0, "cats": {}})


def shares(age: str = "", sex: str = "") -> dict:
    """표준 카테고리별 소비 비중(0~1)."""
    c = _cohort(age, sex)
    total = c.get("total") or 0
    cats = c.get("cats", {})
    if not total:
        return {k: 0.0 for k in CANONICAL}
    return {k: cats.get(k, 0) / total for k in CANONICAL}


def prefill(age: str = "", sex: str = "", budget: int = 1500000) -> dict:
    """코호트 비중 × 예산 → 카테고리별 추천 입력값(원, 1000원 단위 반올림)."""
    sh = shares(age, sex)
    out = {}
    for k, r in sh.items():
        v = int(round(r * budget / 1000) * 1000)
        if v > 0:
            out[k] = v
    return out
