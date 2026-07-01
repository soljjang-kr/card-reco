"""card-fighter 의 cards.json 로드 (개별 카드 상시 혜택)."""
import json
from functools import lru_cache

from .config import CARDS_PATH


@lru_cache(maxsize=1)
def load_cards() -> list[dict]:
    with open(CARDS_PATH, encoding="utf-8") as f:
        return json.load(f)


@lru_cache(maxsize=1)
def list_categories() -> list[str]:
    """benefit_categories 에서 등장하는 카테고리 라벨을 빈도순으로 추출."""
    counter: dict[str, int] = {}
    for c in load_cards():
        for label in (c.get("benefit_categories") or "").split(","):
            label = label.strip()
            if label:
                counter[label] = counter.get(label, 0) + 1
    return [k for k, _ in sorted(counter.items(), key=lambda x: -x[1])]
