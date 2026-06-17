# FitFindr — planning.md

Thrifting is not just a way to shop — it's a whole process. We are searching across multiple platforms, trying to picture how something fits with what we already own, figuring out if the price is actually good, and ultimately deciding whether it's worth it. That process involves a lot of searching, comparing, and reasoning that could be significantly more useful with the right tools.

FitFindr: a multi-tool AI agent that helps users find secondhand pieces and figure out how to wear them. The agent orchestrates a set of tools in response to a natural language request — searching listings, evaluating fit against an existing wardrobe, and generating a shareable outfit description — while handling the messy reality of what happens when a tool fails or returns nothing useful.

## Tools

### Tool 1: search_listings

**What it does:**
Searches the mock listings dataset and returns matching items. Must handle the case where no matches are found.

**Input parameters:**
- `description` (str): describes the item the user is looking for (e.g., "vintage graphic tee")
- `size` (str): the size of the item the user is looking for
- `max_price` (float): the maximum price the user is willing to pay

**What it returns:**
Returns a list of matching listings, each containing:
- `id` (str): unique listing identifier (e.g., `"lst_001"`)
- `title` (str): short name of the item
- `description` (str): seller's full description of the item
- `category` (str): one of `tops`, `bottoms`, `outerwear`, `shoes`, `accessories`
- `style_tags` (list[str]): aesthetic labels (e.g., `["vintage", "grunge", "streetwear"]`)
- `size` (str): size as listed by the seller (e.g., `"M"`, `"W30 L30"`, `"US 8"`)
- `condition` (str): one of `excellent`, `good`, `fair`
- `price` (float): listed price in USD
- `colors` (list[str]): color(s) of the item (e.g., `["black", "charcoal"]`)
- `brand` (str or null): brand name if known, otherwise `null`
- `platform` (str): where the item is listed — one of `depop`, `poshmark`, `thredUp`

**What happens if it fails or returns nothing:**
If no listings match the query, the tool returns an empty list. The agent should inform the user that no results were found for their criteria and suggest they try broadening the search — for example, by increasing `max_price`, relaxing the `size`, or using a more general `description`.

---

### Tool 2: suggest_outfit

**What it does:**
Given a specific item and the user's current wardrobe, generates outfit combinations using an LLM (`pydantic_ai.Agent` with `result_type=list[OutfitSuggestion]` for validated structured output). Compatible wardrobe pieces (those sharing at least one `style_tag` with the new item) are identified first; the LLM is only called when compatible items exist. If the LLM call fails, a rule-based fallback generates suggestions from tag overlap. Must handle an empty or minimal wardrobe.

**Input parameters:**
- `new_item` (dict): a single listing object as returned by `search_listings` — contains `id`, `title`, `category`, `style_tags`, `colors`, `size`, `condition`, `price`, `brand`, `platform`
- `wardrobe` (list[dict]): the user's existing wardrobe items, each with at minimum `category` (str) and `description` (str); may also include `colors` and `style_tags`

**What it returns:**
Returns a list of outfit suggestions, each containing:
- `outfit_items` (list[str]): descriptions of the wardrobe pieces paired with the new item
- `outfit_description` (str): a natural-language sentence describing the full look
- `style_notes` (str): brief reasoning for why the combination works (e.g., shared aesthetic, color harmony, silhouette balance)

**What happens if it fails or returns nothing:**
If `wardrobe` is empty or none of its items are compatible with the new item, the tool returns an empty list. The agent should acknowledge the limitation and fall back to generic styling suggestions based on the new item's `style_tags` and `category` — e.g., "This grunge-tagged top pairs well with wide-leg jeans or cargo pants."

---

### Tool 3: create_fit_card

**What it does:**
Generates a short, shareable caption for a complete outfit using an LLM (`pydantic_ai.Agent` with plain string output). The LLM is given the item title, price, platform, and outfit description, and asked to produce a casual 1–2 sentence social-media-style caption. If the LLM call fails, a string-interpolation fallback is used. Must produce something different each time for different inputs.

**Input parameters:**
- `outfit` (str): the `outfit_description` from `suggest_outfit` — a natural-language description of the full look (e.g., `"faded band tee with wide-leg jeans and chunky sneakers"`)
- `new_item` (dict): the listing object from `search_listings` — used to pull `title`, `price`, and `platform` for the caption

**What it returns:**
Returns a single string: a short, caption-style fit card (1–2 sentences) written in a casual first-person voice. It references the thrifted item, its price, the platform it came from, and the outfit it completes. Example: `"thrifted this faded band tee off depop for $22 and honestly it was made for my wide-legs 🖤 full look in my stories"`

**What happens if it fails or returns nothing:**
If `outfit` is an empty string or `new_item` is missing required fields (`title`, `price`, `platform`), the tool should return a fallback caption using only the fields that are available — and if nothing is usable, return `None`. The agent should then skip the fit card step and tell the user the card couldn't be generated.

---

### Tool 4: compare_price

**What it does:**
Given a listing, compares its price against other items in the same `category` and `condition` from the dataset and returns a verdict on whether the price is a deal, fair, or steep.

**Input parameters:**
- `item` (dict): the listing to evaluate — must contain `category` (str), `condition` (str), and `price` (float), all of which are present in every `listings.json` entry

**What it returns:**
Returns a dict containing:
- `verdict` (str): one of `"great deal"`, `"fair price"`, or `"a bit steep"` — based on where `item.price` falls relative to the comparable set
- `avg_price` (float): average price of comparable listings (same `category` + same `condition`)
- `price_range` (dict): `{"min": float, "max": float}` across those comparables
- `comparables` (list[dict]): the listings used for comparison, each with `id`, `title`, `price`, and `condition`
- `summary` (str): a one-sentence plain-language explanation, e.g. `"At $22, this is below the $28.50 average for good-condition tops — solid deal."`

**What happens if it fails or returns nothing:**
If no other listings share the same `category` and `condition`, widen the filter to `category` only and note this in `summary`. If the category itself has no other listings, tell the user there aren't enough comparable items to make a call and return the item's price with no verdict rather than guessing.


---

## Planning Loop

**How does your agent decide which tool to call next?**

The planning loop runs one step at a time, checking the session state after each tool call to decide whether to continue, branch, or return early.

**Step 1 — Run search_listings**
Call `search_listings(description, size, max_price)` using the values parsed from the user's query.
- If `results` is an empty list: set `session.error = "No listings matched your search. Try a higher max_price, a looser size, or a broader description."` and return early. Do not proceed.
- If `results` is non-empty: set `session.selected_item = results[0]` and continue to Step 2.

**Step 2 — Run compare_price**
Call `compare_price(item=session.selected_item)`.
- If comparables are found: set `session.price_verdict = {verdict, avg_price, price_range, summary}`.
- If no comparables are found (tool signals insufficient data): set `session.price_verdict = None` and store a note that the price check was inconclusive. Either way, continue to Step 3 — this step is never a blocker.

**Step 3 — Run suggest_outfit**
Call `suggest_outfit(new_item=session.selected_item, wardrobe=session.wardrobe)`.
- If `suggestions` is non-empty: set `session.outfit_suggestion = suggestions[0].outfit_description` and continue to Step 4.
- If `suggestions` is empty (wardrobe was empty or no compatible items): generate a generic fallback string from `session.selected_item.style_tags` and `session.selected_item.category` (e.g., `"This vintage grunge top pairs well with wide-leg jeans or cargo pants"`). Set `session.outfit_suggestion = <fallback>` and continue to Step 4. Do not return early.

**Step 4 — Run create_fit_card**
Call `create_fit_card(outfit=session.outfit_suggestion, new_item=session.selected_item)`.
- If the result is a non-empty string: set `session.fit_card = result`.
- If required fields were missing and a minimal fallback caption was generated instead: set `session.fit_card = <fallback caption>` and note to the user that the full outfit details weren't available.
- Either way, continue to the return step.

**Return**
Return the full session: `{selected_item, price_verdict, outfit_suggestion, fit_card}`. Surface each piece to the user in order — price verdict first, then outfit suggestion, then fit card.

---

## State Management

**How does information from one tool get passed to the next?**
Information returned by one tool must be available to subsequent tools in the same session. For example, the item found by `search_listings` should flow into suggest_outfit without the user having to re-enter it. 

---

## Error Handling

For each tool, describe the specific failure mode you're handling and what the agent does in response.

| Tool | Failure mode | Agent response |
|------|-------------|----------------|
| search_listings | No results match the query | Tell the user no listings matched and explain which filters were too restrictive. Ask them to try again with a higher `max_price`, a looser `size`, or a broader `description`. Do not proceed to Tool 2 until a non-empty result is returned. |
| suggest_outfit | Wardrobe is empty | Tell the user no wardrobe was provided. Fall back to generic styling suggestions based on the new item's `style_tags` and `category` (e.g., "This grunge-tagged top pairs well with wide-leg jeans or cargo pants"). Pass that fallback string to Tool 3 so the chain continues. |
| create_fit_card | Outfit input is missing or incomplete | Tell the user the full outfit details weren't available. Generate a minimal fallback caption from whatever is present — at minimum the item's `title` and `platform` (e.g., `"just thrifted this Vintage Band Tee off depop — outfit details coming soon"`). Never return silently with nothing. |

---

### Example interaction

User: "I'm looking for a vintage graphic tee under $30, size M. I mostly wear baggy jeans and chunky sneakers."

Step 1 — Search: search_listings("vintage graphic tee", size="M", max_price=30.0) returns 3 matching listings sorted by relevance. FitFindr picks the top result: "Faded Band Tee — $22, Depop, Good condition."

Step 2 — Price check: compare_price(item=<band tee>) finds 6 other good-condition tops in the dataset averaging $23.50. Returns verdict: `"fair price"`, summary: `"At $22, this is just under the $23.50 average for good-condition tops — reasonable ask."` FitFindr surfaces this to the user before committing to the outfit flow.

Step 3 — Suggest outfit: suggest_outfit(new_item=<band tee>, wardrobe=<user's wardrobe>) returns: "Pair this with your wide-leg jeans and platform Docs for a classic 90s grunge look. Roll the sleeves once and tuck the front corner slightly for shape."

Step 4 — Fit card: create_fit_card(outfit=<suggestion>, new_item=<band tee>) returns: "thrifted this faded band tee off depop for $22 and honestly it was made for my wide-legs 🖤 full look in my stories"

Error path (search fails): If search_listings returns nothing, FitFindr tells the user which filters were too tight and asks them to retry. Does not call any subsequent tools.

Error path (price check inconclusive): If compare_price finds no comparables in the same category, it tells the user there isn't enough data to judge and shows the raw price. The agent continues to Step 3 regardless — price check is informational, not a gate.

Error path (wardrobe empty): If suggest_outfit receives an empty wardrobe, it returns generic styling tips based on the item's style_tags and passes that string to Step 4 so the fit card still generates.

## Architecture

```
User query
    │
    ▼
Planning Loop ───────────────────────────────────────────────┐
    │                                                        │
    ├─► search_listings(description, size, max_price)        │
    │       │ results=[]                                     │
    │       ├──► [ERROR] "No listings found,                 │
    │       │            try broader filters" ───────────────┤
    │       │                                                │
    │       │ results=[item, ...]                            │
    │       ▼                                                │
    │   Session: selected_item = results[0]                  │
    │       │                                                │
    ├─► compare_price(selected_item)                         │
    │       │ no comparables in category                     │
    │       ├──► [WARN] "Not enough data to judge price"     │
    │       │       │   (non-blocking — chain continues)     │
    │       │                                                │
    │       │ comparables found                              │
    │       ▼                                                │
    │   Session: price_verdict = {verdict, avg_price,        │
    │                             price_range, summary}      │
    │       │                                                │
    ├─► suggest_outfit(selected_item, wardrobe)              │
    │       │ wardrobe=[]                                    │
    │       ├──► [WARN] "No wardrobe provided"               │
    │       │       │   fallback: generic tips from          │
    │       │       │   style_tags + category                │
    │       │       ▼                                        │
    │       │   outfit_suggestion = <generic fallback>       │
    │       │                                                │
    │       │ wardrobe has items                             │
    │       ▼                                                │
    │   Session: outfit_suggestion = outfit_description      │
    │       │                                                │
    └─► create_fit_card(outfit_suggestion, selected_item)    │
            │ outfit="" or missing fields                    │
            ├──► [WARN] "Full details unavailable"           │
            │       │   minimal caption from title+platform  │
            │       ▼                                        │
            │   fit_card = "just thrifted this               │
            │               <title> off <platform>..."       │
            │                                                │
            │ full data available                            │
            ▼                                               │
        Session: fit_card = "<caption>"                     │
            │                                               └─ error paths return here
            ▼
        Return session
        {selected_item, price_verdict, outfit_suggestion, fit_card}
```