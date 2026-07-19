from django.shortcuts import render, redirect
from django.contrib import messages
from shop.models import Product, Category, Review

def home(request):
    # Retrieve categorized products for sections
    featured_products = Product.objects.filter(is_featured=True)[:8]
    trending_products = Product.objects.filter(is_trending=True)[:8]
    new_arrivals = Product.objects.filter(is_new_arrival=True)[:8]
    best_sellers = Product.objects.filter(is_best_seller=True)[:8]
    
    # Deals (products with discount_price)
    deals = Product.objects.filter(discount_price__isnull=False)[:8]
    
    # Top rated products
    top_rated = sorted(Product.objects.all(), key=lambda p: p.average_rating, reverse=True)[:4]

    # Category listing for Shop by Category
    categories = Category.objects.filter(parent=None)

    # Recently Viewed from session
    recently_viewed_ids = request.session.get('recently_viewed', [])
    recently_viewed = Product.objects.filter(id__in=recently_viewed_ids) if recently_viewed_ids else []

    # Premium Reviews for slider
    reviews = Review.objects.all().order_by('-created_at')[:6]

    context = {
        'featured_products': featured_products,
        'trending_products': trending_products,
        'new_arrivals': new_arrivals,
        'best_sellers': best_sellers,
        'deals': deals,
        'top_rated': top_rated,
        'categories': categories,
        'recently_viewed': recently_viewed,
        'customer_reviews': reviews,
    }
    return render(request, 'core/home.html', context)

def about(request):
    return render(request, 'core/about.html')

def contact(request):
    if request.method == 'POST':
        name = request.POST.get('name')
        email = request.POST.get('email')
        subject = request.POST.get('subject')
        message = request.POST.get('message')
        
        # In production, send email. For mock:
        messages.success(request, f"Thank you, {name}! Your message has been received. We will get back to you shortly.")
        return redirect('core:contact')
        
    return render(request, 'core/contact.html')

def faq(request):
    return render(request, 'core/faq.html')

def privacy_policy(request):
    return render(request, 'core/privacy_policy.html')

def terms_conditions(request):
    return render(request, 'core/terms_conditions.html')

def return_policy(request):
    return render(request, 'core/return_policy.html')

def shipping_policy(request):
    return render(request, 'core/shipping_policy.html')

def custom_404_view(request, exception):
    return render(request, 'core/404.html', status=404)
