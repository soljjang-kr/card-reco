"""간단 동작 확인용 (개발 검증). 운영 코드 아님."""
import io, sys
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

from app.recommend import recommend_profile
from app.spending import prefill, shares

print("=== 프리필 (age 05, M, 150만) ===")
pf = prefill("05", "M", 1500000)
for k, v in pf.items():
    print(f"  {k}: {v:,}원")

profile = {"카페·디저트": 150000, "온라인쇼핑": 300000, "주유·자동차": 120000, "편의점·마트": 100000, "음식·외식": 200000}
r = recommend_profile(profile, top_n=6)
print(f"\n=== 추천 (source={r['source']}, 카드 {r['count']}) ===")
for i, x in enumerate(r["results"], 1):
    print(f"{i}. {x['company']:<9} {x['card_name'][:18]:<18} 순이득 {x['net_monthly_benefit']:>8,}원 커버{x['coverage_pct']}%")
    print(f"     {x['reasons']}")
