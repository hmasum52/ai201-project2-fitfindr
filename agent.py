"""
agent.py

The FitFindr planning loop. Orchestrates the three tools in response to a
natural language user query, passing state between them via a session dict.

Complete tools.py and test each tool in isolation before implementing this file.

Usage (once implemented):
    from agent import run_agent
    from utils.data_loader import get_example_wardrobe

    result = run_agent(
        query="vintage graphic tee under $30, size M",
        wardrobe=get_example_wardrobe(),
    )
    print(result["fit_card"])
    print(result["error"])   # None on success
"""

import re

from tools import search_listings, compare_price, suggest_outfit, create_fit_card


# ── session state ─────────────────────────────────────────────────────────────

def _new_session(query: str, wardrobe: list[dict]) -> dict:
    return {
        "query": query,
        "parsed": {},
        "search_results": [],
        "selected_item": None,
        "wardrobe": wardrobe,
        "price_verdict": None,
        "outfit_suggestion": None,
        "fit_card": None,
        "error": None,
    }


def _parse_query(query: str) -> dict:
    text = query

    # Extract max_price: "under $30", "under 30"
    m_price = re.search(r'under\s+\$?([\d.]+)', text, re.IGNORECASE)
    max_price = float(m_price.group(1)) if m_price else None

    # Extract size: prefer "size M" form, fall back to bare token
    m_size = re.search(
        r'\bsize\s+(XXXL|XXL|XL|XXXS|XXS|XS|S|M|L)\b',
        text, re.IGNORECASE,
    )
    if not m_size:
        m_size = re.search(
            r'\b(XXXL|XXL|XL|XXXS|XXS|XS|S|M|L)\b',
            text, re.IGNORECASE,
        )
    size = m_size.group(1).upper() if m_size else None

    # Description: remove price/size spans, strip common filler
    desc = text
    if m_price:
        desc = desc[:m_price.start()] + ' ' + desc[m_price.end():]
    m2 = re.search(
        r'\bsize\s+(?:XXXL|XXL|XL|XXXS|XXS|XS|S|M|L)\b'
        r'|\b(?:XXXL|XXL|XL|XXXS|XXS|XS|S|M|L)\b',
        desc, re.IGNORECASE,
    )
    if m2:
        desc = desc[:m2.start()] + ' ' + desc[m2.end():]
    desc = re.sub(
        r"\bI(?:'m| am)\s+looking\s+for\b|\blooking\s+for\b|\bI\s+want\b|\bfind\s+me\b",
        '', desc, flags=re.IGNORECASE,
    )
    desc = re.sub(r'[,.\s]+', ' ', desc).strip()

    return {"description": desc, "size": size, "max_price": max_price}


# ── planning loop ─────────────────────────────────────────────────────────────

def run_agent(query: str, wardrobe: list[dict]) -> dict:
    """
    Main agent entry point. Parses a natural language query and runs the
    FitFindr planning loop: search → price → outfit → fit card.

    Args:
        query:    Natural language request (e.g., "vintage graphic tee size M under $30")
        wardrobe: List of wardrobe item dicts (may be empty)

    Returns:
        Session dict with: selected_item, price_verdict, outfit_suggestion,
        fit_card, error. Check session["error"] first — if set, the chain
        halted early and the other output fields will be None.
    """
    session = _new_session(query, wardrobe)

    parsed = _parse_query(query)
    session["parsed"] = parsed
    description = parsed["description"]
    size = parsed["size"]
    max_price = parsed["max_price"]

    results = search_listings(description, size, max_price)
    if not results:
        hints = []
        if description:
            hints.append(f'broaden description (was: "{description}")')
        if size:
            hints.append(f'loosen size filter (was: "{size}")')
        if max_price is not None:
            hints.append(f'increase max_price (was: ${max_price})')
        session["error"] = (
            "No listings found. Try: " + "; ".join(hints) + "."
            if hints else "No listings found."
        )
        return session

    session["selected_item"] = results[0]
    session["search_results"] = results
    item = results[0]

    session["price_verdict"] = compare_price(item)

    suggestions = suggest_outfit(item, wardrobe)
    if suggestions:
        outfit_str = suggestions[0]["outfit_description"]
    else:
        tags = ", ".join(item.get("style_tags", [])) or "versatile"
        category = item.get("category", "piece")
        outfit_str = f"This {tags} {category} pairs well with classic basics or statement pieces."
    session["outfit_suggestion"] = outfit_str

    session["fit_card"] = create_fit_card(outfit_str, item)

    return session


# ── CLI test ──────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    from utils.data_loader import get_example_wardrobe, get_empty_wardrobe

    print("=== Happy path: graphic tee ===\n")
    session = run_agent(
        query="looking for a vintage graphic tee under $30",
        wardrobe=get_example_wardrobe()["items"],
    )
    if session["error"]:
        print(f"Error: {session['error']}")
    else:
        print(f"Found: {session['selected_item']['title']}")
        print(f"\nOutfit: {session['outfit_suggestion']}")
        print(f"\nFit card: {session['fit_card']}")

    print("\n\n=== No-results path ===\n")
    session2 = run_agent(
        query="designer ballgown size XXS under $5",
        wardrobe=get_example_wardrobe()["items"],
    )
    print(f"Error message: {session2['error']}")
