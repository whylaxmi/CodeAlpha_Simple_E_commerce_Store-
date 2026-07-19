from django.urls import path
from . import views

app_name = 'accounts'

urlpatterns = [
    path('login/', views.login_view, name='login'),
    path('register/', views.register_view, name='register'),
    path('logout/', views.logout_view, name='logout'),
    path('forgot-password/', views.forgot_password, name='forgot_password'),
    path('reset-password/', views.reset_password, name='reset_password'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('address/create/', views.address_create, name='address_create'),
    path('address/delete/<int:addr_id>/', views.address_delete, name='address_delete'),
    path('address/default/<int:addr_id>/', views.address_set_default, name='address_set_default'),
    
    # Store Admin Routes
    path('admin-dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('admin/product/<int:product_id>/stock/', views.admin_update_stock, name='admin_update_stock'),
    path('admin/order/<int:order_id>/status/', views.admin_update_order_status, name='admin_update_order_status'),
    path('admin/coupon/create/', views.admin_create_coupon, name='admin_create_coupon'),
    path('admin/review/<int:review_id>/moderate/', views.admin_moderate_review, name='admin_moderate_review'),
]
