from django.contrib import admin
from .models import Expense, Tag


class TagAdmin(admin.ModelAdmin):
    list_display = ('name', 'color', 'created_at')
    list_editable = ('color',)
    search_fields = ('name',)


class ExpenseAdmin(admin.ModelAdmin):
    list_display = ('item', 'amount', 'cashback', 'net_amount', 'category', 'date', 'user')
    list_filter = ('category', 'date', 'user', 'tags')  # ← добавляем tags в фильтры
    search_fields = ('item',)
    list_editable = ('amount', 'cashback')
    filter_horizontal = ('tags',)  # ← это для удобного выбора тегов в админке

admin.site.register(Expense, ExpenseAdmin)
admin.site.register(Tag, TagAdmin)

