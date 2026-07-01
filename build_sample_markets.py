# -*- coding: utf-8 -*-
"""Phase 3 데모용 상가 샘플 생성 → data/sample_markets.json.

실데이터(data.go.kr 소상공인 상가정보)는 대용량이라, 데모는 지역×표준카테고리별
대표 가맹점을 합성해 사용. 카테고리별 밀도(개수)는 현실적 비율을 흉내냄.
"""
import json
import os

REGIONS = {
    "성남시": (37.420, 127.126), "수원시": (37.263, 127.028), "용인시": (37.241, 127.177),
    "화성시": (37.199, 126.831), "안양시": (37.394, 126.957), "김포시": (37.615, 126.715),
}
# 표준 카테고리 -> (가게명 키워드, 지역당 개수)  ※ 오프라인 매장 위주
DENSITY = {
    "음식·외식": ("식당", 9), "카페·디저트": ("카페", 7), "편의점·마트": ("마트", 6),
    "의료·약국": ("의원", 5), "패션·뷰티": ("샵", 4), "주유·자동차": ("주유소", 3),
    "여가·문화": ("문화", 3), "교육": ("학원", 5), "생활·가전·가정": ("생활", 3),
}
BRANDS = ["", "본점", "역점", "사거리점", "central", "프라자", "스퀘어"]

merchants = []
i = 0
for region, (lat, lng) in REGIONS.items():
    for cat, (word, n) in DENSITY.items():
        for k in range(n):
            i += 1
            merchants.append({
                "id": i,
                "name": f"{region[:-1]} {word}{BRANDS[k % len(BRANDS)]}".strip(),
                "region": region,
                "category": cat,
                "addr": f"{'경기 ' + region} 일대",
                "lat": round(lat + (k - n / 2) * 0.004, 5),
                "lng": round(lng + (k - n / 2) * 0.004, 5),
            })

out = {"_comment": "데모용 합성 상가 샘플. 실데이터는 data.go.kr 소상공인 상가정보 API.",
       "merchants": merchants}
os.makedirs("data", exist_ok=True)
json.dump(out, open("data/sample_markets.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(f"생성: {len(merchants)}개 가맹점, {len(REGIONS)}개 지역")
