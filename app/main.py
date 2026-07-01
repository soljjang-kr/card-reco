"""FastAPI 진입점.

실행: uvicorn app.main:app --reload --port 8100
"""
import json
import os
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from .toss import fetch_card_promotions
from .recommend import recommend, recommend_profile
from .cards import list_categories
from .company_codes import company_name, TOSS_TO_CARDFIGHTER
from .benefits import card_benefit
from .category_taxonomy import CANONICAL
from .spending import meta as spending_meta, prefill as spending_prefill, shares as spending_shares
from .opinet import fuel_info
from . import markets
from .config import CARD_DETAIL_DIR

_BASE = Path(__file__).resolve().parent.parent
app = FastAPI(title="Card-Reco — 실시간 프로모션 카드 추천")


class RecoRequest(BaseModel):
    category: str = ""
    amount: int = 0


class ProfileRequest(BaseModel):
    spending: dict[str, int] = {}


@app.get("/api/health")
def health():
    return {"ok": True}


@app.get("/api/categories")
def categories():
    """프론트 입력용 표준 소비 카테고리 16개."""
    return {"categories": CANONICAL}


@app.get("/api/spending-meta")
def spending_meta_api():
    """평균소비 프리필용 메타(연령코드·성별·카테고리)."""
    return spending_meta()


@app.get("/api/avg-spending")
def avg_spending(age: str = "", sex: str = "", budget: int = 1500000):
    """(연령·성별) 코호트의 카테고리별 소비 비중 + 예산 기반 프리필 금액."""
    return {
        "age": age, "sex": sex, "budget": budget,
        "shares": spending_shares(age, sex),
        "prefill": spending_prefill(age, sex, budget),
    }


@app.get("/api/card/{idx}")
def card_detail_view(idx: int):
    """카드 상세: 구조화 혜택율(top_benefit) + 원본 상세(key_benefit 한도표 등)."""
    bi = card_benefit(idx) or {}
    raw = {}
    fp = os.path.join(CARD_DETAIL_DIR, f"{idx}.json")
    if os.path.exists(fp):
        with open(fp, encoding="utf-8") as f:
            raw = json.load(f)
    else:
        raise HTTPException(status_code=404, detail="card not found")
    return {
        "idx": idx,
        "card_name": raw.get("card_name"),
        "company": raw.get("company"),
        "annual_fee_detail": raw.get("annual_fee_detail"),
        "pre_month_condition": raw.get("pre_month_condition"),
        "base_rate": bi.get("base_rate"),
        "category_rates": bi.get("category_rates"),
        "monthly_cap": bi.get("monthly_cap"),
        "benefits": bi.get("benefits"),
        "key_benefit": raw.get("key_benefit"),
    }


@app.get("/api/promotions")
def promotions():
    """토스 프로모션 원본 + 카드사명 라벨을 붙여 반환."""
    data, source = fetch_card_promotions()

    def enrich(item):
        code = item.get("companyCode")
        return {
            **item,
            "companyName": company_name(code),
            "matchedCardFighter": TOSS_TO_CARDFIGHTER.get(code),
        }

    return {
        "source": source,
        "discountCards": [enrich(x) for x in data.get("discountCards", [])],
        "interestFreeCards": [enrich(x) for x in data.get("interestFreeCards", [])],
    }


@app.post("/api/recommend")
def api_recommend(req: RecoRequest):
    return recommend(req.category, req.amount)


@app.post("/api/recommend-profile")
def api_recommend_profile(req: ProfileRequest):
    """영역별 지출 프로필 종합 분석 추천."""
    return recommend_profile(req.spending)


@app.get("/api/regions")
def regions():
    """상가 데이터 보유 시군구 목록."""
    return {"regions": markets.regions()}


@app.get("/api/fuel")
def fuel(sido: str = "경기"):
    """Phase 2 — 시도 평균 유가 + 최저가 주유소."""
    data, src = fuel_info(sido)
    return {"source": src, **data}


@app.get("/api/markets")
def markets_api(region: str = "", category: str = ""):
    """Phase 3 — 지역 표준 카테고리별 가맹점 수 + 샘플 목록."""
    return {
        "source": markets.source(),
        "region": region,
        "counts": markets.count_by_category(region),
        "merchants": markets.list_merchants(region, category, n=8),
    }


# 정적 프론트엔드 (마지막에 mount — 위 API 라우트가 우선)
app.mount("/", StaticFiles(directory=str(_BASE / "static"), html=True), name="static")
