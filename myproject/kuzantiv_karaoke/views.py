from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render

from .forms import CategoryForm, KaraokeBarForm, SetlistForm, SongForm
from .models import Category, KaraokeBar, Setlist, Song


def _visible_songs(user):
    """Общие песни + свои (для залогиненного пользователя)."""
    if user.is_authenticated:
        return Song.objects.filter(Q(is_private=False) | Q(user=user))
    return Song.objects.filter(is_private=False)


@login_required
def song_list(request):
    songs = _visible_songs(request.user).select_related("user")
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
