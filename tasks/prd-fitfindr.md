# PRD: FitFindr — Multi-Tool Thrifting AI Agent

## Introduction

FitFindr is a multi-tool AI agent that helps users find secondhand clothing and figure out how to wear it. Given a natural language request, the agent orchestrates four tools in sequence: searching listings from a mock dataset, evaluating price fairness, generating outfit suggestions from the user's wardrobe, and creating a shareable caption-style fit card. The agent handles failure gracefully at each step — halting when search fails, falling back to generic tips when the wardrobe is empty, and always producing some output for the fit card.

---

## Goals

- Implement all four tools (`search_listings`, `compare_price`, `suggest_outfit`, `create_fit_card`) with correct inputs, outputs, and failure behavior as specified
- Implement a planning loop that orchestrates the four tools in order, managing session state between steps
- Handle every defined failure mode without crashing — either halting the chain (search) or continuing with a graceful fallback (all other tools)
- Achieve full unit test coverage for each tool's success and failure paths
- Achieve smoke test coverage for the full planning loop (happy path + each error path)

---

## User Stories

### US-001: Search listings by description, size, and price
**Description:** As a user, I want to search for secondhand items by what I'm looking for, my size, and my budget so that FitFindr returns relevant listings.

**Acceptance Criteria:**
- [x] `search_listings(description, size, max_price)` returns a list of dicts, each containing: `id`, `title`, `description`, `category`, `style_tags`, `size`, `condition`, `price`, `colors`, `brand`, `platform`
- [x] Results include only items where `price <= max_price` and `size` matches the query
- [x] `description` is matched loosely (keyword/semantic match against title and description fields)
- [x] When no listings match, the function returns an empty list `[]` — it does not raise an exception
- [x] Unit tests pass (see Test Specifications)

---

### US-002: Compare a listing's price to similar items
**Description:** As a user, I want to know whether the price of a listing is a good deal so that I can make an informed decision before committing to the outfit flow.

**Acceptance Criteria:**
- [ ] `compare_price(item)` accepts a dict with `category`, `condition`, and `price`
- [ ] Returns a dict with: `verdict` (one of `"great deal"`, `"fair price"`, `"a bit steep"`), `avg_price` (float), `price_range` (`{"min": float, "max": float}`), `comparables` (list of dicts with `id`, `title`, `price`, `condition`), `summary` (str)
- [ ] Verdict is derived by comparing `item.price` to the average price of other listings with the same `category` AND `condition`
- [ ] If no listings share `category` + `condition`, the function widens the filter to `category` only and notes this in `summary`
- [ ] If no listings share even the `category`, the function returns `verdict = None` and `summary` explains there is insufficient data; it does not raise an exception
- [ ] This tool is non-blocking — the planning loop always continues regardless of outcome
- [ ] Unit tests pass (see Test Specifications)

---

### US-003: Suggest outfits using the user's wardrobe
**Description:** As a user, I want FitFindr to suggest complete outfit combinations using items I already own so that I can visualize how a thrifted piece fits into my style.

**Acceptance Criteria:**
- [ ] `suggest_outfit(new_item, wardrobe)` accepts a listing dict and a list of wardrobe dicts (each with at minimum `category` and `description`; optionally `colors` and `style_tags`)
- [ ] Returns a list of outfit suggestions, each with: `outfit_items` (list[str]), `outfit_description` (str), `style_notes` (str)
- [ ] When `wardrobe` is an empty list, the function returns `[]` — it does not raise an exception
- [ ] When no compatible wardrobe items exist, the function returns `[]`
- [ ] The agent falls back to a generic suggestion string built from `new_item.style_tags` and `new_item.category` when the result is `[]` (e.g., `"This vintage grunge top pairs well with wide-leg jeans or cargo pants"`)
- [ ] The fallback string is passed to `create_fit_card` so the chain continues
- [ ] Unit tests pass (see Test Specifications)

---

### US-004: Generate a shareable fit card caption
**Description:** As a user, I want a short, caption-style description of my full outfit so that I can share it on social media or save it as a reference.

**Acceptance Criteria:**
- [ ] `create_fit_card(outfit, new_item)` accepts an outfit description string and a listing dict
- [ ] Returns a single string: 1–2 sentences, casual first-person voice, referencing `title`, `price`, and `platform` from `new_item`
- [ ] Each call produces output that feels natural and different for different inputs (not a rigid template repeat)
- [ ] When `outfit` is an empty string or `new_item` is missing `title`, `price`, or `platform`, the function returns a minimal fallback caption using whatever fields are available (e.g., `"just thrifted this Vintage Band Tee off depop — outfit details coming soon"`)
- [ ] If no usable fields exist at all, the function returns `None` — it does not raise an exception
- [ ] The agent skips the fit card step and notifies the user if `None` is returned; it does not crash
- [ ] Unit tests pass (see Test Specifications)

---

### US-005: Orchestrate the four tools via a planning loop
**Description:** As a user, I want to make a single natural language request and have FitFindr run all four tools in the right order, passing results between them automatically.

**Acceptance Criteria:**
- [ ] The planning loop runs in this order: `search_listings` → `compare_price` → `suggest_outfit` → `create_fit_card`
- [ ] A `session` object carries state across steps: `selected_item`, `price_verdict`, `outfit_suggestion`, `fit_card`, `error`
- [ ] `session.selected_item = results[0]` is set after a successful search
- [ ] `session.price_verdict` is set if comparables are found; `None` otherwise
- [ ] `session.outfit_suggestion` is always set — either from `suggest_outfit` or from the generic fallback
- [ ] `session.fit_card` is always set — either from `create_fit_card` or from a fallback caption
- [ ] Final return is `{selected_item, price_verdict, outfit_suggestion, fit_card}`
- [ ] Smoke tests pass for all paths (see Test Specifications)

---

### US-006: Handle search failure — halt chain and inform user
**Description:** As a user, I want a clear message when my search returns nothing so that I know which filters to relax.

**Acceptance Criteria:**
- [ ] When `search_listings` returns `[]`, the planning loop sets `session.error` with a message naming the filters that were too restrictive (description, size, max_price)
- [ ] The loop returns immediately without calling `compare_price`, `suggest_outfit`, or `create_fit_card`
- [ ] The user-facing message explicitly suggests: increase `max_price`, loosen `size`, or broaden `description`
- [ ] Smoke test for this path passes (see Test Specifications)

---

### US-007: Handle empty wardrobe — fall back to generic styling tips
**Description:** As a user without a saved wardrobe, I want FitFindr to still give me styling ideas so that the fit card can still be generated.

**Acceptance Criteria:**
- [ ] When `suggest_outfit` returns `[]` (empty wardrobe or no compatible items), the agent generates a fallback string from `new_item.style_tags` and `new_item.category`
- [ ] The fallback string is stored in `session.outfit_suggestion` and passed to `create_fit_card`
- [ ] The chain does not halt; the fit card is still generated
- [ ] Smoke test for this path passes (see Test Specifications)

---

## Functional Requirements

- **FR-1:** `search_listings(description: str, size: str, max_price: float) -> list[dict]` — filters the mock dataset by size and max price; matches description loosely; returns `[]` on no match
- **FR-2:** `compare_price(item: dict) -> dict` — compares `item.price` against listings with same `category` + `condition`; falls back to `category`-only if needed; returns `verdict = None` with no-data summary if category has no comparables
- **FR-3:** `suggest_outfit(new_item: dict, wardrobe: list[dict]) -> list[dict]` — returns outfit suggestions or `[]`; never raises on empty wardrobe
- **FR-4:** `create_fit_card(outfit: str, new_item: dict) -> str | None` — returns a caption string; returns minimal fallback if fields are missing; returns `None` only if nothing is usable
- **FR-5:** Planning loop runs tools in order (search → price → outfit → card), carrying state via a `session` dict
- **FR-6:** Planning loop halts after `search_listings` if results are empty; all other failures are non-blocking
- **FR-7:** Agent surfaces user-friendly messages for every failure mode — never silently swallows an error or returns nothing without explanation
- **FR-8:** Output surfaces results in order: price verdict → outfit suggestion → fit card

---

## Non-Goals

- No real API calls to Depop, Poshmark, or ThredUp — data comes from a mock `listings.json` dataset
- No user authentication, accounts, or saved wardrobe persistence across sessions
- No image search or visual similarity matching
- No ranking or sorting of search results beyond what the mock dataset provides
- No retry logic for tool calls — each tool is called once per planning loop run

---

## Technical Considerations

- All four tools operate on the mock `listings.json` dataset in the project repo
- The `session` object is a plain dict (or simple dataclass); no database or external storage
- Tools must be callable independently (for unit testing) without invoking the planning loop
- Fallback strings for `suggest_outfit` are constructed from `new_item.style_tags` and `new_item.category` — no LLM call required for the fallback itself
- `create_fit_card` is the only tool expected to produce varied natural-language output (LLM-backed or template-varied)

---

## Test Specifications

All tests live in `tests/`. Run with `pytest`.

---

### Unit Tests: `search_listings`

**File:** `tests/test_search_listings.py`

#### UT-SL-01: Happy path — matching results returned
```python
# Input
description = "vintage graphic tee"
size = "M"
max_price = 30.0

# Assert
results = search_listings(description, size, max_price)
assert isinstance(results, list)
assert len(results) > 0
assert all(r["price"] <= 30.0 for r in results)
assert all(r["size"] == "M" for r in results)
assert all(k in results[0] for k in ["id", "title", "description", "category",
    "style_tags", "size", "condition", "price", "colors", "brand", "platform"])
```

#### UT-SL-02: No results — returns empty list, no exception
```python
# Input: impossible filters
results = search_listings(description="xyzzy unicorn jacket", size="XXXS", max_price=0.01)

assert results == []
```

#### UT-SL-03: Price ceiling respected
```python
results = search_listings(description="jeans", size="M", max_price=15.0)

assert all(r["price"] <= 15.0 for r in results)
```

#### UT-SL-04: Size filter respected
```python
results = search_listings(description="top", size="L", max_price=100.0)

assert all(r["size"] == "L" for r in results)
```

---

### Unit Tests: `compare_price`

**File:** `tests/test_compare_price.py`

#### UT-CP-01: Happy path — same category + condition comparables found
```python
item = {"category": "tops", "condition": "good", "price": 22.0}

result = compare_price(item)

assert result["verdict"] in ["great deal", "fair price", "a bit steep"]
assert isinstance(result["avg_price"], float)
assert "min" in result["price_range"] and "max" in result["price_range"]
assert isinstance(result["comparables"], list) and len(result["comparables"]) > 0
assert isinstance(result["summary"], str) and len(result["summary"]) > 0
```

#### UT-CP-02: Verdict thresholds — great deal when price is well below average
```python
# Assumes dataset has good-condition tops averaging ~$25
item = {"category": "tops", "condition": "good", "price": 5.0}

result = compare_price(item)

assert result["verdict"] == "great deal"
```

#### UT-CP-03: No comparables in same condition — widens to category only
```python
# Use a condition that exists for the category but has no peers
item = {"category": "shoes", "condition": "fair", "price": 40.0}

result = compare_price(item)

# Either found comparables in same condition, or widened — never raises
assert result["verdict"] is not None or "not enough" in result["summary"].lower()
assert "condition" in result["summary"].lower() or "category" in result["summary"].lower()
```

#### UT-CP-04: No comparables at all — returns None verdict with explanation
```python
item = {"category": "accessories", "condition": "excellent", "price": 999.0}
# Patch or use a category known to have no other listings

result = compare_price(item)

# If no comparables at all:
if len(result["comparables"]) == 0:
    assert result["verdict"] is None
    assert "not enough" in result["summary"].lower() or "insufficient" in result["summary"].lower()
```

---

### Unit Tests: `suggest_outfit`

**File:** `tests/test_suggest_outfit.py`

#### UT-SO-01: Happy path — non-empty wardrobe, suggestions returned
```python
new_item = {
    "id": "lst_001", "title": "Faded Band Tee", "category": "tops",
    "style_tags": ["vintage", "grunge"], "colors": ["black"], "size": "M",
    "condition": "good", "price": 22.0, "brand": None, "platform": "depop"
}
wardrobe = [
    {"category": "bottoms", "description": "wide-leg jeans", "colors": ["blue"], "style_tags": ["grunge"]},
    {"category": "shoes", "description": "chunky platform sneakers", "colors": ["white"], "style_tags": ["streetwear"]}
]

suggestions = suggest_outfit(new_item, wardrobe)

assert isinstance(suggestions, list)
assert len(suggestions) > 0
assert all("outfit_items" in s and "outfit_description" in s and "style_notes" in s for s in suggestions)
assert all(isinstance(s["outfit_description"], str) and len(s["outfit_description"]) > 0 for s in suggestions)
```

#### UT-SO-02: Empty wardrobe — returns empty list, no exception
```python
new_item = {"id": "lst_001", "title": "Faded Band Tee", "category": "tops",
            "style_tags": ["vintage", "grunge"], "colors": ["black"], "size": "M",
            "condition": "good", "price": 22.0, "brand": None, "platform": "depop"}

suggestions = suggest_outfit(new_item, wardrobe=[])

assert suggestions == []
```

#### UT-SO-03: Wardrobe present but no compatible items — returns empty list
```python
new_item = {"id": "lst_002", "title": "Sequin Blazer", "category": "outerwear",
            "style_tags": ["formal", "glam"], "colors": ["gold"], "size": "S",
            "condition": "excellent", "price": 45.0, "brand": None, "platform": "poshmark"}
wardrobe = [
    {"category": "bottoms", "description": "ripped cargo pants", "colors": ["olive"], "style_tags": ["streetwear"]}
]

suggestions = suggest_outfit(new_item, wardrobe)

# Tool returns [] — agent is responsible for fallback, not the tool
assert suggestions == []
```

---

### Unit Tests: `create_fit_card`

**File:** `tests/test_create_fit_card.py`

#### UT-FC-01: Happy path — full data, caption returned
```python
outfit = "faded band tee with wide-leg jeans and chunky sneakers"
new_item = {"id": "lst_001", "title": "Faded Band Tee", "category": "tops",
            "style_tags": ["vintage", "grunge"], "colors": ["black"], "size": "M",
            "condition": "good", "price": 22.0, "brand": None, "platform": "depop"}

result = create_fit_card(outfit, new_item)

assert isinstance(result, str)
assert len(result) > 0
assert "depop" in result.lower()
assert "22" in result or "$22" in result
assert "band tee" in result.lower() or "faded" in result.lower()
```

#### UT-FC-02: Empty outfit string — returns fallback caption using available fields
```python
new_item = {"title": "Vintage Blazer", "price": 35.0, "platform": "poshmark",
            "category": "outerwear", "style_tags": [], "colors": ["beige"],
            "size": "M", "condition": "good", "id": "lst_010", "brand": None}

result = create_fit_card(outfit="", new_item=new_item)

assert result is not None
assert isinstance(result, str)
assert "vintage blazer" in result.lower() or "poshmark" in result.lower()
```

#### UT-FC-03: Missing required fields (title, price, platform) — returns None
```python
result = create_fit_card(outfit="", new_item={})

assert result is None
```

#### UT-FC-04: Partial fields — returns minimal fallback, not None
```python
new_item = {"title": "Denim Jacket", "platform": "depop"}  # missing price

result = create_fit_card(outfit="", new_item=new_item)

assert result is not None
assert "denim jacket" in result.lower() or "depop" in result.lower()
```

#### UT-FC-05: Varied output for different inputs
```python
outfit_a = "band tee with wide-leg jeans"
outfit_b = "sequin blazer with slip skirt and strappy heels"
item_a = {"title": "Band Tee", "price": 22.0, "platform": "depop", ...}
item_b = {"title": "Sequin Blazer", "price": 45.0, "platform": "poshmark", ...}

result_a = create_fit_card(outfit_a, item_a)
result_b = create_fit_card(outfit_b, item_b)

assert result_a != result_b
```

---

### Smoke Tests: Planning Loop

**File:** `tests/test_planning_loop.py`

These tests exercise the full agent pipeline end-to-end.

#### ST-PL-01: Happy path — all four tools succeed
```python
# Input
query = {"description": "vintage graphic tee", "size": "M", "max_price": 30.0}
wardrobe = [
    {"category": "bottoms", "description": "wide-leg jeans", "colors": ["blue"], "style_tags": ["grunge"]},
    {"category": "shoes", "description": "chunky sneakers", "colors": ["white"], "style_tags": ["streetwear"]}
]

session = run_fitfindr(query, wardrobe)

# Assert all four steps completed
assert session["selected_item"] is not None
assert session["selected_item"]["price"] <= 30.0
assert session["price_verdict"] is not None  # comparables were found
assert session["price_verdict"]["verdict"] in ["great deal", "fair price", "a bit steep"]
assert session["outfit_suggestion"] is not None and len(session["outfit_suggestion"]) > 0
assert session["fit_card"] is not None and len(session["fit_card"]) > 0
assert "error" not in session or session.get("error") is None
```

#### ST-PL-02: Error path — search returns nothing, chain halts
```python
query = {"description": "xyzzy unicorn jacket", "size": "XXXS", "max_price": 0.01}
wardrobe = []

session = run_fitfindr(query, wardrobe)

# Assert early exit
assert session.get("selected_item") is None
assert session.get("error") is not None
assert "max_price" in session["error"].lower() or "size" in session["error"].lower() or "description" in session["error"].lower()
# None of the downstream tools should have been called
assert session.get("price_verdict") is None
assert session.get("outfit_suggestion") is None
assert session.get("fit_card") is None
```

#### ST-PL-03: Error path — price check inconclusive, chain continues
```python
# Use an item category/condition with no comparables in dataset
query = {"description": "rare vintage item", "size": "M", "max_price": 200.0}
wardrobe = [{"category": "bottoms", "description": "jeans", "colors": ["blue"], "style_tags": []}]

session = run_fitfindr(query, wardrobe)

# price_verdict is None or has verdict=None — but chain did not stop
assert session.get("outfit_suggestion") is not None
assert session.get("fit_card") is not None
```

#### ST-PL-04: Error path — empty wardrobe, fallback outfit suggestion, fit card still generated
```python
query = {"description": "vintage graphic tee", "size": "M", "max_price": 30.0}
wardrobe = []

session = run_fitfindr(query, wardrobe)

# outfit_suggestion is the generic fallback (not from suggest_outfit)
assert session["outfit_suggestion"] is not None
assert len(session["outfit_suggestion"]) > 0
# fit_card still generated from the fallback
assert session["fit_card"] is not None
assert len(session["fit_card"]) > 0
```

#### ST-PL-05: State flows correctly — selected_item is passed to all downstream tools
```python
query = {"description": "vintage graphic tee", "size": "M", "max_price": 30.0}
wardrobe = [{"category": "bottoms", "description": "jeans", "colors": ["blue"], "style_tags": ["vintage"]}]

session = run_fitfindr(query, wardrobe)

# The item used for price check, outfit, and fit card is the same item from search
item_id = session["selected_item"]["id"]
# fit_card references the title or platform of selected_item
assert session["selected_item"]["platform"].lower() in session["fit_card"].lower() or \
       session["selected_item"]["title"].lower() in session["fit_card"].lower()
```

---

## Success Metrics

- All 16 unit tests (4 per tool) pass with `pytest`
- All 5 smoke tests pass with `pytest`
- No tool raises an unhandled exception for any defined input, including all failure cases
- Planning loop never silently returns an empty session — every run either returns all four fields or sets `session.error` with a user-readable message

---

## Open Questions

1. Is `search_listings` doing exact size matching or fuzzy (e.g., should `"Medium"` match `"M"`)?
2. For `compare_price` verdict thresholds: what percentage above/below average defines "great deal" vs. "a bit steep"? (e.g., >20% below = great deal?)
3. Is `create_fit_card` backed by an LLM call, or is it a template with variation? This affects how UT-FC-05 (varied output) is enforced.
4. What is the entry point for `run_fitfindr`? Is it a function in `agent.py`, a CLI command, or a notebook cell?
5. Should the mock `listings.json` be committed to the repo, or generated by a fixture in `conftest.py`?
