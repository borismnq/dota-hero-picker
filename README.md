# dota-picker

FastAPI backend for Dota 2 hero recommendations with:

- deterministic scoring (`/recommend`)
- Gemini-powered draft analysis (`/recommend/llm`)

## Requirements

- Python 3.11+
- `pip`

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Run

```bash
uvicorn app.main:app --reload
```

- API docs (Swagger UI): `http://127.0.0.1:8000/docs`
- Frontend UI: `http://127.0.0.1:8000/`
- Put your Gemini credentials in `.env`:

```env
GEMINI_API_KEY=your_api_key_here
GEMINI_MODEL=gemini-2.5-flash
```

## Endpoint

### `POST /recommend`

Request body:

```json
{
  "my_heroes": ["Templar Assassin", "Juggernaut", "Luna"],
  "enemy_heroes": ["Shadow Fiend", "Razor"],
  "ally_heroes": ["Crystal Maiden", "Alchemist"]
}
```

Example response:

```json
{
  "recommendations": [
    {
      "hero": "Templar Assassin",
      "score": 9.0,
      "reasons": [
        "+3 counters enemy Shadow Fiend",
        "-3 is countered by enemy Razor",
        "+2 synergizes with ally Crystal Maiden",
        "+2 synergizes with ally Alchemist",
        "+1 comfort bonus"
      ]
    },
    {
      "hero": "Juggernaut",
      "score": 3.0,
      "reasons": [
        "-3 is countered by enemy Razor",
        "+2 synergizes with ally Crystal Maiden",
        "+1 comfort bonus"
      ]
    }
  ]
}
```

### `POST /recommend/llm`

Uses Gemini to return ranked picks plus natural-language explanations and patch context.

Request body (same schema):

```json
{
  "my_heroes": ["Templar Assassin", "Juggernaut", "Luna"],
  "enemy_heroes": ["Shadow Fiend", "Razor"],
  "ally_heroes": ["Crystal Maiden", "Alchemist"]
}
```

Example response:

```json
{
  "recommendations": [
    {
      "hero": "Templar Assassin",
      "score": 84.0,
      "reasons": [
        "Good lane pressure into Shadow Fiend",
        "Fits burst follow-up with Crystal Maiden control"
      ],
      "explanation": "Templar Assassin gives you strong tempo and objective pressure while matching your ally setup."
    },
    {
      "hero": "Luna",
      "score": 77.0,
      "reasons": [
        "Fast farming and timing push windows",
        "Benefits from defensive support structure"
      ],
      "explanation": "Luna provides stable scaling and can convert early map control into towers."
    }
  ],
  "summary": "Prioritize tempo and objective conversion while avoiding over-commitment into Razor's fight shape.",
  "patch_context": "Latest known public patch appears to be 7.40c. Weight recommendations toward that patch's hero trends and interactions.",
  "patch_source": "https://liquipedia.net/dota2/Patches"
}
```

## Quick curl test

```bash
curl -X POST "http://127.0.0.1:8000/recommend" \
  -H "Content-Type: application/json" \
  -d '{
    "my_heroes": ["Templar Assassin", "Juggernaut", "Luna"],
    "enemy_heroes": ["Shadow Fiend", "Razor"],
    "ally_heroes": ["Crystal Maiden", "Alchemist"]
  }'
```

LLM curl test:

```bash
curl -X POST "http://127.0.0.1:8000/recommend/llm" \
  -H "Content-Type: application/json" \
  -d '{
    "my_heroes": ["Templar Assassin", "Juggernaut", "Luna"],
    "enemy_heroes": ["Shadow Fiend", "Razor"],
    "ally_heroes": ["Crystal Maiden", "Alchemist"]
  }'
```

## Frontend draft page

The app includes a built-in frontend at `/`:

- Loads full hero catalog (127 heroes) with small icon images
- Lets you assign heroes into:
  - `my_heroes`
  - `ally_heroes`
  - `enemy_heroes`
- Uses clickable section panels (`My Heroes`, `Allies`, `Enemies`) to choose where hero picks are assigned
- Includes a floating bottom nav with:
  - `Hero Picker`
  - `Recommendation`
- Sends the selection to `/recommend/llm`
- Renders scored recommendations and natural-language explanations
- Persists the latest recommendation in browser storage (`localStorage`) so it remains available after refresh/restart

## Scoring logic

For each hero in `my_heroes`:

- `+3` if hero counters an enemy hero
- `-3` if hero is countered by an enemy hero
- `+2` if hero has synergy with an ally hero
- `+1` comfort bonus

Recommendations are returned sorted by score (descending).

