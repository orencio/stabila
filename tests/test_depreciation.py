"""Deterministic English CLI, source and regime tests; observations here are synthetic."""
from __future__ import annotations

import contextlib
import csv
import hashlib
import io
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlparse

import depreciation as d


def temporary_test_directory():
    root = d.PROJECT_ROOT / "tmp" / "tests"
    root.mkdir(parents=True, exist_ok=True)
    return tempfile.TemporaryDirectory(dir=root)


@contextlib.contextmanager
def working_directory(path):
    previous = Path.cwd()
    os.chdir(path)
    try:
        yield
    finally:
        os.chdir(previous)


def annual_fixture(values, flags=None):
    years = list(values)
    return json.dumps({"id": ["freq", "time", "geo"], "size": [1, len(years), 1],
                       "dimension": {"time": {"category": {"index": {str(y): i for i, y in enumerate(years)}}}},
                       "value": {str(i): v for i, v in enumerate(values.values()) if v is not None},
                       "status": flags or {}}).encode()


def monthly_fixture(source, values, short_year=None):
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["KEY", "TIME_PERIOD", "OBS_VALUE", "OBS_STATUS"])
    for year, value in values.items():
        for month in range(1, 12 if year == short_year else 13):
            writer.writerow(["BSI." + source.ec_key, f"{year}-{month:02d}", value, "A"])
    return output.getvalue().encode()


def fred_fixture(source, values, short_year=None):
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["observation_date", source.ec_key])
    for year, value in values.items():
        for month in range(1, 12 if year == short_year else 13):
            writer.writerow([f"{year}-{month:02d}-01", value])
    return output.getvalue().encode()


def worldbank_fixture(source, values):
    return json.dumps([{"page": 1, "pages": 1, "per_page": 1000, "total": len(values), "sourceid": "2"},
        [{"indicator": {"id": source.ec_key, "value": "Synthetic series"},
          "country": {"id": "ES", "value": "Spain"}, "countryiso3code": "ESP",
          "date": str(year), "value": value, "unit": "", "obs_status": "", "decimal": 0}
         for year, value in sorted(values.items(), reverse=True)]]).encode()


def fixture_years(source, base, end):
    """Use each synthetic request's exact year range, including the bridge year."""
    q = parse_qs(urlparse(source.url).query)
    if "startPeriod" in q:
        return range(int(q["startPeriod"][0][:4]), int(q["endPeriod"][0][:4]) + 1)
    if "sinceTimePeriod" in q:
        return range(int(q["sinceTimePeriod"][0]), int(q["untilTimePeriod"][0]) + 1)
    if "cosd" in q:
        return range(int(q["cosd"][0][:4]), int(q["coed"][0][:4]) + 1)
    if "date" in q:
        start, stop = q["date"][0].split(":")
        return range(int(start), int(stop)+1)
    return range(base,end+1)


def install_fixtures(folder, base=2008, end=2011, short_year=2010):
    """Synthetic cache matching the actual source query URLs; deliberately not real data."""
    folder.mkdir(parents=True)
    for source in d.sources(base, end):
        years = fixture_years(source, base, end)
        values = {y: 100.0 * 1.02 ** (y - min(years)) for y in years}
        if source.key in ("m3_index", "m3_stock_es"):
            for i,y in enumerate(years):
                values[y] = 100.0 * 1.05 ** i
        parser_name = getattr(source, "parser", "")
        if parser_name == "fred":
            content = fred_fixture(source, values, short_year)
        elif parser_name == "worldbank":
            content = worldbank_fixture(source, values)
        elif source.monthly:
            content = monthly_fixture(source, values, short_year)
        else:
            flags = {str(len(values) - 1): "p"} if source.key == "real_gdp_ea" else None
            content = annual_fixture(values, flags)
        path, meta = d.cache_paths(source, folder)
        path.write_bytes(content)
        meta.write_text(json.dumps({"url": source.url, "downloaded_utc": "SYNTHETIC TEST",
                                   "sha256": hashlib.sha256(content).hexdigest()}), encoding="utf-8")


def observations(values):
    return {y: d.Observation(v) for y,v in values.items()}


def invoke(argv):
    with patch.object(d, "urlopen", side_effect=AssertionError("Network forbidden in offline tests")), \
         contextlib.redirect_stderr(io.StringIO()), contextlib.redirect_stdout(io.StringIO()):
        return d.main(argv)


class TestDecoding(unittest.TestCase):
    def test_eurostat_sparse_and_flags(self):
        data = d.parse_eurostat(annual_fixture({2008:90, 2009:None, 2010:115}, {"2":"p"}))
        self.assertEqual(list(data), [2008,2010]); self.assertEqual(data[2010].flag,"p")

    def test_eurostat_dense(self):
        raw = {"id":["time"], "size":[2], "dimension":{"time":{"category":{"index":["2008","2009"]}}},
               "value":[100,102], "status":[None,"e"]}
        self.assertEqual(d.parse_eurostat(json.dumps(raw).encode())[2009], d.Observation(102,"e"))

    def test_eurostat_multiple_series_rejected(self):
        with self.assertRaises(d.DataError):
            d.parse_eurostat(b'{"id":["time","geo"],"size":[2,2],"dimension":{"time":{"category":{"index":["2008","2009"]}}},"value":[1,2,3,4]}')

    def test_ecb_mean_incomplete_year(self):
        src = next(s for s in d.sources(2008,2009) if s.key == "m3_index")
        series = d.parse_ecb(monthly_fixture(src,{2008:100,2009:120},2009),src.ec_key)
        annual,counts = d.annualize(series,2008,2009)
        self.assertEqual(annual[2008].value,100); self.assertEqual(counts[2009],11); self.assertNotIn(2009,annual)

    def test_ecb_duplicate_month_rejected(self):
        with self.assertRaises(d.DataError):
            d.parse_ecb(b'TIME_PERIOD,OBS_VALUE\n2008-01,100\n2008-01,105\n',d.M3_INDEX_KEY)

    def test_ecb_wrong_key_rejected(self):
        with self.assertRaises(d.DataError):
            d.parse_ecb(b'KEY,TIME_PERIOD,OBS_VALUE\nWRONG,2008-01,100\n',d.M3_INDEX_KEY)

    def test_invalid_nonpositive(self):
        with self.assertRaises(d.DataError): d.number(0)


class TestModel(unittest.TestCase):
    def test_annual_inflation_tracks_cost_between_consecutive_years(self):
        money = {2008: 100, 2009: 125, 2010: 150, 2011: 135, 2012: 135}
        data = {"m3_index": observations(money),
                "real_gdp_ea": observations({year: 100 for year in money})}
        rows = d.make_rows(data, {}, 2008, 2012, 1000, "monetary", 2026)
        self.assertIsNone(rows[0]["annual_inflation_pct"])
        self.assertAlmostEqual(rows[1]["annual_change_pct"], -20)
        for row, expected in zip(rows[1:], (25, 20, -10, 0), strict=True):
            with self.subTest(year=row["year"]):
                self.assertAlmostEqual(row["annual_inflation_pct"], expected)

    def test_monetary_formula(self):
        data = {"m3_index":observations({2008:100,2009:120,2011:132}),"real_gdp_ea":observations({2008:100,2009:110,2011:120})}
        rows=d.make_rows(data,{},2008,2011,1000,"monetary",2026)
        self.assertEqual(rows[0]["equivalent_amount_eur"],1000)
        self.assertIsNone(rows[0]["annual_change_pct"])
        self.assertAlmostEqual(rows[1]["equivalent_amount_eur"],1000*1.1/1.2)
        self.assertAlmostEqual(rows[1]["annual_change_pct"],(1.1/1.2-1)*100)
        self.assertAlmostEqual(rows[1]["model_value_loss_pct"],(1-1.1/1.2)*100)
        self.assertIsNone(rows[2]["equivalent_amount_eur"])
        self.assertIsNone(rows[3]["annual_change_pct"])
        self.assertEqual(rows[2]["data_status"],"pending")

    def test_deflator_and_velocity_identity(self):
        data = {"m3_index":observations({2008:90,2009:120}),"real_gdp_ea":observations({2008:100,2009:110}),
                "nominal_gdp_ea":observations({2008:2000,2009:2200}),"nominal_consumption_es":observations({2008:200,2009:260}),
                "real_consumption_es":observations({2008:100,2009:120})}
        row=d.make_rows(data,{},2008,2009,1000,"consumption-deflator",2026)[1]
        self.assertAlmostEqual(row["equivalent_amount_eur"],1000*1.2/1.3)
        self.assertAlmostEqual(row["annual_inflation_pct"], (1.3 / 1.2 - 1) * 100)
        self.assertAlmostEqual(row["monetary_amount_eur"] / (row["implied_velocity_index_base100"]/100),row["gdp_deflator_ea_amount_eur"])

    def test_base_missing_fails(self):
        with self.assertRaises(d.DataError): d.make_rows({}, {}, 2008,2009,1000,"monetary",2026)

    def test_exact_value_depreciation(self):
        vals={2008:1,2009:1/0.99,2010:1/0.99**2,2011:1/(0.99**2*1.05)}
        data={"m3_index":observations(vals),"real_gdp_ea":observations({y:1 for y in vals})}
        rows=d.make_rows(data,{},2008,2011,1000,"monetary",2026)
        self.assertAlmostEqual(rows[1]["equivalent_amount_eur"],990)
        self.assertAlmostEqual(rows[2]["equivalent_amount_eur"],980.1)
        self.assertAlmostEqual(rows[1]["annual_change_pct"],-1)
        self.assertAlmostEqual(rows[2]["model_value_loss_pct"],1.99)
        self.assertAlmostEqual(rows[3]["annual_change_pct"],5)

    def test_historical_only(self):
        data={"m3_stock_es":observations({1975:100,1976:125}),"real_gdp_es":observations({1975:100,1976:110})}
        rows=d.make_rows(data,{},1975,1976,1000,"monetary",2026)
        self.assertEqual(len(rows),2); self.assertAlmostEqual(rows[1]["equivalent_amount_eur"],880)
        self.assertIsNone(rows[1]["hicp_es_amount_eur"])

    def test_bridge_uses_only_within_area_growth(self):
        data={"m3_stock_es":observations({1997:1000000,1998:1200000}),"real_gdp_es":observations({1997:1000,1998:1080}),
              "m3_index":observations({1998:100,1999:110,2000:121}),"real_gdp_ea":observations({1998:2000,1999:2100,2000:2205})}
        rows=d.make_rows(data,{},1997,2000,1000,"monetary",2026)
        self.assertAlmostEqual(rows[1]["equivalent_amount_eur"],900)
        self.assertAlmostEqual(rows[2]["equivalent_amount_eur"],900*1.05/1.1)
        self.assertAlmostEqual(rows[2]["annual_inflation_pct"], (1.1 / 1.05 - 1) * 100)
        self.assertAlmostEqual(rows[3]["equivalent_amount_eur"],900*(1.05/1.1)**2)
        self.assertEqual(rows[1]["currency"],"ESP"); self.assertEqual(rows[2]["currency"],"EUR")
        self.assertNotEqual(rows[1]["monetary_area"],rows[2]["monetary_area"])

    def test_missing_bridge_is_not_invented(self):
        data={"m3_stock_es":observations({1997:100,1998:120}),"real_gdp_es":observations({1997:100,1998:108}),
              "m3_index":observations({1999:110,2000:121}),"real_gdp_ea":observations({1998:2000,1999:2100,2000:2205})}
        rows=d.make_rows(data,{},1997,2000,1000,"monetary",2026)
        self.assertAlmostEqual(rows[1]["equivalent_amount_eur"],900)
        self.assertIsNone(rows[2]["equivalent_amount_eur"]); self.assertIsNone(rows[3]["equivalent_amount_eur"])
        self.assertIsNone(rows[2]["annual_inflation_pct"])

    def test_consumption_bridge_same_source_each_increment(self):
        data={"nominal_consumption_es_historical":observations({1997:100000,1998:120000}),
              "real_consumption_es_historical":observations({1997:1000,1998:1100}),
              "nominal_consumption_es":observations({1998:50,1999:60}),
              "real_consumption_es":observations({1998:100,1999:115})}
        rows=d.make_rows(data,{},1997,1999,1000,"consumption-deflator",2026)
        self.assertAlmostEqual(rows[2]["equivalent_amount_eur"],1000*(1.1/1.2)*(1.15/1.2))


class TestCLI(unittest.TestCase):
    def test_ecb_bridge_request_timeout(self):
        for options, expected in (([], 60.0), (["--timeout", "7.5"], 7.5)):
            with self.subTest(options=options), patch.object(d, "urlopen", side_effect=TimeoutError) as request:
                with contextlib.redirect_stderr(io.StringIO()):
                    result = d.main(["--base-year", "1975", "--end-year", "1999", "--retries", "0", *options])
                self.assertEqual(result, 1)
                request.assert_called_once()
                self.assertIn(d.M3_INDEX_KEY, request.call_args.args[0].full_url)
                self.assertEqual(request.call_args.kwargs["timeout"], expected)

    def test_offline_end_to_end(self):
        with temporary_test_directory() as tmp:
            folder=Path(tmp)/"cache"; install_fixtures(folder); result=Path(tmp)/"out.csv"
            self.assertEqual(invoke(["--end-year","2011","--offline","--cache-dir",str(folder),"--output",str(result)]),0)
            with result.open(encoding="utf-8-sig",newline="") as handle:
                rows=list(csv.DictReader(handle,delimiter=";"))
            self.assertEqual(len(rows),4); self.assertEqual(float(rows[0]["equivalent_amount_eur"]),1000)
            self.assertEqual(rows[2]["equivalent_amount_eur"],""); self.assertEqual(rows[3]["annual_change_pct"],"")
            self.assertAlmostEqual(float(rows[1]["annual_inflation_pct"]), (1.05 / 1.02 - 1) * 100)
            for index in (0, 2, 3):
                self.assertEqual(rows[index]["annual_inflation_pct"], "")
            self.assertEqual(rows[3]["data_status"], "provisional_or_flagged")
            meta = json.loads(result.with_suffix(".csv.metadata.json").read_text())
            self.assertEqual(meta["version"], d.VERSION)
            self.assertEqual(meta["pending_years"], [2010])
            self.assertIn("annual_inflation_pct", meta["annual_inflation_definition"])
            weights = meta["logarithmic_weights"]
            self.assertEqual(weights["m3_index"], -1)
            self.assertEqual(weights["real_gdp_ea"], 1)
            self.assertEqual(weights["hicp_es"], 0)

    def test_historical_offline_cli(self):
        with temporary_test_directory() as tmp:
            folder=Path(tmp)/"cache"; install_fixtures(folder,1975,1978,None); result=Path(tmp)/"out.json"
            rc=invoke(["--base-year","1975","--end-year","1978","--offline","--cache-dir",str(folder),"--output",str(result),"--format","json"])
            self.assertEqual(rc,0)
            rows=json.loads(result.read_text()); self.assertEqual([r["year"] for r in rows],list(range(1975,1979)))
            self.assertAlmostEqual(rows[-1]["equivalent_amount_eur"],1000*(1.02/1.05)**3)

    def test_mixed_offline_cli(self):
        with temporary_test_directory() as tmp:
            folder = Path(tmp) / "cache"
            install_fixtures(folder, 1997, 2002, short_year=2002)
            for fmt in ("csv", "json"):
                with self.subTest(format=fmt):
                    result = Path(tmp) / f"out.{fmt}"
                    rc = invoke(["--base-year", "1997", "--end-year", "2002", "--offline",
                                 "--cache-dir", str(folder), "--output", str(result), "--format", fmt])
                    self.assertEqual(rc, 0)
                    if fmt == "json":
                        rows = json.loads(result.read_text())
                        self.assertAlmostEqual(rows[4]["equivalent_amount_eur"], 1000 * (1.02 / 1.05)**4)
                        self.assertIsNone(rows[-1]["annual_inflation_pct"])
                    else:
                        with result.open(encoding="utf-8-sig", newline="") as handle:
                            rows = list(csv.DictReader(handle, delimiter=";"))
                        self.assertEqual(rows[-1]["annual_inflation_pct"], "")
                    self.assertEqual(len(rows), 6)
                    self.assertAlmostEqual(float(rows[2]["annual_inflation_pct"]), (1.05 / 1.02 - 1) * 100)

    def test_json_and_model_selection(self):
        with temporary_test_directory() as tmp:
            folder=Path(tmp)/"cache"; install_fixtures(folder); out=Path(tmp)/"out.json"
            rc=invoke(["--end-year","2011","--offline","--cache-dir",str(folder),"--output",str(out),"--format","json","--model","hicp-es","--base-amount","2000"])
            self.assertEqual(rc,0); data=json.loads(out.read_text()); self.assertEqual(data[0]["equivalent_amount_eur"],2000)
            self.assertAlmostEqual(data[1]["equivalent_amount_eur"],2000/1.02)
            self.assertIsNone(data[0]["annual_inflation_pct"])
            self.assertAlmostEqual(data[2]["annual_inflation_pct"], 2)
            self.assertIsNone(data[2]["monetary_amount_eur"]); self.assertIsNotNone(data[2]["equivalent_amount_eur"])

    def test_strict_missing_historic(self):
        with temporary_test_directory() as tmp:
            folder=Path(tmp)/"cache"; install_fixtures(folder); out=Path(tmp)/"out.csv"
            self.assertEqual(invoke(["--end-year","2011","--offline","--strict","--cache-dir",str(folder),"--output",str(out)]),1)
            self.assertFalse(out.exists())

    def test_cache_integrity(self):
        with temporary_test_directory() as tmp:
            folder=Path(tmp)/"cache"; install_fixtures(folder); src=next(s for s in d.sources(2008,2011) if s.key=="m3_index")
            path,_=d.cache_paths(src,folder); path.write_bytes(b"corrupt")
            with self.assertRaises(d.DataError): d.get_cached(src,folder,True,1,0)

    def test_version_file_and_cli_from_other_directory(self):
        expected = (d.PROJECT_ROOT / "VERSION").read_text().strip()
        self.assertRegex(expected, r"^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\+m(0|[1-9][0-9]*)$")
        self.assertEqual(d.VERSION, expected)
        with temporary_test_directory() as tmp:
            cli=subprocess.run([sys.executable,"-B",str(d.PROJECT_ROOT/"depreciation.py"),"--version"],cwd=tmp,capture_output=True,text=True,check=True)
        self.assertEqual(cli.stdout.strip(),expected)

    def test_default_paths_are_project_relative_for_both_formats(self):
        self.assertEqual(d.parser().parse_args([]).cache_dir,d.PROJECT_ROOT/"tmp"/"cache_depreciation")
        with temporary_test_directory() as tmp:
            project=Path(tmp)/"project"; cache=project/"tmp"/"cache_depreciation"; install_fixtures(cache)
            with patch.object(d,"PROJECT_ROOT",project),working_directory(tmp):
                for fmt in ("csv","json"):
                    with self.subTest(format=fmt):
                        self.assertEqual(invoke(["--end-year","2011","--offline","--format",fmt]),0)
                        out = project / "target" / f"depreciation.{fmt}"
                        self.assertTrue(out.is_file())
                        metadata = json.loads(out.with_suffix(f".{fmt}.metadata.json").read_text())
                        self.assertEqual(metadata["version"], d.VERSION)
                        self.assertEqual({Path(s["cache_file"]).parent for s in metadata["sources"]}, {cache})
                        self.assertFalse(Path(f"depreciation.{fmt}").exists())

    def test_explicit_relative_paths_stay_relative_to_caller(self):
        with temporary_test_directory() as tmp:
            caller=Path(tmp); install_fixtures(caller/"cache")
            with working_directory(caller):
                self.assertEqual(invoke(["--end-year","2011","--offline","--cache-dir","cache","--output","results/out.csv"]),0)
            self.assertTrue((caller/"results"/"out.csv").is_file())
            metadata = json.loads((caller / "results" / "out.csv.metadata.json").read_text())
            self.assertEqual({Path(s["cache_file"]).parent for s in metadata["sources"]}, {Path("cache")})

    def test_network_request_user_agent_uses_application_version(self):
        with temporary_test_directory() as tmp:
            folder=Path(tmp)/"cache"; src=next(s for s in d.sources(2008,2008) if s.key=="m3_index"); payload=monthly_fixture(src,{2008:100})
            with patch.object(d,"urlopen") as urlopen:
                urlopen.return_value.__enter__.return_value.read.return_value=payload
                contents,_=d.get_cached(src,folder,False,1,0)
                self.assertEqual(contents, payload)
                self.assertEqual(urlopen.call_args.args[0].get_header("User-agent"), f"EuroDepreciation/{d.VERSION}")

    def test_range_before_1975_rejected(self):
        with self.assertRaises(SystemExit),contextlib.redirect_stderr(io.StringIO()):
            d.main(["--base-year","1974","--end-year","1990"])


if __name__ == "__main__":
    unittest.main()
