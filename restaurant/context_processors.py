from decimal import Decimal

def cart_context(request):
    cart = request.session.get("cart", {})
    count = sum(int(qty) for qty in cart.values())
    total = Decimal("0.00")
    for item_id, qty in cart.items():
        try:
            from .models import MenuItem
            item = MenuItem.objects.get(pk=item_id, is_available=True)
            total += item.price * int(qty)
        except Exception:
            continue
    return {"cart_count": count, "cart_total": total}
