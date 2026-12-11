from django.urls import path

from . import views

app_name = 'orders'

urlpatterns = [
    path('create/', views.create_order_view, name='create'),
    path('<int:pk>/', views.order_detail_view, name='detail'),
    path('<int:pk>/edit/', views.edit_order_view, name='edit'),
    path('<int:pk>/delete/', views.delete_order_view, name='delete'),
    path('clear-all/', views.clear_all_orders_view, name='clear_all'),
]
