from django.urls import path

from . import views

app_name = 'store'

urlpatterns = [
    path('', views.product_list, name='product_list'),
    path('cart/', views.cart_detail, name='cart_detail'),
    path('cart/add/<int:product_id>/', views.cart_add, name='cart_add'),
    path('cart/remove/<int:product_id>/', views.cart_remove, name='cart_remove'),
    path('cart/clear/', views.cart_clear, name='cart_clear'),
    path('cookie/set/', views.cookie_set, name='cookie_set'),
    path('cookie/', views.cookie_detail, name='cookie_detail'),
    path('cookie/clear/', views.cookie_clear, name='cookie_clear'),
]
