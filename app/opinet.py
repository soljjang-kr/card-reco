"""Phase 2 — 오피넷(한국석유공사) 유가 OpenAPI 클라이언트.

시도별 평균 판매가 + 지역 최저가 주유소 TOP.
OPINET_API_KEY 가 있으면 live, 없으면 data/sample_fuel.json 폴백.
공식: https://www.opinet.co.kr/user/custapi/custApiInfo.do
  - 시도평균: GET /avgSidoPrice.do?out=json&code=KEY
  - 최저가TOP: GET /lowTop10.do?out=json&code=KEY&prodcd=B027&area=<시도코드>&cnt=10
"""
import json

import requests

from .config import OPINET_API_KEY, OPINET_API_BASE, SAMPLE_FUEL

# 오피넷 시도 코드
AREA_CODES = {
    "서울": "01", "경기": "02", "강원": "03", "충북": "04", "충남": "05",
    "전북": "06", "전남": "07", "경북": "08", "경남": "09", "부산": "10",
    "울산": "11", "대구": "12", "인천": "13", "광주": "14", "대전": "15",
    "제주": "16", "세종": "17",
}
PROD = {"gasoline": "B027", "diesel": "D047"}  # 휘발유 / 경유


def _sample():
    with open(SAMPLE_FUEL, encoding="utf-8") as f:
        return json.load(f)


def _live_sido_avg():
    r = requests.get(f"{OPINET_API_BASE}/avgSidoPrice.do",
                     params={"out": "json", "code": OPINET_API_KEY}, timeout=10)
    r.raise_for_status()
    oil = r.json().get("RESULT", {}).get("OIL", [])
    out = {}
    for row in oil:
        sido = row.get("SIDONM"); prod = row.get("PRODCD"); price = row.get("PRICE")
        if not sido:
            continue
        d = out.setdefault(sido, {})
        if prod == PROD["gasoline"]:
            d["gasoline"] = round(float(price))
        elif prod == PROD["diesel"]:
            d["diesel"] = round(float(price))
    return out


def _live_cheapest(sido):
    area = AREA_CODES.get(sido)
    if not area:
        return []
    r = requests.get(f"{OPINET_API_BASE}/lowTop10.do",
                     params={"out": "json", "code": OPINET_API_KEY,
                             "prodcd": PROD["gasoline"], "area": area, "cnt": 10}, timeout=10)
    r.raise_for_status()
    oil = r.json().get("RESULT", {}).get("OIL", [])
    return [{"name": o.get("OS_NM"), "addr": o.get("NEW_ADR") or o.get("VAN_ADR"),
             "brand": o.get("POLL_DIV_CD"), "gasoline": round(float(o.get("PRICE", 0)))}
            for o in oil]


def fuel_info(sido: str = "경기"):
    """(데이터, 출처) — 시도 평균가 + 해당 시도 최저가 주유소."""
    if not OPINET_API_KEY:
        s = _sample()
        return {
            "sido": sido,
            "sido_avg": s.get("sido_avg", {}),
            "cheapest": s.get("cheapest", {}).get(sido, []),
            "updated": s.get("updated"),
        }, "sample"
    try:
        return {
            "sido": sido,
            "sido_avg": _live_sido_avg(),
            "cheapest": _live_cheapest(sido),
            "updated": None,
        }, "live"
    except Exception as e:  # noqa: BLE001
        s = _sample()
        return {
            "sido": sido, "sido_avg": s.get("sido_avg", {}),
            "cheapest": s.get("cheapest", {}).get(sido, []), "updated": s.get("updated"),
        }, f"sample (live 실패: {e})"
