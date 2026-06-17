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

from tools import search_listings, compare_price, suggest_outfit, create_fit_card


# ── session state ─────────────────────────────────────────────────────────────

def _new_session(query: str, wardrobe: dict) -> dict:
    """
    Initialize and return a fresh session dict for one user interaction.

    The session dict is the single source of truth for everything that happens
    during a run — it stores the original query, parsed parameters, tool results,
    and any error that caused early termination.

    You may add fields to this dict as needed for your implementation.
    """
    return {
        "query": query,              # original user query
        "parsed": {},                # extracted description / size / max_price
        "search_results": [],        # list of matching listing dicts
        "selected_item": None,       # top result, passed into suggest_outfit
        "wardrobe": wardrobe,        # user's wardrobe dict
        "outfit_suggestion": None,   # string returned by suggest_outfit
        "fit_card": None,            # string returned by create_fit_card
        "error": None,               # set if the interaction ended early
    }


# ── planning loop ─────────────────────────────────────────────────────────────

def run_agent(query: str, wardrobe: dict) -> dict:
    """
    Main agent entry point. Runs the FitFindr planning loop for a single
    user interaction and returns the completed session dict.

    Args:
        query:    Natural language user request
                  (e.g., "vintage graphic tee under $30, size M")
        wardrobe: User's wardrobe dict — use get_example_wardrobe() or
                  get_empty_wardrobe() from utils/data_loader.py

    Returns:
        The session dict after the interaction completes. Check session["error"]
        first — if it is not None, the interaction ended early and the other
        output fields (outfit_suggestion, fit_card) will be None.

    TODO — implement this function using the planning loop you designed in planning.md:

        Step 1: Initialize the session with _new_session().

        Step 2: Parse the user's query to extract a description, size, and
                max_price. You can use regex, string splitting, or ask the LLM
                to parse it — document your choice in planning.md.
                Store the result in session["parsed"].

        Step 3: Call search_listings() with the parsed parameters.
                Store results in session["search_results"].
                If no results: set session["error"] to a helpful message and
                return the session early. Do NOT proceed to suggest_outfit
                with empty input.

        Step 4: Select the item to use (e.g., the top result).
                Store it in session["selected_item"].

        Step 5: Call suggest_outfit() with the selected item and wardrobe.
                Store the result in session["outfit_suggestion"].

        Step 6: Call create_fit_card() with the outfit suggestion and selected item.
                Store the result in session["fit_card"].

        Step 7: Return the session.

    Before writing code, complete the Planning Loop and State Management sections
    of planning.md — your implementation should match what you described there.
    """
    # TODO: implement the planning loop
    session = _new_session(query, wardrobe)
    session["error"] = "Planning loop not yet implemented."
    return session


# ── planning loop (structured query) ─────────────────────────────────────────

def run_fitfindr(query: dict, wardrobe: list[dict]) -> dict:
    """
    Orchestrate the four FitFindr tools for a single user interaction.

    Args:
        query:   Dict with keys: description (str), size (str|None), max_price (float|None)
        wardrobe: List of wardrobe item dicts (may be empty)

    Returns:
        Session dict with: selected_item, price_verdict, outfit_suggestion, fit_card, error
    """
    session = {
        "selected_item": None,
        "price_verdict": None,
        "outfit_suggestion": None,
        "fit_card": None,
        "error": None,
    }

    description = query.get("description", "")
    size = query.get("size")
    max_price = query.get("max_price")

    # Step 1: Search — halt chain on empty results (US-006)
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

    # Step 2: Select top result
    session["selected_item"] = results[0]
    item = results[0]

    # Step 3: Compare price (non-blocking)
    session["price_verdict"] = compare_price(item)

    # Step 4: Suggest outfit; fall back to generic string if empty (US-007)
    suggestions = suggest_outfit(item, wardrobe)
    if suggestions:
        outfit_str = suggestions[0]["outfit_description"]
    else:
        tags = ", ".join(item.get("style_tags", [])) or "versatile"
        category = item.get("category", "piece")
        outfit_str = f"This {tags} {category} pairs well with classic basics or statement pieces."
    session["outfit_suggestion"] = outfit_str

    # Step 5: Create fit card
    session["fit_card"] = create_fit_card(outfit_str, item)

    return session


# ── CLI test ──────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    from utils.data_loader import get_example_wardrobe, get_empty_wardrobe

    print("=== Happy path: graphic tee ===\n")
    session = run_agent(
        query="looking for a vintage graphic tee under $30",
        wardrobe=get_example_wardrobe(),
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
        wardrobe=get_example_wardrobe(),
    )
    print(f"Error message: {session2['error']}")
