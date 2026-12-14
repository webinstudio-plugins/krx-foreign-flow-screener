# KRX Foreign & Institutional Flow Screener (`krx_screener.py`)

[![CI](https://github.com/webinstudio-plugins/krx-foreign-flow-screener/actions/workflows/ci.yml/badge.svg)](https://github.com/webinstudio-plugins/krx-foreign-flow-screener/actions/workflows/ci.yml)
[![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-3776ab)](https://www.python.org/)
[![Zero Dependencies](https://img.shields.io/badge/dependencies-stdlib--only-10b981)](./krx_screener.py)
[![RapidAPI Korea KRX](https://img.shields.io/badge/RapidAPI-Korea_KRX_API-0055da)](https://rapidapi.com/webinstudioplugins/api/korea-krx-koscom-asia-financial-intel)
[![Polar Pro Key](https://img.shields.io/badge/All--Access_Pro_Key-%2419%2Fmo-6366f1)](https://buy.polar.sh/polar_cl_97McTbxJFyqKeW2kDPBGeaOxA2OtVDEKLjIZ00KV52K)

Bilingual **EN/KO** zero-dependency Python CLI for tracking **South Korea KRX (KOSPI / KOSDAQ)** daily **Foreigner / Institutional / Retail net buying flow (외국인·기관·개인 수급)**, live KRW/USD quotes & valuation multiples, GAAP financials, and daily OHLCV candlesticks.

**Zero `pip install`. Zero signup.** Runs immediately out-of-the-box via free live `/v1/preview/kr/*` endpoints, and unlocks all **2,700+ KOSPI/KOSDAQ stocks** (6-digit ticker, Korean name, or English name) automatically when `WEBIN_API_KEY` or `RAPIDAPI_KEY` is set.

---

## 2-Second Quickstart (Zero Signup)

```bash
git clone https://github.com/webinstudio-plugins/krx-foreign-flow-screener.git
cd krx-foreign-flow-screener

# 1. Foreign / Institutional / Retail investor flow (수급)
python krx_screener.py flow 005930
python krx_screener.py --lang ko flow SK하이닉스

# 2. Live KRW + USD quote, PER/PBR, foreign ownership & analyst target
python krx_screener.py quote Samsung

# 3. Bilingual GAAP financials (Revenue, Op Margin, ROE, Debt Ratio, EPS)
python krx_screener.py financials 000660

# 4. Daily OHLCV candlesticks with live USD conversion
python krx_screener.py ohlcv 005930

# 5. Multi-ticker foreign/institutional flow batch scan
python krx_screener.py scan --tickers 005930,000660,005380,035420
```

Pipe structured JSON directly to `jq` or pandas with `--json`:

```bash
python krx_screener.py --json flow 005930 | jq '.sample.cumulative5D'
```

---

## 한국어 요약 (Korean Quick Guide)

- **외국인·기관·개인 일별 수급 (`flow`):** 5일/20일 누적 순매수(주·USD 환산), 외국인 연속 매수/매도 일수, 외국인 보유 비중, `FOREIGN_INST_DOUBLE_BUY / DOUBLE_SELL` 자동 시그널 제공.
- **실시간 시세·밸류에이션 (`quote`):** 원화/달러 동시 종가, 시가총액, PER·PBR·EPS·BPS·배당수익률·애널리스트 목표주가.
- **재무제표 (`financials`) 및 일봉 (`ohlcv`):** 연간/분기 GAAP 재무 요약 및 최대 120일 OHLCV 일봉 캔들.
- **무료 체험 vs 전체 2,700+ 종목 잠금 해제:** 키 없이 실행하면 삼성전자(`005930`) 실시간 프리뷰 데이터를 즉시 확인할 수 있으며, `WEBIN_API_KEY` 또는 `RAPIDAPI_KEY`를 설정하면 `SK하이닉스`, `현대차`, `NAVER` 등 코스피·코스닥 전 종목을 무제한 조회합니다.

---

## Unlock All 2,700+ KOSPI/KOSDAQ Tickers

| Mode | Environment Variable | What You Unlock | Link |
| :--- | :--- | :--- | :--- |
| **Zero-Signup Preview (Default)** | *(none)* | Live cached Samsung Electronics (`005930`) flow/quote/financials/OHLCV sample | Built-in |
| **Polar All-Access Pro Key** | `WEBIN_API_KEY=WEBIN_API_...` | **$19/mo unlimited** across all 46 x402 Gateway APIs (all 2,700+ KRX tickers, up to 60D flow / 120D OHLCV) **+ SEC EDGAR API** | [Get Pro Key on Polar.sh](https://buy.polar.sh/polar_cl_97McTbxJFyqKeW2kDPBGeaOxA2OtVDEKLjIZ00KV52K) |
| **RapidAPI Hub** | `RAPIDAPI_KEY=...` | `$0` Basic / `$29` Pro / `$99` Ultra / `$249` Mega credit-card plans | [Subscribe on RapidAPI](https://rapidapi.com/webinstudioplugins/api/korea-krx-koscom-asia-financial-intel) |
| **Autonomous Agents (`x402` / MCP)** | `POST /mcp` or `PAYMENT-SIGNATURE` | `$0.003–$0.005` Base Mainnet USDC per call | [Gateway Docs](https://webinstudio-x402-mcp-gateway.thenthenthen.workers.dev/) |

```bash
export WEBIN_API_KEY="WEBIN_API_..."
python krx_screener.py scan --tickers 005930,000660,005380,035420 --days 20
```

---

## Development & Tests

```bash
python -m unittest discover -s tests -v
```

Maintained by **Webin Studio** (`support@webinstudio.co.kr`) — [Product Portal](https://webinstudio-plugins.github.io/webin-studio-products/).
