from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render

from .forms import CatalogSongForm, CategoryForm, KaraokeBarForm, SetlistForm, SongForm
from .karaoke_io import (
    FIELDS,
    SongImporter,
    build_template_csv,
    export_songs_csv,
    parse_buffer,
    parse_csv,
    parse_xlsx,
)
from .models import Category, KaraokeBar, Setlist, Song


@login_required
def song_list(request):
    """Мои песни: только личные записи пользователя."""
    songs = Song.objects.filter(user=request.user).select_related("user")
    category_filter = request.GET.get("category")
    bar_filter = request.GET.get("bar")
    search = request.GET.get("q", "").strip()

    if category_filter:
        songs = songs.filter(categories__id=category_filter)
    if bar_filter:
        songs = songs.filter(bars__id=bar_filter)
    if search:
        songs = songs.filter(
            Q(title__icontains=search) | Q(artist__icontains=search)
        )

    categories = Category.objects.all()
    bars = KaraokeBar.objects.all()

    context = {
        "songs": songs.distinct(),
        "categories": categories,
        "bars": bars,
        "selected_category": category_filter,
        "selected_bar": bar_filter,
        "search": search,
    }
    return render(request, "kuzantiv_karaoke/song_list.html", context)


@login_required
def catalog_list(request):
    """Каталог заготовок: общие песни, которые можно скопировать себе."""
    songs = Song.objects.filter(is_catalog=True).prefetch_related("categories", "bars")
    category_filter = request.GET.get("category")
    bar_filter = request.GET.get("bar")
    search = request.GET.get("q", "").strip()

    if category_filter:
        songs = songs.filter(categories__id=category_filter)
    if bar_filter:
        songs = songs.filter(bars__id=bar_filter)
    if search:
        songs = songs.filter(
            Q(title__icontains=search) | Q(artist__icontains=search)
        )

    songs = songs.distinct()

    own_titles = set(
        Song.objects.filter(user=request.user).values_list("title", "artist")
    )

    for song in songs:
        song.has_copy = (song.title, song.artist) in own_titles

    categories = Category.objects.all()
    bars = KaraokeBar.objects.all()

    context = {
        "songs": songs,
        "categories": categories,
        "bars": bars,
        "selected_category": category_filter,
        "selected_bar": bar_filter,
        "search": search,
        "own_titles": own_titles,
    }
    return render(request, "kuzantiv_karaoke/catalog.html", context)


@login_required
def add_to_my_songs(request, pk):
    """Скопировать заготовку из каталога в личный список."""
    if request.method != "POST":
        return redirect("karaoke:karaoke_catalog_list")

    song = get_object_or_404(Song, pk=pk, is_catalog=True)
    already = Song.objects.filter(
        user=request.user, title=song.title, artist=song.artist
    ).exists()
    if already:
        messages.info(request, f"«{song.title}» уже есть в вашем списке.")
        return redirect("karaoke:karaoke_catalog_list")

    copy = Song.objects.create(
        user=request.user,
        title=song.title,
        artist=song.artist,
        lyrics=song.lyrics,
        video_url=song.video_url,
        key=song.key,
        difficulty=song.difficulty,
        rating=song.rating,
        is_private=False,
        is_catalog=False,
    )
    copy.categories.set(song.categories.all())
    copy.bars.set(song.bars.all())
    messages.success(request, f"«{song.title}» добавлена в ваш список!")
    return redirect("karaoke:karaoke_song_detail", pk=copy.pk)


@login_required
def add_catalog_song(request):
    if request.method == "POST":
        form = CatalogSongForm(request.POST)
        if form.is_valid():
            song = form.save(commit=False)
            song.user = None
            song.is_catalog = True
            song.is_private = False
            song.save()
            form.save_m2m()
            messages.success(request, f"Песня «{song.title}» добавлена в каталог!")
            return redirect("karaoke:karaoke_catalog_detail", pk=song.pk)
    else:
        form = CatalogSongForm()
    return render(request, "kuzantiv_karaoke/catalog_form.html", {"form": form, "mode": "add"})


@login_required
def edit_catalog_song(request, pk):
    song = get_object_or_404(Song, pk=pk, is_catalog=True)
    if request.method == "POST":
        form = CatalogSongForm(request.POST, instance=song)
        if form.is_valid():
            form.save()
            messages.success(request, "Песня в каталоге обновлена.")
            return redirect("karaoke:karaoke_catalog_detail", pk=song.pk)
    else:
        form = CatalogSongForm(instance=song)
    return render(request, "kuzantiv_karaoke/catalog_form.html", {"form": form, "mode": "edit", "song": song})


@login_required
def delete_catalog_song(request, pk):
    song = get_object_or_404(Song, pk=pk, is_catalog=True)
    if request.method == "POST":
        song.delete()
        messages.success(request, "Песня удалена из каталога.")
        return redirect("karaoke:karaoke_catalog_list")
    return render(request, "kuzantiv_karaoke/catalog_confirm_delete.html", {"song": song})


@login_required
def catalog_song_detail(request, pk):
    song = get_object_or_404(Song, pk=pk, is_catalog=True)
    return render(
        request,
        "kuzantiv_karaoke/catalog_detail.html",
        {"song": song, "bars": song.bars.all()},
    )


@login_required
def song_detail(request, pk):
    song = get_object_or_404(Song, pk=pk)
    if song.is_private and song.user != request.user:
        messages.error(request, "У вас нет доступа к этой песне.")
        return redirect("karaoke:karaoke_song_list")
    return render(
        request,
        "kuzantiv_karaoke/song_detail.html",
        {"song": song, "bars": song.bars.all()},
    )


@login_required
def song_sing(request, pk):
    """Режим пения: текст крупным шрифтом."""
    song = get_object_or_404(Song, pk=pk)
    if song.is_private and song.user != request.user:
        messages.error(request, "У вас нет доступа к этой песне.")
        return redirect("karaoke:karaoke_song_list")
    return render(request, "kuzantiv_karaoke/song_sing.html", {"song": song})


@login_required
def add_song(request):
    if request.method == "POST":
        form = SongForm(request.POST)
        if form.is_valid():
            song = form.save(commit=False)
            song.user = request.user
            song.save()
            form.save_m2m()
            messages.success(request, f"Песня «{song.title}» добавлена!")
            return redirect("karaoke:karaoke_song_detail", pk=song.pk)
    else:
        form = SongForm()
    return render(request, "kuzantiv_karaoke/song_form.html", {"form": form, "mode": "add"})


@login_required
def edit_song(request, pk):
    song = get_object_or_404(Song, pk=pk, user=request.user)
    if request.method == "POST":
        form = SongForm(request.POST, instance=song)
        if form.is_valid():
            form.save()
            messages.success(request, "Песня обновлена.")
            return redirect("karaoke:karaoke_song_detail", pk=song.pk)
    else:
        form = SongForm(instance=song)
    return render(request, "kuzantiv_karaoke/song_form.html", {"form": form, "mode": "edit", "song": song})


@login_required
def delete_song(request, pk):
    song = get_object_or_404(Song, pk=pk, user=request.user)
    if request.method == "POST":
        song.delete()
        messages.success(request, "Песня удалена.")
        return redirect("karaoke:karaoke_song_list")
    return render(request, "kuzantiv_karaoke/song_confirm_delete.html", {"song": song})


@login_required
def category_list(request):
    categories = Category.objects.all()
    return render(request, "kuzantiv_karaoke/category_list.html", {"categories": categories})


@login_required
def add_category(request):
    if request.method == "POST":
        form = CategoryForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Категория добавлена.")
            return redirect("karaoke:karaoke_category_list")
    else:
        form = CategoryForm()
    return render(request, "kuzantiv_karaoke/category_form.html", {"form": form, "mode": "add"})


@login_required
def edit_category(request, pk):
    category = get_object_or_404(Category, pk=pk)
    if request.method == "POST":
        form = CategoryForm(request.POST, instance=category)
        if form.is_valid():
            form.save()
            messages.success(request, "Категория обновлена.")
            return redirect("karaoke:karaoke_category_list")
    else:
        form = CategoryForm(instance=category)
    return render(request, "kuzantiv_karaoke/category_form.html", {"form": form, "mode": "edit", "category": category})


@login_required
def delete_category(request, pk):
    category = get_object_or_404(Category, pk=pk)
    if request.method == "POST":
        category.delete()
        messages.success(request, "Категория удалена.")
        return redirect("karaoke:karaoke_category_list")
    return render(request, "kuzantiv_karaoke/category_confirm_delete.html", {"category": category})


@login_required
def bar_list(request):
    bars = KaraokeBar.objects.all()
    return render(request, "kuzantiv_karaoke/bar_list.html", {"bars": bars})


@login_required
def add_bar(request):
    if request.method == "POST":
        form = KaraokeBarForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Бар добавлен.")
            return redirect("karaoke:karaoke_bar_list")
    else:
        form = KaraokeBarForm()
    return render(request, "kuzantiv_karaoke/bar_form.html", {"form": form, "mode": "add"})


@login_required
def edit_bar(request, pk):
    bar = get_object_or_404(KaraokeBar, pk=pk)
    if request.method == "POST":
        form = KaraokeBarForm(request.POST, instance=bar)
        if form.is_valid():
            form.save()
            messages.success(request, "Бар обновлен.")
            return redirect("karaoke:karaoke_bar_list")
    else:
        form = KaraokeBarForm(instance=bar)
    return render(request, "kuzantiv_karaoke/bar_form.html", {"form": form, "mode": "edit", "bar": bar})


@login_required
def delete_bar(request, pk):
    bar = get_object_or_404(KaraokeBar, pk=pk)
    if request.method == "POST":
        bar.delete()
        messages.success(request, "Бар удален.")
        return redirect("karaoke:karaoke_bar_list")
    return render(request, "kuzantiv_karaoke/bar_confirm_delete.html", {"bar": bar})


@login_required
def setlist_list(request):
    setlists = Setlist.objects.filter(
        Q(is_private=False) | Q(user=request.user)
    ).select_related("user")
    return render(request, "kuzantiv_karaoke/setlist_list.html", {"setlists": setlists})


@login_required
def setlist_detail(request, pk):
    setlist = get_object_or_404(Setlist, pk=pk)
    if setlist.is_private and setlist.user != request.user:
        messages.error(request, "У вас нет доступа к этому набору.")
        return redirect("karaoke:karaoke_setlist_list")
    return render(request, "kuzantiv_karaoke/setlist_detail.html", {"setlist": setlist})


@login_required
def add_setlist(request):
    if request.method == "POST":
        form = SetlistForm(request.POST)
        if form.is_valid():
            setlist = form.save(commit=False)
            setlist.user = request.user
            setlist.save()
            form.save_m2m()
            messages.success(request, f"Набор «{setlist.name}» создан!")
            return redirect("karaoke:karaoke_setlist_detail", pk=setlist.pk)
    else:
        form = SetlistForm()
    return render(request, "kuzantiv_karaoke/setlist_form.html", {"form": form, "mode": "add"})


@login_required
def edit_setlist(request, pk):
    setlist = get_object_or_404(Setlist, pk=pk, user=request.user)
    if request.method == "POST":
        form = SetlistForm(request.POST, instance=setlist)
        if form.is_valid():
            form.save()
            messages.success(request, "Набор обновлен.")
            return redirect("karaoke:karaoke_setlist_detail", pk=setlist.pk)
    else:
        form = SetlistForm(instance=setlist)
    return render(request, "kuzantiv_karaoke/setlist_form.html", {"form": form, "mode": "edit", "setlist": setlist})


@login_required
def delete_setlist(request, pk):
    setlist = get_object_or_404(Setlist, pk=pk, user=request.user)
    if request.method == "POST":
        setlist.delete()
        messages.success(request, "Набор удален.")
        return redirect("karaoke:karaoke_setlist_list")
    return render(request, "kuzantiv_karaoke/setlist_confirm_delete.html", {"setlist": setlist})


@login_required
def export_songs(request):
    """Экспорт своих песен в CSV."""
    songs = Song.objects.filter(user=request.user).prefetch_related("categories")
    content = export_songs_csv(songs)

    response = HttpResponse(content, content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = 'attachment; filename="my_songs.csv"'
    response["Content-Encoding"] = "utf-8"
    response.write("\ufeff")
    return response


@login_required
def download_template(request):
    """Скачать шаблон CSV для заполнения."""
    content = build_template_csv()
    response = HttpResponse(content, content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = 'attachment; filename="karaoke_template.csv"'
    response.write("\ufeff")
    return response


@login_required
def import_songs(request):
    """Импорт песен из CSV/XLSX или буфера обмена."""
    context = {"fields": FIELDS}

    if request.method == "POST":
        # Шаг 2: подтверждение с ручным маппингом
        if request.POST.get("confirm"):
            stored = request.session.get("karaoke_import_data")
            if not stored:
                messages.error(request, "Сессия импорта истекла. Начните заново.")
                return redirect("karaoke:karaoke_import")

            mapping = {}
            for field, _ in FIELDS:
                selected = request.POST.get(f"map_{field}")
                if selected:
                    mapping[field] = selected

            importer = SongImporter(request.user)
            if stored.get("is_buffer"):
                importer.mapping = mapping
                importer.rows = []
                for i, data in enumerate(stored["rows"], start=2):
                    row_data = dict(data)
                    for field in ("artist", "title"):
                        if field not in row_data:
                            row_data[field] = ""
                    importer.rows.append(importer._make_row(i, row_data))
            else:
                importer.load_from_mapping(stored["headers"], stored["rows"], mapping)
            saved = importer.save()
            request.session.pop("karaoke_import_data", None)
            messages.success(request, f"Импортировано песен: {saved}")
            return redirect("karaoke:karaoke_song_list")

        # Шаг 1: разбор источника
        importer = SongImporter(request.user)
        source = request.POST.get("source", "file")

        if source == "buffer":
            text = request.POST.get("buffer_text", "")
            if not text.strip():
                messages.error(request, "Вставьте текст со списком песен.")
                return render(request, "kuzantiv_karaoke/import.html", context)
            headers, rows_data, mapping = parse_buffer(text)
            request.session["karaoke_import_data"] = {
                "headers": headers,
                "rows": rows_data,
                "is_buffer": True,
            }
            importer.mapping = mapping
            importer.rows = []
            for i, data in enumerate(rows_data, start=2):
                importer.rows.append(importer._make_row(i, data))
            context["source_type"] = "buffer"
            context["headers"] = ["artist", "title"]

        else:
            if "csv_file" not in request.FILES:
                messages.error(request, "Выберите файл.")
                return render(request, "kuzantiv_karaoke/import.html", context)

            file = request.FILES["csv_file"]
            content = file.read()
            name = (file.name or "").lower()

            try:
                if name.endswith((".xlsx", ".xls")):
                    headers, raw_rows = parse_xlsx(content)
                else:
                    delimiter = request.POST.get("delimiter", ",")
                    encoding = request.POST.get("encoding", "utf-8")
                    headers, raw_rows = parse_csv(content, encoding, delimiter)
            except Exception as e:
                messages.error(request, f"Не удалось прочитать файл: {e}")
                return render(request, "kuzantiv_karaoke/import.html", context)

            if not headers or raw_rows is None:
                messages.error(request, "Файл пуст или имеет неверный формат.")
                return render(request, "kuzantiv_karaoke/import.html", context)

            if not importer.load(headers, raw_rows):
                messages.error(request, " ".join(importer.errors))
                context["headers"] = headers
                context["raw_rows"] = raw_rows[:3]
                context["auto_mapping"] = importer.mapping
                return render(request, "kuzantiv_karaoke/import.html", context)

            request.session["karaoke_import_data"] = {
                "headers": headers,
                "rows": raw_rows,
            }
            context["source_type"] = "file"
            context["headers"] = headers

        valid = [r for r in importer.rows if r.is_valid]
        invalid = [r for r in importer.rows if not r.is_valid]
        context.update(
            {
                "valid_rows": valid,
                "invalid_rows": invalid,
                "total": len(importer.rows),
                "valid_count": len(valid),
                "invalid_count": len(invalid),
                "mapping": importer.mapping,
                "confirm_mode": True,
            }
        )
        return render(request, "kuzantiv_karaoke/import.html", context)

    return render(request, "kuzantiv_karaoke/import.html", context)


@login_required
def find_video(request, pk):
    """Поиск караоке-видео на YouTube для песни."""
    song = get_object_or_404(Song, pk=pk)

    if request.method == "POST":
        video_url = request.POST.get("video_url", "").strip()
        if video_url:
            song.video_url = video_url
            song.save(update_fields=["video_url"])
            messages.success(request, "Ссылка на видео сохранена!")
            return redirect("karaoke:karaoke_song_detail", pk=song.pk)

    from .youtube import search_youtube

    results = search_youtube(song.artist, song.title)
    return render(
        request,
        "kuzantiv_karaoke/find_video.html",
        {"song": song, "results": results, "has_results": bool(results)},
    )
