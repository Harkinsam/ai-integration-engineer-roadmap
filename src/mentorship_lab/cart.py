def calculate_line_subtotal(price, quantity):
    if quantity <= 0 :
        raise ValueError("Quantity must greater than zero")
    return price * quantity



def calculate_order_total(cart_items: list[dict]):
    if not cart_items:
        raise ValueError("Cart cannot be empty")

    total = 0

    for item in cart_items:
        subtotal = calculate_line_subtotal(
            item.get("price"),
            item.get("quantity")
        )
        total += subtotal

    return total