# FitFindr — Starter Kit

This starter kit contains everything you need to begin Project 2.

## What's Included

```
ai201-project2-fitfindr-starter/
├── data/
│   ├── listings.json          # 40 mock secondhand listings
│   └── wardrobe_schema.json   # Wardrobe format + example wardrobe
├── utils/
│   └── data_loader.py         # Helper functions for loading the data
├── planning.md                # Your planning template — fill this out first
└── requirements.txt           # Python dependencies
```

## Setup

**macOS / Linux:**
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

**Windows:**
```bash
python -m venv .venv
source .venv/Scripts/activate
pip install -r requirements.txt
```

Set your API credentials in a `.env` file (copy from `.env.example`):
```
API_BASE_URL=https://api.openai.com/v1
API_KEY=your_key_here
TEMPERATURE=0.0
```

## The Mock Listings Dataset

`data/listings.json` contains 40 mock secondhand listings across categories (tops, bottoms, outerwear, shoes, accessories) and styles (vintage, y2k, grunge, cottagecore, streetwear, and more).

Each listing has: `id`, `title`, `description`, `category`, `style_tags`, `size`, `condition`, `price`, `colors`, `brand`, and `platform`.

Load it with:
```python
from utils.data_loader import load_listings
listings = load_listings()
```

## The Wardrobe Schema

`data/wardrobe_schema.json` defines the format your agent uses to represent a user's existing wardrobe. It includes:

- `schema`: field definitions for a wardrobe item
- `example_wardrobe`: a sample wardrobe with 10 items you can use for testing
- `empty_wardrobe`: a starting template for a new user

Load an example wardrobe with:
```python
from utils.data_loader import get_example_wardrobe
wardrobe = get_example_wardrobe()
```

## Tool Inventory

### search_listings
- **Signature:** `search_listings(description: str, size: str | None = None, max_price: float | None = None) -> list[dict]`
- **Purpose:** Keyword-scores all mock listings against `description`, then filters by `size` and `max_price`. Returns matches sorted highest-score-first; empty list if none match.
- **Returns:** List of listing dicts, each with: `id`, `title`, `description`, `category`, `style_tags`, `size`, `condition`, `price`, `colors`, `brand`, `platform`.

### compare_price
- **Signature:** `compare_price(item: dict) -> dict`
- **Purpose:** Compares `item["price"]` against same-category, same-condition listings. Widens to category-only if no exact-condition matches exist.
- **Returns:** `{verdict, avg_price, price_range: {min, max}, comparables: list[dict], summary}`. `verdict` is `None` when no comparables exist at all.

### suggest_outfit
- **Signature:** `suggest_outfit(new_item: dict, wardrobe: list[dict]) -> list[dict]`
- **Purpose:** Finds wardrobe items sharing at least one `style_tag` with `new_item`, then calls an LLM (`pydantic_ai.Agent`, `output_type=list[OutfitSuggestion]`) to generate outfit combinations. Falls back to rule-based output if the LLM call fails.
- **Returns:** List of dicts, each with `outfit_items: list[str]`, `outfit_description: str`, `style_notes: str`. Returns `[]` when wardrobe is empty or no compatible items exist.

### create_fit_card
- **Signature:** `create_fit_card(outfit: str, new_item: dict) -> str | None`
- **Purpose:** Calls an LLM to write a casual 1–2 sentence social-media caption referencing title, platform, and price. Falls back to string interpolation on LLM failure.
- **Returns:** Caption string. Returns a minimal fallback string when `outfit` is empty but item fields are present. Returns `None` only when `new_item` has no usable fields at all.

---

## Interaction Walkthrough

**User query:** "vintage graphic tee under $30"

**Step 1 — Tool called:**
- Tool: `search_listings`
- Input: `description="vintage graphic tee under $30"` — parsed by `_parse_query` into `description="vintage graphic tee"`, `size=None`, `max_price=30.0`
- Why this tool: Converts the natural language request into a ranked list of actual listings before any other work can proceed.
- Output: List of tops priced ≤ $30 scored by keyword overlap; top result is the Faded Band Tee at $22, depop, good condition.

**Step 2 — Tool called:**
- Tool: `compare_price`
- Input: `{"category": "tops", "condition": "good", "price": 22.0}`
- Why this tool: Tells the user whether $22 is competitive before they commit to the outfit flow. Non-blocking — chain continues regardless of outcome.
- Output: `verdict="fair price"`, `avg_price` of good-condition tops in the dataset, `summary` explaining the comparison.

**Step 3 — Tool called:**
- Tool: `suggest_outfit`
- Input: `new_item=<Faded Band Tee dict>`, `wardrobe=<example_wardrobe with 10 items>`
- Why this tool: Checks which wardrobe pieces share style tags with the new item ("vintage", "grunge") and generates outfit combinations from the compatible set.
- Output: List of outfit suggestion dicts; the first suggestion's `outfit_description` is stored as `outfit_str`.

**Step 4 — Tool called:**
- Tool: `create_fit_card`
- Input: `outfit=outfit_str`, `new_item=<Faded Band Tee dict>`
- Why this tool: Produces a shareable one-liner the user can copy directly to social media.
- Output: Casual 1–2 sentence caption referencing the item name, platform (depop), and price ($22).

**Final output to user:** Three Gradio panels — (1) listing title, price, platform, condition, size, and price verdict; (2) outfit suggestion; (3) fit card caption.

---

## Error Handling and Fail Points

| Tool | Failure mode | Agent response |
|------|-------------|----------------|
| `search_listings` | No listings match the filters | Sets `session["error"]` with specific hints (e.g., "broaden description (was: 'designer ballgown')"; "increase max_price (was: $5)"); returns early — no subsequent tools are called. Tested with query "designer ballgown size XXS under $5". |
| `compare_price` | No same-category + same-condition comparables | Widens to category-only and notes this in `summary`. If the category has no listings at all, returns `verdict=None` and `summary="Insufficient data…"`. Non-blocking — chain always continues to `suggest_outfit`. |
| `suggest_outfit` | Empty wardrobe or no style-tag overlap | Returns `[]`; agent generates a generic fallback from `style_tags` + `category` (e.g., "This vintage, grunge tops pairs well with classic basics or statement pieces") and passes it to `create_fit_card`. Tested via `test_so_02` (empty wardrobe) and `test_so_03` (no tag overlap). |
| `create_fit_card` | `new_item` has no usable fields at all | Returns `None`. If only `outfit` is empty but item fields are present, returns minimal fallback: "just thrifted Faded Band Tee off depop for $22 — outfit details coming soon". LLM failure falls back silently to string interpolation. Tested via `test_fc_02`, `test_fc_03`, `test_fc_04`. |

---

## Spec Reflection

**One way planning.md helped during implementation:**
The Planning Loop section explicitly labeled which failures are blockers vs. non-blockers before any code was written. This made the conditional branching in `run_agent` straightforward: search returning empty is the only hard stop; price check and empty wardrobe both continue the chain with a fallback. Without that distinction in the spec, the agent logic would have required several rounds of back-and-forth revision to get right.

**One divergence from your spec, and why:**
`planning.md`'s `## Tools` section numbered `suggest_outfit` as Tool 2 and `compare_price` as Tool 4, but the execution order in both `tools.py` (code comments) and the Planning Loop runs `compare_price` before `suggest_outfit`. The tool headers were written before the pipeline order was finalized; the Planning Loop section captured the correct sequence, but the numbering was never updated. This caused no runtime issues because `run_agent` follows the loop order, not the header numbers — but it created a confusing mismatch that required care when reading the spec.

---

## AI Usage

**Instance 1 — Structured LLM output in `suggest_outfit`:**
I directed Claude Code to implement `suggest_outfit` using `pydantic_ai.Agent` with a `pydantic.BaseModel` (`OutfitSuggestion`) for validated structured output. The initial plan (and plan file) used `result_type=list[OutfitSuggestion]` as the Agent constructor parameter. Claude attempted to implement it and hit a `UserError: Unknown keyword arguments: result_type`. It then inspected `Agent.__init__`'s signature at runtime and discovered that pydantic-ai 1.107.0 uses `output_type=` instead. I overrode the plan's parameter name and Claude revised the implementation accordingly. I also directed it to move the `Agent(...)` constructor call inside the `try` block after the first version left it outside, causing uncaught construction errors to bypass the fallback path.

**Instance 2 — Fix `get_empty_wardrobe()` and `get_example_wardrobe()` returning wrong type:**
Running `suggest_outfit(results[0], get_empty_wardrobe())` crashed with `AttributeError: 'str' object has no attribute 'get'`. I asked Claude Code to diagnose the error. It traced the crash to `utils/data_loader.py`: both helper functions were returning `{"items": [...]}` (a dict) instead of the items list, so iterating the dict yielded string keys like `"items"` rather than wardrobe dicts. Claude fixed both functions to return `schema["example_wardrobe"]["items"]` and `schema["empty_wardrobe"]["items"]` directly, and updated `agent.py` to remove the `["items"]` unwrap that had been silently compensating for the bug.

---

## Where to Start

1. **Read `planning.md` and fill it out before writing any code.**
2. Verify the data loads correctly by running `python utils/data_loader.py`.
3. Build and test each tool individually before connecting them through your planning loop.

Your implementation files go in this same directory. There's no required file structure for your agent code — organize it however makes sense for your design.
