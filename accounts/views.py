from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, authenticate, logout
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.db.models import Sum
from .models import Address, Profile
from shop.models import Product, Category, Review, Brand
from cart.models import Coupon, Wishlist
from orders.models import Order, OrderItem

# ==========================================
# CUSTOMER AUTHENTICATION & VIEWS
# ==========================================

def register_view(request):
    if request.user.is_authenticated:
        return redirect('core:home')
        
    if request.method == 'POST':
        username = request.POST.get('username')
        email = request.POST.get('email')
        password = request.POST.get('password')
        confirm_password = request.POST.get('confirm_password')
        
        if password != confirm_password:
            messages.error(request, "Passwords do not match.")
            return redirect('accounts:register')
            
        if User.objects.filter(username=username).exists():
            messages.error(request, "Username already exists.")
            return redirect('accounts:register')
            
        if User.objects.filter(email=email).exists():
            messages.error(request, "Email already registered.")
            return redirect('accounts:register')
            
        # Create User
        user = User.objects.create_user(username=username, email=email, password=password)
        # Create user wishlist
        Wishlist.objects.create(user=user)
        
        login(request, user)
        messages.success(request, f"Welcome to LUXE, {username}! Your account has been created.")
        return redirect('core:home')
        
    return render(request, 'accounts/register.html')

def login_view(request):
    if request.user.is_authenticated:
        return redirect('core:home')
        
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            messages.success(request, f"Logged in successfully. Welcome back, {username}!")
            return redirect(request.GET.get('next', 'core:home'))
        else:
            messages.error(request, "Invalid username or password.")
            
    return render(request, 'accounts/login.html')

def logout_view(request):
    if request.method == 'POST':
        logout(request)
        messages.success(request, "You have been logged out. See you soon!")
    return redirect('core:home')

def forgot_password(request):
    if request.method == 'POST':
        # Mock reset workflow
        email = request.POST.get('email')
        messages.info(request, f"Mock reset: We've sent a password recovery link to {email}.")
        return redirect('accounts:login')
    return render(request, 'accounts/forgot_password.html')

def reset_password(request):
    # Mock view
    messages.success(request, "Your password has been reset successfully.")
    return redirect('accounts:login')

@login_required
def dashboard(request):
    user = request.user
    
    # Retrieve order history
    orders = Order.objects.filter(user=user).order_by('-created_at')
    
    # Retrieve addresses
    addresses = Address.objects.filter(user=user)
    
    # Profile update processing
    if request.method == 'POST':
        action = request.POST.get('action')
        
        if action == 'update_profile':
            first_name = request.POST.get('first_name')
            last_name = request.POST.get('last_name')
            email = request.POST.get('email')
            phone = request.POST.get('phone')
            avatar = request.POST.get('avatar_url')
            
            user.first_name = first_name
            user.last_name = last_name
            user.email = email
            user.save()
            
            profile = user.profile
            profile.phone_number = phone
            if avatar:
                profile.avatar_url = avatar
            profile.save()
            
            messages.success(request, "Profile details updated successfully.")
            return redirect('accounts:dashboard')
            
    context = {
        'orders': orders,
        'addresses': addresses,
        'profile': user.profile
    }
    return render(request, 'accounts/dashboard.html', context)

@login_required
def address_create(request):
    if request.method == 'POST':
        full_name = request.POST.get('full_name')
        phone = request.POST.get('phone')
        street = request.POST.get('street')
        apt = request.POST.get('apt')
        city = request.POST.get('city')
        state = request.POST.get('state')
        zip_code = request.POST.get('zip')
        country = request.POST.get('country')
        addr_type = request.POST.get('type', 'shipping')
        is_default = request.POST.get('is_default') == 'on'
        
        Address.objects.create(
            user=request.user,
            full_name=full_name,
            phone=phone,
            street_address=street,
            apartment_address=apt,
            city=city,
            state=state,
            zip_code=zip_code,
            country=country,
            address_type=addr_type,
            is_default=is_default
        )
        messages.success(request, "New address added to your address book.")
        
    return redirect('accounts:dashboard')

@login_required
def address_delete(request, addr_id):
    address = get_object_or_404(Address, id=addr_id, user=request.user)
    if request.method == 'POST':
        address.delete()
        messages.success(request, "Address removed.")
    return redirect('accounts:dashboard')

@login_required
def address_set_default(request, addr_id):
    address = get_object_or_404(Address, id=addr_id, user=request.user)
    if request.method == 'POST':
        address.is_default = True
        address.save()
        messages.success(request, f"Set as default {address.get_address_type_display()}.")
    return redirect('accounts:dashboard')


# ==========================================
# SECURED STORE MANAGER ADMIN PANEL
# ==========================================

def is_staff_check(user):
    return user.is_authenticated and (user.is_staff or user.is_superuser)

@user_passes_test(is_staff_check, login_url='accounts:login')
def admin_dashboard(request):
    # Analytics Calculations
    total_sales = Order.objects.filter(payment_status='paid').count()
    gross_revenue_aggregate = Order.objects.filter(payment_status='paid').aggregate(total=Sum('total_amount'))
    gross_revenue = gross_revenue_aggregate['total'] or 0.00
    
    # Inventory Low Stock trigger: stock <= 10
    low_stock_products = Product.objects.filter(stock__lte=10)
    low_stock_count = low_stock_products.count()
    
    # Lists
    products = Product.objects.all()
    categories = Category.objects.all()
    brands = Brand.objects.all()
    orders = Order.objects.all().order_by('-created_at')
    coupons = Coupon.objects.all()
    reviews = Review.objects.all().order_by('-created_at')
    users = User.objects.all()
    
    # Chart coordinates (Monthly revenues)
    sales_by_month = Order.objects.filter(payment_status='paid').order_by('created_at')[:10]

    context = {
        'total_sales': total_sales,
        'gross_revenue': gross_revenue,
        'low_stock_count': low_stock_count,
        'low_stock_products': low_stock_products,
        'products': products,
        'categories': categories,
        'brands': brands,
        'orders': orders,
        'coupons': coupons,
        'reviews': reviews,
        'users': users,
        'sales_by_month': sales_by_month
    }
    return render(request, 'accounts/admin_dashboard.html', context)

@user_passes_test(is_staff_check, login_url='accounts:login')
def admin_update_stock(request, product_id):
    product = get_object_or_404(Product, id=product_id)
    if request.method == 'POST':
        stock = request.POST.get('stock')
        if stock is not None:
            product.stock = int(stock)
            product.save()
            messages.success(request, f"Updated stock for {product.name} to {stock}.")
    return redirect('accounts:admin_dashboard')

@user_passes_test(is_staff_check, login_url='accounts:login')
def admin_update_order_status(request, order_id):
    order = get_object_or_404(Order, id=order_id)
    if request.method == 'POST':
        status = request.POST.get('status')
        if status:
            order.order_status = status
            order.save()
            messages.success(request, f"Order status for {order.tracking_number} updated to {status.upper()}.")
    return redirect('accounts:admin_dashboard')

@user_passes_test(is_staff_check, login_url='accounts:login')
def admin_create_coupon(request):
    if request.method == 'POST':
        code = request.POST.get('code').strip().upper()
        dtype = request.POST.get('discount_type')
        amount = float(request.POST.get('amount'))
        valid_from = request.POST.get('valid_from') or timezone.now()
        
        # Simple date calculation offset
        from django.utils import timezone
        import datetime
        valid_to = timezone.now() + datetime.timedelta(days=30)
        
        Coupon.objects.create(
            code=code,
            discount_type=dtype,
            discount_amount=amount,
            valid_from=valid_from,
            valid_to=valid_to,
            active=True
        )
        messages.success(request, f"Coupon code '{code}' created successfully.")
    return redirect('accounts:admin_dashboard')

@user_passes_test(is_staff_check, login_url='accounts:login')
def admin_moderate_review(request, review_id):
    review = get_object_or_404(Review, id=review_id)
    if request.method == 'POST':
        review.delete()
        messages.success(request, "Review removed from listing.")
    return redirect('accounts:admin_dashboard')
