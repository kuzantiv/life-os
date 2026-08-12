from .models import AccessGrant, File, Folder


def _is_admin(user):
    return user.is_superuser or user.is_staff


def _folder_access(folder, user):
    """Вернуть уровень доступа ('read'/'write'/None) для папки с учётом наследования.

    Владелец папки всегда имеет запись, далее проверяются выданные права
    (наследуются от родительских папок).
    """
    if _is_admin(user):
        return "write"
    node = folder
    while node is not None:
        if node.owner_id == user.id:
            return "write"
        grant = AccessGrant.objects.filter(folder=node, user=user).first()
        if grant:
            return grant.level
        node = node.parent
    return None


def _can_read(folder, user):
    return _folder_access(folder, user) is not None


def _can_write(folder, user):
    return _folder_access(folder, user) == "write"


def _visible_folders(user, root=None):
    """Папки, доступные пользователю (прямые + через наследование)."""
    if _is_admin(user):
        qs = Folder.objects.all()
        return qs.filter(parent=root) if root is not None else qs.filter(parent=None)

    granted_ids = set(
        AccessGrant.objects.filter(user=user).values_list("folder_id", flat=True)
    )
    owned_ids = set(Folder.objects.filter(owner=user).values_list("id", flat=True))
    visible = set()
    for fid in granted_ids | owned_ids:
        node = Folder.objects.filter(pk=fid).first()
        while node is not None:
            visible.add(node.id)
            node = node.parent
    # если смотрим внутри папки — нужны её дети с наследованием
    qs = Folder.objects.filter(pk__in=visible)
    if root is not None:
        qs = qs.filter(parent=root)
    return qs


def _visible_files(folder, user):
    if folder is None:
        # Корень хранилища: файлы без папки. Админ видит все,
        # остальные — только свои загрузки.
        qs = File.objects.filter(folder__isnull=True, deleted_at__isnull=True)
        if not _is_admin(user):
            qs = qs.filter(uploaded_by=user)
        return qs
    if _can_read(folder, user):
        return folder.files.filter(deleted_at__isnull=True)
    return File.objects.none()


def _file_access(file_obj, user):
    """Доступ к конкретному файлу ('read'/'write'/None).

    Файлы в корне: админ и загрузивший имеют полный доступ.
    """
    if file_obj.folder_id is None:
        if _is_admin(user):
            return "write"
        if file_obj.uploaded_by_id == user.id:
            return "write"
        return None
    return _folder_access(file_obj.folder, user)


def _can_read_file(file_obj, user):
    return _file_access(file_obj, user) is not None


def _can_write_file(file_obj, user):
    return _file_access(file_obj, user) == "write"
