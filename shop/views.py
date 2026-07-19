from django.shortcuts import render, get_object_or_404, redirect
from django.http import JsonResponse
from django.contrib import messages
from django.db.models import Q, Avg
from .models import Category, Brand, Product, ProductImage, ProductVariant, Review

def shop_grid(request):
    products = Product.objects.all().distinct()
    
    # Retrieve filters from query parameters
    q_search = request.GET.get('q')
    cat_slug = request.GET.get('category')
    brand_slug = request.GET.get('brand')
    price_min = request.GET.get('price_min')
    price_max = request.GET.get('price_max')
    rating_val = request.GET.get('rating')
    color_val = request.GET.get('color')
    size_val = request.GET.get('size')
    discount_only = request.GET.get('discount')
    in_stock = request.GET.get('stock')

    # Apply Search Query (Flipkart-like tokenized AND logic)
    if q_search:
        terms = q_search.strip().split()
        q_combined = Q()
        for term in terms:
            q_combined &= (
                Q(name__icontains=term) | 
                Q(description__icontains=term) | 
                Q(brand__name__icontains=term) |
                Q(category__name__icontains=term) |
                Q(category__parent__name__icontains=term)
            )
        products = products.filter(q_combined)
        
    # Apply Category Filter (handles child subcategories as well)
    if cat_slug:
        category = get_object_or_404(Category, slug=cat_slug)
        # Fetch products of this category and all its children subcategories
        child_categories = Category.objects.filter(parent=category)
        category_ids = [category.id] + [c.id for c in child_categories]
        products = products.filter(category_id__in=category_ids)
        
    # Apply Brand Filter
    if brand_slug:
        products = products.filter(brand__slug=brand_slug)
        
    # Apply Price Range Filter
    if price_min:
        products = products.filter(Q(discount_price__gte=price_min) | Q(discount_price__isnull=True, price__gte=price_min))
    if price_max:
        products = products.filter(Q(discount_price__lte=price_max) | Q(discount_price__isnull=True, price__lte=price_max))
        
    # Apply Color Variant Filter
    if color_val:
        products = products.filter(variants__color__iexact=color_val)
        
    # Apply Size Variant Filter
    if size_val:
        products = products.filter(variants__size__iexact=size_val)
        
    # Apply Discount / Sale Filter
    if discount_only == 'true' or discount_only is True:
        products = products.filter(discount_price__isnull=False)
        
    # Apply Stock Availability Filter
    if in_stock == 'true':
        products = products.filter(stock__gt=0)

    # Apply Rating Filter (annotating average rating first)
    if rating_val:
        # Filter products whose average rating is >= rating_val
        products = [p for p in products if p.average_rating >= float(rating_val)]
        # Re-convert back to list-like structure since python filter resolves instantly
        
    # Apply Sorting
    sort_by = request.GET.get('sort', 'newest')
    
    # If products is a list (due to average rating list comprehension), sort in memory
    if isinstance(products, list):
        if sort_by == 'newest':
            products = sorted(products, key=lambda p: p.created_at, reverse=True)
        elif sort_by == 'price_low':
            products = sorted(products, key=lambda p: p.current_price)
        elif sort_by == 'price_high':
            products = sorted(products, key=lambda p: p.current_price, reverse=True)
        elif sort_by == 'best_rated':
            products = sorted(products, key=lambda p: p.average_rating, reverse=True)
        elif sort_by == 'popularity':
            products = sorted(products, key=lambda p: p.reviews.count(), reverse=True)
    else:
        if sort_by == 'newest':
            products = products.order_by('-created_at')
        elif sort_by == 'price_low':
            products = products.order_by('discount_price', 'price') # simplified sort, but works
        elif sort_by == 'price_high':
            products = products.order_by('-discount_price', '-price')
        elif sort_by == 'best_rated':
            products = sorted(products, key=lambda p: p.average_rating, reverse=True)
        elif sort_by == 'popularity':
            products = sorted(products, key=lambda p: p.reviews.count(), reverse=True)

    # Meta collections for filtering sidebar
    all_categories = Category.objects.all()
    all_brands = Brand.objects.all()
    
    # Fixed filter option values for UI
    available_colors = ['Soft Peach', 'Midnight Black', 'Ivory White', 'Camel Beige', 'Charcoal Grey', 'Deep Black', 'Vibrant Red', 'Phantom White', 'Space Grey', 'Chestnut Brown', 'Coral Pink']
    available_sizes = ['XS', 'S', 'M', 'L', 'XL', '8', '9', '10', '11', '50ml', '100ml']

    # Total count calculation before paging
    total_count = len(products)

    # Apply Pagination
    from django.core.paginator import Paginator
    paginator = Paginator(products, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    # Calculate sliding window of up to 10 page numbers
    current_page = page_obj.number
    total_pages = paginator.num_pages
    start_page = max(1, current_page - 4)
    end_page = min(total_pages, start_page + 9)
    if end_page - start_page < 9:
        start_page = max(1, end_page - 9)
    custom_page_range = range(start_page, end_page + 1)

    context = {
        'products': page_obj,
        'total_count': total_count,
        'all_categories': all_categories,
        'all_brands': all_brands,
        'colors': available_colors,
        'sizes': available_sizes,
        'selected_sort': sort_by,
        'custom_page_range': custom_page_range,
    }
    return render(request, 'shop/shop.html', context)

def product_detail(request, slug):
    product = get_object_or_404(Product, slug=slug)
    
    # Store in "Recently Viewed" session (avoid duplicates, limit to 4 items)
    recently_viewed = request.session.get('recently_viewed', [])
    if product.id in recently_viewed:
        recently_viewed.remove(product.id)
    recently_viewed.insert(0, product.id)
    request.session['recently_viewed'] = recently_viewed[:4]
    
    # Retrieve related products (in same subcategory, excluding current product)
    related_products = Product.objects.filter(category=product.category).exclude(id=product.id)[:4]
    
    # Retrieve similar products (in same parent category, but different subcategories)
    similar_products = Product.objects.filter(category__parent=product.category.parent).exclude(category=product.category)[:4]
    
    # Group product variants to extract unique colors and sizes for forms
    variants = product.variants.all()
    colors = sorted(list(set(v.color for v in variants if v.color)))
    sizes = sorted(list(set(v.size for v in variants if v.size)))

    context = {
        'product': product,
        'related_products': related_products,
        'similar_products': similar_products,
        'colors': colors,
        'sizes': sizes,
        'reviews': product.reviews.all().order_by('-created_at')
    }
    return render(request, 'shop/product_detail.html', context)

def search_suggestions(request):
    query = request.GET.get('q', '')
    results = []
    if len(query) >= 2:
        matches = Product.objects.filter(
            Q(name__icontains=query) | Q(brand__name__icontains=query)
        )[:5]
        for match in matches:
            results.append({
                'name': match.name,
                'slug': match.slug,
                'price': str(match.current_price),
                'image': match.main_image
            })
    return JsonResponse({'results': results})

def quick_view(request, slug):
    product = get_object_or_404(Product, slug=slug)
    variants = product.variants.all()
    colors = sorted(list(set(v.color for v in variants if v.color)))
    sizes = sorted(list(set(v.size for v in variants if v.size)))
    
    return JsonResponse({
        'status': 'success',
        'id': product.id,
        'name': product.name,
        'brand': product.brand.name if product.brand else 'Luxury Shop',
        'category': product.category.name,
        'price': str(product.price),
        'discount_price': str(product.discount_price) if product.discount_price else None,
        'image_url': product.main_image,
        'short_description': product.short_description,
        'description': product.description,
        'colors': colors,
        'sizes': sizes
    })

def review_create(request, product_id):
    if not request.user.is_authenticated:
        messages.error(request, "You must be logged in to submit reviews.")
        return redirect('accounts:login')
        
    product = get_object_or_404(Product, id=product_id)
    if request.method == 'POST':
        rating = request.POST.get('rating')
        comment = request.POST.get('comment')
        
        if rating and comment:
            Review.objects.create(
                product=product,
                user=request.user,
                rating=int(rating),
                comment=comment
            )
            messages.success(request, "Thank you! Your review has been submitted.")
        else:
            messages.error(request, "Failed to submit review. Please fill out all fields.")
            
    return redirect('shop:product_detail', slug=product.slug)
