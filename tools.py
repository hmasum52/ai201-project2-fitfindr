"""
tools.py

The three required FitFindr tools. Each tool is a standalone function that
can be called and tested independently before being wired into the agent loop.

Complete and test each tool before moving to agent.py.

Tools:
    search_listings(description, size, max_price)  → list[dict]
    suggest_outfit(new_item, wardrobe)              → list[dict]
    create_fit_card(outfit, new_item)               → str
"""

import os

from dotenv import load_dotenv
from pydantic import BaseModel
from pydantic_ai import Agent
from pydantic_ai.models.openai import OpenAIChatModel
from pydantic_ai.providers.openai import OpenAIProvider

from utils.data_loader import load_listings

load_dotenv()


# ── Structured output schema ──────────────────────────────────────────────────

class OutfitSuggestion(BaseModel):
    outfit_items: list[str]
    outfit_description: str
    style_notes: str


# ── OpenAI-compatible model ───────────────────────────────────────────────────

TEMPERATURE = float(os.environ.get("TEMPERATURE", "0.0"))


def _get_model() -> OpenAIChatModel:
    """Return a pydantic-ai model configured from API_BASE_URL and API_KEY in .env."""
    return OpenAIChatModel(
        os.environ.get("MODEL_NAME", "gpt-4o-mini"),
        provider=OpenAIProvider(
            base_url=os.environ.get("API_BASE_URL"),
            api_key=os.environ.get("API_KEY"),
        ),
    )


# ── Tool 1: search_listings ───────────────────────────────────────────────────

def search_listings(
    description: str,
    size: str | None = None,
    max_price: float | None = None,
) -> list[dict]:
    """
    Search the mock listings dataset for items matching the description,
    optional size, and optional price ceiling.

    Args:
        description: Keywords describing what the user is looking for
                     (e.g., "vintage graphic tee").
        size:        Size string to filter by, or None to skip size filtering.
                     Matching is case-insensitive (e.g., "M" matches "S/M").
        max_price:   Maximum price (inclusive), or None to skip price filtering.

    Returns:
        A list of matching listing dicts, sorted by relevance (best match first).
        Returns an empty list if nothing matches — does NOT raise an exception.

    Each listing dict has the following fields:
        id, title, description, category, style_tags (list), size,
        condition, price (float), colors (list), brand, platform

    TODO:
        1. Load all listings with load_listings().
        2. Filter by max_price and size (if provided).
        3. Score each remaining listing by keyword overlap with `description`.
        4. Drop any listings with a score of 0 (no relevant matches).
        5. Sort by score, highest first, and return the listing dicts.

    Before writing code, fill in the Tool 1 section of planning.md.
    """
    listings = load_listings()

    if max_price is not None:
        listings = [l for l in listings if l["price"] <= max_price]

    if size is not None:
        listings = [l for l in listings if l["size"].lower() == size.lower()]

    keywords = description.lower().split()
    if not keywords:
        return []

    def _score(listing):
        text = " ".join([
            listing["title"],
            listing["description"],
            " ".join(listing["style_tags"]),
            listing["category"],
        ]).lower()
        return sum(1 for kw in keywords if kw in text)

    scored = [(l, _score(l)) for l in listings]
    scored = [(l, s) for l, s in scored if s > 0]
    scored.sort(key=lambda x: x[1], reverse=True)
    return [l for l, _ in scored]


# ── Tool 2: compare_price ────────────────────────────────────────────────────

def compare_price(item: dict) -> dict:
    """
    Compare a listing's price against similar items in the mock dataset.

    Args:
        item: A dict with at minimum: category (str), condition (str), price (float).

    Returns:
        A dict with:
            verdict     - "great deal", "fair price", or "a bit steep" (None if no data)
            avg_price   - float average of comparables (None if no data)
            price_range - {"min": float, "max": float} (None values if no data)
            comparables - list of dicts with id, title, price, condition
            summary     - human-readable explanation string
    """
    listings = load_listings()
    category = item["category"]
    condition = item["condition"]
    price = item["price"]

    comparables = [
        l for l in listings
        if l["category"] == category and l["condition"] == condition
    ]

    widened = False
    if not comparables:
        comparables = [l for l in listings if l["category"] == category]
        widened = True

    if not comparables:
        return {
            "verdict": None,
            "avg_price": None,
            "price_range": {"min": None, "max": None},
            "comparables": [],
            "summary": (
                f"Insufficient data — no listings found in the {category} category."
            ),
        }

    prices = [l["price"] for l in comparables]
    avg_price = sum(prices) / len(prices)

    if price < avg_price * 0.8:
        verdict = "great deal"
    elif price > avg_price * 1.2:
        verdict = "a bit steep"
    else:
        verdict = "fair price"

    comparable_dicts = [
        {"id": l["id"], "title": l["title"], "price": l["price"], "condition": l["condition"]}
        for l in comparables
    ]

    if widened:
        summary = (
            f"No {condition}-condition comparables found in {category}; "
            f"widened comparison to all {category} listings. "
            f"Average price: ${avg_price:.2f}."
        )
    else:
        summary = (
            f"Compared against {len(comparables)} {condition}-condition "
            f"{category} listing(s). Average price: ${avg_price:.2f}."
        )

    return {
        "verdict": verdict,
        "avg_price": round(avg_price, 2),
        "price_range": {"min": min(prices), "max": max(prices)},
        "comparables": comparable_dicts,
        "summary": summary,
    }


# ── Tool 3: suggest_outfit ────────────────────────────────────────────────────

def suggest_outfit(new_item: dict, wardrobe: list[dict]) -> list[dict]:
    """
    Given a thrifted item and the user's wardrobe, suggest outfit combinations.

    Args:
        new_item: A listing dict (the item the user is considering buying).
        wardrobe: A flat list of wardrobe item dicts, each with at minimum
                  'category' and 'description'; optionally 'colors' and 'style_tags'.
                  Pass an empty list when the user has no saved wardrobe.

    Returns:
        A list of outfit suggestion dicts, each containing:
            outfit_items        - list[str] of item names/descriptions in the outfit
            outfit_description  - str describing the full outfit look
            style_notes         - str with styling commentary
        Returns [] when wardrobe is empty or no compatible items exist.
        Never raises an exception.
    """
    if not wardrobe:
        return []

    new_tags = set(new_item.get("style_tags", []))

    compatible = [
        w for w in wardrobe
        if set(w.get("style_tags", [])) & new_tags
    ]

    if not compatible:
        return []

    prompt = (
        f"New thrifted item: {new_item.get('title')} "
        f"({new_item.get('category')}, {', '.join(new_item.get('style_tags', []))}, "
        f"colors: {', '.join(new_item.get('colors', []))}).\n"
        "Compatible wardrobe pieces:\n"
        + "\n".join(
            f"- {w.get('description') or w.get('name', 'item')} "
            f"({w.get('category')}, {', '.join(w.get('style_tags', []))})"
            for w in compatible
        )
    )
    try:
        agent = Agent(
            model=_get_model(),
            output_type=list[OutfitSuggestion],
            system_prompt=(
                "You are a fashion stylist. Given a thrifted item and compatible wardrobe pieces, "
                "return outfit combination suggestions."
            ),
        )
        result = agent.run_sync(prompt)
        return [s.model_dump() for s in result.output]
    except Exception:
        pass

    suggestions = []
    for w_item in compatible:
        shared = sorted(new_tags & set(w_item.get("style_tags", [])))
        style_label = ", ".join(shared) if shared else new_item.get("category", "versatile")
        w_label = w_item.get("description") or w_item.get("name", "wardrobe item")
        suggestions.append({
            "outfit_items": [new_item["title"], w_label],
            "outfit_description": (
                f"{new_item['title']} paired with {w_label} "
                f"for a {style_label} look."
            ),
            "style_notes": (
                f"Combines {new_item.get('category', 'this piece')} with "
                f"{w_item.get('category', 'wardrobe staple')} "
                f"in a {style_label} aesthetic."
            ),
        })
    return suggestions


# ── Tool 4: create_fit_card ───────────────────────────────────────────────────

def create_fit_card(outfit: str, new_item: dict) -> str | None:
    """
    Generate a short, shareable outfit caption for the thrifted find.

    Args:
        outfit:   The outfit suggestion string from suggest_outfit() (may be empty).
        new_item: The listing dict for the thrifted item.

    Returns:
        A casual 1-2 sentence caption string referencing title, price, and platform.
        Returns a minimal fallback string when outfit is empty or fields are missing.
        Returns None only when new_item has no usable fields at all.
        Never raises an exception.
    """
    title = new_item.get("title")
    price = new_item.get("price")
    platform = new_item.get("platform")

    if not any([title, price is not None, platform]):
        return None

    price_str = f"${price:.0f}" if price is not None else None

    if not outfit or not outfit.strip():
        parts = [p for p in [
            title,
            f"off {platform}" if platform else None,
            f"for {price_str}" if price_str else None,
        ] if p]
        desc = " ".join(parts) if parts else "this find"
        return f"just thrifted {desc} — outfit details coming soon"

    item_ref = " ".join(p for p in [
        title,
        f"off {platform}" if platform else None,
        f"for {price_str}" if price_str else None,
    ] if p)
    prompt = f"Item: {title} from {platform} for {price_str}. Outfit: {outfit}"
    try:
        agent = Agent(
            model=_get_model(),
            system_prompt=(
                "You are a social media copywriter for a thrift fashion account. "
                "Write a casual, enthusiastic 1-2 sentence caption for a thrifted find. "
                "Always mention the item name, platform, and price. Return only the caption text."
            ),
        )
        result = agent.run_sync(prompt)
        return result.output.strip()
    except Exception:
        return f"just thrifted {item_ref} — wearing it with {outfit}."
