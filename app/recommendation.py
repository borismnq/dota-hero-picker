from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from app.data_loader import HeroData
from app.schemas import HeroRecommendation, RecommendRequest


COUNTER_BONUS: float = 3.0
COUNTER_PENALTY: float = -3.0
SYNERGY_BONUS: float = 2.0
COMFORT_BONUS: float = 1.0


class RecommendationEngine(Protocol):
    def recommend(self, request: RecommendRequest, hero_data: HeroData) -> list[HeroRecommendation]:
        ...


@dataclass(slots=True)
class DeterministicRecommendationEngine:
    counter_bonus: float = COUNTER_BONUS
    counter_penalty: float = COUNTER_PENALTY
    synergy_bonus: float = SYNERGY_BONUS
    comfort_bonus: float = COMFORT_BONUS

    def recommend(self, request: RecommendRequest, hero_data: HeroData) -> list[HeroRecommendation]:
        recommendations: list[HeroRecommendation] = []

        for hero in request.my_heroes:
            if hero not in hero_data:
                recommendations.append(
                    HeroRecommendation(
                        hero=hero,
                        score=0.0,
                        reasons=["Hero data not found; defaulted to neutral score"],
                    )
                )
                continue

            score, reasons = self._score_hero(
                hero=hero,
                enemy_heroes=request.enemy_heroes,
                ally_heroes=request.ally_heroes,
                hero_data=hero_data,
            )
            recommendations.append(HeroRecommendation(hero=hero, score=score, reasons=reasons))

        return sorted(recommendations, key=lambda item: item.score, reverse=True)

    def _score_hero(
        self,
        hero: str,
        enemy_heroes: list[str],
        ally_heroes: list[str],
        hero_data: HeroData,
    ) -> tuple[float, list[str]]:
        relations = hero_data[hero]
        score = 0.0
        reasons: list[str] = []

        for enemy in enemy_heroes:
            if enemy in relations["counters"]:
                score += self.counter_bonus
                reasons.append(f"+{self.counter_bonus:g} counters enemy {enemy}")
            if enemy in relations["countered_by"]:
                score += self.counter_penalty
                reasons.append(f"{self.counter_penalty:g} is countered by enemy {enemy}")

        for ally in ally_heroes:
            if ally in relations["synergy"]:
                score += self.synergy_bonus
                reasons.append(f"+{self.synergy_bonus:g} synergizes with ally {ally}")

        score += self.comfort_bonus
        reasons.append(f"+{self.comfort_bonus:g} comfort bonus")

        return score, reasons

