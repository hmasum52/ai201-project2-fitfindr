from agent import run_fitfindr


def test_pl_01_happy_path():
    query = {"description": "vintage graphic tee", "size": "M", "max_price": 30.0}
    wardrobe = [
        {"category": "bottoms", "description": "wide-leg jeans", "colors": ["blue"], "style_tags": ["grunge"]},
        {"category": "shoes", "description": "chunky sneakers", "colors": ["white"], "style_tags": ["streetwear"]},
    ]
    session = run_fitfindr(query, wardrobe)

    assert session["selected_item"] is not None
    assert session["selected_item"]["price"] <= 30.0
    assert session["price_verdict"] is not None
    assert session["price_verdict"]["verdict"] in ["great deal", "fair price", "a bit steep"]
    assert session["outfit_suggestion"] is not None and len(session["outfit_suggestion"]) > 0
    assert session["fit_card"] is not None and len(session["fit_card"]) > 0
    assert session.get("error") is None


def test_pl_02_search_fails_chain_halts():
    query = {"description": "xyzzy unicorn jacket", "size": "XXXS", "max_price": 0.01}
    session = run_fitfindr(query, wardrobe=[])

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
    query = {"description": "rare vintage item", "size": "M", "max_price": 200.0}
    wardrobe = [{"category": "bottoms", "description": "jeans", "colors": ["blue"], "style_tags": []}]
    session = run_fitfindr(query, wardrobe)

    assert session.get("outfit_suggestion") is not None
    assert session.get("fit_card") is not None


def test_pl_04_empty_wardrobe_fallback_still_generates_fit_card():
    query = {"description": "vintage graphic tee", "size": "M", "max_price": 30.0}
    session = run_fitfindr(query, wardrobe=[])

    assert session["outfit_suggestion"] is not None
    assert len(session["outfit_suggestion"]) > 0
    assert session["fit_card"] is not None
    assert len(session["fit_card"]) > 0


def test_pl_05_fit_card_references_selected_item():
    query = {"description": "vintage graphic tee", "size": "M", "max_price": 30.0}
    wardrobe = [{"category": "bottoms", "description": "jeans", "colors": ["blue"], "style_tags": ["vintage"]}]
    session = run_fitfindr(query, wardrobe)

    assert (
        session["selected_item"]["platform"].lower() in session["fit_card"].lower()
        or session["selected_item"]["title"].lower() in session["fit_card"].lower()
    )
