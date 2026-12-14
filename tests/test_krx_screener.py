import io
import json
import os
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

import krx_screener


class FakeHttpResponse:
    def __init__(self, payload: dict, status: int = 200):
        self._raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.status = status

    def read(self) -> bytes:
        return self._raw

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


class TestKrxScreener(unittest.TestCase):
    def test_auth_routing_modes(self):
        with patch.dict(os.environ, {}, clear=True):
            c_prev = krx_screener.KrxApiClient()
            self.assertEqual(c_prev.auth_mode, "preview")
            url, _ = c_prev.build_request("investor-flow", {"query": "005930"})
            self.assertIn("/v1/preview/kr/investor-flow?query=005930", url)

        c_webin = krx_screener.KrxApiClient(api_key="WEBIN_API_DEMO")
        url, headers = c_webin.build_request("quote", {"query": "SK하이닉스"})
        self.assertIn("/v1/kr/quote?query=", url)
        self.assertEqual(headers["X-Webin-Api-Key"], "WEBIN_API_DEMO")

        c_rapid = krx_screener.KrxApiClient(rapidapi_key="RAPID_KEY")
        url, headers = c_rapid.build_request("ohlcv", {"query": "005930", "days": 30})
        self.assertTrue(url.startswith(f"https://{krx_screener.DEFAULT_RAPIDAPI_HOST}/v1/kr/ohlcv"))
        self.assertEqual(headers["X-RapidAPI-Key"], "RAPID_KEY")

    def test_all_subcommands_en_and_ko(self):
        sample_flow = {
            "preview": True,
            "sample": {
                "ok": True,
                "ticker": "005930",
                "companyNameKo": "삼성전자",
                "companyNameEn": "Samsung Electronics",
                "exchange": "KOSPI",
                "closePriceKrw": 175100,
                "usdKrwRate": 1321.4,
                "latestForeignOwnershipPct": 45.86,
                "flowSignal": "FOREIGN_INST_DOUBLE_SELL",
                "foreignStreakDays": -1,
                "cumulative5D": {
                    "foreignNetShares": -7309853,
                    "institutionalNetShares": -3118843,
                    "estimatedForeignNetUsd": -1002220268,
                    "estimatedInstitutionalNetUsd": -428678007,
                },
                "cumulative20D": {
                    "foreignNetShares": -7309853,
                    "institutionalNetShares": -3118843,
                    "estimatedForeignNetUsd": -1002220268,
                    "estimatedInstitutionalNetUsd": -428678007,
                },
                "dailyFlow": [
                    {
                        "date": "2026-12-11",
                        "closePriceKrw": 179500,
                        "foreignNetShares": -5066851,
                        "institutionalNetShares": -1142104,
                        "retailNetShares": 5994203,
                        "foreignOwnershipPct": 45.86,
                    }
                ],
            },
        }
        sample_quote = {
            "preview": True,
            "sample": {
                "ok": True,
                "ticker": "005930",
                "companyNameKo": "삼성전자",
                "companyNameEn": "Samsung Electronics",
                "exchange": "KOSPI",
                "usdKrwRate": 1321.2,
                "quote": {
                    "closePriceKrw": 175100,
                    "closePriceUsd": 132.53,
                    "changeKrw": -800,
                    "changePct": -0.45,
                    "direction": "FALLING",
                    "marketStatus": "OPEN",
                    "localTradedAt": "2026-12-14T14:28:00+09:00",
                    "tradingVolume": 16534668,
                },
                "valuation": {
                    "marketCapDisplay": "1,023조 9,757억",
                    "marketCapUsd": 774917284698,
                    "per": 5.51,
                    "pbr": 1.89,
                    "epsKrw": 31809,
                    "bpsKrw": 92903,
                    "dividendYieldPct": 3.36,
                    "foreignOwnershipPct": 45.86,
                    "high52WeekKrw": 380000,
                    "low52WeekKrw": 102700,
                    "consensusTargetPriceKrw": 460952,
                    "consensusTargetPriceUsd": 348.84,
                    "consensusRating": "4.00",
                },
            },
        }
        sample_fin = {
            "preview": True,
            "sample": {
                "ok": True,
                "ticker": "005930",
                "companyNameKo": "삼성전자",
                "companyNameEn": "Samsung Electronics",
                "exchange": "KOSPI",
                "usdKrwRate": 1321.2,
                "quarterlyLatestSummary": {
                    "periodLabel": "2026.09.",
                    "revenueKrw": 195253200000000,
                    "revenueUsd": 147784741144,
                    "operatingIncomeKrw": 107440500000000,
                    "operatingMarginPct": 55.03,
                    "netIncomeKrw": 75136100000000,
                    "roePct": 42.26,
                    "debtRatioPct": 28.94,
                    "epsKrw": 11312,
                },
            },
        }
        sample_ohlcv = {
            "preview": True,
            "sample": {
                "ok": True,
                "ticker": "005930",
                "companyNameKo": "삼성전자",
                "companyNameEn": "Samsung Electronics",
                "exchange": "KOSPI",
                "summary": {
                    "oldestDate": "2026-12-08",
                    "latestDate": "2026-12-14",
                    "latestCloseKrw": 175300,
                    "latestCloseUsd": 132.64,
                    "periodHighKrw": 191700,
                    "periodLowKrw": 175200,
                    "periodReturnPct": -5.85,
                },
                "candles": [
                    {
                        "date": "2026-12-14",
                        "open": 181500,
                        "high": 182500,
                        "low": 175200,
                        "close": 175300,
                        "closeUsd": 132.64,
                        "changePct": -0.34,
                        "volume": 16443080,
                    }
                ],
            },
        }

        def fake_urlopen(req, timeout=25):
            url = req.full_url if hasattr(req, "full_url") else str(req)
            if "investor-flow" in url:
                return FakeHttpResponse(sample_flow)
            if "quote" in url:
                return FakeHttpResponse(sample_quote)
            if "financials" in url:
                return FakeHttpResponse(sample_fin)
            if "ohlcv" in url:
                return FakeHttpResponse(sample_ohlcv)
            raise AssertionError(f"Unexpected URL: {url}")

        with patch("urllib.request.urlopen", side_effect=fake_urlopen):
            for argv, needle in [
                (["--preview", "flow", "005930"], "FOREIGN_INST_DOUBLE_SELL"),
                (["--preview", "--lang", "ko", "flow", "SK하이닉스"], "외국인·기관 수급"),
                (["--preview", "quote", "Samsung"], "5.51x"),
                (["--preview", "financials", "000660"], "55.03%"),
                (["--preview", "ohlcv", "005930"], "2026-12-14"),
                (["--preview", "scan", "--tickers", "005930,000660,005380,035420"], "005380"),
            ]:
                buf = io.StringIO()
                with redirect_stdout(buf):
                    rc = krx_screener.main(argv)
                self.assertEqual(rc, 0)
                self.assertIn(needle, buf.getvalue())


if __name__ == "__main__":
    unittest.main()
