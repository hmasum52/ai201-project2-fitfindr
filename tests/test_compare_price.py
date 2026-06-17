from tools import compare_price


def test_cp_01_happy_path():
    item = {"category": "tops", "condition": "good", "price": 22.0}
    result = compare_price(item)

    assert result["verdict"] in ["great deal", "fair price", "a bit steep"]
    assert isinstance(result["avg_price"], float)
    assert "min" in result["price_range"] and "max" in result["price_range"]
    assert isinstance(result["comparables"], list) and len(result["comparables"]) > 0
    assert isinstance(result["summary"], str) and len(result["summary"]) > 0


def test_cp_02_great_deal():
    item = {"category": "tops", "condition": "good", "price": 5.0}
    result = compare_price(item)

    assert result["verdict"] == "great deal"


def test_cp_03_widen_or_found():
    item = {"category": "shoes", "condition": "fair", "price": 40.0}
    result = compare_price(item)

    assert result["verdict"] is not None or "not enough" in result["summary"].lower()
    assert "condition" in result["summary"].lower() or "category" in result["summary"].lower()


def test_cp_04_no_comparables_returns_none_verdict():
    item = {"category": "accessories", "condition": "excellent", "price": 999.0}
    result = compare_price(item)

    if len(result["comparables"]) == 0:
        assert result["verdict"] is None
        assert "not enough" in result["summary"].lower() or "insufficient" in result["summary"].lower()
