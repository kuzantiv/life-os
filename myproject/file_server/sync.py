import re
import shutil
import uuid
from pathlib import Path

from django.conf import settings
from django.db import transaction

from .models import File, Folder, _storage_path

# Служебные подпапки плоского хранилища (имя из двух hex-символов).
_SHARD_RE = re.compile(r"^[0-9a-f]{2}$")


def _ensure_folder_chain(parts, owner):
    """Создать цепочку папок, повторяющую структуру на диске."""
    folder = None
    for name in parts:
        folder = Folder.objects.get_or_create(
            name=name, parent=folder, defaults={"owner": owner}
        )[0]
    return folder


def _root_import_folder(owner):
    """Папка для файлов, положенных прямо в корень хранилища."""
    return Folder.objects.get_or_create(
        name="Из диска", parent=None, defaults={"owner": owner}
    )[0]


def sync_disk(owner=None):
    """Импортировать файлы, положенные в FILE_SERVER_ROOT напрямую, в базу.

    Файлы, уже известные базе (по storage_name), пропускаются.
    Возвращает список импортированных имён.
    """
    root = settings.FILE_SERVER_ROOT
    imported = []
    if not root.exists():
        return imported

    known = set(File.objects.values_list("storage_name", flat=True))
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        if path.name in known:
            continue
        rel = path.relative_to(root)
        # Пропускаем служебные подпапки хранилища.
        if _SHARD_RE.match(rel.parts[0]):
            continue
        try:
            with transaction.atomic():
                folder = _ensure_folder_chain(rel.parts[:-1], owner)
                if folder is None:
                    folder = _root_import_folder(owner)
                storage_name = uuid.uuid4().hex
                dest = _storage_path(storage_name)
                dest.parent.mkdir(parents=True, exist_ok=True)
                size = path.stat().st_size
                file_obj = File.objects.create(
                    folder=folder,
                    name=path.name,
                    storage_name=storage_name,
                    size=size,
                    uploaded_by=owner,
                )
                shutil.move(str(path), str(dest))
            imported.append(path.name)
        except OSError:
            # Если перемещение не удалось, файл не импортирован.
            try:
                file_obj.delete()
            except (OSError, UnboundLocalError):
                pass
    return imported
