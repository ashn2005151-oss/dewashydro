"""
Root URL configuration for GFPL Sales Order End-to-End Monitoring.
Routes each functional module to its dedicated Django app (no admin panel).
"""

from django.urls import include, path

urlpatterns = [
    path('', include('dashboard.urls')),
    path('accounts/', include('accounts.urls')),
    path('orders/', include('orders.urls')),
    path('rm/', include('rm_monitoring.urls')),
    path('excel/', include('excel_sync.urls')),
    path('security/', include('security.urls')),
]
