#!/usr/bin/env python3
"""Annual euro monetary estimates and purchasing-power comparisons."""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import io
import json
import math
import re
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from statistics import fmean
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

PROJECT_ROOT = Path(__file__).resolve().parent
VERSION = (PROJECT_ROOT / "VERSION").read_text(encoding="utf-8").strip()
ECB = "https://data-api.ecb.europa.eu/service/data/BSI/"
EUROSTAT = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/"
M3_INDEX_KEY = "M.U2.Y.V.M30.X.I.U2.2300.Z01.E"
M3_STOCK_KEY = "M.U2.Y.V.M30.X.1.U2.2300.Z01.E"
CURRENT_YEAR = dt.date.today().year


class DataError(RuntimeError):
    """Data download, format or validation error."""


@dataclass(frozen=True)
class Observation:
    value: float
    flag: str = ""


@dataclass(frozen=True)
class Source:
    key: str
    name: str
    provider: str
    url: str
    monthly: bool = False
    ec_key: str = ""


def sources(base: int, end: int) -> list[Source]:
    def ecb(key: str, name: str, series: str) -> Source:
        params = urlencode({"startPeriod": f"{base}-01", "endPeriod": f"{end}-12", "format": "csvdata"})
        return Source(key, name, "BCE", f"{ECB}{series}?{params}", True, series)

    def est(key: str, name: str, dataset: str, **filters: str) -> Source:
        params = urlencode({"lang": "EN", "freq": "A", **filters,
                            "sinceTimePeriod": str(base), "untilTimePeriod": str(end)})
        return Source(key, name, "Eurostat", f"{EUROSTAT}{dataset}?{params}")

    return [
        ecb("m3_indice", "M3, índice ajustado de saldos teóricos, eurozona", M3_INDEX_KEY),
        est("pib_real_ea", "PIB real de la eurozona, índice de volumen 2020=100", "nama_10_gdp",
            unit="CLV_I20", na_item="B1GQ", geo="EA"),
        ecb("m3_saldo", "M3, saldo mensual de cierre, millones EUR, eurozona", M3_STOCK_KEY),
        est("pib_nominal_ea", "PIB nominal de la eurozona, millones EUR", "nama_10_gdp",
            unit="CP_MEUR", na_item="B1GQ", geo="EA"),
        est("ipca_es", "IPCA general España, media anual, 2025=100", "prc_hicp_ainr",
            unit="INX_A_AVG", coicop18="TOTAL", geo="ES"),
        est("ipca_ea", "IPCA general eurozona, media anual, 2025=100", "prc_hicp_ainr",
            unit="INX_A_AVG", coicop18="TOTAL", geo="EA"),
        est("consumo_nominal_es", "Consumo final de hogares e ISFLSH España, millones EUR", "nama_10_gdp",
            unit="CP_MEUR", na_item="P31_S14_S15", geo="ES"),
        est("consumo_real_es", "Consumo final de hogares e ISFLSH España, índice de volumen 2020=100", "nama_10_gdp",
            unit="CLV_I20", na_item="P31_S14_S15", geo="ES"),
    ]


# El exponente es la contribución en logaritmos: un cociente tiene +1/-1.
# Los demás índices actúan como contraste, no se suman al principal.
MODELS: dict[str, dict[str, int]] = {
    "monetario": {"m3_indice": 1, "pib_real_ea": -1},
    "ipca-es": {"ipca_es": 1},
    "ipca-ea": {"ipca_ea": 1},
    "deflactor-consumo": {"consumo_nominal_es": 1, "consumo_real_es": -1},
    "deflactor-pib-ea": {"pib_nominal_ea": 1, "pib_real_ea": -1},
    "m3-bruto": {"m3_indice": 1},
}
MODEL_COLUMNS = {
    "monetario": "importe_monetario_eur",
    "ipca-es": "importe_ipca_es_eur",
    "ipca-ea": "importe_ipca_ea_eur",
    "deflactor-consumo": "importe_deflactor_consumo_es_eur",
    "deflactor-pib-ea": "importe_deflactor_pib_ea_eur",
    "m3-bruto": "importe_m3_bruto_eur",
}


def number(raw: object) -> float | None:
    if raw is None or str(raw).strip() in ("", ":", "NaN", "nan", "NA", "N/A"):
        return None
    try:
        n = float(raw)
    except (ValueError, TypeError) as exc:
        raise DataError(f"Observación no numérica: {raw!r}") from exc
    if not math.isfinite(n):
        return None
    if n <= 0:
        raise DataError(f"Índice/saldo no positivo: {n}")
    return n


def flags_join(items: list[str]) -> str:
    return " ".join(sorted({s for s in items if s and s not in ("A", "normal")}))


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat()


def cache_paths(source: Source, cache: Path) -> tuple[Path, Path]:
    fingerprint = hashlib.sha256(source.url.encode()).hexdigest()[:16]
    path = cache / f"{source.key}_{fingerprint}.{ 'csv' if source.monthly else 'json'}"
    return path, path.with_suffix(path.suffix + ".meta.json")


def decode(payload: bytes) -> str:
    return payload.decode("utf-8-sig", errors="strict")


def get_cached(source: Source, cache: Path, offline: bool, timeout: float, retries: int) -> tuple[bytes, dict]:
    path, meta_path = cache_paths(source, cache)
    if offline:
        if not path.is_file() or not meta_path.is_file():
            raise DataError(f"Sin caché para {source.key} ({path.name})")
        data = path.read_bytes()
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        if meta.get("url") != source.url or meta.get("sha256") != hashlib.sha256(data).hexdigest():
            raise DataError(f"Caché alterada o URL distinta: {path.name}")
        return data, {**meta, "modo": "offline", "archivo_cache": str(path)}

    if source.monthly:
        accept = "text/csv"
    else:
        accept = "application/json"
    request = Request(source.url, headers={"Accept": accept, "User-Agent": f"DepreciacionEuro/{VERSION}"})
    for attempt in range(retries + 1):
        try:
            with urlopen(request, timeout=timeout) as response:
                data = response.read()
            if not data:
                raise DataError(f"Respuesta vacía: {source.key}")
            # Valida formato y serie ANTES de sobrescribir una caché anterior.
            if source.monthly:
                parse_ecb(data, source.ec_key)
            else:
                parse_eurostat(data)
            cache.mkdir(parents=True, exist_ok=True)
            meta = {"url": source.url, "fecha_descarga_utc": utc_now(),
                    "sha256": hashlib.sha256(data).hexdigest(), "modo": "red", "archivo_cache": str(path)}
            path.write_bytes(data)
            meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
            return data, meta
        except HTTPError as exc:
            if exc.code not in (408, 425, 429, 500, 502, 503, 504) or attempt == retries:
                raise DataError(f"HTTP {exc.code}: {source.key}") from exc
        except (URLError, TimeoutError, ConnectionError) as exc:
            if attempt == retries:
                raise DataError(f"No se pudo consultar {source.key}: {exc}") from exc
        time.sleep(min(2 ** attempt, 8))
    raise DataError(f"Descarga fallida: {source.key}")


def parse_ecb(payload: bytes, expected_key: str) -> dict[str, Observation]:
    reader = csv.DictReader(io.StringIO(decode(payload)))
    if not reader.fieldnames or not {"TIME_PERIOD", "OBS_VALUE"}.issubset(reader.fieldnames):
        raise DataError("CSV del BCE sin TIME_PERIOD/OBS_VALUE")
    result: dict[str, Observation] = {}
    for row in reader:
        if row.get("KEY") and row["KEY"] not in (expected_key, "BSI." + expected_key):
            raise DataError(f"El BCE devolvió una clave distinta: {row['KEY']}")
        period = (row.get("TIME_PERIOD") or "").strip()
        if not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", period):
            raise DataError(f"Periodo mensual inesperado: {period!r}")
        value = number(row.get("OBS_VALUE"))
        if value is None:
            continue
        if period in result:
            raise DataError(f"Mes duplicado en BCE: {period}")
        result[period] = Observation(value, (row.get("OBS_STATUS") or "").strip())
    if not result:
        raise DataError("CSV del BCE sin observaciones válidas")
    return result


def sparse_get(container: dict | list, index: int):
    if isinstance(container, list):
        if index < len(container):
            return container[index]
        return None
    return container.get(str(index), container.get(index))


def parse_eurostat(payload: bytes) -> dict[int, Observation]:
    """JSON-stat filtered to one series, with the time dimension in any position."""
    try:
        root = json.loads(decode(payload))
        ids, sizes = root["id"], root["size"]
        dims, vals = root["dimension"], root["value"]
        time_position = ids.index("time")
        index = dims["time"]["category"]["index"]
        if isinstance(index, list):
            index = {x: i for i, x in enumerate(index)}
        status = root.get("status", {})
        if len(ids) != len(sizes) or any(s != 1 for i, s in enumerate(sizes) if i != time_position):
            raise DataError("Eurostat devolvió más de una serie; revisar filtros")
        if not isinstance(vals, (list, dict)) or not isinstance(status, (list, dict)):
            raise DataError("JSON-stat con estructura de value/status inesperada")
    except (ValueError, KeyError, TypeError) as exc:
        raise DataError("Respuesta Eurostat no es JSON-stat válido") from exc
    stride = math.prod(sizes[time_position + 1:])
    result: dict[int, Observation] = {}
    for period, position in index.items():
        if not re.fullmatch(r"\d{4}", period):
            raise DataError(f"Periodo Eurostat no anual: {period!r}")
        cell = position * stride
        value = number(sparse_get(vals, cell))
        if value is not None:
            result[int(period)] = Observation(value, str(sparse_get(status, cell) or ""))
    if not result:
        raise DataError("Eurostat sin observaciones anuales válidas")
    return result


def annualize(monthly: dict[str, Observation], base: int, end: int) -> tuple[dict[int, Observation], dict[int, int]]:
    """Arithmetic mean of twelve month-end observations; never use partial years."""
    annual: dict[int, Observation] = {}
    counts: dict[int, int] = {}
    for year in range(base, end + 1):
        obs = [monthly[f"{year}-{m:02d}"] for m in range(1, 13) if f"{year}-{m:02d}" in monthly]
        counts[year] = len(obs)
        if len(obs) == 12:
            annual[year] = Observation(fmean(x.value for x in obs), flags_join([x.flag for x in obs]))
    return annual, counts


def model_factor(data: dict[str, dict[int, Observation]], model: str, year: int, base: int) -> float | None:
    result = 1.0
    for key, exponent in MODELS[model].items():
        series = data.get(key, {})
        if year not in series or base not in series:
            return None
        result *= (series[year].value / series[base].value) ** exponent
    return result


def annual_change(new: float | None, old: float | None) -> float | None:
    if new is None or old is None:
        return None
    return 100 * (new / old - 1)


def make_rows(data: dict[str, dict[int, Observation]], counts: dict[str, dict[int, int]],
              base: int, end: int, amount: float, model: str, today_year: int) -> list[dict]:
    if model_factor(data, model, base, base) is None:
        raise DataError(f"El año base {base} no tiene todos los datos del modelo {model!r}")
    rows = []
    prior_amount = None
    previous_values: dict[str, float | None] = {}
    keys = [s.key for s in sources(base, end)]
    for year in range(base, end + 1):
        vals = {k: data.get(k, {}).get(year) for k in keys}
        raw = {k: v.value if v is not None else None for k, v in vals.items()}
        factors = {m: model_factor(data, m, year, base) for m in MODELS}
        result = factors[model] * amount if factors[model] is not None else None
        # Los datos fuente completos no implican definitividad; preservar flags.
        model_flags = flags_join([o.flag for k in MODELS[model] for o in
                                  (vals.get(k), data.get(k, {}).get(base)) if o is not None])
        if result is None:
            state = "pendiente"
        elif year >= today_year or re.search(r"[pebu]", model_flags.lower()):
            state = "provisional_o_con_aviso"
        elif model_flags:
            state = "publicado_con_aviso"
        else:
            state = "publicado_sujeto_a_revision"
        row: dict = {
            "anio": year, "importe_equivalente_eur": result,
            "variacion_anual_pct": annual_change(result, prior_amount),
            "variacion_acumulada_pct": annual_change(result, amount),
            "perdida_valor_modelo_pct": (1 - amount / result) * 100 if result is not None else None,
            "indice_modelo_base100": factors[model] * 100 if factors[model] is not None else None,
            "modelo": model, "indices_utilizados": " ; ".join(f"{k}:{e:+d}" for k, e in MODELS[model].items()),
            "estado_datos": state, "flags_modelo": model_flags,
            "m3_meses_disponibles": counts.get("m3_indice", {}).get(year, 0),
            "m3_saldo_meses_disponibles": counts.get("m3_saldo", {}).get(year, 0),
        }
        for k in keys:
            row[k] = raw[k]
            row[k + "_variacion_pct"] = annual_change(raw[k], previous_values.get(k))
            row[k + "_flag"] = vals[k].flag if vals[k] else ""
        for name, col in MODEL_COLUMNS.items():
            row[col] = factors[name] * amount if factors[name] is not None else None
            row[col.removeprefix("importe_").removesuffix("_eur") + "_indice_base100"] = (
                factors[name] * 100 if factors[name] is not None else None)
        observed, predicted = factors["ipca-es"], factors["monetario"]
        row["diferencia_monetario_vs_ipca_pct"] = annual_change(predicted, observed)
        # PIB/m3 saldo, ambos en millones EUR. Es una aproximación de rotación anual.
        row["velocidad_m3_aprox"] = (raw["pib_nominal_ea"] / raw["m3_saldo"]
                                     if raw["pib_nominal_ea"] is not None and raw["m3_saldo"] is not None else None)
        # Identidad exacta con las series ajustadas, no otro factor a añadir al modelo.
        d, m = factors["deflactor-pib-ea"], factors["monetario"]
        row["velocidad_implicita_indice_base100"] = 100 * d / m if d is not None and m is not None else None
        row["fuentes_con_datos"] = ", ".join(k for k in keys if vals[k] is not None)
        rows.append(row)
        prior_amount = result  # no saltar huecos para el cálculo interanual
        previous_values = raw
    return rows


def write_json(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def write_results(path: Path, rows: list[dict], fmt: str, decimal_comma: bool) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if fmt == "json":
        write_json(path, rows)
        return
    def serialize(x):
        if x is None:
            return ""
        if isinstance(x, float):
            val = format(x, ".10g")  # no redondear durante el cálculo
            return val.replace(".", ",") if decimal_comma else val
        return x
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]), delimiter=";")
        writer.writeheader()
        writer.writerows({k: serialize(v) for k, v in row.items()} for row in rows)


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Actualiza importes monetarios usando M3/PIB real y compara con índices de precios.",
        epilog="Los resultados monetarios son escenarios teóricos, no inflación observada. Los años incompletos quedan pendientes. Consulte docs/METHODOLOGY.md.")
    p.add_argument("--version", action="version", version=VERSION)
    p.add_argument("--anio-base", type=int, default=2008, help="Año base (por defecto 2008).")
    p.add_argument("--anio-fin", type=int, default=CURRENT_YEAR, help="Último año incluido (por defecto año actual).")
    p.add_argument("--importe-base", type=float, default=1000.0, help="Importe en euros del año base (por defecto 1000).")
    p.add_argument("--modelo", choices=MODELS, default="monetario", help="Modelo de la columna importe_equivalente_eur (por defecto monetario). Se generan todos los contrastes disponibles.")
    p.add_argument("--salida", type=Path, help="Ruta del CSV o JSON. Por defecto target/depreciacion.csv o target/depreciacion.json en la raíz del proyecto.")
    p.add_argument("--formato", choices=("csv", "json"), default="csv", help="Formato de salida (por defecto CSV con separador punto y coma).")
    p.add_argument("--decimal-coma", action="store_true", help="Usa coma decimal en CSV (útil para Excel configurado en español).")
    p.add_argument("--cache-dir", type=Path, default=PROJECT_ROOT / "tmp" / "cache_depreciacion", help="Carpeta para conservar respuestas originales y SHA-256 (por defecto tmp/cache_depreciacion en la raíz del proyecto).")
    p.add_argument("--offline", action="store_true", help="Usa exclusivamente el caché del mismo rango de años, sin consultar internet.")
    p.add_argument("--timeout", type=float, default=25.0, help="Segundos de espera por petición (por defecto 25).")
    p.add_argument("--reintentos", type=int, default=1, help="Reintentos adicionales para fallos transitorios (por defecto 1).")
    p.add_argument("--estricto", action="store_true", help="Falla también si una fuente de contraste no está disponible o faltan años completos anteriores al actual para el modelo elegido.")
    return p


def main(argv: list[str] | None = None) -> int:
    p = parser()
    args = p.parse_args(argv)
    if not (1999 <= args.anio_base <= args.anio_fin <= CURRENT_YEAR):
        p.error(f"Se exige 1999 <= año base <= año fin <= {CURRENT_YEAR} (existencia del euro).")
    if not math.isfinite(args.importe_base) or args.importe_base <= 0:
        p.error("El importe base debe ser positivo y finito.")
    if not math.isfinite(args.timeout) or args.timeout <= 0 or not 0 <= args.reintentos <= 5:
        p.error("El timeout debe ser positivo y los reintentos estar entre 0 y 5.")
    if args.decimal_coma and args.formato != "csv":
        p.error("--decimal-coma solo es válido con --formato csv.")
    path = args.salida or PROJECT_ROOT / "target" / f"depreciacion.{args.formato}"
    metadata_path = path.with_suffix(path.suffix + ".metadata.json")
    data: dict[str, dict[int, Observation]] = {}
    counts: dict[str, dict[int, int]] = {}
    receipts = []
    errors = []
    required = set(MODELS[args.modelo])
    for source in sources(args.anio_base, args.anio_fin):
        print(f"Consultando {source.key} ({source.provider})...", file=sys.stderr)
        try:
            payload, meta = get_cached(source, args.cache_dir, args.offline, args.timeout, args.reintentos)
            if source.monthly:
                monthly = parse_ecb(payload, source.ec_key)
                data[source.key], counts[source.key] = annualize(monthly, args.anio_base, args.anio_fin)
            else:
                data[source.key] = parse_eurostat(payload)
            receipts.append({"indice": source.key, "descripcion": source.name, "organismo": source.provider,
                             **meta, "anios_validos": sorted(data[source.key])})
        except (DataError, OSError, UnicodeError, json.JSONDecodeError) as exc:
            message = f"{source.key}: {exc}"
            print("AVISO: " + message, file=sys.stderr)
            errors.append(message)
            receipts.append({"indice": source.key, "descripcion": source.name, "organismo": source.provider,
                             "url": source.url, "error": str(exc)})
            if source.key in required or args.estricto:
                print("ERROR: fuente requerida no disponible. No se ha escrito una tabla nueva.", file=sys.stderr)
                return 1
    try:
        rows = make_rows(data, counts, args.anio_base, args.anio_fin, args.importe_base, args.modelo, CURRENT_YEAR)
        missing = [row["anio"] for row in rows if row["anio"] < CURRENT_YEAR and row["importe_equivalente_eur"] is None]
        if missing and args.estricto:
            raise DataError(f"Faltan años históricos completos del modelo elegido: {missing}")
        if missing:
            errors.append(f"Años históricos pendientes del modelo elegido: {missing}")
        metadata = {"version": VERSION, "generado_utc": utc_now(), "modelo": args.modelo,
                    "anio_base": args.anio_base, "anio_fin": args.anio_fin, "importe_base": args.importe_base,
                    "ponderaciones_logaritmicas": {s: MODELS[args.modelo].get(s, 0) for s in sorted({x.key for x in sources(args.anio_base, args.anio_fin)})},
                    "todos_los_modelos": MODELS, "frecuencia": "anual; media de 12 cierres mensuales de M3",
                    "supuesto_monetario": "Velocidad constante; proxy de expansión monetaria por unidad de PIB real, no inflación observada.",
                    "fuentes": receipts, "avisos": errors,
                    "anios_pendientes": [r["anio"] for r in rows if r["importe_equivalente_eur"] is None],
                    "redondeo": "CSV: 10 cifras significativas; cálculos sin redondeo intermedio."}
        write_results(path, rows, args.formato, args.decimal_coma)
        write_json(metadata_path, metadata)
    except (DataError, OSError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    print(f"Tabla: {path} | {len(rows)} filas; pendientes: {metadata['anios_pendientes']}")
    print(f"Metadatos y fuentes: {metadata_path}")
    if errors:
        print("Existen avisos en los metadatos; los campos sin datos quedan vacíos.", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
