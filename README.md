# FridgeRecipe 🍳

Turn leftover ingredients into easy meals. Type what's in your fridge, pick your cooking time and tools,
and get two or three dishes rewritten into **six or fewer beginner steps**.

Built for students living alone who are beginner cooks — less wasted food, less extra grocery money.

## How it works

1. **Search (code)** — your words are mapped to Korean ingredient names with a synonym list
   (`egg`, `eggs`, `계란`, `달걀` → `계란`). Recipes with your allergies or tools you don't have are removed,
   and the 10 recipes sharing the most ingredients are kept.
2. **AI chef (Claude Haiku 5.5)** — picks 2–3 dishes, lists missing ingredients, estimates minutes
   and rewrites the steps for beginners. Answers JSON only.
3. **Check (code)** — the JSON is parsed and every dish is checked (required keys, recipe is a real candidate,
   1–6 steps, within the time limit, no allergy). If Claude fails, the app retries once and then shows the
   original recipes. It never crashes.

No API key? The app runs in **Demo mode**: 5 sample fridges show saved AI answers, and any other input shows
code-matched original recipes.

## Files

| Path | What it is |
|---|---|
| `app.py` | Streamlit screen |
| `core.py` | Synonyms, search, prompt, answer check, demo mode (no Streamlit, easy to test) |
| `data/recipes.json` | Recipe data. Starts as 36 sample recipes; replaced by real data from the GitHub Action |
| `data/demo_outputs.json` | Saved answers for Demo mode |
| `scripts/fetch_recipes.py` | Downloads 식품의약품안전처 조리식품의 레시피 DB (COOKRCP01) |
| `.github/workflows/update-data.yml` | Runs the download every Monday |

## Setup

**Run on Streamlit Community Cloud**
1. [share.streamlit.io](https://share.streamlit.io) → *Create app* → this repo, branch `main`, file `app.py`.
2. (Optional) *Advanced settings → Secrets*: `ANTHROPIC_API_KEY = "sk-ant-..."`. Without it the app uses Demo mode.

**Real recipe data**
1. Get an API key at [식품안전나라 Open API](https://www.foodsafetykorea.go.kr/api/main.do) (조리식품의 레시피 DB, COOKRCP01).
2. GitHub repo → *Settings → Secrets and variables → Actions* → new secret `FOOD_API_KEY`.
3. (Optional) add a second secret `ANTHROPIC_API_KEY` so new recipes are translated into English once
   (about $0.30 for the whole database; later runs only translate new recipes). Without it, recipes shown
   without AI stay in Korean.
4. *Actions → Update recipe data → Run workflow*. The Action writes `data/recipes.json`; Streamlit restarts with it.
   If the download fails, the old file is kept.

**Run locally**
```bash
pip install -r requirements.txt
streamlit run app.py
```

## Data and cost

- Recipe data: 식품의약품안전처 조리식품의 레시피 DB via 공공데이터포털 ([data.go.kr/data/15060073](https://www.data.go.kr/data/15060073/openapi.do)),
  free, 이용허락범위 제한 없음.
- Claude Haiku 5.5: about 4,000 input + 1,000 output tokens per search ≈ $0.001. 1,000 searches a month ≈ $1.
  Set a monthly spend limit in the Claude Console.
