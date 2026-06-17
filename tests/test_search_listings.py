from tools import search_listings

EXPECTED_KEYS = {
    "id", "title", "description", "category",
    "style_tags", "size", "condition", "price",
    "colors", "brand", "platform",
}


def test_sl_01_happy_path():
    results = search_listings("vintage graphic tee", "M", 30.0)
    assert isinstance(results, list)
    assert len(results) > 0
    assert all(r["price"] <= 30.0 for r in results)
    assert all(r["size"] == "M" for r in results)
    assert all(k in results[0] for k in EXPECTED_KEYS)


def test_sl_02_no_results():
    results = search_listings("xyzzy unicorn jacket", "XXXS", 0.01)
    assert results == []


def test_sl_03_price_ceiling():
    results = search_listings("jeans", "M", 15.0)
    assert all(r["price"] <= 15.0 for r in results)


def test_sl_04_size_filter():
    results = search_listings("top", "L", 100.0)
    assert all(r["size"] == "L" for r in results)
