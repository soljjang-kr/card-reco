"""전처리된 카드별 혜택율 인덱스 로더 (build_benefits.py 산출물)."""
import json
import os
from functools import lru_cache

from .config import CARD_BENEFITS_PATH


@lru_cache(maxsize=1)
def load_benefits() -> dict:
    if not os.path.exists(CARD_BENEFITS_PATH):
        return {}
    with open(CARD_BENEFITS_PATH, encoding="utf-8") as f:
        return json.load(f)


def card_benefit(idx) -> dict | None:
    """카드 idx -> {base_rate, category_rates, benefits} (없으면 None)."""
    return load_benefits().get(str(idx))
