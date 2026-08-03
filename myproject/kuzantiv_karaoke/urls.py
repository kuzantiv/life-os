from django.urls import path

from . import views

app_name = "karaoke"

urlpatterns = [
    path("", views.song_list, name="karaoke_song_list"),
    path("catalog/", views.catalog_list, name="karaoke_catalog_list"),
    path("catalog/add/", views.add_catalog_song, name="karaoke_catalog_add"),
    path("catalog/<int:pk>/", views.catalog_song_detail, name="karaoke_catalog_detail"),
    path("catalog/<int:pk>/edit/", views.edit_catalog_song, name="karaoke_catalog_edit"),
    path("catalog/<int:pk>/delete/", views.delete_catalog_song, name="karaoke_catalog_delete"),
    path("song/<int:pk>/add-to-mine/", views.add_to_my_songs, name="karaoke_add_to_mine"),
    path("song/add/", views.add_song, name="karaoke_song_add"),
    path("song/<int:pk>/", views.song_detail, name="karaoke_song_detail"),
    path("song/<int:pk>/sing/", views.song_sing, name="karaoke_song_sing"),
    path("song/<int:pk>/edit/", views.edit_song, name="karaoke_song_edit"),
    path("song/<int:pk>/delete/", views.delete_song, name="karaoke_song_delete"),
    path("categories/", views.category_list, name="karaoke_category_list"),
    path("categories/add/", views.add_category, name="karaoke_category_add"),
    path("categories/<int:pk>/edit/", views.edit_category, name="karaoke_category_edit"),
    path("categories/<int:pk>/delete/", views.delete_category, name="karaoke_category_delete"),
    path("bars/", views.bar_list, name="karaoke_bar_list"),
    path("bars/add/", views.add_bar, name="karaoke_bar_add"),
    path("bars/<int:pk>/edit/", views.edit_bar, name="karaoke_bar_edit"),
    path("bars/<int:pk>/delete/", views.delete_bar, name="karaoke_bar_delete"),
    path("setlists/", views.setlist_list, name="karaoke_setlist_list"),
    path("setlists/<int:pk>/", views.setlist_detail, name="karaoke_setlist_detail"),
    path("setlists/add/", views.add_setlist, name="karaoke_setlist_add"),
    path("setlists/<int:pk>/edit/", views.edit_setlist, name="karaoke_setlist_edit"),
    path("setlists/<int:pk>/delete/", views.delete_setlist, name="karaoke_setlist_delete"),
    path("import/", views.import_songs, name="karaoke_import"),
    path("export/", views.export_songs, name="karaoke_export"),
    path("template/", views.download_template, name="karaoke_template"),
    path("song/<int:pk>/find-video/", views.find_video, name="karaoke_find_video"),
]
