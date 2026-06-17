from tools import create_fit_card


ITEM_BAND_TEE = {
    "id": "lst_001", "title": "Faded Band Tee", "category": "tops",
    "style_tags": ["vintage", "grunge"], "colors": ["black"], "size": "M",
    "condition": "good", "price": 22.0, "brand": None, "platform": "depop",
    "description": "A faded vintage band tee with a distressed graphic.",
}

ITEM_BLAZER = {
    "id": "lst_002", "title": "Sequin Blazer", "category": "outerwear",
    "style_tags": ["formal", "glam"], "colors": ["gold"], "size": "S",
    "condition": "excellent", "price": 45.0, "brand": None, "platform": "poshmark",
    "description": "A gold sequin blazer with structured shoulders.",
}


def test_fc_01_happy_path():
    outfit = "faded band tee with wide-leg jeans and chunky sneakers"
    result = create_fit_card(outfit, ITEM_BAND_TEE)

    assert isinstance(result, str)
    assert len(result) > 0
    assert "depop" in result.lower()
    assert "22" in result or "$22" in result
    assert "band tee" in result.lower() or "faded" in result.lower()


def test_fc_02_empty_outfit_returns_fallback():
    new_item = {
        "id": "lst_010", "title": "Vintage Blazer", "category": "outerwear",
        "style_tags": [], "colors": ["beige"], "size": "M", "condition": "good",
        "price": 35.0, "brand": None, "platform": "poshmark",
    }
    result = create_fit_card(outfit="", new_item=new_item)

    assert result is not None
    assert isinstance(result, str)
    assert "vintage blazer" in result.lower() or "poshmark" in result.lower()


def test_fc_03_empty_item_returns_none():
    result = create_fit_card(outfit="", new_item={})

    assert result is None


def test_fc_04_partial_fields_returns_fallback_not_none():
    new_item = {"title": "Denim Jacket", "platform": "depop"}  # missing price

    result = create_fit_card(outfit="", new_item=new_item)

    assert result is not None
    assert "denim jacket" in result.lower() or "depop" in result.lower()


def test_fc_05_different_inputs_produce_different_outputs():
    outfit_a = "band tee with wide-leg jeans"
    outfit_b = "sequin blazer with slip skirt and strappy heels"

    result_a = create_fit_card(outfit_a, ITEM_BAND_TEE)
    result_b = create_fit_card(outfit_b, ITEM_BLAZER)

    assert result_a != result_b
