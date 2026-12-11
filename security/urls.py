from django.urls import path

from . import views

app_name = 'security'

urlpatterns = [
    path('change-password/', views.change_password_view, name='change_password'),
    path('verify-password/', views.verify_password_view, name='verify_password'),
]
