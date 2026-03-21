from django.contrib.auth import login, authenticate
from django.contrib.auth.decorators import login_required
from django.db.models import Sum

from .forms import ExpenseForm, RegistrationForm
from .models import Expense


@login_required
def expense_list(request):
    expenses = Expense.objects.filter(user=request.user)

    # Статистика
    total_spent = expenses.aggregate(total=Sum("amount"))["total"] or 0
    total_cashback = expenses.aggregate(total=Sum("cashback"))["total"] or 0
    net_spent = total_spent - total_cashback

    # По категориям
    by_category = (
        expenses.values("category")
        .annotate(total=Sum("amount"), cashback=Sum("cashback"))
        .order_by("-total")
    )

    context = {
        "expenses": expenses,
        "total_spent": total_spent,
        "total_cashback": total_cashback,
        "net_spent": net_spent,
        "by_category": by_category,
        "form": ExpenseForm(),
    }
    return render(request, "expenses/list.html", context)


@login_required
def add_expense(request):
    tags = Tag.objects.all()  # получаем все теги

    if request.method == "POST":
        form = ExpenseForm(request.POST)
        if form.is_valid():
            expense = form.save(commit=False)
            expense.user = request.user
            expense.save()
            form.save_m2m()  # ВАЖНО для ManyToMany полей!
            messages.success(request, "Расход успешно добавлен!")
            return redirect("expense_list")
    else:
        form = ExpenseForm()

    return render(
        request,
        "expenses/add.html",
        {
            "form": form,
            "tags": tags,  # передаем теги в шаблон
        },
    )


@login_required
def edit_expense(request, pk):
    expense = get_object_or_404(Expense, pk=pk, user=request.user)
    tags = Tag.objects.all()  # получаем все теги

    if request.method == "POST":
        form = ExpenseForm(request.POST, instance=expense)
        if form.is_valid():
            form.save()
            messages.success(request, "Расход обновлен!")
            return redirect("expense_list")
    else:
        form = ExpenseForm(instance=expense)

    return render(
        request,
        "expenses/edit.html",
        {
            "form": form,
            "expense": expense,
            "tags": tags,  # передаем теги
        },
    )


@login_required
def delete_expense(request, pk):
    expense = get_object_or_404(Expense, pk=pk, user=request.user)
    if request.method == "POST":
        expense.delete()
        messages.success(request, "Расход удален!")
        return redirect("expense_list")

    # Если GET запрос - показываем форму подтверждения
    return render(request, "expenses/delete.html", {"expense": expense})


def stats_view(request):
    if not request.user.is_authenticated:
        return redirect("login")

    expenses = Expense.objects.filter(user=request.user)

    # Общая статистика
    total_stats = expenses.aggregate(
        total_spent=Sum("amount"), total_cashback=Sum("cashback")
    )

    total_spent = total_stats["total_spent"] or 0
    total_cashback = total_stats["total_cashback"] or 0

    # Ежемесячная статистика
    monthly_stats = (
        expenses.extra({"month": "strftime('%%Y-%%m', date)"})
        .values("month")
        .annotate(monthly_spent=Sum("amount"), monthly_cashback=Sum("cashback"))
        .order_by("-month")[:6]
    )

    context = {
        "total_spent": total_spent,
        "total_cashback": total_cashback,
        "net_spent": total_spent - total_cashback,
        "monthly_stats": monthly_stats,
    }

    return render(request, "expenses/stats.html", context)


def register(request):
    if request.method == "POST":
        form = RegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()

            # Автоматически входим после регистрации
            username = form.cleaned_data.get("username")
            password = form.cleaned_data.get("password1")
            user = authenticate(username=username, password=password)

            if user is not None:
                login(request, user)
                messages.success(request, f"Добро пожаловать, {username}!")
                return redirect("expense_list")
    else:
        form = RegistrationForm()

    return render(request, "registration/register.html", {"form": form})


from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .models import Tag


@login_required
def tag_list(request):
    """Список всех тегов"""
    tags = Tag.objects.all().order_by("name")
    return render(request, "expenses/tag_list.html", {"tags": tags})


@login_required
def add_tag(request):
    """Добавить тег"""
    if request.method == "POST":
        name = request.POST.get("name", "").strip()
        color = request.POST.get("color", "#6c757d")

        if name:
            tag, created = Tag.objects.get_or_create(
                name=name, defaults={"color": color}
            )
            if created:
                messages.success(request, f'Тег "{name}" добавлен')
            else:
                messages.info(request, f'Тег "{name}" уже существует')
        else:
            messages.error(request, "Введите название тега")

        return redirect("tag_list")

    return render(request, "expenses/add_tag.html")


@login_required
def delete_tag(request, tag_id):
    """Удалить тег"""
    tag = get_object_or_404(Tag, id=tag_id)

    # Проверяем, используется ли тег
    used_count = tag.expense_set.count()

    if request.method == "POST":
        if used_count == 0:
            tag.delete()
            messages.success(request, f'Тег "{tag.name}" удален')
        else:
            messages.error(
                request, f'Тег "{tag.name}" используется в {used_count} расходах'
            )

        return redirect("tag_list")

    return render(
        request, "expenses/delete_tag.html", {"tag": tag, "used_count": used_count}
    )


@login_required
def edit_tag(request, tag_id):
    """Редактировать тег"""
    tag = get_object_or_404(Tag, id=tag_id)

    if request.method == "POST":
        name = request.POST.get("name", "").strip()
        color = request.POST.get("color", "#6c757d")

        if name:
            if Tag.objects.filter(name=name).exclude(id=tag.id).exists():
                messages.error(request, f'Тег с именем "{name}" уже существует')
            else:
                tag.name = name
                tag.color = color
                tag.save()
                messages.success(request, "Тег обновлен")
        else:
            messages.error(request, "Введите название тега")

        return redirect("tag_list")

    return render(request, "expenses/edit_tag.html", {"tag": tag})


@login_required
def profile_view(request):
    """Страница профиля пользователя"""
    from telegram_bot.models import TelegramUser

    telegram_user, created = TelegramUser.objects.get_or_create(user=request.user)
    link_code = telegram_user.link_code

    return render(
        request,
        "expenses/profile.html",
        {
            "telegram_user": telegram_user,
            "link_code": link_code,
        },
    )
