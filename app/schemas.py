from __future__ import annotations

from pydantic import BaseModel, Field


class RecommendRequest(BaseModel):
    my_heroes: list[str] = Field(default_factory=list)
    enemy_heroes: list[str] = Field(default_factory=list)
    ally_heroes: list[str] = Field(default_factory=list)


class HeroRecommendation(BaseModel):
    hero: str
    score: float
    reasons: list[str] = Field(default_factory=list)


class RecommendResponse(BaseModel):
    recommendations: list[HeroRecommendation]


class LLMHeroRecommendation(BaseModel):
    hero: str
    score: float
    reasons: list[str] = Field(default_factory=list)
    explanation: str


class RecommendLLMResponse(BaseModel):
    recommendations: list[LLMHeroRecommendation]
    summary: str
    patch_context: str
    patch_source: str


class HeroOption(BaseModel):
    hero: str
    icon: str

