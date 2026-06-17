from unittest.mock import patch
import tools
from agent import run_agent


def test_pl_01_happy_path():
    query = "vintage graphic tee size M under $30"
    wardrobe = [
        {"category": "bottoms", "description": "wide-leg jeans", "colors": ["blue"], "style_tags": ["grunge"]},
        {"category": "shoes", "description": "chunky sneakers", "colors": ["white"], "style_tags": ["streetwear"]},
    ]
    session = run_agent(query, wardrobe)

    assert session["selected_item"] is not None
    assert session["selected_item"]["price"] <= 30.0
    assert session["price_verdict"] is not None
    assert session["price_verdict"]["verdict"] in ["great deal", "fair price", "a bit steep"]
    assert session["outfit_suggestion"] is not None and len(session["outfit_suggestion"]) > 0
    assert session["fit_card"] is not None and len(session["fit_card"]) > 0
    assert session.get("error") is None


def test_pl_02_search_fails_chain_halts():
    query = "xyzzy unicorn jacket size XXXS under $0.01"
    session = run_agent(query, wardrobe=[])

    assert session.get("selected_item") is None
    assert session.get("error") is not None
    assert (
        "max_price" in session["error"].lower()
        or "size" in session["error"].lower()
        or "description" in session["error"].lower()
    )
    assert session.get("price_verdict") is None
    assert session.get("outfit_suggestion") is None
    assert session.get("fit_card") is None


def test_pl_03_price_inconclusive_chain_continues():
    query = "rare vintage item size M under $200"
    wardrobe = [{"category": "bottoms", "description": "jeans", "colors": ["blue"], "style_tags": []}]
    session = run_agent(query, wardrobe)

    assert session.get("outfit_suggestion") is not None
    assert session.get("fit_card") is not None


def test_pl_04_empty_wardrobe_fallback_still_generates_fit_card():
    query = "vintage graphic tee size M under $30"
    session = run_agent(query, wardrobe=[])

    assert session["outfit_suggestion"] is not None
    assert len(session["outfit_suggestion"]) > 0
    assert session["fit_card"] is not None
    assert len(session["fit_card"]) > 0


def test_pl_05_fit_card_references_selected_item():
    query = "vintage graphic tee size M under $30"
    wardrobe = [{"category": "bottoms", "description": "jeans", "colors": ["blue"], "style_tags": ["vintage"]}]
    session = run_agent(query, wardrobe)

    assert (
        session["selected_item"]["platform"].lower() in session["fit_card"].lower()
        or session["selected_item"]["title"].lower() in session["fit_card"].lower()
    )


def test_pl_06_state_flows_through_planning_md_walkthrough():
    """
    Exact example from planning.md. Verifies that the same dict placed in
    session["selected_item"] is the object received by suggest_outfit, and that
    the string placed in session["outfit_suggestion"] is the string received by
    create_fit_card. If the agent is re-querying or using hardcoded values between
    steps, these identity / equality assertions will fail.
    """
    query = "I'm looking for a vintage graphic tee under $30, size M"
    wardrobe = [
        {"category": "bottoms", "description": "baggy jeans", "colors": ["blue"], "style_tags": ["vintage", "grunge"]},
        {"category": "shoes", "description": "chunky sneakers", "colors": ["white"], "style_tags": ["streetwear"]},
    ]

    with patch("agent.suggest_outfit", wraps=tools.suggest_outfit) as mock_suggest, \
         patch("agent.create_fit_card", wraps=tools.create_fit_card) as mock_fit_card:
        session = run_agent(query, wardrobe)

    suggest_new_item = mock_suggest.call_args[0][0]   # first positional arg
    fit_card_outfit  = mock_fit_card.call_args[0][0]  # first positional arg

    print(f"\nsession['selected_item']:       {session['selected_item']}")
    print(f"suggest_outfit received item:   {suggest_new_item}")
    print(f"\nsession['outfit_suggestion']:   {session['outfit_suggestion']}")
    print(f"create_fit_card received outfit:{fit_card_outfit}")

    assert session["selected_item"] is suggest_new_item, (
        "selected_item was NOT the same object passed to suggest_outfit — state is leaking"
    )
    assert session["outfit_suggestion"] == fit_card_outfit, (
        "outfit_suggestion was NOT the string passed to create_fit_card — state is leaking"
    )
