"""추천 엔진.

[상시 혜택] card-fighter 개별 카드 (카테고리 매칭)
        +
[실시간 프로모션] 토스페이먼츠 카드사 즉시할인 / 무이자 할부
        ->
소비 카테고리 + 결제금액 기준으로 카드 점수화 후 상위 N개 추천.
"""
import re
from datetime import date

from .toss import fetch_card_promotions
from .cards import load_cards
from .company_codes import TOSS_TO_CARDFIGHTER
from .benefits import card_benefit

# 소비 프로필 분석용 가정값
DEFAULT_RATE = 0.005     # 혜택율을 못 찾았을 때 가정 적립률(0.5%)
RATE_CAP = 0.05          # 대표 혜택율 상한(5%) — 과대추정 방지
W_PROFILE_DISCOUNT = 20  # 프로필 추천에서 토스 즉시할인 보너스
W_PROFILE_INTEREST = 12  # 프로필 추천에서 토스 무이자 보너스
PREV_FAIL_FACTOR = 0.4   # 전월실적 미달 시 점수 패널티

# 점수 가중치
W_CATEGORY = 50          # 소비 카테고리에 혜택이 걸린 카드
W_DISCOUNT_BASE = 30     # 토스 즉시할인 활성 시 기본 보너스
W_DISCOUNT_PER_1000 = 1  # 할인액 1,000원당 추가 (상한 W_DISCOUNT_CAP)
W_DISCOUNT_CAP = 30
W_INTEREST_FREE = 15     # 무이자 할부 활성 시 보너스


def _parse_date(s):
    try:
        return date.fromisoformat(s) if s else None
    except (TypeError, ValueError):
        return None


def _build_company_promos(promotions: dict) -> dict:
    """card-fighter 카드사명 -> {'discount': [...], 'interest_free': [...]}"""
    out: dict[str, dict] = {}
    for d in promotions.get("discountCards", []) or []:
        name = TOSS_TO_CARDFIGHTER.get(d.get("companyCode"))
        if name:
            out.setdefault(name, {"discount": [], "interest_free": []})["discount"].append(d)
    for f in promotions.get("interestFreeCards", []) or []:
        name = TOSS_TO_CARDFIGHTER.get(f.get("companyCode"))
        if name:
            out.setdefault(name, {"discount": [], "interest_free": []})["interest_free"].append(f)
    return out


def _discount_active(d: dict, amount: int, today: date) -> bool:
    due = _parse_date(d.get("dueDate"))
    if due and due < today:
        return False
    if (d.get("balance") or 0) <= 0:
        return False
    mn = d.get("minimumPaymentAmount") or 0
    mx = d.get("maximumPaymentAmount") or 10 ** 12
    return mn <= amount <= mx


def _interest_free_active(f: dict, amount: int, today: date) -> bool:
    due = _parse_date(f.get("dueDate"))
    if due and due < today:
        return False
    return amount >= (f.get("minimumPaymentAmount") or 0)


def recommend(category: str, amount: int, top_n: int = 12) -> dict:
    promotions, source = fetch_card_promotions()
    today = date.today()
    company_promos = _build_company_promos(promotions)

    scored = []
    for c in load_cards():
        cats = c.get("benefit_categories") or ""
        summ = c.get("top_benefit_summary") or ""
        benefit_hit = bool(category) and (category in cats or category in summ)

        score = W_CATEGORY if benefit_hit else 0
        reasons = []
        if benefit_hit:
            reasons.append(f"'{category}' 카테고리 상시 혜택")

        best_discount = 0
        interest_months: set[int] = set()
        promos = company_promos.get(c.get("company"))
        if promos:
            for d in promos["discount"]:
                if _discount_active(d, amount, today):
                    best_discount = max(best_discount, d.get("discountAmount") or 0)
            for f in promos["interest_free"]:
                if _interest_free_active(f, amount, today):
                    interest_months |= set(f.get("installmentFreeMonths") or [])

        if best_discount:
            score += W_DISCOUNT_BASE + min(best_discount / 1000 * W_DISCOUNT_PER_1000, W_DISCOUNT_CAP)
            reasons.append(f"🔥 토스 즉시할인 {best_discount:,}원")
        if interest_months:
            score += W_INTEREST_FREE
            months = sorted(interest_months)
            reasons.append(f"🔥 토스 무이자 {months[0]}~{months[-1]}개월")

        if score <= 0:
            continue

        scored.append({
            "card_name": c.get("card_name"),
            "company": c.get("company"),
            "card_img": c.get("card_img"),
            "annual_fee": c.get("annual_fee"),
            "benefit_summary": summ,
            "score": round(score, 1),
            "estimated_discount": best_discount,
            "interest_free_months": sorted(interest_months),
            "has_live_promo": bool(best_discount or interest_months),
            "reasons": reasons,
            "detail_url": c.get("detail_url"),
        })

    scored.sort(key=lambda x: (x["score"], x["estimated_discount"]), reverse=True)
    return {
        "source": source,
        "category": category,
        "amount": amount,
        "count": len(scored),
        "results": scored[:top_n],
    }


# ────────────────────────────────────────────────────────────
# 소비 프로필(영역별 금액) 종합 분석 추천
# ────────────────────────────────────────────────────────────

def _headline_rate(summary: str) -> float:
    """top_benefit_summary 에서 대표 적립/할인율 추정 (없으면 기본값)."""
    pcts = [float(x) for x in re.findall(r"(\d+(?:\.\d+)?)\s*%", summary or "")]
    if not pcts:
        return DEFAULT_RATE
    return min(max(pcts) / 100, RATE_CAP)


def _annual_fee_monthly(fee_str: str) -> int:
    """연회비 문자열에서 최저 금액을 뽑아 월 환산(원)."""
    nums = [int(x.replace(",", "")) for x in re.findall(r"([\d,]{3,})\s*원", fee_str or "")]
    return int(min(nums) / 12) if nums else 0


INTEREST_FREE_WON = 3000        # 무이자 혜택의 대략적 원화 환산(랭킹용)
DEFAULT_MONTHLY_CAP = 30000     # 월 한도 미파악 카드의 기본 가정 상한(원)


def recommend_profile(spending: dict, top_n: int = 12) -> dict:
    """영역별 지출 프로필을 종합 분석해 카드 추천.

    card_detail 의 실제 카테고리별 혜택율(top_benefit)을 적용해
    "예상 월 이득(원)"을 산출하고 이를 핵심 랭킹 기준으로 삼는다.

    spending: {카테고리: 월지출액}
    """
    promotions, source = fetch_card_promotions()
    today = date.today()
    company_promos = _build_company_promos(promotions)

    clean = {k: int(v) for k, v in (spending or {}).items() if k and (v or 0) > 0}
    total = sum(clean.values())

    scored = []
    for c in load_cards():
        summ = c.get("top_benefit_summary") or ""
        bi = card_benefit(c.get("idx")) or {}
        cat_rates = bi.get("category_rates") or {}
        covered = set(bi.get("covered") or [])
        base_rate = bi.get("base_rate") or 0.0
        card_cap = bi.get("monthly_cap")

        meets_prev = total >= (c.get("pre_month_money") or 0)

        # 표준 카테고리별 혜택율 적용 → 예상 혜택액
        gross = 0
        matched = []          # 이 카드가 커버하는(특화 혜택 있는) 소비 영역
        per_category = {}
        for cat, amt in clean.items():
            rate = cat_rates.get(cat)
            is_cov = (cat in covered) or (rate is not None)
            if is_cov:
                matched.append(cat)
            # 혜택율은 원본(card_detail) 값 그대로 사용 — 보정/캡 없음 (팀에서 직접 조정)
            eff = rate if rate else (base_rate if base_rate else DEFAULT_RATE)
            won = int(amt * eff)
            per_category[cat] = {"rate": round(eff, 4), "won": won, "specific": is_cov}
            gross += won
        if not meets_prev:
            gross = 0

        # 월 할인한도 적용 (카드 명시값 or 기본 가정)
        eff_cap = card_cap if card_cap else DEFAULT_MONTHLY_CAP
        cap_source = "card" if card_cap else "default"
        capped = min(gross, eff_cap)

        matched_spend = sum(clean[c2] for c2 in matched)
        coverage = matched_spend / total if total else 0
        monthly_fee = _annual_fee_monthly(c.get("annual_fee"))
        net_benefit = capped - monthly_fee

        best_discount, interest_months = 0, set()
        promos = company_promos.get(c.get("company"))
        if promos:
            for d in promos["discount"]:
                if _discount_active(d, total, today):
                    best_discount = max(best_discount, d.get("discountAmount") or 0)
            for f in promos["interest_free"]:
                if _interest_free_active(f, total, today):
                    interest_months |= set(f.get("installmentFreeMonths") or [])
        promo_value = best_discount + (INTEREST_FREE_WON if interest_months else 0)

        # 랭킹 점수 = 순혜택 + 프로모(원화 환산). 모두 원 단위라 변별력 있음.
        total_value = net_benefit + promo_value

        reasons = []
        if matched:
            reasons.append(f"내 지출 {coverage*100:.0f}% 특화혜택 ({', '.join(matched[:4])}"
                           + ("…" if len(matched) > 4 else "") + ")")
        elif base_rate:
            reasons.append(f"기본 적립 {base_rate*100:.2g}%")
        if not meets_prev:
            reasons.append(f"⚠️ 전월실적 {c.get('pre_month_money'):,}원 미달 (혜택 제외)")
        if best_discount:
            reasons.append(f"🔥 토스 즉시할인 {best_discount:,}원")
        if interest_months:
            m = sorted(interest_months)
            reasons.append(f"🔥 토스 무이자 {m[0]}~{m[-1]}개월")

        if capped < gross:
            reasons.append(f"월 한도 {eff_cap:,}원({'카드명시' if cap_source == 'card' else '기본가정'}) 적용")

        scored.append({
            "idx": c.get("idx"),
            "card_name": c.get("card_name"),
            "company": c.get("company"),
            "card_img": c.get("card_img"),
            "annual_fee": c.get("annual_fee"),
            "pre_month_money": c.get("pre_month_money") or 0,
            "benefit_summary": summ,
            "score": total_value,
            "coverage_pct": round(coverage * 100),
            "matched_categories": matched,
            "per_category": per_category,
            "meets_prev_month": meets_prev,
            "est_monthly_benefit": capped,
            "est_uncapped": gross,
            "monthly_cap": eff_cap,
            "cap_source": cap_source,
            "monthly_fee": monthly_fee,
            "net_monthly_benefit": net_benefit,
            "promo_value": promo_value,
            "interest_free_months": sorted(interest_months),
            "has_live_promo": bool(best_discount or interest_months),
            "reasons": reasons,
            "detail_url": c.get("detail_url"),
        })

    scored.sort(key=lambda x: (x["score"], x["coverage_pct"]), reverse=True)
    return {
        "source": source,
        "total_spending": total,
        "spending": clean,
        "count": len(scored),
        "results": scored[:top_n],
    }
