# Card-Reco 로드맵 (약 2개월)

> **목표**: 공공 데이터 + 웹 크롤링을 활용한 서비스.
> **컨셉**: 내 소비패턴을 입력하면, 카드 혜택·실시간 프로모션·공공데이터(평균소비·유가·상권)를 종합해
> "나에게 가장 이득인 카드 + 어디서 어떻게 쓰면 되는지"까지 알려주는 소비 코치.

## 데이터 축 (크롤링 1 + API 1 + 공공데이터 3)

| 축 | 출처 | 형태 | 상태 |
|----|------|------|------|
| 크롤링 | card-gorilla (`card-fighter`) | 스크래핑 | ✅ 완료 |
| 결제 프로모션 | 토스페이먼츠 `/v1/promotions/card` | 공식 API(키) | ✅ 완료(live) |
| 공공① 평균소비 | 경기 카드소비(신한, 로컬) ※KOSIS 대체 | CSV 48개 | ✅ Phase 1 (집계+프리필) |
| 공공② 유가 | 한국석유공사 오피넷 | OpenAPI(키) | ✅ Phase 2 (sample, 키 대기) |
| 공공③ 상권 | 소상공인시장진흥공단 상가정보 | OpenAPI/다운로드 | ✅ Phase 3 (sample, 키 대기) |

> 진행 상태(2026-06-29): Phase 1~4 골격 완성. 오피넷·상가는 **샘플 데이터**로 동작하며 키 설정 시 live 전환. 상세는 `WORKLOG.md` §7~8.

### 공식 출처 링크
- 오피넷 유가 OpenAPI: https://www.opinet.co.kr/user/custapi/custApiInfo.do (API: OilSidoAvgPrice 시도평균, OilTop10Price 최저가TOP, OilALLStation 주유소위치 등 / 무료, 공사 발급 Key 필요)
- 한국석유공사 전국 주유소 평균가격(공공데이터포털): https://www.data.go.kr/data/15150932/openapi.do
- 소상공인 상가(상권)정보 API: https://www.data.go.kr/data/15012005/openapi.do (상호·주소·업종 대/중/소분류·위경도. 출처: 국세청/카드사)
- KOSIS 공유서비스(OpenAPI): https://kosis.kr/openapi — 가계동향 "가구당 월평균 소비지출"(소득분위·연령별)

## 아키텍처 진화 (서비스 확장 대비)

```
data_sources/            # 공공데이터별 수집·정규화 모듈 (소스 1개 = 폴더 1개)
  kosis/    opinet/    sangga/
app/
  ingest/   # 수집 스크립트 (배치) → 정규화 저장
  store/    # SQLite (상권 등 대용량) + JSON (소형)
  services/ # recommend, fuel, market 등 도메인 로직
  main.py   # FastAPI 라우터
static/ 또는 frontend/   # 화면 (규모 커지면 별도 SPA 검토)
```
- 현재 JSON 파일 → **상권(수십만 건)은 SQLite로**, 소형 데이터는 JSON 유지.
- 각 소스는 "수집(ingest) → 정규화 → 서비스에서 조회" 동일 패턴.

## 단계별 계획

### Phase 1 — 평균소비(가계동향) · 1~2주  ⭐먼저
- KOSIS에서 연령·소득분위별 **월평균 소비지출(항목별)** 확보 → `data/avg_spending.json`
- 입력 폼 **자동 프리필**(또래 평균) + *"내 소비 vs 평균"* 비교 차트
- 산출물: `data_sources/kosis/`, `/api/avg-spending`, 비교 UI
- 가치: 진입장벽↓ + 분석 인사이트 → 추천 설득력↑

### Phase 2 — 오피넷 유가 · 2~3주
- 오피넷 Key 발급 → 시도/시군구 평균가 + 최저가 주유소 TOP
- **위치(시/도) 입력** 도입 → 주유 카테고리 추천에 "내 지역 최저가 주유소 + 카드할인" 결합
- 산출물: `data_sources/opinet/`, `/api/fuel`, 주유 결과 카드에 주유소 정보
- 가치: 실시간 공공 API 데모 + 구체적 절약 스토리

### Phase 3 — 소상공인 상권정보 · 3~4주
- 상가 데이터(대용량) → **SQLite 적재** + 인덱스(업종/지역)
- *"내 동네에서 이 카드 혜택 쓸 수 있는 가맹점"* 지도/개수 (카테고리 ↔ 업종 매핑)
- 산출물: `data_sources/sangga/`, `/api/markets`, 지도 화면
- 가치: 위치 기반 + 시각화로 발표 임팩트

### Phase 4 — 통합·배포·발표 · 마무리 1~2주
- DB/캐시 정리, 배치 갱신(주기적 수집), 대시보드
- 배포(서버/Vercel) + 발표 자료(아키텍처·데이터흐름·데모)

## 정해야 할 것 (팀 논의)
- DB: SQLite로 시작(권장) vs 처음부터 Postgres
- 프론트: 정적 HTML 유지 vs SPA(React 등) 전환 시점
- 위치 입력 단위: 시/도 → 시군구 → 동
- 배포 방식 / 키 관리(.env, 절대 커밋 금지)
- 깃: card-reco 자체 레포 신설 vs card-fighter 포함 (현재 "로컬만")
