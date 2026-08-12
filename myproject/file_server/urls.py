from django.urls import path

from . import views

app_name = "file_server"

urlpatterns = [
    path("", views.index, name="index"),
    path("sync/", views.sync_from_disk, name="sync"),
    path("folder/<int:pk>/", views.folder_detail, name="folder_detail"),
    path("folder/add/", views.folder_create, name="folder_create"),
    path("folder/<int:pk>/rename/", views.folder_rename, name="folder_rename"),
    path("folder/<int:pk>/delete/", views.folder_delete, name="folder_delete"),
    path("folder/<int:pk>/grant/", views.grant_access, name="grant_access"),
    path("folder/<int:pk>/revoke/", views.revoke_access, name="revoke_access"),
    path("upload/<int:folder_id>/", views.file_upload, name="file_upload"),
    path("upload/", views.file_upload, name="file_upload_root"),
    path("file/<int:pk>/download/", views.file_download, name="file_download"),
    path("file/<int:pk>/preview/", views.file_preview, name="file_preview"),
    path("file/<int:pk>/stream/", views.file_stream, name="file_stream"),
    path("file/<int:pk>/rename/", views.file_rename, name="file_rename"),
    path("file/<int:pk>/delete/", views.file_delete, name="file_delete"),
    path("file/<int:pk>/link/", views.file_link_create, name="file_link_create"),
    path("link/<uuid:token>/", views.public_link, name="public_link"),
    path("trash/", views.trash, name="trash"),
    path("file/<int:pk>/restore/", views.file_restore, name="file_restore"),
    path("file/<int:pk>/purge/", views.file_purge, name="file_purge"),
    path("search/", views.search, name="search"),
]
