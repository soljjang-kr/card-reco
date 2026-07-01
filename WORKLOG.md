# 작업 노트 — card-reco (2026-06-29)

> 다른 세션/다른 작업에서도 참고할 수 있도록 **오늘 한 일 + 방향성**을 정리한 문서.
> 전체 단계 계획은 [ROADMAP.md](ROADMAP.md) 참고.

## 1. 프로젝트 한 줄 정의
내 **소비패턴**을 입력하면 — 카드 상시혜택 · 실시간 결제 프로모션 · 공공 소비/유가/상권 데이터를 종합해
**나에게 가장 이득인 카드**를 추천하는 서비스. (목표 요건: 공공데이터 + 웹크롤링 활용 / 약 2개월)

## 2. 오늘 한 일 (완료)
- `icb10proj2/card-reco` 신규 로컬 프로젝트 생성 (card-fighter 깃과 별개, **현재 깃 미반영 — "로컬만" 결정**).
- **FastAPI + 정적 HTML** 구조. 실행: `card-reco` 에서
  `.\.venv\Scripts\python.exe -m uvicorn app.main:app --port 8100` → http://localhost:8100
  (이 PC는 `py` 런처 없음. 실제 python은 `icb10proj2/.venv`(3.14.4)뿐 — card-reco/.venv 는 그걸로 생성)
- **데이터 연동**
  - card-fighter `cards.json`(1,111장) + `card_detail/*.json`(1,563개) → `build_benefits.py` 로
    `top_benefit` 의 카테고리별 혜택율을 전처리 → `data/card_benefits.json`.
  - 토스페이먼츠 `GET /v1/promotions/card` (즉시할인·무이자, 카드사 단위) — **실제 키 연동 성공(live)**.
    키는 `card-reco/.env`(.gitignore됨). 카드사 코드 매핑: `app/company_codes.py`.
- **추천 기능**
  - 단일 카테고리 추천 `/api/recommend` + **소비 프로필(영역별 금액) 종합 추천** `/api/recommend-profile`.
  - 점수 = 카테고리별 실제 혜택율 × 지출 → 예상 월 이득(원) − 월환산 연회비 + 토스 프로모(원화환산).
  - 전월실적(`pre_month_money`) 미달 시 감점·경고.
  - 화면: 소비 프로필 입력 → Top3 비교표(C) + 혜택율 칩(B) + "혜택 상세" 모달(B 혜택구조 + D `key_benefit` 한도표).
  - **혜택율은 원본(card_detail) 값을 그대로 표시** (보정/캡 없음 — 팀에서 직접 조정하기로 함).

### 주요 파일
```
app/recommend.py     추천 로직 (recommend, recommend_profile)
app/toss.py          토스 API 클라이언트 (+ 샘플 폴백)
app/benefits.py      전처리된 혜택율 로더
app/company_codes.py 토스 카드사코드 ↔ card-fighter 카드사명
app/categories_map.py 소비 카테고리 ↔ 업종 키워드 매핑
build_benefits.py    card_detail → data/card_benefits.json 전처리
static/index.html    데모 UI
```

## 3. 핵심 의사결정 / 제약
- ⛔ **토스·카카오페이 앱(로그인) 데이터 자동 크롤링은 하지 않음.** 인증서 피닝 우회·약관·법(정보통신망법/전자금융거래법) 위반.
  → 프로모션은 **공식 API(토스페이먼츠)**, 카드정보는 **공개 사이트 크롤링(card-gorilla)** 으로만 취득.
- top_benefit 혜택율은 "최대 N%" 헤드라인이라 과대추정 소지 있음 → **원본값 표시 + 보정은 팀이 직접**.
- 비밀키는 `.env` 로만, **절대 커밋 금지**.

## 4. ★ 새로 확보한 핵심 공공데이터 — 경기 카드소비
경로: `card-reco/카드소비 데이터_202601-202603/` (신한카드 경기도 일별 소비, CSV 48개, 2026-01~03)

**스키마** (`tbsh_gyeonggi_day_YYYYMM_<시>.csv`):
| 컬럼 | 의미 |
|------|------|
| `ta_ymd` | 거래일자(YYYYMMDD) |
| `cty_rgn_no` / `admi_cty_no` | 시군구 / 행정동 코드 |
| `card_tpbuz_cd` | 업종 코드 |
| `card_tpbuz_nm_1` / `_2` | 업종 대분류 / 중분류 |
| `hour` | 시간대(00~23) |
| `sex` | 성별(M/F) |
| `age` | 연령대 코드(02~11, 10구간) |
| `day` | 요일(01~07) |
| `amt` / `cnt` | 결제금액 / 건수 |

- 업종 대분류 ~9개: 소매/유통, 음식, 의료/건강, 미디어/통신, 생활서비스, 학문/교육, 여가/오락, 공공/기업/단체, 숙박/여행
- 중분류 79개 (커피/음료, 한식, 패스트푸드 …) → **우리 소비 카테고리와 매핑 가능**
- 파일당 6~176MB(총 수 GB) → **그대로 못 씀. 집계(group by 지역·연령·성별·업종) 후 압축 저장 필요(SQLite 권장)**

**이 데이터로 할 수 있는 것** (KOSIS보다 강력 → Phase 1 핵심 소스로 승격):
1. **연령·성별·지역별 실제 평균 소비패턴** → 입력 폼 자동 프리필 + "내 소비 vs (내 또래/우리 동네) 평균" 비교
2. **업종(카테고리)별 소비 분포** → 카드 혜택 카테고리와 직접 매칭한 추천 정교화
3. **시간대·요일 패턴** → "주말/저녁 소비 많음" 등 인사이트, 카드 추천 보강
4. 지역 단위 분석(시군구/행정동) → 추후 상권(소상공인) 데이터와 결합

> 주의: 경기도 한정·신한카드 표본 데이터임을 명시. 연령(age)/요일(day) 코드의 **정확한 라벨은 경기데이터드림 메타(코드북) 확인 필요**.

### 전체 집계 결과 (analyze_spending.py → data/spending_analysis.json, 2026-06-29 실행)
- 규모: **2026.01~03, 48파일, 5,130만 행, 총 44.0조원 / 10.5억 건** (집계 ~3분)
- 업종 대분류 비중: 생활서비스 30.2% · 미디어/통신 24.5% · 소매/유통 24.0% · 음식 9.3% · 의료/건강 7.8%
- 연령: age 04~07 구간이 소비의 84% (라벨 미확정)
- 성별: M 50.3 / F 49.7
- 중분류 TOP: 인터넷쇼핑·전문서비스·종합소매점·세탁/가사·일반병원·연료판매·한식
- ⚠️ **데이터 해석 주의(중요)**:
  1. **성남시 58%(25조) 쏠림** — 가맹점 *소재지* 기준 데이터라 인터넷쇼핑/전문서비스 본사 밀집지(성남 판교)에 집중. "거주자 소비"가 아니라 "가맹점 매출" 관점 → 평균소비 추정 시 보정·명시 필요.
  2. **age·day 코드 한자리/두자리 혼재**(`04` vs `4`) → 정제 필요.
  3. 대분류는 온라인·전문서비스가 큼 → 카드 카테고리(오프라인 생활밀착) 매핑은 **중분류 레벨**(한식·연료판매·커피 등)로 해야 함.
- 산출물: `analyze_spending.py`(전체 스트리밍 집계), `data/spending_analysis.json`(요약 통계).

## 5. 방향성 / 다음 할 일
- **Phase 1 (수정)**: KOSIS 대신(또는 병행) **경기 카드소비 데이터로 평균 소비패턴 기능** 구현.
  - 집계 스크립트: CSV 48개 → `(시군구, 연령, 성별, 업종대분류) → 평균 amt/cnt` 요약 테이블(SQLite/Parquet).
  - `/api/avg-spending?region=&age=&sex=` → 프리필 + 비교 차트.
  - 업종 대/중분류 ↔ `categories_map.py` 카테고리 매핑표 정리.
- **Phase 2**: 오피넷 유가 API (주유 + 최저가 주유소, 위치 입력 도입).
- **Phase 3**: 소상공인 상가정보 (가맹점 지도, SQLite 적재).
- **공통**: 대용량 대비 SQLite 도입, 데이터 출처/표본 한계 표기, `.env` 키 관리.
- **미결정(팀 논의)**: DB(SQLite 시작 권장), 프론트(정적 유지 vs SPA), 위치 단위(시도→시군구→동), 깃 반영 시점/방식.

## 6. 공식 데이터 출처
- 토스페이먼츠 프로모션 API: https://docs.tosspayments.com (`/v1/promotions/card`)
- 오피넷 유가 OpenAPI: https://www.opinet.co.kr/user/custapi/custApiInfo.do
- 소상공인 상가(상권)정보: https://www.data.go.kr/data/15012005/openapi.do
- KOSIS 가계동향(보조): https://kosis.kr/openapi
- 경기 카드소비: 경기데이터드림(신한카드 제공) — 로컬 보유분 사용 중

## 7. Phase 1 완료 (2026-06-29) — 표준 카테고리 + 평균소비
- **표준 카테고리 16개** 도입: `app/category_taxonomy.py` (CANONICAL + card-fighter 154라벨/경기 79중분류 → 표준 매핑 + top_benefit 키워드맵). 기존 임의 12개 폐기.
  - 16개: 음식·외식 / 카페·디저트 / 배달 / 편의점·마트 / 온라인쇼핑 / 패션·뷰티 / 생활·가전·가정 / 주유·자동차 / 대중교통 / 통신·디지털구독 / 의료·약국 / 교육 / 여가·문화 / 여행·숙박 / 금융·공과금 / 해외·면세
  - 제외: 간편결제·적립멤버십·프로모 문구(노이즈).
- **혜택 전처리 재작성**(`build_benefits.py`): 표준 `category_rates` + `covered`(benefit_categories 기반) 산출. 1,563개 중 카테고리율 1,011 / 커버 1,488.
- **추천 재배선**(`recommend.py recommend_profile`): 표준 카테고리의 covered+rate 사용 → 동점 해소, 근거에 표준 카테고리명 표시.
- **경기 소비 정제+집계**(`build_spending_profile.py` → `data/spending_profile.json`): age 2자리 통일, 중분류→표준 매핑(미매핑 0.8%), (연령·성별)별 카테고리 비중. 22개 (age,sex) 조합.
- **평균소비 API/UI**: `/api/spending-meta`, `/api/avg-spending?age=&sex=&budget=`(비중×예산 프리필). UI에 연령·성별·예산 + "또래 평균으로 채우기" + "내 소비 vs 또래 평균" 비교표 추가. `/api/categories`=표준16.
- ⚠️ **남은 한계**: (1) 평균 분포가 가맹점 소재지 기준이라 생활·가전·가정(전문서비스)·온라인 과대, 대중교통·통신 ≈0 — 프리필 해석 주의. (2) age/day 코드 라벨 미확정(코드북 필요). (3) 생활·가전·가정이 catch-all로 큼. (4) 혜택율 원본값이라 순이득 과대추정 가능(보정은 팀).
- 신규 파일: `app/category_taxonomy.py`, `app/spending.py`, `build_spending_profile.py`, `data/spending_profile.json`. (구 `app/categories_map.py`는 미사용)
- **다음(Phase 2)**: 오피넷 유가 API — 주유·자동차 카테고리에 최저가 주유소 결합, 위치(시도) 입력 도입.

## 8. Phase 2·3·4 완료 (2026-06-29) — 공공데이터 통합
구조 방침: 외부 키/대용량 미보유 → **샘플 데이터 + 환경변수 키(있으면 live)** 패턴(토스와 동일). 팀이 키만 꽂으면 실데이터 전환.

- **Phase 2 — 오피넷 유가** (`app/opinet.py`, `data/sample_fuel.json`, `/api/fuel?sido=`)
  - 시도 평균 유가 + 시도 최저가 주유소 TOP. `OPINET_API_KEY` 설정 시 live(avgSidoPrice/lowTop10).
  - UI ④ 패널: 주유·자동차 지출>0 이면 경기 평균가 + 최저가 주유소 + "최저가 주유소 × 1위 카드 주유할인" 결합 메시지.
- **Phase 3 — 소상공인 상가** (`app/markets.py`, `build_sample_markets.py` → `data/sample_markets.json` 270곳, `/api/markets?region=&category=`, `/api/regions`)
  - 지역(시군구)별 표준 카테고리 가맹점 수 + 샘플 목록. `DATAGO_API_KEY`(data.go.kr 15012005)로 실데이터 전환 예정(대용량 적재 파이프라인 필요).
  - UI ⑤ 패널: 선택 지역 가맹점 분포, 1위 카드가 혜택 주는 카테고리에 ✓ 표시.
- **Phase 4 — 통합/문서화**: `.env.example`에 OPINET/DATAGO 키 추가, README/ROADMAP/WORKLOG 갱신, 전 엔드포인트 검증.
- **전체 데이터 축(완성)**: 크롤링(card-gorilla) · API(토스 live) · 공공①(경기 카드소비, 평균/추천) · 공공②(오피넷 유가, sample) · 공공③(상가, sample).
- ⚠️ 유가·상가는 **샘플**이며 실 키 연동 시 live. 상가 실데이터는 대용량 → SQLite 적재 필요(미구현).
- 신규 파일: `app/opinet.py`, `app/markets.py`, `build_sample_markets.py`, `data/sample_fuel.json`, `data/sample_markets.json`.

### 전체 API 목록
`/api/categories`(표준16) · `/api/spending-meta` · `/api/avg-spending` · `/api/recommend` · `/api/recommend-profile` · `/api/promotions` · `/api/card/{idx}` · `/api/regions` · `/api/fuel` · `/api/markets` · `/api/health`

### 다시 빌드/실행 (요약)
```
# 데이터 갱신 시
python build_benefits.py          # card_detail → 표준 혜택율
python build_spending_profile.py  # 경기 소비 → 연령·성별 프로필 (~2분)
python build_sample_markets.py    # 상가 샘플
# 실행
.\.venv\Scripts\python.exe -m uvicorn app.main:app --port 8100
```

## 9. 월 할인한도 반영 (2026-06-29)
카드 혜택의 **월 할인한도**를 추정 이득에 반영(기존 무한정 적용 → 과대추정 해결).
- 한도는 `card_detail.key_benefit` 자유텍스트에 있음(표현 제각각·전월실적 구간별·이용금액한도 혼재) → **100% 파싱 불가**.
- **베스트에포트 파서**(`build_benefits.py parse_monthly_cap`): "월 N원 (할인)한도/캐시백", 한글숫자("1만5천") 처리. 신뢰범위 월 1,000~50,000원, '이용/건당/ℓ' 문맥 제외, 카드합산 ≤80,000 클램프. → **460개 카드(29%)** 한도 추출.
- 적용(`recommend.py`): `net = min(gross, 한도) − 월연회비`. 한도 미파악 카드는 **기본 가정 30,000원/월**. `cap_source`(card/default)·`est_uncapped`·`monthly_cap` 출력, UI에 "월 한도 N원(카드명시/기본가정)" 표기 + 한도 적용 시 배지.
- 효과: 상위 추천 순이득 약 21만원대 → **5~8만원대**로 현실화.
- ⚠️ 한계: 71% 카드는 한도 미파악(기본값), 전월실적 구간별 정확값·카테고리별 개별한도는 미반영. 정밀화하려면 key_benefit 구조화 파싱 또는 수기 보정 필요.

## 남은 과제 (실서비스화)
- 실 키/실데이터 연동(오피넷·상가·KOSIS), 상가 대용량 → SQLite, age/day 코드북 확정.
- 추천 혜택율 보정(팀), 가맹점 소재지 편향 보정, 위치 단위 세분화(시군구→동), 깃 반영·배포.
