#!/usr/bin/env python3
"""Fetch WGS84 coordinates for ``agh_places`` rows via Nominatim (OpenStreetMap).

Respects the public usage policy: one request per second, identifiable User-Agent.
Merge results into ``src/disease_spread_model/agh_geocode_cache.json``.

Usage (from repo root)::

    uv run python scripts/geocode_agh_places.py
    uv run python scripts/geocode_agh_places.py --plot /tmp/agh_layout.png

``--force`` re-fetches every id (overwrites cache). Default run skips ids already
present so trusted ``approximate: false`` rows are kept. Retired place ids are
dropped from the cache after each run.

Do not hammer this script in CI; regenerate only when dorm addresses change.
"""

from __future__ import annotations

import argparse
import json
import math
import ssl
import time
import urllib.parse
import urllib.request
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path

# -----------------------------------------------------------------------------
# Imports after sys.path hygiene when run as loose script
# -----------------------------------------------------------------------------
_REPO_ROOT = Path(__file__).resolve().parents[1]
import sys

if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT / "src"))

from disease_spread_model.agh_places import _PLACE_ROWS  # noqa: E402

USER_AGENT = "disease-spread-model/0.1 (campus placelist; university project)"
NOMINATIM = "https://nominatim.openstreetmap.org/search"
_CACHE_REL = Path("src/disease_spread_model/agh_geocode_cache.json")

# New pavilion id -> retired cache key whose coordinates we keep when ``approximate: false``.
_LEGACY_COORDS_SEED: dict[str, str] = {
    "PAV_D10": "FAC_WiFIS_D10",
    "PAV_D17": "FAC_WiT_D17",
    "PAV_C5": "ENERGY_CENTER_C5",
}

_COLLAPSE_RADIUS_M = 2.5

# Rough WGS84 box around AGH main campus (excludes Podgórze / Skawina false positives).
_AGH_CAMPUS_BOX = (50.03, 50.10, 19.88, 19.96)


def _asciify(txt: str) -> str:
    """Fold PL diacritics for Nominatim free-text queries (more reliable than raw UTF-8)."""
    pl = str.maketrans(
        "\u0105\u0107\u0119\u0142\u0144\u00f3\u015b\u017a\u017c"
        "\u0104\u0106\u0118\u0141\u0143\u00d3\u015a\u0179\u017b",
        "acelnoszzACELNOSZZ",
    )
    return txt.translate(pl)


def _postal_and_city(postal_city: str) -> tuple[str, str]:
    parts = postal_city.strip().split(None, 1)
    if len(parts) == 2 and parts[0][:1].isdigit():
        return parts[0], parts[1]
    return "", postal_city.strip()


def _street_housenumber(street_line: str) -> tuple[str, str]:
    raw = street_line.strip()
    for prefix in ("ul.", "al.", "Ul.", "Al."):
        if raw.startswith(prefix):
            raw = raw[len(prefix) :].strip()
            break
    bits = raw.rsplit(None, 1)
    if len(bits) == 2 and bits[1] and bits[1][0].isdigit():
        return bits[0], bits[1]
    return street_line.strip(), ""


def _street_for_structured(street_line: str) -> str:
    name, hno = _street_housenumber(street_line)
    if not hno:
        return name
    return f"{hno} {name}"


def _osm_street_synonym_query(street_line: str) -> str | None:
    """Official PL street names vs OSM cadastre (e.g. Leona vs Józefa Rostafińskiego)."""
    road, hn = _street_housenumber(street_line)
    if not hn:
        return None
    rl = road.lower()
    syn: str | None = None
    if "rostafińskiego" in rl:
        syn = f"Rostafinskiego {hn}"
    elif "tokarskiego" in rl:
        syn = f"Tokarskiego {hn}"
    elif "budryka" in rl or "staszica" in rl:
        syn = f"Budryka {hn}"
    elif "reymonta" in rl:
        syn = f"Reymonta {hn}"
    elif "czarnowiejska" in rl:
        syn = f"Czarnowiejska {hn}"
    elif "mickiewicza" in rl:
        syn = f"Mickiewicza {hn}"
    elif "kawiory" in rl:
        syn = f"Kawiory {hn}"
    elif "gramatyka" in rl:
        syn = f"Gramatyka {hn}"
    elif "nawojki" in rl:
        syn = f"Nawojki {hn}"
    if syn is None:
        return None
    return f"{syn}, Krakow, Poland"


def _nominatim_query(row: dict) -> str:
    """Prefer building-specific wording where many places share one street number."""
    pid = row["id"]
    street = row["street_line"]
    city = row["postal_city"]
    bc = row.get("building_code")

    if pid == "PAV_A0":
        return _asciify(f"Akademia Gorniczo-Hutnicza rektorat Gmach Glowny, {street}, {city}, Poland")
    if pid == "LIBRARY_MAIN_U1":
        return _asciify(f"Biblioteka Glowna AGH, {street}, {city}, Poland")
    if pid == "ADMIN_STUDENT_CAMPUS_MIASTECZKO":
        osm = _osm_street_synonym_query(street)
        if osm:
            return osm
        return _asciify(f"Miasteczko Studenckie AGH, {street}, {city}, Poland")
    if pid == "DS_ALFA":
        return "Reymonta 17, Krakow, Poland"
    if row["type"].value == "dormitory":
        osm = _osm_street_synonym_query(street)
        if osm:
            return osm
        return _asciify(f"{street}, {city}, Poland")

    if str(pid).startswith("PAV_") and bc:
        sl = street.lower()
        if pid == "PAV_D9":
            return _asciify(f"AGH pawilon D-9 Kawiory 40, {street}, {city}, Poland")
        if pid == "PAV_D12":
            return _asciify(f"AGH dobudowka pawilonu Kawiory 40 D-12, {street}, {city}, Poland")
        if pid == "PAV_D10":
            return _asciify(f"Pawilon D-10 AGH WiFIS, {street}, {city}, Poland")
        if pid == "PAV_D17":
            return "Wydzial Informatyki AGH, Kawiory 21, Krakow, Poland"
        if pid in ("PAV_C5", "PAV_C6"):
            osm = _osm_street_synonym_query(street)
            if osm:
                return osm
            return _asciify(f"Centrum Energetyki AGH pawilon {bc}, {street}, {city}, Poland")
        if "mickiewicza" in sl and "30" in street:
            return _asciify(f"Pawilon {bc} AGH, {street}, {city}, Poland")
        return _asciify(f"AGH pawilon {bc}, {street}, {city}, Poland")

    osm = _osm_street_synonym_query(street)
    if osm:
        return osm
    return _asciify(f"{street}, {city}, Poland")


def _fetch_coordinates_q(
    q: str, ctx: ssl.SSLContext, *, campus_only: bool = False
) -> tuple[float, float, str | None] | None:
    limit = 10 if campus_only else 1
    params = urllib.parse.urlencode({"q": q, "format": "json", "limit": limit})
    url = f"{NOMINATIM}?{params}"
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, context=ctx, timeout=45) as resp:
        body = resp.read().decode()
    arr = json.loads(body)
    if not arr:
        return None
    for hit in arr:
        lat, lon = float(hit["lat"]), float(hit["lon"])
        disp = hit.get("display_name")
        if campus_only and (
            not _in_agh_campus_bbox(lat, lon) or _display_likely_wrong_mickiewicza30(disp)
        ):
            continue
        return lat, lon, disp
    return None


def _fetch_coordinates_structured(
    street_line: str, postal_city: str, ctx: ssl.SSLContext
) -> tuple[float, float, str | None] | None:
    pc, city = _postal_and_city(postal_city)
    street = _street_for_structured(street_line)
    params = {
        "street": _asciify(street),
        "city": _asciify(city),
        "postalcode": pc,
        "country": "Poland",
        "format": "json",
        "limit": 1,
    }
    url = f"{NOMINATIM}?{urllib.parse.urlencode(params)}"
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, context=ctx, timeout=45) as resp:
        body = resp.read().decode()
    arr = json.loads(body)
    if not arr:
        return None
    hit = arr[0]
    return float(hit["lat"]), float(hit["lon"]), hit.get("display_name")


def _is_mickiewicza_campus_30(street_line: str) -> bool:
    sl = street_line.lower()
    return "mickiewicza" in sl and "30" in street_line


def _in_agh_campus_bbox(lat: float, lon: float) -> bool:
    lo_lat, hi_lat, lo_lon, hi_lon = _AGH_CAMPUS_BOX
    return lo_lat <= lat <= hi_lat and lo_lon <= lon <= hi_lon


def _display_likely_wrong_mickiewicza30(display: str | None) -> bool:
    """Nominatim often maps free-text 'Mickiewicza 30' to wrong '30' elsewhere."""
    if not display:
        return False
    low = display.lower()
    if "zamoyskiego" in low or "podgórze" in low or "podgorze" in low:
        return True
    if "skawina" in low:
        return True
    return False


def _resolve_coordinates(
    row: dict, ctx: ssl.SSLContext, delay_s: float
) -> tuple[float, float, str | None, str]:
    street = row["street_line"]
    city = row["postal_city"]

    def try_once(
        source: str, getter: Callable[[], tuple[float, float, str | None] | None]
    ) -> tuple[float, float, str | None, str] | None:
        time.sleep(delay_s)
        got = getter()
        if got is None:
            return None
        lat, lon, disp = got
        if _is_mickiewicza_campus_30(street):
            if not _in_agh_campus_bbox(lat, lon) or _display_likely_wrong_mickiewicza30(disp):
                return None
        return lat, lon, disp, source

    if _is_mickiewicza_campus_30(street):
        hit = try_once(
            f"structured:{_asciify(_street_for_structured(street))}",
            lambda: _fetch_coordinates_structured(street, city, ctx),
        )
        if hit is not None:
            return hit

    qs: list[str] = [_nominatim_query(row)]
    if _is_mickiewicza_campus_30(street):
        qs.append(
            _asciify(f"Akademia Gorniczo-Hutnicza im. Stanislawa Staszica, {street}, {city}, Poland")
        )
        qs.append(_asciify(f"University of Science and Technology AGH, {street}, {city}, Poland"))
        qs.append(_asciify(f"AGH, {street}, {city}, Poland"))
        if row["id"] == "LIBRARY_MAIN_U1":
            qs.append(_asciify("Biblioteka Glowna U-1 AGH, Krakow, Poland"))
        bc = row.get("building_code")
        if bc and str(row["id"]).startswith("PAV_"):
            qs.append(_asciify(f"{bc}, AGH Krakow, Poland"))

    syn = _osm_street_synonym_query(street)
    if syn and syn not in qs and not _is_mickiewicza_campus_30(street):
        qs.append(syn)

    mick = _is_mickiewicza_campus_30(street)
    q_campus_modes = [mick, False] if mick else [False]
    for q in qs:
        for campus_only in q_campus_modes:
            hit = try_once(
                q,
                lambda q=q, campus_only=campus_only: _fetch_coordinates_q(
                    q, ctx, campus_only=campus_only
                ),
            )
            if hit is not None:
                return hit

    hit = try_once(
        f"structured:{_asciify(_street_for_structured(street))}",
        lambda: _fetch_coordinates_structured(street, city, ctx),
    )
    if hit is not None:
        return hit

    msg = f"no usable Nominatim results for place {row['id']!r} (tried {qs!r})"
    raise RuntimeError(msg)


def _load_cache(path: Path) -> dict:
    if not path.exists():
        return {"places": {}}
    return json.loads(path.read_text(encoding="utf-8"))


def _haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = math.sin(dlat / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dlon / 2) ** 2
    return 2 * r * math.asin(min(1.0, math.sqrt(a)))


def _seed_from_legacy(
    places_out: dict[str, dict],
    *,
    force: bool,
) -> None:
    if force:
        return
    for new_id, legacy_id in _LEGACY_COORDS_SEED.items():
        if new_id in places_out:
            continue
        old = places_out.get(legacy_id)
        if not old:
            continue
        if old.get("approximate", False):
            continue
        seeded = dict(old)
        q_prev = str(seeded.get("nominatim_query", ""))
        seeded["nominatim_query"] = f"migrated:{legacy_id}" + (f" ({q_prev})" if q_prev else "")
        places_out[new_id] = seeded


def _mark_collapsed_geocodes(places_out: dict[str, dict], row_ids: list[str]) -> None:
    """If two different places share virtually the same coordinates, mark both approximate."""
    have = [pid for pid in row_ids if pid in places_out]
    for i, a in enumerate(have):
        ga = places_out[a]
        la, oa = float(ga["lat"]), float(ga["lon"])
        for b in have[i + 1 :]:
            gb = places_out[b]
            lb, ob = float(gb["lat"]), float(gb["lon"])
            if _haversine_m(la, oa, lb, ob) <= _COLLAPSE_RADIUS_M:
                ga["approximate"] = True
                gb["approximate"] = True


def run(*, force: bool, delay_s: float) -> Path:
    out_path = _REPO_ROOT / _CACHE_REL
    out_path.parent.mkdir(parents=True, exist_ok=True)
    cache = _load_cache(out_path)
    places_out: dict[str, dict] = dict(cache.get("places", {}))
    valid_ids = {row["id"] for row in _PLACE_ROWS}
    ctx = ssl.create_default_context()

    _seed_from_legacy(places_out, force=force)

    for row in _PLACE_ROWS:
        pid = row["id"]
        if pid in places_out and not force:
            continue
        lat, lon, disp, used = _resolve_coordinates(row, ctx, delay_s)
        places_out[pid] = {
            "lat": lat,
            "lon": lon,
            "approximate": False,
            "nominatim_query": used,
            "nominatim_display": disp,
        }

    row_ids = [row["id"] for row in _PLACE_ROWS]
    _mark_collapsed_geocodes(places_out, row_ids)

    places_out = {pid: places_out[pid] for pid in places_out if pid in valid_ids}

    payload = {
        "generated_utc": datetime.now(UTC).isoformat(),
        "attribution": "Geocoding © OpenStreetMap contributors (ODbL). https://www.openstreetmap.org/copyright",
        "places": places_out,
    }
    out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return out_path


def main() -> None:
    ap = argparse.ArgumentParser(description="Geocode AGH place rows into a JSON cache.")
    ap.add_argument("--force", action="store_true", help="Re-fetch every id even if cached (overwrites).")
    ap.add_argument("--delay", type=float, default=1.1, help="Seconds between Nominatim calls (default 1.1).")
    ap.add_argument("--plot", metavar="PATH", help="Write matplotlib layout PNG to PATH.")
    args = ap.parse_args()
    path = run(force=args.force, delay_s=args.delay)
    print(f"Wrote {path} with {len(json.loads(path.read_text())['places'])} places")
    if args.plot:
        import matplotlib.pyplot as plt

        sys.path.insert(0, str(_REPO_ROOT / "src"))
        from disease_spread_model.agh_places import get_places, plot_layout

        plot_layout()
        plt.tight_layout()
        plt.savefig(args.plot, dpi=150)
        print(f"Saved plot {args.plot}")


if __name__ == "__main__":
    main()
