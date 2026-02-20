from __future__ import annotations

import json
from pathlib import Path
from typing import TypedDict


class HeroRelations(TypedDict):
    counters: list[str]
    countered_by: list[str]
    synergy: list[str]


HeroData = dict[str, HeroRelations]


def load_hero_data(file_path: Path) -> HeroData:
    with file_path.open("r", encoding="utf-8") as data_file:
        raw_data = json.load(data_file)

    hero_data: HeroData = {}
    for hero_name, relations in raw_data.items():
        hero_data[hero_name] = {
            "counters": list(relations.get("counters", [])),
            "countered_by": list(relations.get("countered_by", [])),
            "synergy": list(relations.get("synergy", [])),
        }
    return hero_data

