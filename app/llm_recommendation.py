from __future__ import annotations

import os
import re
from dataclasses import dataclass

import httpx
from dotenv import load_dotenv
from pydantic import BaseModel, Field
from pydantic_ai import Agent

from app.schemas import LLMHeroRecommendation, RecommendLLMResponse, RecommendRequest

PATCH_SOURCE_URL = "https://liquipedia.net/dota2/Patches"


def _extract_latest_patch(raw_text: str) -> str | None:
    match = re.search(r"Version\s+(\d+\.\d+[a-z]?)", raw_text, re.IGNORECASE)
    if not match:
        return None
    return match.group(1)


def get_current_patch_context() -> tuple[str, str]:
    try:
        with httpx.Client(timeout=8.0, follow_redirects=True) as client:
            response = client.get(PATCH_SOURCE_URL)
            response.raise_for_status()

        patch_version = _extract_latest_patch(response.text)
        if patch_version:
            return (
                f"Latest known public patch appears to be {patch_version}. "
                "Weight recommendations toward that patch's hero trends and interactions.",
                PATCH_SOURCE_URL,
            )
    except Exception:
        pass

    return (
        "Live patch lookup unavailable. Use the most recent stable Dota 2 patch knowledge and state assumptions.",
        PATCH_SOURCE_URL,
    )


class _LLMStructuredRecommendation(BaseModel):
    hero: str
    score: float = Field(ge=0, le=100)
    reasons: list[str] = Field(default_factory=list)
    explanation: str


class _LLMStructuredOutput(BaseModel):
    recommendations: list[_LLMStructuredRecommendation] = Field(default_factory=list)
    summary: str


SYSTEM_PROMPT = (
    "You are a high-MMR + professional Dota 2 draft analyst. "
    "Recommend heroes ONLY from the player's hero pool. "
    "Optimize for matchup quality, timing windows, team composition, and current patch context."
)


def _build_prompt(request: RecommendRequest, patch_context: str) -> str:
    return (
        "Task: Recommend the best picks from my_heroes.\n\n"
        "Rules:\n"
        "1) You MUST only recommend heroes from my_heroes.\n"
        "2) Consider lane pressure, teamfight, catch, scaling, objective control, and timing windows.\n"
        "3) Account for enemy picks and ally picks.\n"
        "4) Account for patch context.\n"
        "5) Return up to 5 recommendations, sorted by score descending.\n"
        "6) Each reason should be short and specific.\n"
        "7) If confidence is limited, explain assumptions in summary.\n\n"
        f"Patch context: {patch_context}\n\n"
        f"my_heroes: {request.my_heroes}\n"
        f"enemy_heroes: {request.enemy_heroes}\n"
        f"ally_heroes: {request.ally_heroes}\n"
    )


def _to_pydantic_ai_model_name(model_name: str) -> str:
    return model_name if ":" in model_name else f"google-gla:{model_name}"


@dataclass(slots=True)
class GeminiRecommendationService:
    api_key_env_var: str = "GEMINI_API_KEY"
    model_env_var: str = "GEMINI_MODEL"

    def recommend(self, request: RecommendRequest) -> RecommendLLMResponse:
        load_dotenv()

        api_key = os.getenv(self.api_key_env_var, "").strip()
        model = os.getenv(self.model_env_var, "").strip()

        if not api_key:
            raise ValueError(f"Missing environment variable: {self.api_key_env_var}")
        if not model:
            raise ValueError(f"Missing environment variable: {self.model_env_var}")

        # pydantic-ai Google provider reads GOOGLE_API_KEY.
        os.environ["GOOGLE_API_KEY"] = api_key

        if not request.my_heroes:
            patch_context, patch_source = get_current_patch_context()
            return RecommendLLMResponse(
                recommendations=[],
                summary="No heroes provided in my_heroes, so there is nothing to rank.",
                patch_context=patch_context,
                patch_source=patch_source,
            )

        patch_context, patch_source = get_current_patch_context()
        prompt = _build_prompt(request=request, patch_context=patch_context)

        agent = Agent(
            _to_pydantic_ai_model_name(model),
            system_prompt=SYSTEM_PROMPT,
            output_type=_LLMStructuredOutput,
        )
        result = agent.run_sync(prompt)
        output = result.output

        filtered: list[LLMHeroRecommendation] = []
        allowed_heroes = set(request.my_heroes)
        for item in output.recommendations:
            hero = item.hero.strip()
            if not hero or hero not in allowed_heroes:
                continue
            filtered.append(
                LLMHeroRecommendation(
                    hero=hero,
                    score=float(item.score),
                    reasons=[str(reason) for reason in item.reasons],
                    explanation=item.explanation.strip(),
                )
            )

        filtered.sort(key=lambda rec: rec.score, reverse=True)

        return RecommendLLMResponse(
            recommendations=filtered[:5],
            summary=output.summary or "No summary provided by model.",
            patch_context=patch_context,
            patch_source=patch_source,
        )

