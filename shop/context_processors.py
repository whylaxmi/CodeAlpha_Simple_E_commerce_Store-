from .models import Category

def shop_context(request):
    # Expose root categories (parent is None) to all templates
    return {
        'nav_categories': Category.objects.filter(parent=None)
    }
