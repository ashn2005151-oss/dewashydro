from django.urls import path

from . import views

app_name = 'dashboard'

urlpatterns = [
    path('', views.index_view, name='overall'),
    path('overall/', views.index_view, name='index'),
    path('dashboard/', views.analytics_dashboard_view, name='analytics'),
]
