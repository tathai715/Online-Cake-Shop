from .models import CartItem

def cart_context(request):
    if request.user.is_authenticated:
        cart_items = CartItem.objects.filter(user=request.user)
        total_price = sum(item.product.clean_price * item.quantity for item in cart_items)
        cart_count = sum(item.quantity for item in cart_items)
    else:
        cart_items = []
        total_price = 0
        cart_count = 0

    return {
        'cart_items': cart_items,
        'total_price': total_price,
        'cart_count': cart_count,
    }

