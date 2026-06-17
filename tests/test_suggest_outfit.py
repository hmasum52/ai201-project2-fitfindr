from tools import search_listings, suggest_outfit
from utils.data_loader import get_empty_wardrobe


NEW_ITEM_BAND_TEE = {
    "id": "lst_001", "title": "Faded Band Tee", "category": "tops",
    "style_tags": ["vintage", "grunge"], "colors": ["black"], "size": "M",
    "condition": "good", "price": 22.0, "brand": None, "platform": "depop",
    "description": "A faded vintage band tee with a distressed graphic.",
}

NEW_ITEM_BLAZER = {
    "id": "lst_002", "title": "Sequin Blazer", "category": "outerwear",
    "style_tags": ["formal", "glam"], "colors": ["gold"], "size": "S",
    "condition": "excellent", "price": 45.0, "brand": None, "platform": "poshmark",
    "description": "A gold sequin blazer with structured shoulders.",
}


def test_so_01_happy_path():
    wardrobe = [
        {"category": "bottoms", "description": "wide-leg jeans", "colors": ["blue"], "style_tags": ["grunge"]},
        {"category": "shoes", "description": "chunky platform sneakers", "colors": ["white"], "style_tags": ["streetwear"]},
    ]
    suggestions = suggest_outfit(NEW_ITEM_BAND_TEE, wardrobe)

    assert isinstance(suggestions, list)
    assert len(suggestions) > 0
    assert all("outfit_items" in s and "outfit_description" in s and "style_notes" in s for s in suggestions)
    assert all(isinstance(s["outfit_description"], str) and len(s["outfit_description"]) > 0 for s in suggestions)


def test_so_02_empty_wardrobe():
    suggestions = suggest_outfit(NEW_ITEM_BAND_TEE, wardrobe=[])

    assert suggestions == []


def test_so_03_no_compatible_items():
    wardrobe = [
        {"category": "bottoms", "description": "ripped cargo pants", "colors": ["olive"], "style_tags": ["streetwear"]},
    ]
    suggestions = suggest_outfit(NEW_ITEM_BLAZER, wardrobe)

    assert suggestions == []


def test_so_04_real_search_result_with_empty_wardrobe():
    results = search_listings("vintage graphic tee", size=None, max_price=50)
    assert results, "search_listings returned no results — check listings.json"

    suggestions = suggest_outfit(results[0], get_empty_wardrobe())

    assert suggestions == []
