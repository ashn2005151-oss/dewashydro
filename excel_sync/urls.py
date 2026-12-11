from django.urls import path

from . import views

app_name = 'excel_sync'

urlpatterns = [
    path('upload/', views.upload_tracker_view, name='upload'),
    path('download-excel/', views.download_excel_view, name='download_excel'),
    path('download-template/', views.download_template_view, name='download_template'),
    path('download-csv/', views.download_csv_view, name='download_csv'),
    path('backup-json/', views.backup_json_view, name='backup_json'),
]
