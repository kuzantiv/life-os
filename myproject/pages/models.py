from django.db import models


class Project(models.Model):
    name = models.CharField(max_length=100, verbose_name="Название")
    description = models.CharField(
        max_length=300, blank=True, verbose_name="Описание"
    )
    url = models.CharField(
        max_length=200, blank=True, verbose_name="Ссылка (URL)"
    )
    icon = models.CharField(
        max_length=10, default="📁", verbose_name="Иконка (эмодзи)"
    )
    is_published = models.BooleanField(default=True, verbose_name="Опубликован")
    order = models.IntegerField(default=0, verbose_name="Порядок")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["order", "id"]

    def __str__(self):
        return self.name
