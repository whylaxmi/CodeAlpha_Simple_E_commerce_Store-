from django.contrib import admin
from .models import Order, OrderItem

class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0

@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ('tracking_number', 'user', 'total_amount', 'payment_method', 'payment_status', 'order_status', 'created_at')
    list_filter = ('payment_method', 'payment_status', 'order_status', 'created_at')
    search_fields = ('tracking_number', 'user__username', 'user__email')
    inlines = [OrderItemInline]
    readonly_fields = ('tracking_number', 'created_at', 'updated_at')
