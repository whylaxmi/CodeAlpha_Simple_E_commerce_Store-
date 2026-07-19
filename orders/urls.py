from django.urls import path
from . import views

app_name = 'orders'

urlpatterns = [
    path('checkout/', views.checkout, name='checkout'),
    path('confirmation/', views.order_confirmation, name='confirmation'),
    path('invoice/<str:tracking_number>/', views.invoice_page, name='invoice_page'),
    path('track/', views.track_order, name='track_order'),
]
