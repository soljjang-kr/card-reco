# Card-Reco — 실시간 프로모션 기반 카드 추천 (로컬 데모)

소비 카테고리와 결제 금액을 입력하면, **card-fighter 의 상시 카드 혜택**과 **토스페이먼츠의 실시간 프로모션(즉시할인·무이자)**을 합쳐 가장 유리한 카드를 추천하는 데모.

> card-fighter 깃과 **별개의 로컬 프로젝트**입니다. (별도 폴더, 자체 git 없음)

## 데이터 두 갈래

| 출처 | 내용 | 단위 | 합법성 |
|------|------|------|--------|
| **card-fighter** (`cards.json`) | 개별 카드 상시 혜택·연회비·카테고리 | 카드 1장 | 공개 데이터 |
| **토스페이먼츠 API** (`GET /v1/promotions/card`) | 즉시할인·무이자 할부 프로모션 | **카드사** | 공식 제휴 API (정식 키) |

토스 데이터는 **카드사(companyCode) 단위**라, card-fighter 카드의 `company` 와 매핑해서 합칩니다.
(매핑 표: [`app/company_codes.py`](app/company_codes.py))

## 추천 로직 (`app/recommend.py`)

```
점수 = 카테고리 상시혜택(+50)
     + 토스 즉시할인 활성(+30 ~ +60, 할인액 비례)
     + 토스 무이자 활성(+15)
```
- 즉시할인 활성 조건: `dueDate` 미만료 · `balance>0` · `minimum ≤ 결제금액 ≤ maximum`
- 무이자 활성 조건: `dueDate` 미만료 · `결제금액 ≥ minimumPaymentAmount`

## 실행

```bash
cd card-reco
python -m venv .venv
.venv\Scripts\activate            # (mac/linux: source .venv/bin/activate)
pip install -r requirements.txt

copy .env.example .env            # 그리고 TOSS_SECRET_KEY 입력 (없으면 샘플로 동작)

uvicorn app.main:app --reload --port 8100
```
→ 브라우저: http://localhost:8100

## API

| 메서드 | 경로 | 설명 |
|--------|------|------|
| GET | `/api/categories` | 카테고리 드롭다운 목록 |
| GET | `/api/promotions` | 토스 프로모션 원본 + 카드사명 라벨 |
| POST | `/api/recommend` | `{category, amount}` → 단일 카테고리 추천 |
| POST | `/api/recommend-profile` | `{spending:{표준카테고리:금액,…}}` → 소비 프로필 종합 분석 추천 |
| GET | `/api/spending-meta` · `/api/avg-spending?age=&sex=&budget=` | 경기 소비 평균 프리필/비교 (Phase 1) |
| GET | `/api/fuel?sido=` | 오피넷 시도 평균유가 + 최저가 주유소 (Phase 2) |
| GET | `/api/regions` · `/api/markets?region=&category=` | 소상공인 상가 가맹점 분포 (Phase 3) |

표준 소비 카테고리(16개)·데이터 매핑·공공데이터 단계는 [`ROADMAP.md`](ROADMAP.md) / 작업 상세는 [`WORKLOG.md`](WORKLOG.md) 참고.
오피넷·상가는 키 없으면 `data/sample_*.json` 으로 동작하고, `OPINET_API_KEY`/`DATAGO_API_KEY` 설정 시 live 전환.

### 소비 프로필 종합 분석 (`recommend_profile`)
영역별 지출을 받아 카드별로 산출:
- **커버리지** = (혜택 매칭된 카테고리 지출) / (총지출) → 점수 기반(×100)
- **전월실적** = 총지출 ≥ `pre_month_money` 충족 여부 (미달 시 ×0.4 감점 + 경고)
- **추정 월 순혜택** = 매칭지출 × 카드 대표율(추정, ≤5%) − 월환산 연회비
- **토스 프로모** = 카드사 실시간 즉시할인(+20)·무이자(+12) 보너스

## 데이터 출처 표시

- 키가 없거나 placeholder면 `data/sample_promotions.json` 으로 동작하고 화면에 **`sample`** 로 표시됩니다.
- 정식 키가 있으면 실제 호출 후 **`live`** 로 표시됩니다.

## ⚠️ 주의

- `TOSS_SECRET_KEY` 는 **절대 깃에 커밋 금지** (`.env` 는 `.gitignore` 처리됨).
- 토스 프로모션은 `dueDate`/`balance` 로 종료되는 한시 데이터 → 운영 시 **주기적 재호출** 필요.
- 카드사 코드↔카드사명 매핑 중 `우리BC→우리카드`, `기업BC→IBK기업은행`, `BC카드→BC 바로카드` 는 **근사 매핑**이라 검수 권장.
