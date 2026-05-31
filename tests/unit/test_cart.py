import pytest

from mentorship_lab.cart import (
    calculate_line_subtotal,
    calculate_order_total,
)


def test_calculate_line_subtotal():
    result = calculate_line_subtotal(1200, 2)

    assert result == 2400



def test_negative_quantity():
    with pytest.raises(ValueError):
        calculate_line_subtotal(1200, -2)


def test_calculate_order_total():
    cart_items = [
        {
            "price": 1200,
            "quantity": 2
        },
        {
            "price": 200,
            "quantity": 3
        }
    ]

    result = calculate_order_total(cart_items)

    assert result == 3000