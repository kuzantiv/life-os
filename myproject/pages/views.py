from django.shortcuts import render


def home(request):
    return render(request, 'pages/home.html', {
        'title': 'Трекер расходов',
        'user': request.user
    })


def welcome(request):
    context = {
        'title': 'Приветствие',
        'message': 'Добро пожаловать в наш проект!',
        'features': ['Быстро', 'Надежно', 'Просто']
    }
    return render(request, 'pages/welcome.html', context)

