from django.urls import path
from . import views

app_name = 'shop'

urlpatterns = [
    path('', views.shop_grid, name='shop_grid'),
    path('product/<slug:slug>/', views.product_detail, name='product_detail'),
    path('search-suggestions/', views.search_suggestions, name='search_suggestions'),
    path('quick-view/<slug:slug>/', views.quick_view, name='quick_view'),
    path('product/<int:product_id>/review/', views.review_create, name='review_create'),
]
