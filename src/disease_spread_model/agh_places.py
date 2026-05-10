"""AGH main campus / Miasteczko geographical catalog for the epidemic ABM prototype.

Coordinates are bundled in ``agh_geocode_cache.json`` (generated via
``scripts/geocode_agh_places.py``). Design follow-up branches for the simulator:
calendar time step resolution; spatial mixing kernel (same cell vs cohort);
compartment model (SEIR+); nightlife / czwartek as capacity hub; interventions
(quarantine location, isolation compliance, contact multipliers).

Source notes cite Miasteczko Studenckie dorm pages (2025/2026) and AGH CKIM /
official building-classification lists (pawilony A‑0 … D‑18, U‑1).
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Any, Iterable


class PlaceType(str, Enum):
    DORMITORY = "dormitory"
    ACADEMIC = "academic"
    ADMIN = "admin"
    FOOD_RETAIL = "food_retail"
    SPORTS = "sports"
    SOCIAL_VENUE = "social_venue"
    TRANSIT_HUB = "transit_hub"
    PUBLIC_SPACE = "public_space"


@dataclass(frozen=True, slots=True)
class Place:
    id: str
    official_name_pl: str
    common_name_en: str | None
    type: PlaceType
    street_line: str
    postal_city: str
    building_code: str | None
    lat: float
    lon: float
    approximate: bool
    source_note: str

    def full_address_line(self) -> str:
        return f"{self.street_line}, {self.postal_city}, Poland"


def _cache_path() -> Path:
    return Path(__file__).with_name("agh_geocode_cache.json")


def _load_geocode_lookup() -> dict[str, dict[str, Any]]:
    path = _cache_path()
    if not path.exists():
        msg = (
            f"Missing {path.name}; run `python scripts/geocode_agh_places.py` "
            "(network) to regenerate the cache."
        )
        raise FileNotFoundError(msg)
    data = json.loads(path.read_text(encoding="utf-8"))
    raw = data.get("places", {})
    return {str(k): dict(v) for k, v in raw.items()}


_PLACE_ROWS: tuple[dict[str, Any], ...] = (
    {
        "id": "DS_ALFA",
        "official_name_pl": "DS Alfa",
        "common_name_en": "DS Alfa",
        "type": PlaceType.DORMITORY,
        "street_line": "ul. Stanisława Reymonta 17",
        "postal_city": "30-059 Kraków",
        "building_code": None,
        "source_note": "Miasteczko Studenckie AGH / Dormitories (EN), DS Alfa",
    },
    {
        "id": "DS_1_OLIMP",
        "official_name_pl": "DS1 Olimp",
        "common_name_en": "DS1 Olimp",
        "type": PlaceType.DORMITORY,
        "street_line": "ul. Leona Rostafińskiego 9",
        "postal_city": "30-072 Kraków",
        "building_code": None,
        "source_note": "Miasteczko Studenckie AGH / Dormitories (EN), DS1",
    },
    {
        "id": "DS_2_BABILON",
        "official_name_pl": "DS2 Babilon",
        "common_name_en": "DS2 Babilon",
        "type": PlaceType.DORMITORY,
        "street_line": "ul. Leona Rostafińskiego 11",
        "postal_city": "30-072 Kraków",
        "building_code": None,
        "source_note": "Miasteczko Studenckie AGH / Dormitories (EN), DS2",
    },
    {
        "id": "DS_3_AKROPOL",
        "official_name_pl": "DS3 Akropol",
        "common_name_en": "DS3 Akropol",
        "type": PlaceType.DORMITORY,
        "street_line": "ul. Stanisława Tokarskiego 1",
        "postal_city": "30-065 Kraków",
        "building_code": None,
        "source_note": "Miasteczko Studenckie AGH / Dormitories (EN), DS3",
    },
    {
        "id": "DS_4_FILUTEK",
        "official_name_pl": "DS4 Filutek",
        "common_name_en": "DS4 Filutek",
        "type": PlaceType.DORMITORY,
        "street_line": "ul. Leona Rostafińskiego 10",
        "postal_city": "30-072 Kraków",
        "building_code": None,
        "source_note": "Miasteczko Studenckie AGH / Dormitories (EN), DS4",
    },
    {
        "id": "DS_5_STRUMYK",
        "official_name_pl": "DS5 Strumyk",
        "common_name_en": "DS5 Strumyk",
        "type": PlaceType.DORMITORY,
        "street_line": "ul. Leona Rostafińskiego 8",
        "postal_city": "30-072 Kraków",
        "building_code": None,
        "source_note": "Miasteczko Studenckie AGH / Dormitories (EN), DS5",
    },
    {
        "id": "DS_6_BRATEK",
        "official_name_pl": "DS6 Bratek",
        "common_name_en": "DS6 Bratek",
        "type": PlaceType.DORMITORY,
        "street_line": "ul. Leona Rostafińskiego 6",
        "postal_city": "30-072 Kraków",
        "building_code": None,
        "source_note": "Miasteczko Studenckie AGH / Dormitories (EN), DS6",
    },
    {
        "id": "DS_7_ZASCIANEK",
        "official_name_pl": "DS7 Zaścianek",
        "common_name_en": "DS7 Zascianek",
        "type": PlaceType.DORMITORY,
        "street_line": "ul. Leona Rostafińskiego 4",
        "postal_city": "30-072 Kraków",
        "building_code": None,
        "source_note": "Miasteczko Studenckie AGH / Dormitories (EN), DS7",
    },
    {
        "id": "DS_8_STOKROTKA",
        "official_name_pl": "DS8 Stokrotka",
        "common_name_en": "DS8 Stokrotka",
        "type": PlaceType.DORMITORY,
        "street_line": "ul. Leona Rostafińskiego 2",
        "postal_city": "30-072 Kraków",
        "building_code": None,
        "source_note": "Miasteczko Studenckie AGH / Dormitories (EN), DS8",
    },
    {
        "id": "DS_9_OMEGA",
        "official_name_pl": "DS9 Omega",
        "common_name_en": "DS9 Omega",
        "type": PlaceType.DORMITORY,
        "street_line": "ul. Stanisława Budryka 9",
        "postal_city": "30-072 Kraków",
        "building_code": None,
        "source_note": "Miasteczko Studenckie AGH / Dormitories (EN), DS9 (listed as ul. Budryka 9)",
    },
    {
        "id": "DS_10_HAJDUCZEK",
        "official_name_pl": "DS10 Hajduczek",
        "common_name_en": "DS10 Hajduczek",
        "type": PlaceType.DORMITORY,
        "street_line": "ul. Stanisława Budryka 7",
        "postal_city": "30-072 Kraków",
        "building_code": None,
        "source_note": "Miasteczko Studenckie AGH / Dormitories (EN), DS10 (listed as ul. Budryka 7)",
    },
    {
        "id": "DS_11_BONUS",
        "official_name_pl": "DS11 Bonus",
        "common_name_en": "DS11 Bonus",
        "type": PlaceType.DORMITORY,
        "street_line": "ul. Stanisława Budryka 5",
        "postal_city": "30-072 Kraków",
        "building_code": None,
        "source_note": "Miasteczko Studenckie AGH / Dormitories (EN), DS11 (listed as ul. Budryka 5)",
    },
    {
        "id": "DS_12_PROMYK",
        "official_name_pl": "DS12 Promyk",
        "common_name_en": "DS12 Promyk",
        "type": PlaceType.DORMITORY,
        "street_line": "ul. Stanisława Budryka 3",
        "postal_city": "30-072 Kraków",
        "building_code": None,
        "source_note": "Miasteczko Studenckie AGH / Dormitories (EN), DS12 (listed as ul. Budryka 3)",
    },
    {
        "id": "DS_13_STRASZNY_DWOR",
        "official_name_pl": "DS13 Straszny Dwór",
        "common_name_en": "DS13 Straszny Dwor",
        "type": PlaceType.DORMITORY,
        "street_line": "ul. Stanisława Budryka 1",
        "postal_city": "30-072 Kraków",
        "building_code": None,
        "source_note": "Miasteczko Studenckie AGH / Dormitories (EN), DS13 (listed as ul. Budryka 1)",
    },
    {
        "id": "DS_14_KAPITOL",
        "official_name_pl": "DS14 Kapitol",
        "common_name_en": "DS14 Kapitol",
        "type": PlaceType.DORMITORY,
        "street_line": "ul. Stanisława Budryka 2",
        "postal_city": "30-072 Kraków",
        "building_code": None,
        "source_note": "Miasteczko Studenckie AGH / Dormitories (EN), DS14 (listed as ul. Budryka 2)",
    },
    {
        "id": "DS_15_MARATON",
        "official_name_pl": "DS15 Maraton",
        "common_name_en": "DS15 Maraton",
        "type": PlaceType.DORMITORY,
        "street_line": "ul. Stanisława Tokarskiego 10",
        "postal_city": "30-065 Kraków",
        "building_code": None,
        "source_note": "Miasteczko Studenckie AGH / Dormitories (EN), DS15",
    },
    {
        "id": "DS_16_ITAKA",
        "official_name_pl": "DS16 Itaka",
        "common_name_en": "DS16 Itaka",
        "type": PlaceType.DORMITORY,
        "street_line": "ul. Stanisława Tokarskiego 8",
        "postal_city": "30-065 Kraków",
        "building_code": None,
        "source_note": "Miasteczko Studenckie AGH / Dormitories (EN), DS16",
    },
    {
        "id": "DS_17_ARKADIA",
        "official_name_pl": "DS17 Arkadia",
        "common_name_en": "DS17 Arkadia",
        "type": PlaceType.DORMITORY,
        "street_line": "ul. Stanisława Tokarskiego 6",
        "postal_city": "30-065 Kraków",
        "building_code": None,
        "source_note": "Miasteczko Studenckie AGH / Dormitories (EN), DS17",
    },
    {
        "id": "DS_18_ODYSEJA",
        "official_name_pl": "DS18 Odyseja",
        "common_name_en": "DS18 Odyseja",
        "type": PlaceType.DORMITORY,
        "street_line": "ul. Stanisława Tokarskiego 4",
        "postal_city": "30-065 Kraków",
        "building_code": None,
        "source_note": "Miasteczko Studenckie AGH / Dormitories (EN), DS18",
    },
    {
        "id": "DS_19_APOLLO",
        "official_name_pl": "DS19 Apollo",
        "common_name_en": "DS19 Apollo",
        "type": PlaceType.DORMITORY,
        "street_line": "ul. Stanisława Tokarskiego 2",
        "postal_city": "30-065 Kraków",
        "building_code": None,
        "source_note": "Miasteczko Studenckie AGH / Dormitories (EN), DS19",
    },
    {
        "id": "LIBRARY_MAIN_U1",
        "official_name_pl": "Biblioteka Główna AGH",
        "common_name_en": "AGH Main Library",
        "type": PlaceType.ACADEMIC,
        "street_line": "al. Adama Mickiewicza 30",
        "postal_city": "30-059 Kraków",
        "building_code": "U-1",
        "source_note": "bg.agh.edu.pl contact / location (pawilon U-1)",
    },
    {
        "id": "PAV_A0",
        "official_name_pl": "Gmach Główny AGH (A-0)",
        "common_name_en": "AGH Main Building (A-0)",
        "type": PlaceType.ADMIN,
        "street_line": "al. Adama Mickiewicza 30",
        "postal_city": "30-059 Kraków",
        "building_code": "A-0",
        "source_note": "AGH klasyfikacja budynków / CKIM — administracja centralna, pawilon dydaktyczno-naukowy",
    },
    {
        "id": "PAV_A1",
        "official_name_pl": "Pawilon A-1",
        "common_name_en": "Pavilion A-1",
        "type": PlaceType.ACADEMIC,
        "street_line": "al. Adama Mickiewicza 30",
        "postal_city": "30-059 Kraków",
        "building_code": "A-1",
        "source_note": "AGH klasyfikacja budynków / CKIM — pawilon dydaktyczno-naukowy",
    },
    {
        "id": "PAV_A2",
        "official_name_pl": "Pawilon A-2",
        "common_name_en": "Pavilion A-2",
        "type": PlaceType.ACADEMIC,
        "street_line": "al. Adama Mickiewicza 30",
        "postal_city": "30-059 Kraków",
        "building_code": "A-2",
        "source_note": "AGH klasyfikacja budynków / CKIM — pawilon dydaktyczno-naukowy",
    },
    {
        "id": "PAV_A3",
        "official_name_pl": "Pawilon A-3",
        "common_name_en": "Pavilion A-3",
        "type": PlaceType.ACADEMIC,
        "street_line": "al. Adama Mickiewicza 30",
        "postal_city": "30-059 Kraków",
        "building_code": "A-3",
        "source_note": "AGH klasyfikacja budynków / CKIM — pawilon dydaktyczno-naukowy",
    },
    {
        "id": "PAV_A4",
        "official_name_pl": "Pawilon A-4",
        "common_name_en": "Pavilion A-4",
        "type": PlaceType.ACADEMIC,
        "street_line": "al. Adama Mickiewicza 30",
        "postal_city": "30-059 Kraków",
        "building_code": "A-4",
        "source_note": "AGH klasyfikacja budynków / CKIM — pawilon dydaktyczno-naukowy",
    },
    {
        "id": "PAV_B1",
        "official_name_pl": "Pawilon B-1",
        "common_name_en": "Pavilion B-1",
        "type": PlaceType.ACADEMIC,
        "street_line": "al. Adama Mickiewicza 30",
        "postal_city": "30-059 Kraków",
        "building_code": "B-1",
        "source_note": "AGH klasyfikacja budynków / CKIM — pawilon dydaktyczno-naukowy",
    },
    {
        "id": "PAV_B2",
        "official_name_pl": "Pawilon B-2",
        "common_name_en": "Pavilion B-2",
        "type": PlaceType.ACADEMIC,
        "street_line": "al. Adama Mickiewicza 30",
        "postal_city": "30-059 Kraków",
        "building_code": "B-2",
        "source_note": "AGH klasyfikacja budynków / CKIM — pawilon dydaktyczno-naukowy",
    },
    {
        "id": "PAV_B3",
        "official_name_pl": "Pawilon B-3",
        "common_name_en": "Pavilion B-3",
        "type": PlaceType.ACADEMIC,
        "street_line": "al. Adama Mickiewicza 30",
        "postal_city": "30-059 Kraków",
        "building_code": "B-3",
        "source_note": "AGH klasyfikacja budynków / CKIM — pawilon dydaktyczno-naukowy",
    },
    {
        "id": "PAV_B4",
        "official_name_pl": "Pawilon B-4",
        "common_name_en": "Pavilion B-4",
        "type": PlaceType.ACADEMIC,
        "street_line": "al. Adama Mickiewicza 30",
        "postal_city": "30-059 Kraków",
        "building_code": "B-4",
        "source_note": "AGH klasyfikacja budynków / CKIM — pawilon dydaktyczno-naukowy",
    },
    {
        "id": "PAV_B5",
        "official_name_pl": "Pawilon B-5",
        "common_name_en": "Pavilion B-5",
        "type": PlaceType.ACADEMIC,
        "street_line": "ul. Czarnowiejska 66",
        "postal_city": "30-054 Kraków",
        "building_code": "B-5",
        "source_note": "AGH klasyfikacja budynków / CKIM — pawilon dydaktyczno-naukowy",
    },
    {
        "id": "PAV_B6",
        "official_name_pl": "Pawilon B-6",
        "common_name_en": "Pavilion B-6",
        "type": PlaceType.ACADEMIC,
        "street_line": "al. Adama Mickiewicza 30",
        "postal_city": "30-059 Kraków",
        "building_code": "B-6",
        "source_note": "AGH klasyfikacja budynków / CKIM — pawilon dydaktyczno-naukowy",
    },
    {
        "id": "PAV_B7",
        "official_name_pl": "Pawilon Matematyki B-7",
        "common_name_en": "Mathematics pavilion B-7",
        "type": PlaceType.ACADEMIC,
        "street_line": "ul. Czarnowiejska 70",
        "postal_city": "30-054 Kraków",
        "building_code": "B-7",
        "source_note": "AGH klasyfikacja budynków / CKIM — pawilon dydaktyczno-naukowy",
    },
    {
        "id": "PAV_B8",
        "official_name_pl": "Centrum Ceramiki B-8",
        "common_name_en": "Ceramics Centre B-8",
        "type": PlaceType.ACADEMIC,
        "street_line": "al. Adama Mickiewicza 30",
        "postal_city": "30-059 Kraków",
        "building_code": "B-8",
        "source_note": "AGH klasyfikacja budynków / CKIM — pawilon dydaktyczno-naukowy",
    },
    {
        "id": "PAV_B9",
        "official_name_pl": "Pawilon B-9",
        "common_name_en": "Pavilion B-9",
        "type": PlaceType.ACADEMIC,
        "street_line": "ul. Czarnowiejska 74",
        "postal_city": "30-054 Kraków",
        "building_code": "B-9",
        "source_note": "AGH klasyfikacja budynków / CKIM — pawilon dydaktyczno-naukowy",
    },
    {
        "id": "PAV_C1",
        "official_name_pl": "Pawilon C-1",
        "common_name_en": "Pavilion C-1",
        "type": PlaceType.ACADEMIC,
        "street_line": "al. Adama Mickiewicza 30",
        "postal_city": "30-059 Kraków",
        "building_code": "C-1",
        "source_note": "AGH klasyfikacja budynków / CKIM — pawilon dydaktyczno-naukowy",
    },
    {
        "id": "PAV_C2",
        "official_name_pl": "Pawilon C-2",
        "common_name_en": "Pavilion C-2",
        "type": PlaceType.ACADEMIC,
        "street_line": "al. Adama Mickiewicza 30",
        "postal_city": "30-059 Kraków",
        "building_code": "C-2",
        "source_note": "AGH klasyfikacja budynków / CKIM — pawilon dydaktyczno-naukowy",
    },
    {
        "id": "PAV_C3",
        "official_name_pl": "Pawilon C-3",
        "common_name_en": "Pavilion C-3",
        "type": PlaceType.ACADEMIC,
        "street_line": "al. Adama Mickiewicza 30",
        "postal_city": "30-059 Kraków",
        "building_code": "C-3",
        "source_note": "AGH klasyfikacja budynków / CKIM — pawilon dydaktyczno-naukowy",
    },
    {
        "id": "PAV_C4",
        "official_name_pl": "Pawilon C-4",
        "common_name_en": "Pavilion C-4",
        "type": PlaceType.ACADEMIC,
        "street_line": "al. Adama Mickiewicza 30",
        "postal_city": "30-059 Kraków",
        "building_code": "C-4",
        "source_note": "AGH klasyfikacja budynków / CKIM — pawilon dydaktyczno-naukowy",
    },
    {
        "id": "PAV_C5",
        "official_name_pl": "Centrum Energetyki C-5",
        "common_name_en": "AGH Energy Centre C-5",
        "type": PlaceType.ACADEMIC,
        "street_line": "ul. Czarnowiejska 36",
        "postal_city": "30-054 Kraków",
        "building_code": "C-5",
        "source_note": "AGH klasyfikacja budynków / CKIM — pawilon badawczo-komercyjny",
    },
    {
        "id": "PAV_C6",
        "official_name_pl": "Centrum Energetyki C-6",
        "common_name_en": "AGH Energy Centre C-6",
        "type": PlaceType.ACADEMIC,
        "street_line": "ul. Czarnowiejska 36",
        "postal_city": "30-054 Kraków",
        "building_code": "C-6",
        "source_note": "AGH klasyfikacja budynków / CKIM — pawilon dydaktyczno-naukowy",
    },
    {
        "id": "PAV_D1",
        "official_name_pl": "Pawilon Wibroakustyki D-1",
        "common_name_en": "Vibroacoustics pavilion D-1",
        "type": PlaceType.ACADEMIC,
        "street_line": "ul. Stanisława Reymonta 9",
        "postal_city": "30-059 Kraków",
        "building_code": "D-1",
        "source_note": "AGH klasyfikacja budynków / CKIM — pawilon dydaktyczno-naukowy",
    },
    {
        "id": "PAV_D4",
        "official_name_pl": "Pawilon D-4",
        "common_name_en": "Pavilion D-4",
        "type": PlaceType.ACADEMIC,
        "street_line": "al. Adama Mickiewicza 30",
        "postal_city": "30-059 Kraków",
        "building_code": "D-4",
        "source_note": "AGH klasyfikacja budynków / CKIM — pawilon dydaktyczno-naukowy",
    },
    {
        "id": "PAV_D5",
        "official_name_pl": "Pawilon Telekomunikacji D-5",
        "common_name_en": "Telecommunications pavilion D-5",
        "type": PlaceType.ACADEMIC,
        "street_line": "ul. Czarnowiejska 78",
        "postal_city": "30-054 Kraków",
        "building_code": "D-5",
        "source_note": "AGH klasyfikacja budynków / CKIM — pawilon dydaktyczno-naukowy",
    },
    {
        "id": "PAV_D6",
        "official_name_pl": "Pawilon Telekomunikacji D-6",
        "common_name_en": "Telecommunications pavilion D-6",
        "type": PlaceType.ACADEMIC,
        "street_line": "ul. Czarnowiejska 78",
        "postal_city": "30-054 Kraków",
        "building_code": "D-6",
        "source_note": "AGH klasyfikacja budynków / CKIM — pawilon dydaktyczno-naukowy",
    },
    {
        "id": "PAV_D7",
        "official_name_pl": "Ząb Geologii D-7",
        "common_name_en": "Geology annex (ząb) D-7",
        "type": PlaceType.ACADEMIC,
        "street_line": "ul. Stanisława Reymonta 21b",
        "postal_city": "30-059 Kraków",
        "building_code": "D-7",
        "source_note": "AGH klasyfikacja budynków / CKIM — pawilon dydaktyczno-naukowy",
    },
    {
        "id": "PAV_D8",
        "official_name_pl": "Pawilon Odlewnictwa D-8",
        "common_name_en": "Foundry pavilion D-8",
        "type": PlaceType.ACADEMIC,
        "street_line": "ul. Stanisława Reymonta 23",
        "postal_city": "30-059 Kraków",
        "building_code": "D-8",
        "source_note": "AGH klasyfikacja budynków / CKIM — pawilon dydaktyczno-naukowy",
    },
    {
        "id": "PAV_D9",
        "official_name_pl": "Ząb Kawiory 40 D-9",
        "common_name_en": "Kawiory 40 annex D-9",
        "type": PlaceType.ACADEMIC,
        "street_line": "ul. Bogdana Kawiory 40",
        "postal_city": "30-055 Kraków",
        "building_code": "D-9",
        "source_note": "AGH klasyfikacja budynków / CKIM — pawilon dydaktyczno-naukowy",
    },
    {
        "id": "PAV_D10",
        "official_name_pl": "Pawilon Fizyki D-10 (WFiIS)",
        "common_name_en": "Physics pavilion D-10 (WiFIS)",
        "type": PlaceType.ACADEMIC,
        "street_line": "ul. Stanisława Reymonta 19",
        "postal_city": "30-059 Kraków",
        "building_code": "D-10",
        "source_note": "AGH klasyfikacja budynków / CKIM — pawilon dydaktyczno-naukowy; WFiIS",
    },
    {
        "id": "PAV_D11",
        "official_name_pl": "Pawilon Kawiory 26 D-11",
        "common_name_en": "Kawiory 26 pavilion D-11",
        "type": PlaceType.ACADEMIC,
        "street_line": "ul. Bogdana Kawiory 26a",
        "postal_city": "30-055 Kraków",
        "building_code": "D-11",
        "source_note": "AGH klasyfikacja budynków / CKIM — pawilon dydaktyczno-naukowy",
    },
    {
        "id": "PAV_D12",
        "official_name_pl": "Dobudówka do Pawilonu Kawiory 40 D-12",
        "common_name_en": "Annex to Kawiory 40 pavilion D-12",
        "type": PlaceType.ACADEMIC,
        "street_line": "ul. Bogdana Kawiory 40",
        "postal_city": "30-055 Kraków",
        "building_code": "D-12",
        "source_note": "AGH klasyfikacja budynków / CKIM — pawilon dydaktyczno-naukowy",
    },
    {
        "id": "PAV_D13",
        "official_name_pl": "Lipsk D-13",
        "common_name_en": "Lipsk building D-13",
        "type": PlaceType.ACADEMIC,
        "street_line": "ul. Jana Gramatyka 8A",
        "postal_city": "30-054 Kraków",
        "building_code": "D-13",
        "source_note": "AGH klasyfikacja budynków / CKIM — pawilon dydaktyczno-naukowy",
    },
    {
        "id": "PAV_D14",
        "official_name_pl": "Pawilon Zarządzania D-14",
        "common_name_en": "Management pavilion D-14",
        "type": PlaceType.ACADEMIC,
        "street_line": "ul. Jana Gramatyka 10",
        "postal_city": "30-054 Kraków",
        "building_code": "D-14",
        "source_note": "AGH klasyfikacja budynków / CKIM — pawilon dydaktyczno-naukowy",
    },
    {
        "id": "PAV_D15",
        "official_name_pl": "Cyfronet D-15",
        "common_name_en": "Cyfronet D-15",
        "type": PlaceType.ACADEMIC,
        "street_line": "ul. Stanisława Nawojki 11",
        "postal_city": "30-072 Kraków",
        "building_code": "D-15",
        "source_note": "AGH klasyfikacja budynków / CKIM — obiekt specjalny",
    },
    {
        "id": "PAV_D16",
        "official_name_pl": "ACMiN D-16",
        "common_name_en": "ACMiN D-16",
        "type": PlaceType.ACADEMIC,
        "street_line": "ul. Bogdana Kawiory 30",
        "postal_city": "30-055 Kraków",
        "building_code": "D-16",
        "source_note": "AGH klasyfikacja budynków / CKIM — pawilon naukowo-badawczy",
    },
    {
        "id": "PAV_D17",
        "official_name_pl": "Centrum Informatyki D-17",
        "common_name_en": "Computer Centre D-17",
        "type": PlaceType.ACADEMIC,
        "street_line": "ul. Bogdana Kawiory 21",
        "postal_city": "30-055 Kraków",
        "building_code": "D-17",
        "source_note": "AGH klasyfikacja budynków / CKIM — pawilon dydaktyczno-naukowy",
    },
    {
        "id": "PAV_D18",
        "official_name_pl": "Hala maszyn Cyfronetu D-18",
        "common_name_en": "Cyfronet machine hall D-18",
        "type": PlaceType.ACADEMIC,
        "street_line": "ul. Stanisława Nawojki 11a",
        "postal_city": "30-072 Kraków",
        "building_code": "D-18",
        "source_note": "AGH klasyfikacja budynków / CKIM — obiekt specjalny",
    },
    {
        "id": "ADMIN_STUDENT_CAMPUS_MIASTECZKO",
        "official_name_pl": "Zarząd Miasteczka Studenckiego AGH",
        "common_name_en": "AGH Student Campus administration",
        "type": PlaceType.ADMIN,
        "street_line": "ul. Leona Rostafińskiego 7a",
        "postal_city": "30-072 Kraków",
        "building_code": None,
        "source_note": "Footer address on Miasteczko site (7a Rostafińskiego St.)",
    },
)


def _build_places(geocode_lookup: dict[str, dict[str, Any]]) -> tuple[Place, ...]:
    out: list[Place] = []
    for row in _PLACE_ROWS:
        pid = row["id"]
        if pid not in geocode_lookup:
            raise KeyError(f"No geocode entry for place id {pid!r}")
        geo = geocode_lookup[pid]
        out.append(
            Place(
                id=pid,
                official_name_pl=row["official_name_pl"],
                common_name_en=row.get("common_name_en"),
                type=row["type"],
                street_line=row["street_line"],
                postal_city=row["postal_city"],
                building_code=row.get("building_code"),
                lat=float(geo["lat"]),
                lon=float(geo["lon"]),
                approximate=bool(geo.get("approximate", False)),
                source_note=str(row["source_note"]),
            )
        )
    return tuple(out)


def build_places_from_lookup(geocode_lookup: dict[str, dict[str, Any]]) -> tuple[Place, ...]:
    """Build ``Place`` tuples for tests or custom caches."""
    return _build_places(geocode_lookup)


_places_memo: tuple[Place, ...] | None = None


def get_places() -> tuple[Place, ...]:
    """All places (requires ``agh_geocode_cache.json`` next to this module)."""
    global _places_memo
    if _places_memo is None:
        _places_memo = _build_places(_load_geocode_lookup())
    return _places_memo


def __getattr__(name: str) -> Any:
    if name == "PLACES":
        return get_places()
    msg = f"module {__name__!r} has no attribute {name!r}"
    raise AttributeError(msg)


def places_by_type(t: PlaceType) -> tuple[Place, ...]:
    return tuple(p for p in get_places() if p.type is t)


def centroid_ref(places: Iterable[Place] | None = None) -> tuple[float, float]:
    seq = tuple(places) if places is not None else get_places()
    if not seq:
        raise ValueError("no places")
    clat = sum(p.lat for p in seq) / len(seq)
    clon = sum(p.lon for p in seq) / len(seq)
    return (clat, clon)


def enu_meters(
    places: Iterable[Place],
    ref: tuple[float, float] | None = None,
) -> dict[str, tuple[float, float]]:
    """East (x) / North (y) offsets in metres from ``ref`` (default: centroid of ``places``)."""
    seq = tuple(places)
    if not seq:
        return {}
    if ref is None:
        ref = centroid_ref(seq)
    ref_lat, ref_lon = ref
    r_earth = 6_378_137.0
    cos_ref = max(1e-6, math.cos(math.radians(ref_lat)))
    out: dict[str, tuple[float, float]] = {}
    for p in seq:
        dlat_m = math.radians(p.lat - ref_lat) * r_earth
        dlon_m = math.radians(p.lon - ref_lon) * r_earth * cos_ref
        out[p.id] = (dlon_m, dlat_m)
    return out


def plot_layout(
    places: Iterable[Place] | None = None,
    *,
    ref: tuple[float, float] | None = None,
    ax: Any = None,
    title: str = "AGH main campus & Miasteczko (relative positions, ENU m)",
) -> Any:
    """Scatter plot of places; returns Matplotlib ``Axes``."""
    import matplotlib.pyplot as plt

    seq = tuple(places) if places is not None else get_places()
    xy = enu_meters(seq, ref=ref)
    if ax is None:
        _, ax = plt.subplots(figsize=(9, 7))
    colours = {
        PlaceType.DORMITORY: "#4e79a7",
        PlaceType.ACADEMIC: "#f28e2b",
        PlaceType.ADMIN: "#59a14f",
        PlaceType.FOOD_RETAIL: "#e15759",
        PlaceType.SPORTS: "#edc948",
        PlaceType.SOCIAL_VENUE: "#af7aa1",
        PlaceType.TRANSIT_HUB: "#ff9da7",
        PlaceType.PUBLIC_SPACE: "#9c755f",
    }
    for p in seq:
        x, y = xy[p.id]
        ax.scatter([x], [y], color=colours[p.type], s=36, alpha=0.85, edgecolors="black", linewidths=0.3)
        ax.annotate(p.id.replace("_", "\n"), (x, y), textcoords="offset points", xytext=(3, 3), fontsize=6)
    ax.set_aspect("equal", adjustable="box")
    ax.set_xlabel("East (m)")
    ax.set_ylabel("North (m)")
    ax.set_title(title)
    ax.grid(True, alpha=0.3)
    handles = [
        plt.Line2D([0], [0], marker="o", color="w", markerfacecolor=colours[t], markersize=8, label=t.value)
        for t in PlaceType
        if any(p.type == t for p in seq)
    ]
    if handles:
        ax.legend(handles=handles, loc="upper left", fontsize=8)
    return ax


def to_geojson(places: Iterable[Place] | None = None) -> dict[str, Any]:
    """GeoJSON FeatureCollection for external map overlays (e.g. QGIS)."""
    seq = tuple(places) if places is not None else get_places()
    feats: list[dict[str, Any]] = []
    for p in seq:
        feats.append(
            {
                "type": "Feature",
                "geometry": {"type": "Point", "coordinates": [p.lon, p.lat]},
                "properties": {
                    "id": p.id,
                    "name_pl": p.official_name_pl,
                    "name_en": p.common_name_en,
                    "place_type": p.type.value,
                    "address": p.full_address_line(),
                    "building_code": p.building_code,
                    "approximate": p.approximate,
                    "source_note": p.source_note,
                },
            }
        )
    return {"type": "FeatureCollection", "features": feats}
