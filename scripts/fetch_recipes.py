"""Download the 식품의약품안전처 '조리식품의 레시피 DB' (COOKRCP01) and write data/recipes.json.

Run by the GitHub Action every Monday. Needs the FOOD_API_KEY environment variable
(apply at https://www.foodsafetykorea.go.kr/api/main.do).
If anything fails, the script exits with an error and the old data file is kept.
"""
from __future__ import annotations

import json
import os
import re
import sys
import urllib.request
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from core import METHOD_TOOLS, SYNONYMS, normalize  # noqa: E402

OUT = ROOT / "data" / "recipes.json"
PAGE = 1000  # API limit per call
URL = "http://openapi.foodsafetykorea.go.kr/api/{key}/COOKRCP01/json/{start}/{end}"
SKIP = {"고명", "양념", "양념장", "소스", "재료", "주재료", "부재료", "드레싱", "육수", "장식"}
CANONICAL = sorted(set(SYNONYMS.values()), key=len, reverse=True)


def fetch_page(key: str, start: int, end: int) -> dict:
    with urllib.request.urlopen(URL.format(key=key, start=start, end=end), timeout=60) as r:
        body = json.load(r)["COOKRCP01"]
    code = body.get("RESULT", {}).get("CODE", "")
    if code not in ("INFO-000", ""):
        raise RuntimeError(f"API error {code}: {body['RESULT'].get('MSG')}")
    return body


def to_canonical(word: str) -> str | None:
    word = re.sub(r"\s+", "", word)
    if not word or len(word) > 12 or word in SKIP:
        return None
    canon = normalize(word)
    if canon:
        return canon
    for c in CANONICAL:  # e.g. 연두부 -> 두부, 다진돼지고기 -> 돼지고기
        if len(c) >= 2 and word.endswith(c):
            return c
    return word


def parse_ingredients(raw: str, dish: str) -> list[str]:
    text = re.sub(r"[●•·]\s*[^:：\n]*[:：]", ",", raw or "")  # '●주재료 :' headers
    text = re.sub(r"\[[^\]]*\]", ",", text)                   # '[소스]'
    out: list[str] = []
    for piece in re.split(r"[,\n]+", text):
        piece = re.sub(r"\([^)]*\)", "", piece).strip()
        if not piece or piece.replace(" ", "") == dish.replace(" ", ""):
            continue
        m = re.match(r"^([가-힣A-Za-z\s]+?)\s*(?:[\d½¼⅓⅔.\/]|약간|조금|적당|$)", piece)
        name = (m.group(1) if m else piece).strip()
        canon = to_canonical(name)
        if canon and canon not in out:
            out.append(canon)
    return out


def clean_step(s: str) -> str:
    s = (s or "").replace("\n", " ").strip()
    return re.sub(r"(?<=[.!])\s*[a-z]$", "", s).strip()


def convert(row: dict) -> dict | None:
    name = (row.get("RCP_NM") or "").strip()
    steps = [clean_step(row.get(f"MANUAL{i:02d}")) for i in range(1, 21)]
    steps = [s for s in steps if s]
    method = (row.get("RCP_WAY2") or "기타").strip()
    raw = (row.get("RCP_PARTS_DTLS") or "").strip()
    ingredients = parse_ingredients(raw, name)
    if not name or not steps or not ingredients:
        return None
    return {
        "recipe_id": str(row.get("RCP_SEQ", "")).strip(),
        "name": name,
        "method": method,
        "tools": METHOD_TOOLS.get(method, METHOD_TOOLS["기타"]),
        "category": (row.get("RCP_PAT2") or "").strip(),
        "ingredients_raw": re.sub(r"\s+", " ", raw),
        "ingredients": ingredients,
        "steps": steps,
    }


def main() -> int:
    key = os.environ.get("FOOD_API_KEY", "").strip()
    if not key:
        print("FOOD_API_KEY not set: keeping the current data file.")
        return 0
    first = fetch_page(key, 1, PAGE)
    total = int(first.get("total_count", 0))
    rows = list(first.get("row", []))
    for start in range(PAGE + 1, total + 1, PAGE):
        rows += fetch_page(key, start, min(start + PAGE - 1, total)).get("row", [])
    recipes = [r for r in (convert(x) for x in rows) if r]
    if len(recipes) < 100:
        raise RuntimeError(f"only {len(recipes)} recipes parsed; refusing to overwrite data")
    OUT.write_text(json.dumps({
        "updated_at": date.today().isoformat(),
        "total_count": total,
        "sample": False,
        "source": "식품의약품안전처 조리식품의 레시피 DB (COOKRCP01), data.go.kr/data/15060073",
        "recipes": recipes,
    }, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Saved {len(recipes)} of {total} recipes to {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
