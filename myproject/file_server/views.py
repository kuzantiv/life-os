import mimetypes
import os
import uuid
from datetime import timedelta

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.views.decorators.csrf import csrf_exempt
from django.http import FileResponse, Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone

from .access import (
    _can_read,
    _can_read_file,
    _can_write,
    _can_write_file,
    _is_admin,
    _visible_files,
    _visible_folders,
)
from .models import AccessGrant, File, Folder, PublicLink, _storage_path
from .sync import sync_disk


@login_required
def sync_from_disk(request):
    """Импортировать файлы, положенные в хранилище напрямую с диска."""
    imported = sync_disk(owner=request.user)
    if imported:
        messages.success(request, f"Импортировано с диска: {len(imported)} файл(ов).")
    else:
        messages.info(request, "Новых файлов на диске нет.")
    return redirect("file_server:index")


def _folder_from_user(folder, user):
    """Достать папку и проверить права на чтение."""
    folder = get_object_or_404(Folder, pk=folder)
    if not _can_read(folder, user):
        raise Http404("Нет доступа к папке")
    return folder


def _shared_context(folder, user):
    return {
        "folder": folder,
        "folders": _visible_folders(user, root=folder),
        "files": _visible_files(folder, user),
        "can_write": _can_write(folder, user),
        "can_read": _can_read(folder, user),
        "is_admin": _is_admin(user),
    }


@login_required
def index(request):
    context = _shared_context(None, request.user)
    context["title"] = "Файловый сервер"
    context["breadcrumbs"] = []
    return render(request, "file_server/folder.html", context)


@login_required
def folder_detail(request, pk):
    folder = _folder_from_user(pk, request.user)
    context = _shared_context(folder, request.user)
    context["title"] = folder.name
    context["breadcrumbs"] = _breadcrumbs(folder)
    return render(request, "file_server/folder.html", context)


def _breadcrumbs(folder):
    chain = []
    node = folder
    while node:
        chain.append(node)
        node = node.parent
    return list(reversed(chain))


@login_required
def folder_create(request):
    parent_id = request.GET.get("parent") or request.POST.get("parent")
    parent = None
    if parent_id:
        parent = _folder_from_user(parent_id, request.user)
        if not _can_write(parent, request.user):
            messages.error(request, "Нет прав на создание папки здесь.")
            return redirect("file_server:folder_detail", pk=parent.pk)

    if request.method == "POST":
        name = request.POST.get("name", "").strip()
        if not name:
            messages.error(request, "Укажите название папки.")
        else:
            Folder.objects.create(name=name, parent=parent, owner=request.user)
            messages.success(request, f"Папка «{name}» создана.")
            if parent:
                return redirect("file_server:folder_detail", pk=parent.pk)
            return redirect("file_server:index")

    return render(request, "file_server/folder_form.html", {"parent": parent})


@login_required
def folder_rename(request, pk):
    folder = _folder_from_user(pk, request.user)
    if not _can_write(folder, request.user):
        messages.error(request, "Нет прав на переименование.")
        return redirect("file_server:index")
    if request.method == "POST":
        name = request.POST.get("name", "").strip()
        if name:
            folder.name = name
            folder.save()
            messages.success(request, "Папка переименована.")
        return redirect("file_server:folder_detail", pk=folder.pk)
    return render(request, "file_server/folder_rename.html", {"folder": folder})


@login_required
def folder_delete(request, pk):
    folder = _folder_from_user(pk, request.user)
    if not _can_write(folder, request.user):
        messages.error(request, "Нет прав на удаление.")
        return redirect("file_server:index")
    parent = folder.parent
    if request.method == "POST":
        _delete_folder_recursively(folder, request.user)
        messages.success(request, "Папка удалена.")
        if parent:
            return redirect("file_server:folder_detail", pk=parent.pk)
        return redirect("file_server:index")
    return render(request, "file_server/folder_delete.html", {"folder": folder})


def _delete_folder_recursively(folder, user):
    for child in list(folder.children.all()):
        _delete_folder_recursively(child, user)
    for file_obj in folder.files.all():
        _move_to_trash(file_obj, user)
    folder.delete()


@login_required
def grant_access(request, pk):
    folder = _folder_from_user(pk, request.user)
    if not _is_admin(request.user):
        messages.error(request, "Права может выдавать только админ.")
        return redirect("file_server:folder_detail", pk=folder.pk)

    from django.contrib.auth.models import User

    if request.method == "POST":
        username = request.POST.get("username", "").strip()
        level = request.POST.get("level", "read")
        user = User.objects.filter(username=username).first()
        if not user:
            messages.error(request, f"Пользователь «{username}» не найден.")
        else:
            AccessGrant.objects.update_or_create(
                folder=folder, user=user, defaults={"level": level}
            )
            messages.success(request, f"Доступ выдан {username}.")
        return redirect("file_server:folder_detail", pk=folder.pk)

    grants = folder.grants.select_related("user")
    return render(
        request,
        "file_server/grant_form.html",
        {"folder": folder, "grants": grants},
    )


@login_required
def revoke_access(request, pk):
    folder = _folder_from_user(pk, request.user)
    if not _is_admin(request.user):
        messages.error(request, "Только админ может отзывать доступ.")
        return redirect("file_server:folder_detail", pk=folder.pk)
    grant_id = request.POST.get("grant_id")
    AccessGrant.objects.filter(pk=grant_id, folder=folder).delete()
    messages.success(request, "Доступ отозван.")
    return redirect("file_server:folder_detail", pk=folder.pk)


@login_required
def file_upload(request, folder_id=0):
    """Загрузка файла. folder_id=0 — корень хранилища."""
    folder = None
    if folder_id:
        folder = _folder_from_user(folder_id, request.user)
        if not _can_write(folder, request.user):
            messages.error(request, "Нет прав на загрузку файлов.")
            return redirect("file_server:folder_detail", pk=folder.pk)
    elif not _can_write(None, request.user):
        messages.error(request, "Нет прав на загрузку файлов.")
        return redirect("file_server:index")

    if request.method == "POST" and request.FILES.get("file"):
        uploaded = request.FILES["file"]
        storage_name = uuid.uuid4().hex
        path = _storage_path(storage_name)
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "wb") as f:
            for chunk in uploaded.chunks():
                f.write(chunk)
        File.objects.create(
            folder=folder,
            name=uploaded.name,
            storage_name=storage_name,
            size=uploaded.size,
            content_type=uploaded.content_type or "",
            uploaded_by=request.user,
        )
        messages.success(request, f"Файл «{uploaded.name}» загружен.")
    else:
        messages.error(request, "Выберите файл.")
    if folder:
        return redirect("file_server:folder_detail", pk=folder.pk)
    return redirect("file_server:index")


@login_required
def file_download(request, pk):
    file_obj = get_object_or_404(File, pk=pk)
    if not _can_read_file(file_obj, request.user):
        raise Http404("Нет доступа к файлу")
    if file_obj.is_deleted:
        raise Http404("Файл в корзине")
    path = _storage_path(file_obj.storage_name)
    if not os.path.exists(path):
        raise Http404("Файл отсутствует на диске")
    response = FileResponse(
        open(path, "rb"),
        content_type=file_obj.content_type or "application/octet-stream",
        as_attachment=True,
        filename=file_obj.name,
    )
    return response


def _serve_file(file_obj, request, attachment=False):
    path = _storage_path(file_obj.storage_name)
    if not os.path.exists(path):
        raise Http404("Файл отсутствует на диске")
    if attachment:
        response = FileResponse(
            open(path, "rb"),
            content_type=file_obj.content_type or "application/octet-stream",
            as_attachment=True,
            filename=file_obj.name,
        )
    else:
        response = FileResponse(
            open(path, "rb"),
            content_type=file_obj.content_type or "application/octet-stream",
        )
    response["Accept-Ranges"] = "bytes"
    return response


@login_required
def file_preview(request, pk):
    file_obj = get_object_or_404(File, pk=pk)
    if not _can_read_file(file_obj, request.user):
        raise Http404("Нет доступа к файлу")
    if file_obj.is_deleted:
        raise Http404("Файл в корзине")
    return render(request, "file_server/preview.html", {"file": file_obj})


@login_required
def file_stream(request, pk):
    """Стриминг видео/аудио с поддержкой Range-запросов."""
    file_obj = get_object_or_404(File, pk=pk)
    if not _can_read_file(file_obj, request.user):
        raise Http404("Нет доступа к файлу")
    if file_obj.is_deleted:
        raise Http404("Файл в корзине")

    path = _storage_path(file_obj.storage_name)
    if not os.path.exists(path):
        raise Http404("Файл отсутствует на диске")

    size = os.path.getsize(path)
    content_type = file_obj.content_type or mimetypes.guess_type(file_obj.name)[0] or "application/octet-stream"
    range_header = request.headers.get("Range")

    if not range_header:
        response = HttpResponse(open(path, "rb"), content_type=content_type)
        response["Content-Length"] = size
        response["Accept-Ranges"] = "bytes"
        return response

    try:
        start_s, _, end_s = range_header.replace("bytes=", "").partition("-")
        start = int(start_s) if start_s else 0
        end = int(end_s) if end_s else size - 1
    except ValueError:
        return HttpResponse("Invalid Range", status=416)

    if start > end or start >= size:
        response = HttpResponse(status=416)
        response["Content-Range"] = f"bytes */{size}"
        return response

    end = min(end, size - 1)
    length = end - start + 1

    with open(path, "rb") as f:
        f.seek(start)
        data = f.read(length)

    response = HttpResponse(data, content_type=content_type, status=206)
    response["Content-Range"] = f"bytes {start}-{end}/{size}"
    response["Accept-Ranges"] = "bytes"
    response["Content-Length"] = length
    return response


@login_required
def file_rename(request, pk):
    file_obj = get_object_or_404(File, pk=pk)
    if not _can_write_file(file_obj, request.user):
        messages.error(request, "Нет прав на переименование.")
        return _file_redirect(file_obj)
    if request.method == "POST":
        name = request.POST.get("name", "").strip()
        if name:
            file_obj.name = name
            file_obj.save()
            messages.success(request, "Файл переименован.")
        return _file_redirect(file_obj)
    return render(request, "file_server/file_rename.html", {"file": file_obj})


def _file_redirect(file_obj):
    """Куда вернуться после действия с файлом."""
    if file_obj.folder_id:
        return redirect("file_server:folder_detail", pk=file_obj.folder_id)
    return redirect("file_server:index")


def _move_to_trash(file_obj, user):
    file_obj.deleted_at = timezone.now()
    file_obj.deleted_by = user
    file_obj.save(update_fields=["deleted_at", "deleted_by"])


@login_required
def file_delete(request, pk):
    file_obj = get_object_or_404(File, pk=pk)
    if not _can_write_file(file_obj, request.user):
        messages.error(request, "Нет прав на удаление.")
        return _file_redirect(file_obj)
    _move_to_trash(file_obj, request.user)
    messages.success(request, f"Файл «{file_obj.name}» перемещён в корзину.")
    return _file_redirect(file_obj)


@login_required
def trash(request):
    if _is_admin(request.user):
        files = File.objects.filter(deleted_at__isnull=False)
    else:
        files = File.objects.filter(
            deleted_at__isnull=False, deleted_by=request.user
        )
    return render(request, "file_server/trash.html", {"files": files})


@login_required
def file_restore(request, pk):
    file_obj = get_object_or_404(File, pk=pk)
    if not (_is_admin(request.user) or file_obj.deleted_by == request.user):
        messages.error(request, "Нет прав на восстановление.")
        return redirect("file_server:trash")
    file_obj.deleted_at = None
    file_obj.deleted_by = None
    file_obj.save(update_fields=["deleted_at", "deleted_by"])
    messages.success(request, f"Файл «{file_obj.name}» восстановлен.")
    return redirect("file_server:trash")


@login_required
def file_purge(request, pk):
    file_obj = get_object_or_404(File, pk=pk)
    if not (_is_admin(request.user) or file_obj.deleted_by == request.user):
        messages.error(request, "Нет прав на удаление.")
        return redirect("file_server:trash")
    file_obj.delete()  # pre_delete уберёт файл с диска
    messages.success(request, "Файл удалён безвозвратно.")
    return redirect("file_server:trash")


@login_required
def file_link_create(request, pk):
    file_obj = get_object_or_404(File, pk=pk)
    if not _can_read_file(file_obj, request.user):
        raise Http404("Нет доступа к файлу")
    if file_obj.is_deleted:
        raise Http404("Файл в корзине")

    if request.method == "POST":
        expires_days = request.POST.get("expires_days", "").strip()
        expires_at = None
        if expires_days:
            try:
                expires_at = timezone.now() + timedelta(days=int(expires_days))
            except ValueError:
                messages.error(request, "Некорректный срок действия.")
                return _file_redirect(file_obj)
        link = PublicLink.objects.create(
            file=file_obj, created_by=request.user, expires_at=expires_at
        )
        url = request.build_absolute_uri(reverse("file_server:public_link", args=[link.token]))
        messages.success(request, f"Ссылка создана: {url}")
        return _file_redirect(file_obj)

    return render(request, "file_server/link_form.html", {"file": file_obj})


@csrf_exempt
def public_link(request, token):
    """Публичная ссылка — доступ без авторизации."""
    link = get_object_or_404(PublicLink, token=token)
    if link.is_expired:
        raise Http404("Ссылка истекла")
    file_obj = link.file
    if file_obj.is_deleted:
        raise Http404("Файл удалён")
    path = _storage_path(file_obj.storage_name)
    if not os.path.exists(path):
        raise Http404("Файл отсутствует на диске")
    return _serve_file(file_obj, request, attachment=True)


@login_required
def search(request):
    q = request.GET.get("q", "").strip()
    results = []
    if q:
        if _is_admin(request.user):
            results = File.objects.filter(
                name__icontains=q, deleted_at__isnull=True
            )
        else:
            visible_folders = list(_visible_folders(request.user))
            if visible_folders:
                results = File.objects.filter(
                    folder__in=visible_folders,
                    name__icontains=q,
                    deleted_at__isnull=True,
                )
    return render(request, "file_server/search.html", {"query": q, "results": results})
