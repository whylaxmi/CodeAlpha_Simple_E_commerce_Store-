from django.contrib import admin
from .models import Coupon, Cart, CartItem, Wishlist

class CartItemInline(admin.TabularInline):
    model = CartItem
    extra = 0

@admin.register(Coupon)
class CouponAdmin(admin.ModelAdmin):
    list_display = ('code', 'discount_type', 'discount_amount', 'valid_from', 'valid_to', 'active')
    list_filter = ('discount_type', 'active')
    search_fields = ('code',)

@admin.register(Cart)
class CartAdmin(admin.ModelAdmin):
    list_display = ('user', 'session_key', 'created_at', 'updated_at', 'total_items_count', 'total_price')
    search_fields = ('user__username', 'session_key')
    inlines = [CartItemInline]

@admin.register(Wishlist)
class WishlistAdmin(admin.ModelAdmin):
    list_display = ('user',)
    search_fields = ('user__username',)
    filter_horizontal = ('products',)
