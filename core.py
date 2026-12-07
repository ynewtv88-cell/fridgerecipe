"""FridgeRecipe core logic: ingredient matching, Claude prompt, answer validation, demo mode.

Kept free of Streamlit so it can be tested on its own.
"""
from __future__ import annotations

import difflib
import json
import re
from datetime import date, datetime
from pathlib import Path

DATA_DIR = Path(__file__).parent / "data"
MODEL = "claude-haiku-5-5"
STALE_DAYS = 14
MAX_CANDIDATES = 10

# ---------------------------------------------------------------------------
# Synonyms: every way a user might type an ingredient -> canonical Korean name
# ---------------------------------------------------------------------------
_SYNONYM_GROUPS = {
    "계란": ["egg", "eggs", "달걀", "계란", "egg yolk", "계란후라이"],
    "밥": ["rice", "cooked rice", "밥", "쌀밥", "공기밥", "흰밥", "즉석밥", "햇반"],
    "양파": ["onion", "onions", "양파"],
    "김치": ["kimchi", "김치", "배추김치", "신김치"],
    "참치": ["tuna", "canned tuna", "tuna can", "참치", "참치캔", "통조림참치"],
    "두부": ["tofu", "bean curd", "두부", "부침두부", "찌개두부"],
    "햄": ["ham", "spam", "햄", "스팸", "통조림햄"],
    "소시지": ["sausage", "sausages", "소시지", "비엔나", "비엔나소시지"],
    "감자": ["potato", "potatoes", "감자"],
    "당근": ["carrot", "carrots", "당근"],
    "파": ["green onion", "green onions", "scallion", "scallions", "spring onion", "파", "대파", "쪽파", "실파"],
    "마늘": ["garlic", "마늘", "다진마늘", "minced garlic"],
    "돼지고기": ["pork", "pork belly", "돼지고기", "삼겹살", "앞다리살", "목살"],
    "소고기": ["beef", "소고기", "쇠고기", "다진소고기"],
    "마요네즈": ["mayo", "mayonnaise", "마요네즈", "마요"],
    "김": ["laver", "gim", "seaweed", "roasted seaweed", "김", "조미김", "김가루"],
    "미역": ["miyeok", "dried seaweed", "wakame", "미역", "건미역"],
    "치즈": ["cheese", "sliced cheese", "치즈", "슬라이스치즈", "모짜렐라"],
    "우유": ["milk", "우유"],
    "식빵": ["bread", "toast", "식빵", "빵"],
    "토마토": ["tomato", "tomatoes", "토마토", "방울토마토"],
    "버섯": ["mushroom", "mushrooms", "버섯", "팽이버섯", "표고버섯", "새송이버섯", "양송이버섯"],
    "애호박": ["zucchini", "courgette", "애호박", "호박"],
    "콩나물": ["bean sprouts", "soybean sprouts", "콩나물"],
    "시금치": ["spinach", "시금치"],
    "어묵": ["fish cake", "fishcake", "어묵", "오뎅"],
    "떡": ["rice cake", "tteok", "떡", "떡볶이떡", "가래떡"],
    "국수": ["noodles", "somen", "noodle", "국수", "소면"],
    "라면": ["ramen", "ramyeon", "instant noodles", "라면"],
    "고추장": ["gochujang", "red pepper paste", "고추장"],
    "된장": ["doenjang", "soybean paste", "된장"],
    "고춧가루": ["gochugaru", "red pepper powder", "chili powder", "고춧가루"],
    "피망": ["bell pepper", "pepper", "paprika", "피망", "파프리카"],
    "케첩": ["ketchup", "케첩", "케찹"],
    "부침가루": ["flour", "pancake mix", "부침가루", "밀가루", "튀김가루"],
    "새우": ["shrimp", "prawn", "prawns", "새우", "칵테일새우"],
    "새우젓": ["salted shrimp", "새우젓"],
    "오이": ["cucumber", "오이"],
    "버터": ["butter", "버터"],
    # basic seasonings (assumed available, never listed as missing)
    "소금": ["salt", "소금"],
    "식용유": ["oil", "cooking oil", "vegetable oil", "식용유", "기름"],
    "간장": ["soy sauce", "간장", "진간장", "국간장"],
    "설탕": ["sugar", "설탕"],
    "참기름": ["sesame oil", "참기름"],
    "후추": ["black pepper", "후추"],
    "깨": ["sesame", "sesame seeds", "깨", "통깨"],
    "물": ["water", "물"],
}

SYNONYMS: dict[str, str] = {
    alias.lower().replace(" ", ""): canon
    for canon, aliases in _SYNONYM_GROUPS.items()
    for alias in aliases
}

BASICS = {"소금", "식용유", "간장", "설탕", "참기름", "후추", "깨", "물"}

# English labels for display
ENGLISH = {canon: aliases[0] for canon, aliases in _SYNONYM_GROUPS.items()}
ENGLISH.update({"파": "green onion", "김": "seaweed (gim)", "미역": "seaweed (miyeok)", "참치": "tuna",
                "부침가루": "flour", "피망": "bell pepper"})

# Allergen -> ingredients that contain it (hidden allergens included)
HIDDEN_ALLERGENS = {
    "계란": {"계란", "마요네즈"},
    "우유": {"우유", "치즈", "버터", "생크림", "요거트"},
    "새우": {"새우", "새우젓"},
    "두부": {"두부", "된장"},  # soy
    "부침가루": {"부침가루", "식빵", "국수", "라면"},  # wheat
}
ALLERGY_ALIASES = {"soy": "두부", "soybean": "두부", "콩": "두부", "대두": "두부",
                   "wheat": "부침가루", "밀": "부침가루", "gluten": "부침가루",
                   "dairy": "우유", "유제품": "우유", "갑각류": "새우", "shellfish": "새우"}

TOOLS = ["frying pan", "microwave", "pot"]
METHOD_TOOLS = {
    "볶기": ["frying pan"], "굽기": ["frying pan"], "튀기기": ["frying pan"],
    "끓이기": ["pot"], "찌기": ["pot", "microwave"], "기타": ["pot", "microwave", "frying pan"],
}

# Common one-tap ingredients shown as buttons (canonical names)
QUICK_PICKS = ["계란", "밥", "김치", "양파", "참치", "두부", "햄", "감자", "파", "치즈"]


def label(canon: str) -> str:
    """English display label for a canonical ingredient."""
    return ENGLISH.get(canon, canon)


def en_ingredient(recipe: dict, canon: str) -> str:
    """English name of one of a recipe's ingredients (uses the data's translation if present)."""
    if canon in ENGLISH:
        return ENGLISH[canon]
    ing, en = recipe.get("ingredients", []), recipe.get("ingredients_en") or []
    if len(en) == len(ing) and canon in ing:
        return en[ing.index(canon)]
    return canon


# ---------------------------------------------------------------------------
# Data loading
# ---------------------------------------------------------------------------
def load_recipes(path: Path | None = None) -> dict:
    path = path or DATA_DIR / "recipes.json"
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def load_demo(path: Path | None = None) -> list[dict]:
    path = path or DATA_DIR / "demo_outputs.json"
    with open(path, encoding="utf-8") as f:
        return json.load(f)["presets"]


def days_old(updated_at: str, today: date | None = None) -> int:
    today = today or date.today()
    return (today - datetime.strptime(updated_at, "%Y-%m-%d").date()).days


# ---------------------------------------------------------------------------
# Step 1: user text -> canonical ingredients
# ---------------------------------------------------------------------------
def split_items(text: str) -> list[str]:
    return [t.strip() for t in re.split(r"[,\n、，]+", text or "") if t.strip()]


def normalize(item: str) -> str | None:
    key = item.lower().replace(" ", "")
    if key in SYNONYMS:
        return SYNONYMS[key]
    if key.endswith("s") and key[:-1] in SYNONYMS:
        return SYNONYMS[key[:-1]]
    return None


def vocabulary(recipes: list[dict]) -> set[str]:
    vocab = set(SYNONYMS)
    for r in recipes:
        vocab.update(r["ingredients"])
    return vocab


def parse_ingredients(text: str, recipes: list[dict]) -> tuple[list[str], dict[str, list[str]]]:
    """Return (known canonical ingredients, {unknown_word: suggestions})."""
    known, unknown = [], {}
    recipe_words = {i for r in recipes for i in r["ingredients"]}
    for item in split_items(text):
        canon = normalize(item)
        if canon is None and item in recipe_words:
            canon = item
        if canon:
            if canon not in known:
                known.append(canon)
            continue
        guesses = difflib.get_close_matches(item.lower().replace(" ", ""), list(vocabulary(recipes)), n=3, cutoff=0.6)
        pretty, seen = [], set()
        for g in guesses:
            canon = SYNONYMS.get(g, g)
            if canon in seen:
                continue
            seen.add(canon)
            word = next((a for a in _SYNONYM_GROUPS.get(canon, []) if a.replace(" ", "") == g), g)
            if not word.isascii():
                word = ENGLISH.get(canon, word)
            if word.isascii() and word not in pretty:
                pretty.append(word)
        unknown[item] = pretty
    return known, unknown


def parse_allergies(text: str) -> list[str]:
    out = []
    for item in split_items(text):
        key = item.lower().replace(" ", "")
        canon = ALLERGY_ALIASES.get(key) or normalize(item) or item
        if canon not in out:
            out.append(canon)
    return out


# ---------------------------------------------------------------------------
# Step 2: code search (filter + rank)
# ---------------------------------------------------------------------------
def allergy_hits(recipe: dict, allergies: list[str]) -> list[str]:
    hits = []
    ingredients = set(recipe["ingredients"])
    raw = recipe.get("ingredients_raw", "")
    for a in allergies:
        bad = HIDDEN_ALLERGENS.get(a, {a})
        if ingredients & bad or any(b in raw for b in bad):
            hits.append(a)
    return hits


def missing_for(recipe: dict, have: list[str]) -> list[str]:
    return [i for i in recipe["ingredients"] if i not in have and i not in BASICS]


def estimate_minutes(recipe: dict) -> int:
    base = {"끓이기": 12, "찌기": 6, "굽기": 6, "볶기": 4, "튀기기": 12}.get(recipe.get("method", ""), 1)
    return max(3, min(60, round(base + 1.2 * len(recipe.get("steps", [])))))


def search(recipes: list[dict], have: list[str], allergies: list[str], tools: list[str],
           limit: int = MAX_CANDIDATES) -> list[dict]:
    """Remove recipes with allergies or missing tools, rank by shared ingredients."""
    scored = []
    for r in recipes:
        if allergy_hits(r, allergies):
            continue
        if tools and not set(r.get("tools", [])) & set(tools):
            continue
        shared = [i for i in r["ingredients"] if i in have]
        if not shared:
            continue
        missing = missing_for(r, have)
        # more shared first, then fewer missing
        scored.append((len(shared), -len(missing), r))
    scored.sort(key=lambda x: (x[0], x[1]), reverse=True)
    return [r for _, _, r in scored[:limit]]


# ---------------------------------------------------------------------------
# Step 3: Claude prompt
# ---------------------------------------------------------------------------
PROMPT = """You are a chef helping students who live alone and are beginner cooks.
Read the JSON below. "user" has the ingredients, allergies, time limit
and tools. "candidates" has up to 10 recipes from a Korean recipe database.
Choose 2-3 dishes.
Rules:
1. Choose only dishes from "candidates" and copy their recipe_id.
2. List any ingredient not in user.ingredients under "missing".
3. Assume basic seasonings (salt, oil, soy sauce, sugar, sesame oil) are available.
4. Rewrite the steps in plain, easy English, 6 steps or fewer, keeping
   every amount and the step order. Use only the user's tools.
5. Estimate total cooking minutes as an integer. Skip dishes that take
   longer than user.max_minutes.
6. Never choose a dish that contains a user allergy, including hidden
   ones (e.g. mayonnaise contains egg).
7. Write "name", "uses" and "missing" in English.
Answer with JSON only, no other text, in exactly this shape:
{"dishes":[{"recipe_id":"","name":"","minutes":0,"uses":[],"missing":[],"steps":[]}]}

[INPUT JSON]
"""


def build_input(have, allergies, max_minutes, tools, candidates) -> dict:
    return {
        "user": {"ingredients": have, "allergies": allergies, "max_minutes": max_minutes,
                 "tools": tools or TOOLS},
        "candidates": [
            {"recipe_id": c["recipe_id"], "name": c["name"], "method": c.get("method", ""),
             "ingredients_raw": c.get("ingredients_raw", ""), "steps": c.get("steps", [])}
            for c in candidates
        ],
    }


def build_prompt(payload: dict) -> str:
    return PROMPT + json.dumps(payload, ensure_ascii=False)


# ---------------------------------------------------------------------------
# Step 4: check Claude's answer
# ---------------------------------------------------------------------------
class AnswerError(ValueError):
    pass


def _extract_json(text: str) -> dict:
    text = text.strip()
    fence = re.search(r"```(?:json)?\s*(.*?)```", text, re.S)
    if fence:
        text = fence.group(1)
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end == -1:
        raise AnswerError("no JSON object in answer")
    try:
        return json.loads(text[start:end + 1])
    except json.JSONDecodeError as e:
        raise AnswerError(f"bad JSON: {e}") from e


def validate_answer(text: str, candidates: list[dict], allergies: list[str], max_minutes: int) -> tuple[list[dict], list[str]]:
    """Return (valid dishes, problems). Raises AnswerError if nothing usable."""
    data = _extract_json(text)
    dishes = data.get("dishes") if isinstance(data, dict) else None
    if not isinstance(dishes, list) or not dishes:
        raise AnswerError("'dishes' missing or empty")
    by_id = {c["recipe_id"]: c for c in candidates}
    good, problems = [], []
    for d in dishes[:3]:
        try:
            if not isinstance(d, dict):
                raise AnswerError("dish is not an object")
            for key, typ in (("recipe_id", str), ("name", str), ("minutes", int), ("uses", list),
                             ("missing", list), ("steps", list)):
                if key not in d:
                    raise AnswerError(f"missing key '{key}'")
                if typ is int and isinstance(d[key], str) and d[key].isdigit():
                    d[key] = int(d[key])
                if not isinstance(d[key], typ) or (typ is int and isinstance(d[key], bool)):
                    raise AnswerError(f"'{key}' has wrong type")
            rid = str(d["recipe_id"])
            if rid not in by_id:
                raise AnswerError(f"recipe_id {rid} is not a candidate")
            if not 1 <= len(d["steps"]) <= 6 or not all(isinstance(s, str) and s.strip() for s in d["steps"]):
                raise AnswerError("steps must be 1-6 strings")
            if not 1 <= d["minutes"] <= 60 or d["minutes"] > max_minutes:
                raise AnswerError(f"minutes {d['minutes']} over limit")
            if allergy_hits(by_id[rid], allergies):
                raise AnswerError("contains allergy")
            if not d["name"].isascii() and by_id[rid].get("name_en"):
                d["name"] = by_id[rid]["name_en"]  # keep the screen in English
            d["uses"] = [str(x) for x in d["uses"]]
            d["missing"] = [str(x) for x in d["missing"]]
            d["source"] = "ai"
            good.append(d)
        except AnswerError as e:
            problems.append(str(e))
    if not good:
        raise AnswerError("; ".join(problems) or "no valid dish")
    return good, problems


def ask_claude(client, payload: dict, candidates, allergies, max_minutes, retries: int = 1):
    """Call Claude, validate, retry once. Returns dishes or raises AnswerError."""
    last = None
    for _ in range(retries + 1):
        try:
            msg = client.messages.create(
                model=MODEL, max_tokens=1500, temperature=0.2, timeout=20,
                messages=[{"role": "user", "content": build_prompt(payload)}],
            )
            text = "".join(getattr(b, "text", "") for b in msg.content)
            dishes, _ = validate_answer(text, candidates, allergies, max_minutes)
            return dishes
        except AnswerError as e:
            last = e
        except Exception as e:  # network, timeout, auth, credit
            last = AnswerError(f"{type(e).__name__}: {e}")
            if _is_auth_or_credit(e):
                break
    raise last


def _is_auth_or_credit(e: Exception) -> bool:
    name = type(e).__name__
    text = str(e).lower()
    return name in {"AuthenticationError", "PermissionDeniedError"} or "credit" in text or "billing" in text


# ---------------------------------------------------------------------------
# Demo mode and code-only fallback
# ---------------------------------------------------------------------------
def demo_match(have: list[str], presets: list[dict]) -> dict | None:
    for p in presets:
        if set(p["ingredients"]) == set(have):
            return p
    return None


def code_only(candidates: list[dict], have: list[str], max_minutes: int, n: int = 3) -> list[dict]:
    """Original recipes, not rewritten (used when Claude is unavailable)."""
    out = []
    for c in candidates:
        mins = estimate_minutes(c)
        if mins > max_minutes:
            continue
        out.append({
            "recipe_id": c["recipe_id"], "name": c.get("name_en") or c["name"], "minutes": mins,
            "uses": [en_ingredient(c, i) for i in c["ingredients"] if i in have],
            "missing": [en_ingredient(c, i) for i in missing_for(c, have)],
            "steps": c.get("steps_en") or c["steps"], "source": "original",
        })
        if len(out) == n:
            break
    return out


def near_misses(recipes, have, allergies, tools, max_missing: int = 2, n: int = 3) -> list[dict]:
    """For 'not enough ingredients': dishes that need only 1-2 more things."""
    found = []
    for r in search(recipes, have, allergies, tools, limit=len(recipes)):
        miss = missing_for(r, have)
        if 1 <= len(miss) <= max_missing:
            found.append(r)
    return found[:n]


def recipe_text(d: dict) -> str:
    lines = [d["name"], f"Time: about {d['minutes']} min", ""]
    if d.get("uses"):
        lines.append("Uses: " + ", ".join(d["uses"]))
    lines.append("Missing: " + (", ".join(d["missing"]) if d.get("missing") else "nothing"))
    lines.append("")
    for i, s in enumerate(d["steps"], 1):
        s = re.sub(r"^\s*\d+[.)]\s*", "", s)
        lines.append(f"{i}. {s}")
    lines += ["", "Made with FridgeRecipe · Recipe data: Korea Ministry of Food and Drug Safety recipe database"]
    return "\n".join(lines)


def slug(name: str) -> str:
    s = re.sub(r"[^\w가-힣]+", "_", name.strip().lower()).strip("_")
    return (s or "recipe") + ".txt"
