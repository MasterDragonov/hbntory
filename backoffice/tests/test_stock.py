import pytest
from stock import add_stock, remove_stock, get_quantity


def test_add_stock(app, fake_product_api):
    assert add_stock(1, "HB-LAP-1001", 5) == 5
    assert get_quantity(1, "HB-LAP-1001") == 5


def test_cannot_remove_more_than_available(app, fake_product_api):
    add_stock(1, "HB-LAP-1001", 2)
    with pytest.raises(ValueError):
        remove_stock(1, "HB-LAP-1001", 3)
    assert get_quantity(1, "HB-LAP-1001") == 2    # unchanged


def test_quantity_must_be_positive(app, fake_product_api):
    with pytest.raises(ValueError):
        add_stock(1, "HB-LAP-1001", 0)