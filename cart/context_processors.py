from .models import Cart, Wishlist

def cart_context(request):
    cart_count = 0
    cart_total = 0.00
    cart_items = []
    wishlist_count = 0
    
    # Ensure session key exists for guest cart tracking
    if not request.session.session_key:
        request.session.create()
    session_key = request.session.session_key

    cart = None
    if request.user.is_authenticated:
        # Retrieve cart belonging to user
        cart = Cart.objects.filter(user=request.user).first()
        # If user has no cart, check if there is an active session cart and associate it
        if not cart and session_key:
            cart = Cart.objects.filter(session_key=session_key).first()
            if cart:
                cart.user = request.user
                cart.save()
    else:
        if session_key:
            cart = Cart.objects.filter(session_key=session_key).first()
            
    if cart:
        cart_count = cart.total_items_count
        cart_total = cart.total_price
        cart_items = cart.items.all()

    # Retrieve wishlist count
    if request.user.is_authenticated:
        wishlist = Wishlist.objects.filter(user=request.user).first()
        if wishlist:
            wishlist_count = wishlist.products.count()

    return {
        'global_cart': cart,
        'cart_count': cart_count,
        'cart_total': cart_total,
        'cart_items': cart_items,
        'wishlist_count': wishlist_count
    }
