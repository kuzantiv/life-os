import uuid

from django.contrib.auth.models import User
from django.db import models
from django.db.models.signals import pre_delete
from django.dispatch import receiver
from django.utils import timezone


class Folder(models.Model):
    """Папка на файловом сервере."""
    name = models.CharField(max_length=255, verbose_name="Название")
    parent = models.ForeignKey(
        "self",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="children",
        verbose_name="Родительская папка",
    )
    owner = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="owned_folders",
        verbose_name="Владелец",
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Создана")

    class Meta:
        verbose_name = "Папка"
        verbose_name_plural = "Папки"
        ordering = ["name"]

    def __str__(self):
        if self.parent:
            return f"{self.parent} / {self.name}"
        return self.name

    @property
    def path(self):
        """Полный виртуальный путь вида /root/sub/file."""
        parts = []
        node = self
        while node:
            parts.append(node.name)
            node = node.parent
        return "/" + "/".join(reversed(parts))


class File(models.Model):
    """Файл на сервере. Физически лежит на диске, в БД — метаданные."""
    folder = models.ForeignKey(
        Folder,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="files",
        verbose_name="Папка",
        help_text="Пусто — файл лежит в корне хранилища.",
    )
    name = models.CharField(max_length=255, verbose_name="Название")
    storage_name = models.CharField(
        max_length=64, unique=True, verbose_name="Имя файла на диске"
    )
    size = models.BigIntegerField(default=0, verbose_name="Размер (байт)")
    content_type = models.CharField(
        max_length=255, blank=True, verbose_name="Тип содержимого"
    )
    uploaded_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="uploaded_files",
        verbose_name="Загрузил",
    )
    uploaded_at = models.DateTimeField(auto_now_add=True, verbose_name="Загружен")
    deleted_at = models.DateTimeField(
        null=True, blank=True, verbose_name="В корзине с"
    )
    deleted_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="deleted_files",
        verbose_name="Удалил",
    )

    class Meta:
        verbose_name = "Файл"
        verbose_name_plural = "Файлы"
        ordering = ["name"]

    def __str__(self):
        return self.name

    @property
    def is_deleted(self):
        return self.deleted_at is not None

    @property
    def extension(self):
        if "." in self.name:
            return self.name.rsplit(".", 1)[1].lower()
        return ""

    @property
    def previewable(self):
        ext = self.extension
        return ext in {"jpg", "jpeg", "png", "gif", "webp", "svg", "pdf", "txt", "md", "mp4", "webm", "mp3"} or self.content_type.startswith("video/")

    @property
    def kind(self):
        ext = self.extension
        if ext in {"jpg", "jpeg", "png", "gif", "webp", "svg"}:
            return "image"
        if ext in {"mp4", "webm", "mkv", "avi", "mov", "m4v"} or self.content_type.startswith("video/"):
            return "video"
        if ext in {"mp3", "wav", "ogg", "flac", "m4a"} or self.content_type.startswith("audio/"):
            return "audio"
        if ext in {"txt", "md", "log", "csv", "json", "html", "css", "py", "js"}:
            return "text"
        if ext == "pdf":
            return "pdf"
        return "other"


class AccessGrant(models.Model):
    """Право пользователя на папку: чтение или запись."""
    READ = "read"
    WRITE = "write"
    LEVEL_CHOICES = [
        (READ, "Чтение"),
        (WRITE, "Чтение и запись"),
    ]

    folder = models.ForeignKey(
        Folder,
        on_delete=models.CASCADE,
        related_name="grants",
        verbose_name="Папка",
    )
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="folder_grants",
        verbose_name="Пользователь",
    )
    level = models.CharField(
        max_length=10, choices=LEVEL_CHOICES, default=READ, verbose_name="Уровень доступа"
    )
    granted_at = models.DateTimeField(auto_now_add=True, verbose_name="Выдан")

    class Meta:
        verbose_name = "Право доступа"
        verbose_name_plural = "Права доступа"
        constraints = [
            models.UniqueConstraint(
                fields=["folder", "user"], name="unique_folder_user_grant"
            )
        ]

    def __str__(self):
        return f"{self.user} → {self.folder} ({self.level})"


class PublicLink(models.Model):
    """Публичная ссылка на файл (без авторизации)."""
    file = models.ForeignKey(
        File, on_delete=models.CASCADE, related_name="public_links", verbose_name="Файл"
    )
    token = models.UUIDField(default=uuid.uuid4, unique=True, verbose_name="Токен")
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="public_links",
        verbose_name="Создал",
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Создана")
    expires_at = models.DateTimeField(
        null=True, blank=True, verbose_name="Истекает"
    )

    class Meta:
        verbose_name = "Публичная ссылка"
        verbose_name_plural = "Публичные ссылки"

    def __str__(self):
        return f"link:{self.token}"

    @property
    def is_expired(self):
        return self.expires_at is not None and self.expires_at <= timezone.now()


def _storage_path(storage_name):
    """Путь к физическому файлу на диске (плоское хранилище с подпапками)."""
    from django.conf import settings

    return settings.FILE_SERVER_ROOT / storage_name[:2] / storage_name


@receiver(pre_delete, sender=File)
def delete_file_on_disk(sender, instance, **kwargs):
    """При жёстком удалении записи убираем файл с диска."""
    import os

    path = _storage_path(instance.storage_name)
    try:
        os.remove(path)
    except OSError:
        pass
