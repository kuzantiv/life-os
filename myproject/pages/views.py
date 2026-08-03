from django.shortcuts import render

from .defaults import ensure_default_projects
from .models import Project


def home(request):
    ensure_default_projects()
    projects = Project.objects.filter(is_published=True)
    return render(request, "pages/home.html", {"projects": projects})


def welcome(request):
    context = {
        "title": "Приветствие",
        "message": "Добро пожаловать в наш проект!",
        "features": ["Быстро", "Надежно", "Просто"],
    }
    return render(request, "pages/welcome.html", context)
