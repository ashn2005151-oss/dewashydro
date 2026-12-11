from django.urls import path

from . import views

app_name = 'rm_monitoring'

urlpatterns = [
    path('order/<int:order_id>/', views.list_rm_items_view, name='list_by_order'),
    path('order/<int:order_id>/add/', views.add_rm_item_view, name='add'),
    path('item/<int:item_id>/update/', views.update_rm_item_view, name='update'),
    path('item/<int:item_id>/delete/', views.delete_rm_item_view, name='delete'),
]
