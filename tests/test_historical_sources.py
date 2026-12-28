"""Deterministic tests for historical source discovery and validation."""

import json
import unittest
from urllib.parse import parse_qs, urlparse

from lib.historical_sources import M3_SPAIN_CODE, historical_sources, parse_historical


def make_wdi(indicator, records):
    return json.dumps([{"page": 1, "pages": 1, "total": len(records), "sourceid": "2"}, [
        {"indicator": {"id": indicator}, "countryiso3code": "ESP", "date": str(year),
         "value": value, "obs_status": flag}
        for year, value, flag in records
    ]]).encode()


class HistoricalSourceTests(unittest.TestCase):
    def test_cross_regime_sources_cap_historical_range(self):
        discovered = {source["key"]: source for source in historical_sources(1975, 2026)}
        self.assertEqual(len(discovered), 6)
        m3 = discovered.pop("m3_stock_es")
        self.assertEqual(m3["parser"], "fred")
        self.assertTrue(m3["monthly"])
        self.assertEqual(parse_qs(urlparse(m3["url"]).query), {
            "id": [M3_SPAIN_CODE], "cosd": ["1975-01-01"], "coed": ["1998-12-01"]
        })
        for key, source in discovered.items():
            self.assertFalse(source["monthly"])
            self.assertEqual(source["parser"], "worldbank")
            params = parse_qs(urlparse(source["url"]).query)
            self.assertEqual(params["date"], ["1975:2026" if key == "cpi_es" else "1975:1998"])
            self.assertEqual(params["source"], ["2"])

    def test_post_euro_only_cpi_requested(self):
        sources = historical_sources(2008, 2019)
        self.assertEqual([source["key"] for source in sources], ["cpi_es"])
        self.assertEqual(parse_qs(urlparse(sources[0]["url"]).query)["date"], ["2008:2019"])

    def test_pre_euro_only_range(self):
        sources = historical_sources(1976, 1982)
        self.assertEqual(len(sources), 6)
        self.assertEqual(parse_qs(urlparse(sources[0]["url"]).query)["coed"], ["1982-12-01"])
        for source in sources[1:]:
            self.assertEqual(parse_qs(urlparse(source["url"]).query)["date"], ["1976:1982"])

    def test_invalid_range(self):
        for base, end in [(1974, 1980), (1999, 1998)]:
            with self.assertRaises(ValueError):
                historical_sources(base, end)

    def test_fred_monthly_and_missing(self):
        data = (f"observation_date,{M3_SPAIN_CODE}\r\n"
                "1975-01-01,1000\r\n1975-02-01,.\r\n1975-03-01,1700\r\n").encode()
        self.assertEqual(parse_historical(data, "fred", M3_SPAIN_CODE), {
            "1975-01": (1000.0, ""), "1975-03": (1700.0, "")
        })

    def test_fred_invalid_payloads(self):
        for data in [
            b"observation_date,WRONG\n1975-01-01,1\n",
            f"observation_date,{M3_SPAIN_CODE}\n1975-13-01,1\n".encode(),
            f"observation_date,{M3_SPAIN_CODE}\n1975-01-01,1\n1975-01-01,2\n".encode(),
            f"observation_date,{M3_SPAIN_CODE}\n1975-01-01,-1\n".encode(),
            f"observation_date,{M3_SPAIN_CODE}\n1975-01-01,nan\n".encode(),
            f"{M3_SPAIN_CODE},{M3_SPAIN_CODE}\n1,2\n".encode(),
            f"observation_date,{M3_SPAIN_CODE}\n1975-01-01,1,2\n".encode(),
            b"<html>invalid</html>",
        ]:
            with self.subTest(data=data), self.assertRaises(ValueError):
                parse_historical(data, "fred", M3_SPAIN_CODE)

    def test_world_bank_annual_missing_flag(self):
        payload = make_wdi("FP.CPI.TOTL", [(1980, 100, ""), (1981, None, ""), (1982, 130, "p")])
        self.assertEqual(parse_historical(payload, "worldbank", "FP.CPI.TOTL"), {
            1980: (100.0, ""), 1982: (130.0, "p")
        })

    def test_world_bank_all_null(self):
        self.assertEqual(parse_historical(make_wdi("FP.CPI.TOTL", [(2026, None, "")]),
                                          "worldbank", "FP.CPI.TOTL"), {})

    def test_world_bank_reject_wrong_country_pagination_or_series(self):
        payload = json.loads(make_wdi("FP.CPI.TOTL", [(2000, 20, "")]))
        for part, key, wrong in [(0, "pages", 2), (0, "total", 2), (0, "sourceid", "5")]:
            bad = json.loads(json.dumps(payload))
            bad[part][key] = wrong
            with self.assertRaises(ValueError):
                parse_historical(json.dumps(bad).encode(), "worldbank", "FP.CPI.TOTL")
        for key, wrong in [("countryiso3code", "PRT"), ("indicator", {"id": "wrong"}), ("date", "2000-Q1")]:
            bad = json.loads(json.dumps(payload))
            bad[1][0][key] = wrong
            with self.assertRaises(ValueError):
                parse_historical(json.dumps(bad).encode(), "worldbank", "FP.CPI.TOTL")

    def test_world_bank_invalid_values_and_duplicate(self):
        for records in [[(2000, -2, "")], [(2000, True, "")], [(2000, "NaN", "")],
                        [(2000, 10, ""), (2000, 20, "")]]:
            with self.assertRaises(ValueError):
                parse_historical(make_wdi("FP.CPI.TOTL", records), "worldbank", "FP.CPI.TOTL")
        with self.assertRaises(ValueError):
            parse_historical(b"[]", "worldbank", "FP.CPI.TOTL")

    def test_wrong_parser(self):
        with self.assertRaises(ValueError):
            parse_historical(b"", "oops", "FP.CPI.TOTL")


if __name__ == "__main__":
    unittest.main()
