"""Phase 3 — 소상공인 상가(상권)정보.

지역(시군구)별 표준 카테고리 가맹점 수 / 샘플 목록.
실데이터(data.go.kr 소상공인 상가정보 API, DATAGO_API_KEY)는 대용량이라
적재 파이프라인이 필요 → 현재는 data/sample_markets.json 으로 데모.
공식: https://www.data.go.kr/data/15012005/openapi.do
"""
import json
from collections import Counter
from functools import lru_cache

from .config import SAMPLE_MARKETS, DATAGO_API_KEY
from .category_taxonomy import CANONICAL


@lru_cache(maxsize=1)
def _load() -> list:
    with open(SAMPLE_MARKETS, encoding="utf-8") as f:
        return json.load(f).get("merchants", [])


def regions() -> list:
    return sorted({m["region"] for m in _load()})


def count_by_category(region: str = "") -> dict:
    """지역의 표준 카테고리별 가맹점 수 (지역 미지정=전체)."""
    c = Counter(m["category"] for m in _load()
                if not region or m["region"] == region)
    return {k: c.get(k, 0) for k in CANONICAL if c.get(k)}


def list_merchants(region: str = "", category: str = "", n: int = 8) -> list:
    out = [m for m in _load()
           if (not region or m["region"] == region)
           and (not category or m["category"] == category)]
    return out[:n]


def source() -> str:
    return "live" if DATAGO_API_KEY else "sample"
