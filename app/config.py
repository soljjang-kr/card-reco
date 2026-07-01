"""환경설정 로드 (.env)"""
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

# card-reco/app/config.py -> card-reco -> icb10proj2
_ROOT = Path(__file__).resolve().parent.parent          # card-reco/
_PROJ = _ROOT.parent                                     # icb10proj2/

TOSS_SECRET_KEY = os.getenv("TOSS_SECRET_KEY", "").strip()
TOSS_API_BASE = os.getenv("TOSS_API_BASE", "https://api.tosspayments.com").rstrip("/")

# card-fighter 의 정제된 카드 목록
CARDS_PATH = os.getenv("CARDS_PATH", str(_PROJ / "card-fighter" / "cards.json"))

# card-fighter 의 카드별 상세 폴더 (top_benefit / key_benefit 포함)
CARD_DETAIL_DIR = os.getenv("CARD_DETAIL_DIR", str(_PROJ / "card-fighter" / "card_detail"))

SAMPLE_PROMOTIONS = str(_ROOT / "data" / "sample_promotions.json")

# 전처리된 카드별 혜택율 인덱스 (build_benefits.py 산출물)
CARD_BENEFITS_PATH = str(_ROOT / "data" / "card_benefits.json")

# Phase 2 — 오피넷 유가
OPINET_API_KEY = os.getenv("OPINET_API_KEY", "").strip()
OPINET_API_BASE = os.getenv("OPINET_API_BASE", "https://www.opinet.co.kr/api").rstrip("/")
SAMPLE_FUEL = str(_ROOT / "data" / "sample_fuel.json")

# Phase 3 — 소상공인 상가(상권)정보
DATAGO_API_KEY = os.getenv("DATAGO_API_KEY", "").strip()
SAMPLE_MARKETS = str(_ROOT / "data" / "sample_markets.json")
