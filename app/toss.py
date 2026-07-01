"""토스페이먼츠 프로모션 API 클라이언트.

GET /v1/promotions/card — 카드사별 즉시할인 / 무이자 할부 프로모션 조회.
인증: Basic base64(SECRET_KEY + ":")
키가 없으면 data/sample_promotions.json 으로 폴백한다.
"""
import base64
import json

import requests

from .config import TOSS_SECRET_KEY, TOSS_API_BASE, SAMPLE_PROMOTIONS


def _auth_header(secret_key: str) -> str:
    token = base64.b64encode(f"{secret_key}:".encode()).decode()
    return f"Basic {token}"


def _load_sample() -> dict:
    with open(SAMPLE_PROMOTIONS, encoding="utf-8") as f:
        return json.load(f)


def fetch_card_promotions() -> tuple[dict, str]:
    """(데이터, 출처) 반환. 출처: 'live' | 'sample' | 'sample (live 실패: ...)'"""
    if not TOSS_SECRET_KEY or TOSS_SECRET_KEY.endswith("xxxxxxxxxxxxxxxxxxxx"):
        return _load_sample(), "sample"
    try:
        resp = requests.get(
            f"{TOSS_API_BASE}/v1/promotions/card",
            headers={
                "Authorization": _auth_header(TOSS_SECRET_KEY),
                "Accept": "application/json",
            },
            timeout=10,
        )
        resp.raise_for_status()
        return resp.json(), "live"
    except Exception as e:  # noqa: BLE001
        return _load_sample(), f"sample (live 실패: {e})"
