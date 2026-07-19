from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from accounts.models import Address
from cart.models import Cart, Coupon
from .models import Order, OrderItem
from shop.models import Product, ProductVariant

@login_required
def checkout(request):
    user = request.user
    
    # Retrieve user's cart
    cart = Cart.objects.filter(user=user).first()
    if not cart or cart.total_items_count == 0:
        messages.error(request, "Your shopping bag is empty.")
        return redirect('cart:cart_detail')
        
    # Get user addresses
    addresses = Address.objects.filter(user=user)
    
    # Calculate costs
    subtotal = float(cart.total_price)
    shipping = 0.00 if subtotal >= 150.00 else 15.00
    tax = subtotal * 0.08
    
    # Check coupon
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

    if request.method == 'POST':
        address_id = request.POST.get('shipping_address')
        payment_method = request.POST.get('payment_method')
        
        # If user submits a new address in checkout
        if not address_id:
            full_name = request.POST.get('full_name')
            phone = request.POST.get('phone')
            street_address = request.POST.get('street_address')
            apartment_address = request.POST.get('apartment_address')
            city = request.POST.get('city')
            state = request.POST.get('state')
            zip_code = request.POST.get('zip_code')
            country = request.POST.get('country')
            
            if full_name and phone and street_address and city and state and zip_code:
                # Create shipping address
                address = Address.objects.create(
                    user=user,
                    full_name=full_name,
                    phone=phone,
                    street_address=street_address,
                    apartment_address=apartment_address,
                    city=city,
                    state=state,
                    zip_code=zip_code,
                    country=country,
                    address_type='shipping',
                    is_default=(not Address.objects.filter(user=user, address_type='shipping').exists())
                )
            else:
                messages.error(request, "Please select an address or fill in all required fields.")
                return redirect('orders:checkout')
        else:
            address = get_object_or_404(Address, id=address_id, user=user)

        # Create Order record
        order = Order.objects.create(
            user=user,
            shipping_address=address,
            billing_address=address, # Simplified: use same address for billing
            total_amount=subtotal + shipping + tax,
            coupon=coupon,
            discount_amount=discount,
            payment_method=payment_method,
            payment_status='paid' if payment_method != 'cod' else 'pending',
            order_status='pending'
        )

        # Create Order Items and adjust inventory stock
        for item in cart.items.all():
            OrderItem.objects.create(
                order=order,
                product=item.product,
                variant=item.variant,
                price=item.unit_price,
                quantity=item.quantity
            )
            # Deduct stock
            if item.variant:
                item.variant.stock = max(0, item.variant.stock - item.quantity)
                item.variant.save()
            else:
                item.product.stock = max(0, item.product.stock - item.quantity)
                item.product.save()

        # Clear Coupon in session & delete cart items
        if 'coupon_code' in request.session:
            del request.session['coupon_code']
        cart.items.all().delete()
        
        request.session['last_order_id'] = order.id
        return redirect('orders:confirmation')

    context = {
        'cart': cart,
        'addresses': addresses,
        'shipping': shipping,
        'tax': round(tax, 2),
        'discount': round(discount, 2),
        'coupon': coupon,
        'grand_total': round(grand_total, 2)
    }
    return render(request, 'orders/checkout.html', context)

@login_required
def order_confirmation(request):
    order_id = request.session.get('last_order_id')
    if not order_id:
        return redirect('core:home')
        
    order = get_object_or_404(Order, id=order_id, user=request.user)
    return render(request, 'orders/confirmation.html', {'order': order})

@login_required
def invoice_page(request, tracking_number):
    order = get_object_or_404(Order, tracking_number=tracking_number)
    # Check access permission: user must own order or be admin
    if order.user != request.user and not request.user.is_staff:
        messages.error(request, "Permission denied.")
        return redirect('core:home')
        
    return render(request, 'orders/invoice.html', {'order': order})

def track_order(request):
    order = None
    tracking_number = request.GET.get('tracking_number')
    if tracking_number:
        order = Order.objects.filter(tracking_number=tracking_number.strip().upper()).first()
        if not order:
            messages.error(request, "No order found with that tracking number.")
            
    return render(request, 'orders/track_order.html', {'order': order})
