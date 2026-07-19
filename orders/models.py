from django.db import models
from django.contrib.auth.models import User
from shop.models import Product, ProductVariant
from accounts.models import Address
from cart.models import Coupon
import uuid

class Order(models.Model):
    PAYMENT_METHODS = (
        ('cod', 'Cash on Delivery'),
        ('card', 'Credit/Debit Card'),
        ('upi', 'UPI / Instant Transfer'),
    )

    PAYMENT_STATUSES = (
        ('pending', 'Pending'),
        ('paid', 'Paid'),
        ('failed', 'Failed'),
    )

    ORDER_STATUSES = (
        ('pending', 'Pending'),
        ('processing', 'Processing'),
        ('shipped', 'Shipped'),
        ('delivered', 'Delivered'),
        ('cancelled', 'Cancelled'),
    )

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='orders')
    shipping_address = models.ForeignKey(Address, on_delete=models.SET_NULL, null=True, related_name='order_shipping')
    billing_address = models.ForeignKey(Address, on_delete=models.SET_NULL, null=True, related_name='order_billing')
    
    total_amount = models.DecimalField(max_digits=10, decimal_places=2)
    coupon = models.ForeignKey(Coupon, on_delete=models.SET_NULL, null=True, blank=True)
    discount_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    
    payment_method = models.CharField(max_length=10, choices=PAYMENT_METHODS, default='cod')
    payment_status = models.CharField(max_length=15, choices=PAYMENT_STATUSES, default='pending')
    order_status = models.CharField(max_length=15, choices=ORDER_STATUSES, default='pending')
    
    tracking_number = models.CharField(max_length=100, unique=True, blank=True)
    order_notes = models.TextField(blank=True, null=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def save(self, *args, **kwargs):
        if not self.tracking_number:
            self.tracking_number = f"ORD-{uuid.uuid4().hex[:10].upper()}"
        super().save(*args, **kwargs)

    def __str__(self):
        return f"Order {self.tracking_number} by {self.user.username}"

    @property
    def final_total(self):
        return self.total_amount - self.discount_amount

class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    variant = models.ForeignKey(ProductVariant, on_delete=models.SET_NULL, null=True, blank=True)
    price = models.DecimalField(max_digits=10, decimal_places=2) # Price at purchase
    quantity = models.PositiveIntegerField(default=1)

    def __str__(self):
        return f"{self.quantity} x {self.product.name} inside Order {self.order.tracking_number}"

    @property
    def subtotal(self):
        return self.price * self.quantity
