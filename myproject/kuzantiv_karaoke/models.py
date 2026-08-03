from django.db import models
from django.contrib.auth.models import User


class Category(models.Model):
    """Категория песни: жанр, настроение, язык или состав участников."""
    CATEGORY_TYPES = [
        ("genre", "Жанр"),
        ("mood", "Настроение"),
        ("language", "Язык"),
        ("group", "Состав"),
    ]

    name = models.CharField(max_length=50, verbose_name="Название")
    category_type = models.CharField(
        max_length=10,
        choices=CATEGORY_TYPES,
        default="genre",
        verbose_name="Тип категории",
    )
    icon = models.CharField(max_length=10, default="🎵", verbose_name="Иконка (эмодзи)")

    class Meta:
        verbose_name = "Категория"
        verbose_name_plural = "Категории"
        ordering = ["category_type", "name"]

    def __str__(self):
        return f"{self.icon} {self.name}"


class KaraokeBar(models.Model):
    """Караоке-бар, где есть песня."""
    name = models.CharField(max_length=100, verbose_name="Название")
    address = models.CharField(max_length=200, blank=True, verbose_name="Адрес")

    class Meta:
        verbose_name = "Караоке-бар"
        verbose_name_plural = "Караоке-бары"
        ordering = ["name"]

    def __str__(self):
        return self.name


class Song(models.Model):
    """Песня для караоке."""
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="karaoke_songs",
        verbose_name="Владелец",
        help_text="Пусто для песен-заготовок из каталога.",
    )
    is_catalog = models.BooleanField(
        default=False,
        verbose_name="Заготовка (в каталоге)",
        help_text="Заготовка видна всем в каталоге, любой может скопировать её себе.",
    )
    title = models.CharField(max_length=200, verbose_name="Название")
    artist = models.CharField(max_length=200, verbose_name="Исполнитель")
    lyrics = models.TextField(blank=True, verbose_name="Текст песни")
    video_url = models.URLField(
        blank=True,
        verbose_name="Ссылка на видео",
        help_text="Ссылка на караоке-версию (YouTube и т.п.)",
    )
    key = models.CharField(max_length=20, blank=True, verbose_name="Тональность")
    difficulty = models.PositiveSmallIntegerField(
        default=1,
        choices=[(i, str(i)) for i in range(1, 6)],
        verbose_name="Сложность (1-5)",
    )
    rating = models.PositiveSmallIntegerField(
        default=0,
        choices=[(i, str(i)) for i in range(0, 6)],
        verbose_name="Оценка (0-5)",
    )
    is_private = models.BooleanField(
        default=False,
        verbose_name="Только для меня",
        help_text="Если включено, песню видите только вы. Иначе — все пользователи.",
    )
    categories = models.ManyToManyField(
        Category, related_name="songs", blank=True, verbose_name="Категории"
    )
    bars = models.ManyToManyField(
        KaraokeBar, related_name="songs", blank=True, verbose_name="Где есть"
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Добавлена")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Изменена")

    class Meta:
        verbose_name = "Песня"
        verbose_name_plural = "Песни"
        ordering = ["artist", "title"]

    def __str__(self):
        return f"{self.artist} — {self.title}"

    @property
    def is_shared(self):
        return not self.is_private


class Setlist(models.Model):
    """Набор песен для вечеринки."""
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="karaoke_setlists",
        verbose_name="Владелец",
    )
    name = models.CharField(max_length=100, verbose_name="Название")
    description = models.CharField(
        max_length=300, blank=True, verbose_name="Описание"
    )
    is_private = models.BooleanField(
        default=False,
        verbose_name="Только для меня",
        help_text="Если включено, набор видите только вы.",
    )
    songs = models.ManyToManyField(
        Song, related_name="setlists", blank=True, verbose_name="Песни"
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Создан")

    class Meta:
        verbose_name = "Набор песен"
        verbose_name_plural = "Наборы песен"
        ordering = ["name"]

    def __str__(self):
        return self.name
