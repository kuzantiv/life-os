from django import forms

from .models import Song, Setlist, KaraokeBar, Category


class SongForm(forms.ModelForm):
    class Meta:
        model = Song
        fields = [
            "title",
            "artist",
            "lyrics",
            "video_url",
            "key",
            "difficulty",
            "rating",
            "is_private",
            "categories",
            "bars",
        ]
        widgets = {
            "title": forms.TextInput(attrs={"class": "form-control"}),
            "artist": forms.TextInput(attrs={"class": "form-control"}),
            "lyrics": forms.Textarea(
                attrs={"class": "form-control", "rows": 10}
            ),
            "video_url": forms.URLInput(attrs={"class": "form-control"}),
            "key": forms.TextInput(attrs={"class": "form-control"}),
            "difficulty": forms.Select(attrs={"class": "form-control"}),
            "rating": forms.Select(attrs={"class": "form-control"}),
            "is_private": forms.CheckboxInput(attrs={"class": "form-check-input"}),
            "categories": forms.CheckboxSelectMultiple(),
            "bars": forms.CheckboxSelectMultiple(),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["categories"].queryset = Category.objects.all()
        self.fields["bars"].queryset = KaraokeBar.objects.all()
        self.fields["categories"].label = "Категории"
        self.fields["bars"].label = "Караоке-бары, где есть песня"


class CatalogSongForm(forms.ModelForm):
    """Форма для песен-заготовок каталога (без видимости — всегда общие)."""

    class Meta:
        model = Song
        fields = [
            "title",
            "artist",
            "lyrics",
            "video_url",
            "key",
            "difficulty",
            "rating",
            "categories",
            "bars",
        ]
        widgets = {
            "title": forms.TextInput(attrs={"class": "form-control"}),
            "artist": forms.TextInput(attrs={"class": "form-control"}),
            "lyrics": forms.Textarea(
                attrs={"class": "form-control", "rows": 10}
            ),
            "video_url": forms.URLInput(attrs={"class": "form-control"}),
            "key": forms.TextInput(attrs={"class": "form-control"}),
            "difficulty": forms.Select(attrs={"class": "form-control"}),
            "rating": forms.Select(attrs={"class": "form-control"}),
            "categories": forms.CheckboxSelectMultiple(),
            "bars": forms.CheckboxSelectMultiple(),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["categories"].queryset = Category.objects.all()
        self.fields["bars"].queryset = KaraokeBar.objects.all()
        self.fields["categories"].label = "Категории"
        self.fields["bars"].label = "Караоке-бары, где есть песня"


class SetlistForm(forms.ModelForm):
    class Meta:
        model = Setlist
        fields = ["name", "description", "is_private", "songs"]
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control"}),
            "description": forms.TextInput(attrs={"class": "form-control"}),
            "is_private": forms.CheckboxInput(attrs={"class": "form-check-input"}),
            "songs": forms.CheckboxSelectMultiple(),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["songs"].queryset = Song.objects.all()
        self.fields["songs"].label = "Песни"


class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ["name", "category_type", "icon"]
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control"}),
            "category_type": forms.Select(attrs={"class": "form-control"}),
            "icon": forms.TextInput(attrs={"class": "form-control"}),
        }


class KaraokeBarForm(forms.ModelForm):
    class Meta:
        model = KaraokeBar
        fields = ["name", "address"]
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control"}),
            "address": forms.TextInput(attrs={"class": "form-control"}),
        }
