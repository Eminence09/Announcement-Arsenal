from django.urls import path
from . import views


urlpatterns = [
    path('', views.files, name='file_upload'),
    path('user_data/', views.show_data, name="show_data"),
    path('filesrestored/', views.delete_all_file, name="del_data"),
    path('files/<int:file_id>/delete/', views.delete_file, name="delete_file"),
    path('temporary/<str:upload_id>/', views.temporary_file, name="temporary_file"),
    path(
        'temporary/<str:upload_id>/delete/',
        views.delete_temporary_file,
        name="delete_temporary_file",
    ),
    # path('file_info/', views.file_info, name="file_information"),
    path('upload_files/', views.files, name="files"),
]