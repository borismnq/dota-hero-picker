from __future__ import annotations

import json
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.data_loader import load_hero_data
from app.llm_recommendation import GeminiRecommendationService
from app.recommendation import DeterministicRecommendationEngine, RecommendationEngine
from app.schemas import HeroOption, RecommendLLMResponse, RecommendRequest, RecommendResponse


def get_data_path() -> Path:
    return Path(__file__).resolve().parent.parent / "data" / "heroes.json"


def get_hero_catalog_path() -> Path:
    return Path(__file__).resolve().parent.parent / "data" / "heroes_catalog.json"


def get_static_dir() -> Path:
    return Path(__file__).resolve().parent / "static"


def load_hero_catalog() -> list[HeroOption]:
    with get_hero_catalog_path().open("r", encoding="utf-8") as catalog_file:
        payload = json.load(catalog_file)
    return [HeroOption(**item) for item in payload]


def recommend_heroes(
    request: RecommendRequest,
    engine: RecommendationEngine,
) -> RecommendResponse:
    hero_data = load_hero_data(get_data_path())
    recommendations = engine.recommend(request=request, hero_data=hero_data)
    return RecommendResponse(recommendations=recommendations)


app = FastAPI(title="dota-picker", version="1.0.0")
app.mount("/static", StaticFiles(directory=get_static_dir()), name="static")


@app.get("/", include_in_schema=False)
def home() -> FileResponse:
    return FileResponse(get_static_dir() / "index.html")


@app.get("/api/heroes", response_model=list[HeroOption])
def get_heroes() -> list[HeroOption]:
    return load_hero_catalog()


@app.post("/recommend", response_model=RecommendResponse)
def recommend(request: RecommendRequest) -> RecommendResponse:
    engine = DeterministicRecommendationEngine()
    return recommend_heroes(request=request, engine=engine)


@app.post("/recommend/llm", response_model=RecommendLLMResponse)
def recommend_llm(request: RecommendRequest) -> RecommendLLMResponse:
    service = GeminiRecommendationService()
    try:
        return service.recommend(request=request)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    except Exception as error:
        raise HTTPException(
            status_code=502,
            detail=f"LLM recommendation failed: {error}",
        ) from error

