from django.contrib import admin

from .models import Category, KaraokeBar, Setlist, Song


class SongAdmin(admin.ModelAdmin):
    list_display = ("title", "artist", "key", "difficulty", "rating", "is_private", "is_catalog", "user")
    list_filter = ("is_private", "is_catalog", "categories", "bars")
    search_fields = ("title", "artist")
    filter_horizontal = ("categories", "bars")


class SetlistAdmin(admin.ModelAdmin):
    list_display = ("name", "user", "is_private", "created_at")
    list_filter = ("is_private",)
    filter_horizontal = ("songs",)


class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "category_type", "icon")
    list_filter = ("category_type",)


class KaraokeBarAdmin(admin.ModelAdmin):
    list_display = ("name", "address")
    search_fields = ("name",)


admin.site.register(Song, SongAdmin)
admin.site.register(Setlist, SetlistAdmin)
admin.site.register(Category, CategoryAdmin)
admin.site.register(KaraokeBar, KaraokeBarAdmin)
