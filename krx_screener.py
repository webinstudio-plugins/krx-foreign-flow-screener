#!/usr/bin/env python3
"""Bilingual EN/KO South Korea KRX Foreign & Institutional Flow (수급) Screener CLI.

Zero external dependencies (Python 3.9+ stdlib only).
Works out-of-the-box in zero-signup --preview mode (/v1/preview/kr/*), or unlocks
all 2,700+ KOSPI/KOSDAQ tickers live automatically when WEBIN_API_KEY (Polar $19/mo
All-Access) or RAPIDAPI_KEY is configured.

Powered by Webin Studio x402 MCP Gateway v2.9.0:
  https://webinstudio-x402-mcp-gateway.thenthenthen.workers.dev
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Dict, List, Optional, Tuple

DIRECT_BASE_URL = "https://webinstudio-x402-mcp-gateway.thenthenthen.workers.dev"
DEFAULT_RAPIDAPI_HOST = "korea-krx-koscom-asia-financial-intel.p.rapidapi.com"
RAPIDAPI_HUB_URL = "https://rapidapi.com/webinstudioplugins/api/korea-krx-koscom-asia-financial-intel"
POLAR_PRO_URL = "https://buy.polar.sh/polar_cl_97McTbxJFyqKeW2kDPBGeaOxA2OtVDEKLjIZ00KV52K"
USER_AGENT = "webinstudio-krx-foreign-flow-screener/1.0.0 (+https://github.com/webinstudio-plugins/krx-foreign-flow-screener)"


def configure_stdout() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass


def fmt_krw(val: Optional[float], signed: bool = False) -> str:
    if val is None:
        return "-"
    sign = ""
    if val < 0:
        sign = "-"
        val = abs(val)
    elif signed and val > 0:
        sign = "+"
    if val >= 1_000_000_000_000:
        return f"{sign}KRW {val / 1_000_000_000_000:.2f}T"
    if val >= 100_000_000:
        return f"{sign}KRW {val / 100_000_000:.1f}억"
    return f"{sign}KRW {val:,.0f}"


def fmt_usd(val: Optional[float], signed: bool = False) -> str:
    if val is None:
        return "-"
    sign = ""
    if val < 0:
        sign = "-"
        val = abs(val)
    elif signed and val > 0:
        sign = "+"
    if val >= 1_000_000_000:
        return f"{sign}${val / 1_000_000_000:.2f}B"
    if val >= 1_000_000:
        return f"{sign}${val / 1_000_000:.2f}M"
    if val >= 1_000:
        return f"{sign}${val / 1_000:.1f}K"
    return f"{sign}${val:,.2f}"


def fmt_shares(val: Optional[float], signed: bool = False) -> str:
    if val is None:
        return "-"
    prefix = "+" if signed and val > 0 else ""
    return f"{prefix}{val:,.0f}"


def fmt_pct(val: Optional[float], signed: bool = False) -> str:
    if val is None:
        return "-"
    prefix = "+" if signed and val > 0 else ""
    return f"{prefix}{val:.2f}%"


def display_width(text: str) -> int:
    """Compute approximate terminal display width accounting for Hangul/CJK wide glyphs."""
    width = 0
    for ch in text:
        code = ord(ch)
        if (
            0xAC00 <= code <= 0xD7A3
            or 0x1100 <= code <= 0x11FF
            or 0x3130 <= code <= 0x318F
            or 0x4E00 <= code <= 0x9FFF
        ):
            width += 2
        else:
            width += 1
    return width


def pad_cell(text: str, target_width: int) -> str:
    pad = max(0, target_width - display_width(text))
    return text + (" " * pad)


def render_table(headers: List[str], rows: List[List[str]]) -> str:
    widths = [display_width(h) for h in headers]
    for row in rows:
        for i, cell in enumerate(row):
            if i < len(widths):
                widths[i] = max(widths[i], display_width(cell))
    sep = "+-" + "-+-".join("-" * w for w in widths) + "-+"
    lines = [
        sep,
        "| " + " | ".join(pad_cell(h, widths[i]) for i, h in enumerate(headers)) + " |",
        sep,
    ]
    if not rows:
        lines.append("| " + pad_cell("No rows returned", len(sep) - 4) + " |")
    else:
        for row in rows:
            padded = [
                pad_cell(row[i] if i < len(row) else "", widths[i])
                for i in range(len(headers))
            ]
            lines.append("| " + " | ".join(padded) + " |")
    lines.append(sep)
    return "\n".join(lines)


class KrxApiClient:
    """Zero-dependency HTTP client for Webin Studio Korea KRX v2 APIs."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        rapidapi_key: Optional[str] = None,
        rapidapi_host: Optional[str] = None,
        base_url: str = DIRECT_BASE_URL,
        force_preview: bool = False,
        timeout: int = 25,
    ) -> None:
        self.api_key = (api_key or os.environ.get("WEBIN_API_KEY") or "").strip()
        self.rapidapi_key = (rapidapi_key or os.environ.get("RAPIDAPI_KEY") or "").strip()
        self.rapidapi_host = (
            rapidapi_host or os.environ.get("RAPIDAPI_HOST") or DEFAULT_RAPIDAPI_HOST
        ).strip()
        self.base_url = base_url.rstrip("/")
        self.force_preview = force_preview
        self.timeout = timeout

    @property
    def auth_mode(self) -> str:
        if self.force_preview:
            return "preview"
        if self.api_key:
            return "webin_api_key"
        if self.rapidapi_key:
            return "rapidapi"
        return "preview"

    def build_request(self, endpoint: str, params: Dict[str, Any]) -> Tuple[str, Dict[str, str]]:
        clean_params = {k: str(v) for k, v in params.items() if v is not None and str(v) != ""}
        qs = urllib.parse.urlencode(clean_params)
        mode = self.auth_mode
        headers = {
            "Accept": "application/json",
            "User-Agent": USER_AGENT,
        }

        if mode == "preview":
            path = f"/v1/preview/kr/{endpoint.lstrip('/')}"
            url = f"{self.base_url}{path}"
        elif mode == "webin_api_key":
            path = f"/v1/kr/{endpoint.lstrip('/')}"
            url = f"{self.base_url}{path}"
            headers["X-Webin-Api-Key"] = self.api_key
        else:
            path = f"/v1/kr/{endpoint.lstrip('/')}"
            url = f"https://{self.rapidapi_host}{path}"
            headers["X-RapidAPI-Key"] = self.rapidapi_key
            headers["X-RapidAPI-Host"] = self.rapidapi_host

        if qs:
            url = f"{url}?{qs}"
        return url, headers

    def get(self, endpoint: str, params: Dict[str, Any]) -> Tuple[Dict[str, Any], Dict[str, Any]]:
        url, headers = self.build_request(endpoint, params)
        req = urllib.request.Request(url, headers=headers, method="GET")
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                raw = json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", errors="replace")[:400]
            raise RuntimeError(f"HTTP {exc.code} from {url}: {body}") from exc
        except urllib.error.URLError as exc:
            raise RuntimeError(f"Network error contacting {url}: {exc.reason}") from exc

        payload = raw.get("sample") if isinstance(raw, dict) and isinstance(raw.get("sample"), dict) else raw
        return payload, raw


def company_label(payload: Dict[str, Any]) -> str:
    ko = payload.get("companyNameKo") or ""
    en = payload.get("companyNameEn") or ""
    ticker = payload.get("ticker") or "-"
    if ko and en:
        return f"{ticker} {ko} ({en})"
    return f"{ticker} {ko or en}".strip()


def print_upgrade_footer(client: KrxApiClient, requested_query: Optional[str], payload: Dict[str, Any]) -> None:
    if client.auth_mode != "preview":
        return
    returned_ticker = str(payload.get("ticker") or "")
    mismatch_note = ""
    if requested_query and requested_query.strip().lower() not in {
        "005930",
        "samsung",
        "samsung electronics",
        "삼성전자",
    } and returned_ticker == "005930":
        mismatch_note = (
            f"Note: Free zero-signup /v1/preview/kr/* serves a live Samsung Electronics (005930) sample "
            f"(requested '{requested_query}').\n"
        )
    print(
        f"\n[Preview Mode] {mismatch_note}"
        "Set WEBIN_API_KEY or RAPIDAPI_KEY to query all 2,700+ KOSPI/KOSDAQ stocks (e.g. SK하이닉스 000660, 현대차 005380, NAVER 035420) up to 60D/120D live:"
    )
    print(f"  - Polar $19/mo All-Access Pro Key (WEBIN_API_KEY): {POLAR_PRO_URL}")
    print(f"  - RapidAPI Korea KRX Hub ($0/$29/$99/$249):        {RAPIDAPI_HUB_URL}")


def format_flow(payload: Dict[str, Any], lang: str = "en") -> str:
    c5 = payload.get("cumulative5D") or {}
    c20 = payload.get("cumulative20D") or {}
    title = (
        f"=== KRX 외국인·기관 수급 (Investor Flow): {company_label(payload)} | {payload.get('exchange', 'KRX')} ==="
        if lang == "ko"
        else f"=== KRX Foreign/Inst Investor Flow (수급): {company_label(payload)} | {payload.get('exchange', 'KRX')} ==="
    )
    lines = [
        title,
        (
            f"Signal: {payload.get('flowSignal', '-')} | "
            f"Close: {fmt_krw(payload.get('closePriceKrw'))} | "
            f"Foreign Ownership: {fmt_pct(payload.get('latestForeignOwnershipPct'))} | "
            f"Foreign Streak: {payload.get('foreignStreakDays', 0)}d | "
            f"USD/KRW: {payload.get('usdKrwRate', '-')}"
        ),
        (
            f"5D Cum  -> Foreign: {fmt_shares(c5.get('foreignNetShares'), True)} sh ({fmt_usd(c5.get('estimatedForeignNetUsd'), True)}) | "
            f"Inst: {fmt_shares(c5.get('institutionalNetShares'), True)} sh ({fmt_usd(c5.get('estimatedInstitutionalNetUsd'), True)})"
        ),
        (
            f"20D Cum -> Foreign: {fmt_shares(c20.get('foreignNetShares'), True)} sh ({fmt_usd(c20.get('estimatedForeignNetUsd'), True)}) | "
            f"Inst: {fmt_shares(c20.get('institutionalNetShares'), True)} sh ({fmt_usd(c20.get('estimatedInstitutionalNetUsd'), True)})"
        ),
    ]
    rows: List[List[str]] = []
    for d in payload.get("dailyFlow") or []:
        rows.append([
            str(d.get("date") or "-"),
            fmt_krw(d.get("closePriceKrw")),
            fmt_shares(d.get("foreignNetShares"), signed=True),
            fmt_shares(d.get("institutionalNetShares"), signed=True),
            fmt_shares(d.get("retailNetShares"), signed=True),
            fmt_pct(d.get("foreignOwnershipPct")),
        ])
    headers = (
        ["일자", "종가", "외국인(주)", "기관(주)", "개인(주)", "외국인보유%"]
        if lang == "ko"
        else ["Date", "Close", "Foreign (sh)", "Inst (sh)", "Retail (sh)", "Foreign%"]
    )
    lines.append(render_table(headers, rows))
    return "\n".join(lines)


def format_quote(payload: Dict[str, Any], lang: str = "en") -> str:
    q = payload.get("quote") or {}
    v = payload.get("valuation") or {}
    header = (
        f"=== KRX 실시간 시세·밸류에이션: {company_label(payload)} | {payload.get('exchange', 'KRX')} ==="
        if lang == "ko"
        else f"=== KRX Live Quote & Valuation: {company_label(payload)} | {payload.get('exchange', 'KRX')} ==="
    )
    rows = [
        ["Close Price / 종가", f"{fmt_krw(q.get('closePriceKrw'))} ({fmt_usd(q.get('closePriceUsd'))})"],
        ["Change / 등락", f"{fmt_shares(q.get('changeKrw'), True)} KRW ({fmt_pct(q.get('changePct'), True)}) [{q.get('direction', '-')}]"],
        ["Volume / 거래량", fmt_shares(q.get("tradingVolume"))],
        ["Market Cap / 시가총액", f"{v.get('marketCapDisplay') or fmt_krw(v.get('marketCapKrw'))} ({fmt_usd(v.get('marketCapUsd'))})"],
        ["PER / PBR", f"PER {v.get('per', '-')}x | PBR {v.get('pbr', '-')}x"],
        ["EPS / BPS / Div Yield", f"EPS {fmt_krw(v.get('epsKrw'))} | BPS {fmt_krw(v.get('bpsKrw'))} | Div {fmt_pct(v.get('dividendYieldPct'))}"],
        ["Foreign Ownership / 외국인", fmt_pct(v.get("foreignOwnershipPct"))],
        ["52W Range", f"{fmt_krw(v.get('low52WeekKrw'))} - {fmt_krw(v.get('high52WeekKrw'))}"],
        ["Analyst Target / 목표주가", f"{fmt_krw(v.get('consensusTargetPriceKrw'))} ({fmt_usd(v.get('consensusTargetPriceUsd'))}) | Rating {v.get('consensusRating', '-')}"],
    ]
    return "\n".join([
        header,
        f"Status: {q.get('marketStatus', '-')} | Traded At: {q.get('localTradedAt', '-')} | USD/KRW: {payload.get('usdKrwRate', '-')}",
        render_table(["Metric", "Value"], rows),
    ])


def format_financials(payload: Dict[str, Any], lang: str = "en") -> str:
    q_latest = payload.get("quarterlyLatestSummary") or (payload.get("quarterly") or {}).get("latestSummary") or {}
    a_latest = (payload.get("annual") or {}).get("latestSummary") or {}
    header = (
        f"=== KRX GAAP 재무제표: {company_label(payload)} | {payload.get('exchange', 'KRX')} ==="
        if lang == "ko"
        else f"=== KRX Bilingual GAAP Financials: {company_label(payload)} | {payload.get('exchange', 'KRX')} ==="
    )
    rows: List[List[str]] = []
    for label, summary in [("Annual Latest", a_latest), ("Quarterly Latest", q_latest)]:
        if not summary:
            continue
        rows.append([
            f"{label} ({summary.get('periodLabel') or summary.get('periodKey') or '-'})",
            f"{fmt_krw(summary.get('revenueKrw'))} ({fmt_usd(summary.get('revenueUsd'))})",
            f"{fmt_krw(summary.get('operatingIncomeKrw'))} ({fmt_pct(summary.get('operatingMarginPct'))})",
            fmt_krw(summary.get("netIncomeKrw")),
            fmt_pct(summary.get("roePct")),
            fmt_pct(summary.get("debtRatioPct")),
            fmt_krw(summary.get("epsKrw")),
        ])
    return "\n".join([
        header,
        f"USD/KRW Rate: {payload.get('usdKrwRate', '-')}",
        render_table(["Period", "Revenue", "Op Income (Mgn)", "Net Income", "ROE", "Debt Ratio", "EPS"], rows),
    ])


def format_ohlcv(payload: Dict[str, Any], lang: str = "en") -> str:
    s = payload.get("summary") or {}
    header = (
        f"=== KRX 일봉 OHLCV: {company_label(payload)} | {payload.get('exchange', 'KRX')} ==="
        if lang == "ko"
        else f"=== KRX Daily OHLCV Candlesticks: {company_label(payload)} | {payload.get('exchange', 'KRX')} ==="
    )
    lines = [
        header,
        (
            f"Range: {s.get('oldestDate', '-')} -> {s.get('latestDate', '-')} | "
            f"Close: {fmt_krw(s.get('latestCloseKrw'))} ({fmt_usd(s.get('latestCloseUsd'))}) | "
            f"Return: {fmt_pct(s.get('periodReturnPct'), True)} | "
            f"High/Low: {fmt_krw(s.get('periodHighKrw'))} / {fmt_krw(s.get('periodLowKrw'))}"
        ),
    ]
    rows: List[List[str]] = []
    for c in payload.get("candles") or []:
        rows.append([
            str(c.get("date") or "-"),
            fmt_shares(c.get("open")),
            fmt_shares(c.get("high")),
            fmt_shares(c.get("low")),
            fmt_shares(c.get("close")),
            fmt_usd(c.get("closeUsd")),
            fmt_pct(c.get("changePct"), True),
            fmt_shares(c.get("volume")),
        ])
    lines.append(
        render_table(["Date", "Open", "High", "Low", "Close(KRW)", "Close(USD)", "Chg%", "Volume"], rows)
    )
    return "\n".join(lines)


def normalize_krx_query(raw: str) -> str:
    """Zero-pad pure numeric KRX tickers (e.g. PowerShell passing 5930 -> 005930)."""
    q = raw.strip()
    if q.isdigit() and 1 <= len(q) < 6:
        return q.zfill(6)
    return q


def cmd_scan(client: KrxApiClient, args: argparse.Namespace) -> int:
    tickers = [normalize_krx_query(t) for t in args.tickers.split(",") if t.strip()]
    if not tickers:
        print("Error: --tickers must specify at least one ticker.", file=sys.stderr)
        return 2

    results: List[Dict[str, Any]] = []
    rows: List[List[str]] = []
    for query in tickers:
        payload, _ = client.get("investor-flow", {"query": query, "days": args.days})
        results.append({"requested": query, "data": payload})
        c5 = payload.get("cumulative5D") or {}
        rows.append([
            query,
            str(payload.get("ticker") or "-"),
            str(payload.get("companyNameKo") or payload.get("companyNameEn") or "-"),
            fmt_krw(payload.get("closePriceKrw")),
            str(payload.get("flowSignal") or "-"),
            fmt_usd(c5.get("estimatedForeignNetUsd"), signed=True),
            fmt_usd(c5.get("estimatedInstitutionalNetUsd"), signed=True),
            fmt_pct(payload.get("latestForeignOwnershipPct")),
        ])

    if args.json:
        print(json.dumps({"authMode": client.auth_mode, "scanned": results}, indent=2, ensure_ascii=False))
    else:
        print(f"=== KRX Multi-Ticker Foreign/Inst Flow Scan ({len(tickers)} symbols) [mode={client.auth_mode}] ===")
        print(
            render_table(
                ["Query", "Ticker", "Name", "Close", "Signal", "5D Foreign$", "5D Inst$", "Foreign%"],
                rows,
            )
        )
        print_upgrade_footer(client, tickers[-1], results[-1]["data"] if results else {})
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="krx_screener.py",
        description="Bilingual EN/KO KRX Foreign & Institutional Flow (수급), Quote, GAAP Financials & OHLCV CLI.",
    )
    parser.add_argument("--preview", action="store_true", help="Force free zero-signup /v1/preview/kr/* mode")
    parser.add_argument("--api-key", default=None, help="Webin Studio Pro API Key (or set WEBIN_API_KEY)")
    parser.add_argument("--rapidapi-key", default=None, help="RapidAPI Key (or set RAPIDAPI_KEY)")
    parser.add_argument("--rapidapi-host", default=None, help="Override RapidAPI host header")
    parser.add_argument("--base-url", default=DIRECT_BASE_URL, help="Override API origin URL")
    parser.add_argument("--lang", choices=["en", "ko"], default="en", help="Table header language (en or ko)")
    parser.add_argument("--timeout", type=int, default=25, help="HTTP timeout in seconds")
    parser.add_argument("--json", action="store_true", help="Print raw JSON output")

    sub = parser.add_subparsers(dest="command", required=True)

    p_flow = sub.add_parser("flow", help="Foreign, Institutional & Retail net flow (외국인/기관/개인 수급)")
    p_flow.add_argument("query", help="6-digit ticker, Korean name, or English name (e.g. 005930, SK하이닉스, Samsung)")
    p_flow.add_argument("--days", type=int, default=20, help="Trading days (up to 60 in paid mode)")

    p_quote = sub.add_parser("quote", help="Live KRX quote, KRW/USD valuation, PER/PBR & consensus target")
    p_quote.add_argument("query", help="Ticker or company name (e.g. Samsung, 005930, 현대차)")

    p_fin = sub.add_parser("financials", help="Annual & quarterly bilingual GAAP financials")
    p_fin.add_argument("query", help="Ticker or company name (e.g. 000660, 005930)")
    p_fin.add_argument("--period", choices=["both", "annual", "quarter"], default="both")

    p_ohlcv = sub.add_parser("ohlcv", help="Multi-day daily OHLCV candlesticks with USD conversion")
    p_ohlcv.add_argument("query", help="Ticker or company name (e.g. 005930)")
    p_ohlcv.add_argument("--days", type=int, default=30, help="Trading days (up to 120 in paid mode)")

    p_scan = sub.add_parser("scan", help="Batch scan multiple KRX tickers for foreign/institutional flow")
    p_scan.add_argument("--tickers", required=True, help="Comma-separated tickers/names (e.g. 005930,000660,005380,035420)")
    p_scan.add_argument("--days", type=int, default=20, help="Trading days per ticker")

    return parser


def main(argv: Optional[List[str]] = None) -> int:
    configure_stdout()
    parser = build_parser()
    args = parser.parse_args(argv)
    client = KrxApiClient(
        api_key=args.api_key,
        rapidapi_key=args.rapidapi_key,
        rapidapi_host=args.rapidapi_host,
        base_url=args.base_url,
        force_preview=args.preview,
        timeout=args.timeout,
    )

    try:
        if args.command == "scan":
            return cmd_scan(client, args)

        if args.command == "flow":
            q = normalize_krx_query(args.query)
            payload, raw = client.get("investor-flow", {"query": q, "days": args.days})
            out = format_flow(payload, lang=args.lang)
        elif args.command == "quote":
            q = normalize_krx_query(args.query)
            payload, raw = client.get("quote", {"query": q})
            out = format_quote(payload, lang=args.lang)
        elif args.command == "financials":
            q = normalize_krx_query(args.query)
            payload, raw = client.get("financials", {"query": q, "period": args.period})
            out = format_financials(payload, lang=args.lang)
        elif args.command == "ohlcv":
            q = normalize_krx_query(args.query)
            payload, raw = client.get("ohlcv", {"query": q, "days": args.days})
            out = format_ohlcv(payload, lang=args.lang)
        else:
            parser.error(f"Unknown command: {args.command}")
            return 2

        if args.json:
            print(json.dumps(raw, indent=2, ensure_ascii=False))
        else:
            print(out)
            print_upgrade_footer(client, getattr(args, "query", None), payload)
        return 0
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
