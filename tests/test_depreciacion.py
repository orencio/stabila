"""Reproducible tests with synthetic data, not historical observations."""
import contextlib
import csv
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import depreciacion as d


def temporary_test_directory():
    """Keep disposable, isolated test resources within the project boundary."""
    root = d.PROJECT_ROOT / "tmp" / "tests"
    root.mkdir(parents=True, exist_ok=True)
    return tempfile.TemporaryDirectory(dir=root)


@contextlib.contextmanager
def working_directory(path):
    """Temporarily use the caller's directory without changing project paths."""
    previous = Path.cwd()
    os.chdir(path)
    try:
        yield
    finally:
        os.chdir(previous)


def annual_fixture(values, flags=None):
    years = list(values)
    # La dimensión time está en medio, y las otras dimensiones son singleton.
    return json.dumps({"id": ["freq", "time", "geo"], "size": [1, len(years), 1],
                       "dimension": {"time": {"category": {"index": {str(y): i for i, y in enumerate(years)}}}},
                       "value": {str(i): v for i, v in enumerate(values.values()) if v is not None},
                       "status": flags or {}}).encode()


def monthly_fixture(source, values, short_year=None):
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(["KEY", "TIME_PERIOD", "OBS_VALUE", "OBS_STATUS"])
    for y, v in values.items():
        for m in range(1, 12 if y == short_year else 13):
            writer.writerow(["BSI." + source.ec_key, f"{y}-{m:02d}", v, "A"])
    return out.getvalue().encode()


def install_fixtures(folder):
    """Create test cache for 2008–2011, with 2010 deliberately incomplete."""
    base, end = 2008, 2011
    values = {
        "m3_indice": {2008: 100, 2009: 120, 2010: 125, 2011: 132},
        "m3_saldo": {2008: 1000, 2009: 1200, 2010: 1250, 2011: 1320},
        "pib_real_ea": {2008: 100, 2009: 110, 2010: 115, 2011: 120},
        "pib_nominal_ea": {2008: 1500, 2009: 1800, 2010: 1900, 2011: 1980},
        "ipca_es": {2008: 80, 2009: 84, 2010: 86, 2011: 88},
        "ipca_ea": {2008: 90, 2009: 99, 2010: 100, 2011: 105},
        "consumo_nominal_es": {2008: 500, 2009: 600, 2010: 610, 2011: 630},
        "consumo_real_es": {2008: 100, 2009: 105, 2010: 106, 2011: 108},
    }
    folder.mkdir()
    for src in d.sources(base, end):
        path, meta = d.cache_paths(src, folder)
        content = (monthly_fixture(src, values[src.key], 2010) if src.monthly
                   else annual_fixture(values[src.key], {"3": "p"} if src.key == "pib_real_ea" else {}))
        path.write_bytes(content)
        meta.write_text(json.dumps({"url": src.url, "fecha_descarga_utc": "TEST DATOS SINTÉTICOS",
                                   "sha256": hashlib.sha256(content).hexdigest()}), encoding="utf-8")


class TestDecoding(unittest.TestCase):
    def test_eurostat_sparse_and_flags(self):
        data = d.parse_eurostat(annual_fixture({2008: 90, 2009: None, 2010: 115}, {"2": "p"}))
        self.assertEqual(list(data), [2008, 2010])
        self.assertEqual(data[2010].flag, "p")

    def test_eurostat_dense(self):
        data = d.parse_eurostat(json.dumps({"id": ["time"], "size": [2],
              "dimension": {"time": {"category": {"index": ["2008", "2009"]}}},
              "value": [100, 102], "status": [None, "e"]}).encode())
        self.assertEqual(data[2009], d.Observation(102, "e"))

    def test_eurostat_multiple_series_rejected(self):
        with self.assertRaises(d.DataError):
            d.parse_eurostat(b'{"id":["time","geo"],"size":[2,2],"dimension":{"time":{"category":{"index":["2008","2009"]}}},"value":[1,2,3,4]}')

    def test_ecb_mean_incomplete_year(self):
        src = d.sources(2008, 2009)[0]
        payload = monthly_fixture(src, {2008: 100, 2009: 120}, 2009)
        series = d.parse_ecb(payload, src.ec_key)
        annual, counts = d.annualize(series, 2008, 2009)
        self.assertEqual(annual[2008].value, 100)
        self.assertEqual(counts[2009], 11)
        self.assertNotIn(2009, annual)

    def test_ecb_duplicate_month_rejected(self):
        with self.assertRaises(d.DataError):
            d.parse_ecb(b'TIME_PERIOD,OBS_VALUE\n2008-01,100\n2008-01,105\n', d.M3_INDEX_KEY)

    def test_ecb_wrong_key_rejected(self):
        with self.assertRaises(d.DataError):
            d.parse_ecb(b'KEY,TIME_PERIOD,OBS_VALUE\nWRONG,2008-01,100\n', d.M3_INDEX_KEY)

    def test_invalid_nonpositive(self):
        with self.assertRaises(d.DataError):
            d.number(0)


class TestModel(unittest.TestCase):
    def test_monetary_formula(self):
        obs = d.Observation
        data = {"m3_indice": {2008: obs(100), 2009: obs(120), 2011: obs(132)},
                "pib_real_ea": {2008: obs(100), 2009: obs(110), 2011: obs(120)}}
        rows = d.make_rows(data, {}, 2008, 2011, 1000, "monetario", 2026)
        self.assertEqual(rows[0]["importe_equivalente_eur"], 1000)
        self.assertIsNone(rows[0]["variacion_anual_pct"])
        self.assertAlmostEqual(rows[1]["importe_equivalente_eur"], 1200 / 1.1)
        self.assertAlmostEqual(rows[1]["variacion_anual_pct"], (1.2 / 1.1 - 1) * 100)
        self.assertAlmostEqual(rows[1]["perdida_valor_modelo_pct"], (1 - 1.1 / 1.2) * 100)
        self.assertIsNone(rows[2]["importe_equivalente_eur"])
        self.assertIsNone(rows[3]["variacion_anual_pct"])  # no comparar con 2009 saltando 2010
        self.assertEqual(rows[2]["estado_datos"], "pendiente")

    def test_deflator_and_velocity_identity(self):
        o = d.Observation
        data = {"m3_indice": {2008: o(90), 2009: o(120)}, "pib_real_ea": {2008:o(100), 2009:o(110)},
                "pib_nominal_ea": {2008:o(2000), 2009:o(2200)}, "consumo_nominal_es": {2008:o(200), 2009:o(260)},
                "consumo_real_es": {2008:o(100), 2009:o(120)}}
        row = d.make_rows(data, {}, 2008, 2009, 1000, "deflactor-consumo", 2026)[1]
        self.assertAlmostEqual(row["importe_equivalente_eur"], 1000 * 1.3 / 1.2)
        self.assertAlmostEqual(row["importe_monetario_eur"] * row["velocidad_implicita_indice_base100"] / 100,
                               row["importe_deflactor_pib_ea_eur"])

    def test_base_missing_fails(self):
        with self.assertRaises(d.DataError):
            d.make_rows({}, {}, 2008, 2009, 1000, "monetario", 2026)


class TestCLI(unittest.TestCase):
    def test_offline_end_to_end(self):
        with temporary_test_directory() as tmp:
            folder = Path(tmp) / "cache"
            install_fixtures(folder)
            result = Path(tmp) / "salida.csv"
            # Con --offline no se debe invocar la red, incluso en los tests.
            with patch.object(d, "urlopen", side_effect=AssertionError("Red no permitida")), \
                    contextlib.redirect_stderr(io.StringIO()), contextlib.redirect_stdout(io.StringIO()):
                rc = d.main(["--anio-fin", "2011", "--offline", "--cache-dir", str(folder), "--salida", str(result)])
            self.assertEqual(rc, 0)
            with result.open(encoding="utf-8-sig", newline="") as handle:
                rows = list(csv.DictReader(handle, delimiter=";"))
            self.assertEqual(len(rows), 4)
            self.assertEqual(float(rows[0]["importe_equivalente_eur"]), 1000)
            self.assertEqual(rows[2]["importe_equivalente_eur"], "")
            self.assertEqual(rows[3]["variacion_anual_pct"], "")
            self.assertIn("provisional", rows[3]["estado_datos"])
            metadata = json.loads(result.with_suffix(".csv.metadata.json").read_text())
            self.assertEqual(metadata["version"], d.VERSION)
            self.assertEqual(metadata["ponderaciones_logaritmicas"]["m3_indice"], 1)
            self.assertEqual(metadata["ponderaciones_logaritmicas"]["pib_real_ea"], -1)
            self.assertEqual(metadata["ponderaciones_logaritmicas"]["ipca_es"], 0)
            self.assertEqual(metadata["anios_pendientes"], [2010])

    def test_json_and_model_selection(self):
        with temporary_test_directory() as tmp:
            folder = Path(tmp) / "cache"
            install_fixtures(folder)
            out = Path(tmp) / "out.json"
            with contextlib.redirect_stderr(io.StringIO()), contextlib.redirect_stdout(io.StringIO()):
                rc = d.main(["--anio-fin", "2011", "--offline", "--cache-dir", str(folder), "--salida", str(out),
                            "--formato", "json", "--modelo", "ipca-es", "--importe-base", "2000"])
            self.assertEqual(rc, 0)
            data = json.loads(out.read_text())
            self.assertEqual(data[0]["importe_equivalente_eur"], 2000)
            self.assertAlmostEqual(data[1]["importe_equivalente_eur"], 2100)
            self.assertIsNone(data[2]["importe_monetario_eur"])
            self.assertIsNotNone(data[2]["importe_equivalente_eur"])

    def test_strict_missing_historic(self):
        with temporary_test_directory() as tmp:
            folder = Path(tmp) / "cache"
            install_fixtures(folder)
            out = Path(tmp) / "out.csv"
            with contextlib.redirect_stderr(io.StringIO()), contextlib.redirect_stdout(io.StringIO()):
                rc = d.main(["--anio-fin", "2011", "--offline", "--estricto", "--cache-dir", str(folder), "--salida", str(out)])
            self.assertEqual(rc, 1)
            self.assertFalse(out.exists())

    def test_cache_integrity(self):
        with temporary_test_directory() as tmp:
            folder = Path(tmp) / "cache"
            install_fixtures(folder)
            src = d.sources(2008, 2011)[0]
            path, _ = d.cache_paths(src, folder)
            path.write_bytes(b"corrupto")
            with self.assertRaises(d.DataError):
                d.get_cached(src, folder, True, 1, 0)

    def test_version_file_and_cli_from_other_directory(self):
        expected = (d.PROJECT_ROOT / "VERSION").read_text(encoding="utf-8").strip()
        self.assertRegex(expected, r"^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\+m(0|[1-9][0-9]*)$")
        self.assertEqual(d.VERSION, expected)
        with temporary_test_directory() as tmp:
            cli = subprocess.run(
                [sys.executable, "-B", str(d.PROJECT_ROOT / "depreciacion.py"), "--version"],
                cwd=tmp, capture_output=True, text=True, check=True,
            )
        self.assertEqual(cli.stdout.strip(), expected)

    def test_default_paths_are_project_relative_for_both_formats(self):
        self.assertEqual(d.parser().parse_args([]).cache_dir, d.PROJECT_ROOT / "tmp" / "cache_depreciacion")
        with temporary_test_directory() as tmp:
            project = Path(tmp) / "project"
            cache = project / "tmp" / "cache_depreciacion"
            cache.parent.mkdir(parents=True)
            install_fixtures(cache)
            with patch.object(d, "PROJECT_ROOT", project), working_directory(tmp), \
                    patch.object(d, "urlopen", side_effect=AssertionError("Network not allowed")), \
                    contextlib.redirect_stderr(io.StringIO()), contextlib.redirect_stdout(io.StringIO()):
                for fmt in ("csv", "json"):
                    with self.subTest(format=fmt):
                        rc = d.main(["--anio-fin", "2011", "--offline", "--formato", fmt])
                        self.assertEqual(rc, 0)
                        out = project / "target" / f"depreciacion.{fmt}"
                        self.assertTrue(out.is_file())
                        metadata = json.loads(out.with_suffix(f".{fmt}.metadata.json").read_text())
                        self.assertEqual(metadata["version"], d.VERSION)
                        self.assertTrue(all(Path(source["archivo_cache"]).parent == cache for source in metadata["fuentes"]))
                        self.assertFalse(Path(f"depreciacion.{fmt}").exists())

    def test_explicit_relative_paths_stay_relative_to_caller(self):
        with temporary_test_directory() as tmp:
            caller = Path(tmp)
            install_fixtures(caller / "cache")
            with working_directory(caller), \
                    patch.object(d, "urlopen", side_effect=AssertionError("Network not allowed")), \
                    contextlib.redirect_stderr(io.StringIO()), contextlib.redirect_stdout(io.StringIO()):
                rc = d.main(["--anio-fin", "2011", "--offline", "--cache-dir", "cache", "--salida", "results/out.csv"])
            self.assertEqual(rc, 0)
            self.assertTrue((caller / "results" / "out.csv").is_file())
            metadata = json.loads((caller / "results" / "out.csv.metadata.json").read_text())
            self.assertTrue(all(Path(source["archivo_cache"]).parent == Path("cache") for source in metadata["fuentes"]))

    def test_network_request_user_agent_uses_application_version(self):
        with temporary_test_directory() as tmp:
            folder = Path(tmp) / "cache"
            src = d.sources(2008, 2008)[0]
            payload = monthly_fixture(src, {2008: 100})
            with patch.object(d, "urlopen") as urlopen:
                urlopen.return_value.__enter__.return_value.read.return_value = payload
                contents, _ = d.get_cached(src, folder, False, 1, 0)
                self.assertEqual(contents, payload)
                self.assertEqual(urlopen.call_args.args[0].get_header("User-agent"), f"DepreciacionEuro/{d.VERSION}")


if __name__ == "__main__":
    unittest.main()
