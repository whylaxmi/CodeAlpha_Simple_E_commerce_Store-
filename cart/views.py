from django.shortcuts import render, redirect, get_object_or_404
from django.template.loader import render_to_string
from django.http import JsonResponse
from django.contrib import messages
from django.utils import timezone
from shop.models import Product, ProductVariant
from .models import Cart, CartItem, Wishlist, Coupon

def get_or_create_cart(request):
    if not request.session.session_key:
        request.session.create()
    session_key = request.session.session_key
    
    if request.user.is_authenticated:
        cart, created = Cart.objects.get_or_create(user=request.user)
        # If a session cart exists, we can merge it
        session_cart = Cart.objects.filter(session_key=session_key).first()
        if session_cart and session_cart != cart:
            for item in session_cart.items.all():
                # check if same item exists in user cart
                existing = cart.items.filter(product=item.product, variant=item.variant).first()
                if existing:
                    existing.quantity += item.quantity
                    existing.save()
                else:
                    item.cart = cart
                    item.save()
            session_cart.delete()
    else:
        cart, created = Cart.objects.get_or_create(session_key=session_key)
        
    return cart

def cart_detail(request):
    cart = get_or_create_cart(request)
    
    # Calculate tax and shipping
    subtotal = float(cart.total_price)
    shipping = 0.00 if subtotal >= 150.00 or subtotal == 0 else 15.00
    tax = subtotal * 0.08 # 8% tax rate
    
    # Check for coupon applied in session
    coupon_code = request.session.get('coupon_code')
    discount = 0.00
    coupon = None
    if coupon_code:
        coupon = Coupon.objects.filter(code=coupon_code).first()
        if coupon and coupon.is_valid():
            if coupon.discount_type == 'percentage':
                discount = subtotal * (float(coupon.discount_amount) / 100.0)
            else:
                discount = float(coupon.discount_amount)
                
    grand_total = subtotal + shipping + tax - discount
    if grand_total < 0: grand_total = 0
    
    context = {
        'cart': cart,
        'shipping': shipping,
        'tax': round(tax, 2),
        'discount': round(discount, 2),
        'coupon': coupon,
        'grand_total': round(grand_total, 2)
    }
    return render(request, 'cart/cart.html', context)

def cart_add_ajax(request):
    if request.method == 'POST':
        product_id = request.POST.get('product_id')
        quantity = int(request.POST.get('quantity', 1))
        color = request.POST.get('color')
        size = request.POST.get('size')
        
        product = get_object_or_404(Product, id=product_id)
        
        # Resolve Variant
        variant = None
        if color or size:
            var_query = ProductVariant.objects.filter(product=product)
            if color: var_query = var_query.filter(color=color)
            if size: var_query = var_query.filter(size=size)
            variant = var_query.first()

        cart = get_or_create_cart(request)
        
        # Check if item already exists in cart
        cart_item = cart.items.filter(product=product, variant=variant).first()
        if cart_item:
            cart_item.quantity += quantity
            cart_item.save()
        else:
            cart_item = CartItem.objects.create(cart=cart, product=product, variant=variant, quantity=quantity)
            
        # Re-fetch items for rendering the sidebar
        cart_items_list = cart.items.all()
        cart_total = cart.total_price
        cart_count = cart.total_items_count
        
        # Render the updated sidebar body content
        html_content = render_to_string('cart/partials/cart_sidebar_content.html', {
            'cart_items': cart_items_list,
            'cart_total': cart_total,
            'cart_count': cart_count
        }, request=request)
        
        return JsonResponse({
            'status': 'success',
            'message': f"Added {product.name} to bag.",
            'cart_count': cart_count,
            'cart_total': str(cart_total),
            'html_content': html_content
        })
        
    return JsonResponse({'status': 'error', 'message': 'Invalid request method.'}, status=400)

def cart_update(request, item_id):
    cart_item = get_object_or_404(CartItem, id=item_id)
    if request.method == 'POST':
        quantity = int(request.POST.get('quantity', 1))
        if quantity > 0:
            cart_item.quantity = quantity
            cart_item.save()
            messages.success(request, f"Updated quantity for {cart_item.product.name}.")
        else:
            cart_item.delete()
            messages.success(request, "Removed item from cart.")
    return redirect('cart:cart_detail')

def cart_remove(request, item_id):
    cart_item = get_object_or_404(CartItem, id=item_id)
    if request.method == 'POST':
        cart_item.delete()
        messages.success(request, "Item removed from cart.")
    return redirect('cart:cart_detail')

def apply_coupon(request):
    if request.method == 'POST':
        code = request.POST.get('coupon_code', '').strip().upper()
        coupon = Coupon.objects.filter(code=code).first()
        
        if coupon and coupon.is_valid():
            request.session['coupon_code'] = coupon.code
            messages.success(request, f"Coupon code '{code}' applied successfully!")
        else:
            messages.error(request, "Invalid or expired coupon code.")
            
    return redirect('cart:cart_detail')

def remove_coupon(request):
    if 'coupon_code' in request.session:
        del request.session['coupon_code']
        messages.success(request, "Coupon removed.")
    return redirect('cart:cart_detail')

def wishlist_view(request):
    if not request.user.is_authenticated:
        messages.error(request, "You must be logged in to view your wishlist.")
        return redirect('accounts:login')
        
    wishlist, created = Wishlist.objects.get_or_create(user=request.user)
    return render(request, 'cart/wishlist.html', {'wishlist': wishlist})

def wishlist_toggle(request, product_id):
    if not request.user.is_authenticated:
        return JsonResponse({'status': 'error', 'message': 'Please log in to manage your wishlist'}, status=401)
        
    product = get_object_or_404(Product, id=product_id)
    wishlist, created = Wishlist.objects.get_or_create(user=request.user)
    
    if product in wishlist.products.all():
        wishlist.products.remove(product)
        action = 'removed'
        message = f"Removed {product.name} from wishlist."
    else:
        wishlist.products.add(product)
        action = 'added'
        message = f"Added {product.name} to wishlist."
        
    return JsonResponse({
        'status': 'success',
        'action': action,
        'message': message,
        'wishlist_count': wishlist.products.count()
    })

def cart_add_multiple_ajax(request):
    from django.db import transaction
    if request.method == 'POST':
        product_ids_raw = request.POST.get('product_ids', '')
        if not product_ids_raw:
            return JsonResponse({'status': 'error', 'message': 'No products selected.'}, status=400)
            
        product_ids = [int(pid.strip()) for pid in product_ids_raw.split(',') if pid.strip().isdigit()]
        
        if request.user.is_authenticated:
            cart, created = Cart.objects.get_or_create(user=request.user)
        else:
            session_key = request.session.session_key
            if not session_key:
                request.session.create()
                session_key = request.session.session_key
            cart, created = Cart.objects.get_or_create(session_key=session_key)

        added_names = []
        with transaction.atomic():
            for pid in product_ids:
                try:
                    product = Product.objects.get(id=pid)
                    variant = product.variants.first()
                    cart_item = CartItem.objects.filter(cart=cart, product=product, variant=variant).first()
                    if cart_item:
                        cart_item.quantity += 1
                        cart_item.save()
                    else:
                        CartItem.objects.create(cart=cart, product=product, variant=variant, quantity=1)
                    added_names.append(product.name)
                except Product.DoesNotExist:
                    continue
                
        cart_items_list = cart.items.all()
        cart_total = sum(item.total_price for item in cart_items_list)
        cart_count = sum(item.quantity for item in cart_items_list)
        
        from django.template.loader import render_to_string
        html_content = render_to_string('cart/partials/cart_sidebar_content.html', {
            'cart_items': cart_items_list,
            'cart_total': cart_total,
            'cart_count': cart_count
        }, request=request)
        
        return JsonResponse({
            'status': 'success',
            'message': f"Added {len(added_names)} luxury items to your bag.",
            'cart_count': cart_count,
            'cart_total': str(cart_total),
            'html_content': html_content
        })
        
    return JsonResponse({'status': 'error', 'message': 'Invalid request method.'}, status=400)

