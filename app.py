"""FridgeRecipe — turn leftover ingredients into easy meals."""
from __future__ import annotations

import html
import logging
import os
import re

import streamlit as st

import core

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("fridgerecipe")

st.set_page_config(page_title="FridgeRecipe", page_icon="🍳", layout="wide")

# ---------------------------------------------------------------------------
# Style
# ---------------------------------------------------------------------------
st.markdown(
    """
<style>
@import url('https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,500;9..144,600&display=swap');
@import url('https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/static/pretendard.min.css');

:root {
  --ink: #1E2A23; --muted: #6B7368; --line: #E6E0D4; --paper: #F6F3EC;
  --card: #FFFFFF; --sage: #2F5D50; --sage-soft: #E4ECE6; --clay: #C8613F; --clay-soft: #F7E6DD;
}
html, body, [class*="css"], .stApp, .stMarkdown, button, input, textarea {
  font-family: 'Pretendard', -apple-system, 'Segoe UI', sans-serif !important;
}
.stApp { background: var(--paper); }
header[data-testid="stHeader"] { background: transparent; }
.block-container { max-width: 1180px; padding-top: 2.6rem; padding-bottom: 3rem; }

/* hero */
.eyebrow { font-size: .78rem; letter-spacing: .18em; font-weight: 700; color: var(--sage); text-transform: uppercase; }
.hero h1 { font-family: 'Fraunces', Georgia, serif !important; font-weight: 600; font-size: 3.1rem; line-height: 1.05;
           color: var(--ink); margin: .35rem 0 .6rem 0; padding: 0; letter-spacing: -.01em; }
.hero p { color: var(--muted); font-size: 1.05rem; margin: 0 0 1.6rem 0; max-width: 620px; }

/* panels */
.st-key-panel, .st-key-detail, .st-key-empty, [class*="st-key-dish"] {
  background: var(--card); border: 1px solid var(--line) !important; border-radius: 20px;
  box-shadow: 0 1px 2px rgba(30,42,35,.04), 0 8px 24px rgba(30,42,35,.05);
}
.st-key-panel { padding: 1.5rem 1.5rem 1.2rem 1.5rem; }
.st-key-detail { padding: 1.8rem 2rem 1.4rem 2rem; margin-top: .6rem; }
[class*="st-key-dish"] { padding: 1.2rem 1.25rem 1rem 1.25rem; height: 100%; }
.section { font-size: .8rem; font-weight: 700; letter-spacing: .08em; text-transform: uppercase; color: var(--muted); margin: .2rem 0 .1rem 0; }

/* widgets */
.stTextArea textarea, .stTextInput input { background: #FBFAF6 !important; border-radius: 12px !important; }
.stButton > button[kind="primary"], .stDownloadButton > button {
  border-radius: 999px; font-weight: 600; padding: .6rem 1.2rem; border: none;
}
.stButton > button[kind="secondary"] { border-radius: 999px; border-color: var(--line); font-weight: 600; }
.stButton > button[kind="secondary"]:hover { border-color: var(--sage); color: var(--sage); }

/* dish card */
.dish-tag { display: inline-block; font-size: .72rem; font-weight: 700; letter-spacing: .04em; padding: .2rem .6rem;
            border-radius: 999px; background: var(--sage-soft); color: var(--sage); }
.dish-tag.orig { background: #EFEDE7; color: var(--muted); }
.dish h3 { font-family: 'Fraunces', Georgia, serif !important; font-size: 1.35rem; font-weight: 600; color: var(--ink);
           margin: .65rem 0 .35rem 0; padding: 0; line-height: 1.2; }
.meta { color: var(--muted); font-size: .92rem; margin-bottom: .7rem; }
.chips { display: flex; flex-wrap: wrap; gap: .35rem; margin-bottom: .45rem; }
.chip { font-size: .8rem; padding: .18rem .55rem; border-radius: 999px; background: #F2EFE8; color: var(--ink); }
.chip.miss { background: var(--clay-soft); color: var(--clay); }
.chip.ok { background: var(--sage-soft); color: var(--sage); }

/* recipe detail */
.detail h2 { font-family: 'Fraunces', Georgia, serif !important; font-size: 2rem; font-weight: 600; color: var(--ink); margin: .2rem 0 .3rem 0; padding: 0; }
.steps { list-style: none; padding: 0; margin: 1.2rem 0 .4rem 0; }
.steps li { display: flex; gap: 1rem; align-items: flex-start; padding: .8rem 0; border-top: 1px solid var(--line); }
.steps li:first-child { border-top: none; }
.steps .n { flex: 0 0 2rem; height: 2rem; border-radius: 50%; background: var(--sage); color: #fff; font-weight: 700;
            display: flex; align-items: center; justify-content: center; font-size: .9rem; }
.steps p { margin: .2rem 0 0 0; font-size: 1.02rem; line-height: 1.55; color: var(--ink); }

.banner { border-radius: 14px; padding: .7rem 1rem; font-size: .92rem; margin: 0 0 1rem 0; }
.banner.demo { background: #ECEAE4; color: #4E554C; }
.banner.warn { background: #FFF4D6; color: #7A5B00; }
.banner.err { background: var(--clay-soft); color: #8A3B20; }

.empty { text-align: center; padding: 2.6rem 1.5rem; color: var(--muted); }
.empty .big { font-family: 'Fraunces', Georgia, serif; font-size: 1.6rem; color: var(--ink); margin-bottom: .4rem; }
.howto { display: flex; gap: .8rem; justify-content: center; margin-top: 1.4rem; flex-wrap: wrap; }
.howto div { background: #F8F6F1; border-radius: 14px; padding: .8rem 1rem; width: 150px; font-size: .88rem; text-align: left; }
.howto b { display: block; color: var(--sage); font-size: .78rem; letter-spacing: .06em; margin-bottom: .2rem; }

.foot { color: var(--muted); font-size: .8rem; margin-top: 2.5rem; text-align: center; }
</style>
""",
    unsafe_allow_html=True,
)


# ---------------------------------------------------------------------------
# Data and keys
# ---------------------------------------------------------------------------
@st.cache_data
def load_data(version: tuple):
    return core.load_recipes(), core.load_demo()


def data_version() -> tuple:
    # reload the cache whenever a data file changes
    return tuple((p.name, p.stat().st_mtime) for p in sorted(core.DATA_DIR.glob("*.json")))


def api_key() -> str | None:
    try:
        key = st.secrets.get("ANTHROPIC_API_KEY")
    except Exception:  # no secrets file
        key = None
    return key or os.environ.get("ANTHROPIC_API_KEY")


DATA, PRESETS = load_data(data_version())
RECIPES = DATA["recipes"]
BY_ID = {r["recipe_id"]: r for r in RECIPES}

ss = st.session_state
ss.setdefault("results", None)
ss.setdefault("selected", 0)
ss.setdefault("auto_search", False)
ss.setdefault("ai_off", False)  # set when the key is refused or credit ran out
ss.setdefault("typed", "")
ss.setdefault("picks", [])
ss.setdefault("allergy", "")
ss.setdefault("time", 20)
ss.setdefault("tools", list(core.TOOLS))
ss.setdefault("pending_view", None)

# Shortcut links (used by the slides): ?try=eggs | potato | tuna | basic | allergy | typo  (&view=2 opens card 2)
SCENARIOS = {
    "basic": dict(typed="eggs, rice, onion, kimchi, tuna", allergy="", time=20, tools=["frying pan"]),
    "allergy": dict(typed="rice, tuna, kimchi, tofu, mayo", allergy="egg", time=10, tools=["microwave"]),
    "typo": dict(typed="tuan, rice, egg", allergy="shrimp", time=20, tools=list(core.TOOLS)),
}
_try = (st.query_params.get("try") or "").lower()
if _try and ss.get("qp_done") != _try:
    ss.qp_done = _try
    scen = SCENARIOS.get(_try)
    if scen is None:
        _, presets = core.load_recipes(), core.load_demo()
        p = next((x for x in presets if (x.get("short") or "").lower() == _try), None)
        if p:
            scen = dict(typed=", ".join(core.ENGLISH.get(i, i) for i in p["ingredients"]), allergy="", time=20,
                        tools=list(core.TOOLS))
    if scen:
        ss.update(scen)
        ss.picks = []
        ss.auto_search = True
        try:
            ss.pending_view = max(0, int(st.query_params.get("view", "1")) - 1)
        except ValueError:
            ss.pending_view = None


STEP_NUM = re.compile(r"^\s*\d+[.)]\s*")


def esc(x) -> str:
    return html.escape(str(x))


# ---------------------------------------------------------------------------
# Search
# ---------------------------------------------------------------------------
def replace_word(old: str, new: str):
    items = [new if t == old else t for t in core.split_items(ss.typed)]
    ss.typed = ", ".join(items)
    ss.auto_search = True


def use_preset(p: dict):
    ss.typed = ", ".join(core.ENGLISH.get(i, i) for i in p["ingredients"])
    ss.picks = []
    ss.auto_search = True


def run_search():
    text = ", ".join(list(ss.get("picks") or []) + [ss.typed])
    have, unknown = core.parse_ingredients(text, RECIPES)
    allergies = core.parse_allergies(ss.get("allergy", ""))
    minutes = ss.get("time") or 30
    tools = list(ss.get("tools") or [])
    res = {"have": have, "unknown": unknown, "dishes": [], "mode": None, "message": None, "minutes": minutes}
    ss.selected = 0

    if not have:
        res["message"] = ("warn", "Add at least one ingredient to get started." if not unknown else
                          "We couldn't identify those ingredients. Check the spelling or try another name.")
        ss.results = res
        return

    candidates = core.search(RECIPES, have, allergies, tools)
    if not candidates:
        near = core.near_misses(RECIPES, have, allergies, tools)
        res["dishes"] = core.code_only(near, have, 60)
        res["mode"] = "original"
        res["message"] = ("warn", "You don't have enough ingredients. These need just one or two more.")
        ss.results = res
        return

    key = None if ss.ai_off else api_key()
    if key:
        try:
            import anthropic

            client = anthropic.Anthropic(api_key=key)
            payload = core.build_input(have, allergies, minutes, tools, candidates)
            with st.spinner("Finding recipes…"):
                res["dishes"] = core.ask_claude(client, payload, candidates, allergies, minutes)
            res["mode"] = "ai"
        except core.AnswerError as e:
            log.warning("Claude failed: %s", e)
            if any(w in str(e) for w in ("AuthenticationError", "PermissionDenied", "credit", "billing")):
                ss.ai_off = True
            res["dishes"] = core.code_only(candidates, have, minutes)
            res["mode"] = "original"
            res["message"] = ("err", "Could not generate recipe, please try again. Showing the original recipes for now.")
    else:
        preset = core.demo_match(have, PRESETS)
        dishes = []
        if preset:
            for d in preset["dishes"]:
                r = BY_ID.get(d["recipe_id"])
                if r and not core.allergy_hits(r, allergies) and d["minutes"] <= minutes and \
                        (not tools or set(r["tools"]) & set(tools)):
                    dishes.append(dict(d, source="demo"))
        if dishes:
            res["dishes"], res["mode"] = dishes, "demo"
        else:
            res["dishes"], res["mode"] = core.code_only(candidates, have, minutes), "original"

    if not res["dishes"]:
        res["message"] = ("warn", f"Nothing fits in {minutes} minutes with your tools. Try a longer time or another tool.")
    ss.results = res


# ---------------------------------------------------------------------------
# Layout
# ---------------------------------------------------------------------------
st.markdown(
    """<div class="hero"><div class="eyebrow">FridgeRecipe</div>
    <h1>What's in your fridge?</h1>
    <p>Tell us what you have. We'll find two or three easy dishes and turn them into simple steps anyone can follow.</p></div>""",
    unsafe_allow_html=True,
)

age = core.days_old(DATA["updated_at"])
if age > core.STALE_DAYS and not DATA.get("sample"):
    st.markdown(f'<div class="banner warn">Recipe data may be out of date (last updated {age} days ago).</div>',
                unsafe_allow_html=True)

demo_mode = ss.ai_off or not api_key()

left, right = st.columns([5, 7], gap="large")

with left:
    with st.container(key="panel"):
        st.markdown('<div class="section">Ingredients</div>', unsafe_allow_html=True)
        st.pills("Quick add", core.QUICK_PICKS, selection_mode="multi", format_func=core.label,
                 key="picks", label_visibility="collapsed")
        st.text_area("Type ingredients", key="typed", height=88, label_visibility="collapsed",
                     placeholder="Type more, separated by commas — e.g. tuna, onion, tofu")
        st.text_input("Allergies", key="allergy", placeholder="e.g. egg, shrimp, peanut")

        st.markdown('<div class="section" style="margin-top:.6rem">Conditions</div>', unsafe_allow_html=True)
        st.segmented_control("Cooking time", [10, 20, 30], key="time",
                             format_func=lambda m: f"{m} min")
        st.pills("Tools", core.TOOLS, selection_mode="multi", key="tools",
                 format_func=lambda t: {"frying pan": "🍳 Pan", "microwave": "📡 Microwave", "pot": "🍲 Pot"}[t])

        clicked = st.button("Find recipes", type="primary", use_container_width=True)

        if demo_mode:
            st.caption("Demo mode · try a sample fridge:")
            shown = [p for p in PRESETS if p.get("short")][:3] or PRESETS[:3]
            cols = st.columns(max(len(shown), 1))
            for col, p in zip(cols, shown):
                col.button(p.get("short") or p["label"], key=f"preset_{p['label']}", on_click=use_preset, args=(p,),
                           use_container_width=True, help=p["label"])

with right:
    if clicked or ss.auto_search:
        ss.auto_search = False
        run_search()
        if ss.pending_view is not None and ss.results and ss.results["dishes"]:
            ss.selected = min(ss.pending_view, len(ss.results["dishes"]) - 1)
        ss.pending_view = None
    res = ss.results
    if res and res["unknown"]:
        for word, guesses in res["unknown"].items():
            if guesses:
                st.markdown(f'<div class="banner warn">We could not find ‘{esc(word)}’. Did you mean '
                            f'{" or ".join("‘" + esc(g) + "’" for g in guesses)}?</div>', unsafe_allow_html=True)
                gcols = st.columns(min(len(guesses), 3) + 1)
                for gc, g in zip(gcols, guesses):
                    gc.button(f"Use “{g}”", key=f"fix_{word}_{g}", on_click=replace_word, args=(word, g))
            else:
                st.markdown(f'<div class="banner warn">Couldn\'t identify ‘{esc(word)}’. Check the spelling or try '
                            f'another name.</div>', unsafe_allow_html=True)

    if not res or (not res["dishes"] and not res["message"]):
        with st.container(key="empty"):
            st.markdown(
                """<div class="empty"><div class="big">Your recipes will appear here</div>
                <div>Pick a few ingredients on the left and press <b>Find recipes</b>.</div>
                <div class="howto">
                  <div><b>01 · ADD</b>Tap or type what's in your fridge</div>
                  <div><b>02 · SET</b>How long you have and which tools</div>
                  <div><b>03 · COOK</b>Six steps or fewer, no hard techniques</div>
                </div></div>""",
                unsafe_allow_html=True,
            )
    else:
        if res["mode"] == "demo":
            st.markdown('<div class="banner demo">Demo mode · saved sample results, no AI call.</div>',
                        unsafe_allow_html=True)
        if res["message"]:
            kind, text = res["message"]
            st.markdown(f'<div class="banner {kind}">{esc(text)}</div>', unsafe_allow_html=True)

        dishes = res["dishes"]
        if dishes:
            st.markdown('<div class="section" style="margin-bottom:.6rem">Suggestions</div>', unsafe_allow_html=True)
            cols = st.columns(len(dishes), gap="small")
            for i, (col, d) in enumerate(zip(cols, dishes)):
                with col, st.container(key=f"dish{i}"):
                    tag = {"ai": ("Beginner steps", ""), "demo": ("Sample", ""),
                           "original": ("Original recipe", " orig")}[d.get("source", "original")]
                    uses = "".join(f'<span class="chip">{esc(u)}</span>' for u in d["uses"][:5])
                    miss = ("".join(f'<span class="chip miss">+ {esc(m)}</span>' for m in d["missing"][:4])
                            if d["missing"] else '<span class="chip ok">✓ You have everything</span>')
                    st.markdown(
                        f"""<div class="dish"><span class="dish-tag{tag[1]}">{tag[0]}</span>
                        <h3>{esc(d['name'])}</h3>
                        <div class="meta">⏱ about {esc(d['minutes'])} min · {len(d['steps'])} steps</div>
                        <div class="chips">{uses}</div><div class="chips">{miss}</div></div>""",
                        unsafe_allow_html=True,
                    )
                    label = "Viewing" if ss.selected == i else "See recipe"
                    if st.button(label, key=f"see{i}", use_container_width=True,
                                 type="primary" if ss.selected == i else "secondary"):
                        ss.selected = i
                        st.rerun()

            d = dishes[min(ss.selected, len(dishes) - 1)]
            with st.container(key="detail"):
                steps = "".join(
                    f'<li><span class="n">{n}</span><p>{esc(STEP_NUM.sub("", s))}</p></li>'
                    for n, s in enumerate(d["steps"], 1)
                )
                need = ", ".join(d["missing"]) if d["missing"] else "nothing — you have it all"
                st.markdown(
                    f"""<div class="detail"><div class="eyebrow">Recipe</div><h2>{esc(d['name'])}</h2>
                    <div class="meta">⏱ about {esc(d['minutes'])} min &nbsp;·&nbsp; Still need: {esc(need)}</div>
                    <ol class="steps">{steps}</ol></div>""",
                    unsafe_allow_html=True,
                )
                st.download_button("Download recipe (.txt)", core.recipe_text(d), file_name=core.slug(d["name"]),
                                   mime="text/plain", type="primary")

note = (f"{DATA['total_count']} sample recipes · real data loads after FOOD_API_KEY is added"
        if DATA.get("sample") else f"{DATA['total_count']:,} recipes · updated {DATA['updated_at']}")
st.markdown(
    f'<div class="foot">Recipe data: Korea Ministry of Food and Drug Safety recipe database (data.go.kr) · {note}'
    f'{" · Demo mode" if demo_mode else " · AI by Claude"}</div>',
    unsafe_allow_html=True,
)
