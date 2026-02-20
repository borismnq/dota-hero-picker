# cursor.md

You are building a FastAPI application called "dota-picker".

Goal:
Create an API that recommends the best hero picks in Dota 2 based on:

* Player main heroes
* Enemy heroes
* Ally heroes

The system includes:

* A deterministic scoring engine (`/recommend`)
* An LLM-powered recommendation endpoint (`/recommend/llm`)
* A lightweight static frontend served from `/`

Tech stack:

* Python 3.11+
* FastAPI
* Pydantic
* Gemini API integration (for `/recommend/llm`)
* Clean architecture
* Fully typed code

Project structure:

app/
main.py
schemas.py
recommendation.py
data_loader.py

data/
heroes.json

requirements.txt

Functional requirements:

1. Create POST endpoint /recommend

Input schema:

class RecommendRequest(BaseModel):
my_heroes: list[str]
enemy_heroes: list[str]
ally_heroes: list[str]

Output schema:

class HeroRecommendation(BaseModel):
hero: str
score: float
reasons: list[str]

class RecommendResponse(BaseModel):
recommendations: list[HeroRecommendation]

2. Load hero relationships from data/heroes.json

Structure:

{
"Hero Name": {
"counters": [],
"countered_by": [],
"synergy": []
}
}

3. Deterministic recommendation engine logic:

For each hero in my_heroes:

score = 0

For each enemy hero:
+3 if hero counters enemy hero
-3 if hero is countered by enemy hero

For each ally hero:
+2 if hero has synergy

Add +1 comfort bonus

Return heroes sorted by score descending

4. LLM recommendation requirements:

* Create POST endpoint `/recommend/llm`
* Input schema is the same as `/recommend`
* Output includes ranked picks, short reasons, explanation text, summary, and patch context
* Recommendations must be filtered to heroes present in `my_heroes`

5. Code quality requirements:

* Fully typed
* Modular
* No global state
* Pure functions when possible
* Separate recommendation logic from FastAPI routes

6. `main.py` must expose:

POST /recommend
POST /recommend/llm

Swagger UI must work

7. Provide example heroes.json with at least:

* Templar Assassin
* Juggernaut
* Luna
* Razor
* Shadow Fiend
* Alchemist
* Phantom Lancer
* Zeus
* Crystal Maiden

8. requirements.txt must include:

fastapi
uvicorn
pydantic
python-dotenv
httpx
pydantic-ai

9. Must run with:

uvicorn app.main:app --reload

10. Recommendation engine must be extensible to future ML integration.

Focus on clean, maintainable architecture.
