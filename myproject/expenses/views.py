from django.contrib.auth import login, authenticate
from django.contrib.auth.decorators import login_required
from django.db.models import Sum
from django.db import models
from django.http import JsonResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from datetime import datetime, timedelta

from .forms import ExpenseForm, RegistrationForm, IncomeForm, IncomeSourceForm
from .models import Expense, Tag, Income, IncomeSource, UserProfile


DEFAULT_INCOME_SOURCES = [
    ("💰 Зарплата", "#28a745"),
    ("💵 Подработка", "#17a2b8"),
    ("🎁 Подарок", "#ffc107"),
    ("📈 Инвестиции", "#6c757d"),
    ("🏠 Аренда", "#6610f2"),
]


def create_default_income_sources(user):
    """Создать источники доходов по умолчанию"""
    for name, color in DEFAULT_INCOME_SOURCES:
        IncomeSource.objects.get_or_create(
            user=user,
            name=name.split()[0],
            defaults={"icon": name.split()[0], "color": color},
        )


@login_required
def income_list(request):
    """Список доходов"""
    incomes = Income.objects.filter(user=request.user).select_related("source")

    total_income = incomes.aggregate(total=Sum("amount"))["total"] or 0

    by_source = (
        incomes.values("source__id", "source__name", "source__icon", "source__color")
        .annotate(total=Sum("amount"))
        .order_by("-total")
    )

    sources = IncomeSource.objects.filter(
        models.Q(user=request.user) | models.Q(user__isnull=True)
    ).distinct()

    context = {
        "incomes": incomes,
        "total_income": total_income,
        "by_source": by_source,
        "form": IncomeForm(user=request.user),
        "sources": sources,
    }
    return render(request, "expenses/income_list.html", context)


@login_required
def add_income(request):
    """Добавить доход"""
    if request.method == "POST":
        form = IncomeForm(request.POST, user=request.user)
        if form.is_valid():
            income = form.save(commit=False)
            income.user = request.user
            income.save()
            
            profile, _ = UserProfile.objects.get_or_create(user=request.user)
            profile.add_experience(15)
            profile.check_and_update_streak()
            
            messages.success(request, "Доход успешно добавлен!")
            return redirect("income_list")
    else:
        form = IncomeForm(user=request.user)

    sources = IncomeSource.objects.filter(
        models.Q(user=request.user) | models.Q(user__isnull=True)
    ).distinct()

    return render(
        request,
        "expenses/add_income.html",
        {"form": form, "sources": sources},
    )


@login_required
def edit_income(request, pk):
    """Редактировать доход"""
    income = get_object_or_404(Income, pk=pk, user=request.user)

    if request.method == "POST":
        form = IncomeForm(request.POST, instance=income, user=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, "Доход обновлен!")
            return redirect("income_list")
    else:
        form = IncomeForm(instance=income, user=request.user)

    sources = IncomeSource.objects.filter(
        models.Q(user=request.user) | models.Q(user__isnull=True)
    ).distinct()

    return render(
        request,
        "expenses/edit_income.html",
        {"form": form, "income": income, "sources": sources},
    )


@login_required
def delete_income(request, pk):
    """Удалить доход"""
    income = get_object_or_404(Income, pk=pk, user=request.user)
    if request.method == "POST":
        income.delete()
        messages.success(request, "Доход удален!")
        return redirect("income_list")
    return render(request, "expenses/delete_income.html", {"income": income})


@login_required
def income_source_list(request):
    """Список источников доходов"""
    sources = IncomeSource.objects.filter(user=request.user).order_by("name")
    return render(request, "expenses/income_source_list.html", {"sources": sources})


@login_required
def add_income_source(request):
    """Добавить источник дохода"""
    if request.method == "POST":
        form = IncomeSourceForm(request.POST)
        if form.is_valid():
            source = form.save(commit=False)
            source.user = request.user
            source.save()
            messages.success(request, f'Источник "{source.name}" добавлен')
            return redirect("income_source_list")
    else:
        form = IncomeSourceForm()

    return render(request, "expenses/add_income_source.html", {"form": form})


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
    tags = Tag.objects.all()

    if request.method == "POST":
        form = ExpenseForm(request.POST)
        if form.is_valid():
            expense = form.save(commit=False)
            expense.user = request.user
            expense.save()
            form.save_m2m()
            
            profile, _ = UserProfile.objects.get_or_create(user=request.user)
            profile.add_experience(10)
            profile.check_and_update_streak()
            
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
            create_default_income_sources(user)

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


def get_date_range(period, date_from=None, date_to=None):
    today = datetime.now().date()

    if period == "today":
        return today, today
    elif period == "week":
        start = today - timedelta(days=today.weekday())
        return start, today
    elif period == "month":
        start = today.replace(day=1)
        return start, today
    elif period == "year":
        start = today.replace(month=1, day=1)
        return start, today
    elif period == "custom" and date_from and date_to:
        return date_from, date_to
    else:
        return None, None


@login_required
def stats_api(request):
    period = request.GET.get("period", "all")
    category = request.GET.get("category", "")
    payment = request.GET.get("payment", "")
    date_from_str = request.GET.get("date_from", "")
    date_to_str = request.GET.get("date_to", "")

    expenses = Expense.objects.filter(user=request.user)

    if period != "all":
        if period == "custom":
            if date_from_str and date_to_str:
                date_from = datetime.strptime(date_from_str, "%Y-%m-%d").date()
                date_to = datetime.strptime(date_to_str, "%Y-%m-%d").date()
            else:
                date_from, date_to = None, None
        else:
            date_from, date_to = get_date_range(period)

        if date_from and date_to:
            expenses = expenses.filter(date__gte=date_from, date__lte=date_to)

    if category:
        expenses = expenses.filter(category=category)

    if payment:
        expenses = expenses.filter(payment_method=payment)

    total_spent = expenses.aggregate(total=Sum("amount"))["total"] or 0
    total_cashback = expenses.aggregate(total=Sum("cashback"))["total"] or 0

    by_category = (
        expenses.values("category").annotate(total=Sum("amount")).order_by("-total")
    )

    by_day = (
        expenses.extra({"date": "strftime('%%Y-%%m-%%d', date)"})
        .values("date")
        .annotate(total=Sum("amount"))
        .order_by("date")
    )

    by_month = (
        expenses.extra({"month": "strftime('%%Y-%%m', date)"})
        .values("month")
        .annotate(spent=Sum("amount"), cashback=Sum("cashback"))
        .order_by("month")
    )

    expense_list = expenses.order_by("-date").values(
        "date", "item", "category", "amount", "cashback", "payment_method"
    )

    return JsonResponse(
        {
            "total_spent": float(total_spent),
            "total_cashback": float(total_cashback),
            "net_spent": float(total_spent - total_cashback),
            "expense_count": expenses.count(),
            "by_category": list(by_category),
            "by_day": list(by_day),
            "by_month": list(by_month),
            "expenses": [
                {
                    "date": e["date"].strftime("%d.%m.%Y")
                    if hasattr(e["date"], "strftime")
                    else str(e["date"]),
                    "item": e["item"],
                    "category": e["category"],
                    "amount": float(e["amount"]),
                    "cashback": float(e["cashback"]) if e["cashback"] else 0,
                    "payment_method": e.get("payment_method", ""),
                }
                for e in expense_list[:50]
            ],
        }
    )


def api_create_test_user(request):
    """Создать тестового пользователя admin/admin123"""
    from django.contrib.auth.models import User

    user, created = User.objects.get_or_create(
        username="admin", defaults={"email": "admin@test.com"}
    )
    if created:
        user.set_password("admin123")
        user.save()

    # Создаем тестовые теги
    tags_data = [
        ("Еда", "#FF6B6B"),
        ("Транспорт", "#4ECDC4"),
        ("Развлечения", "#EF476F"),
        ("Покупки", "#FFD166"),
        ("Счета", "#06D6A0"),
    ]
    for name, color in tags_data:
        Tag.objects.get_or_create(name=name, defaults={"color": color})

    return JsonResponse(
        {
            "success": True,
            "username": user.username,
            "password": "admin123",
            "message": "Пользователь создан"
            if created
            else "Пользователь уже существует",
        }
    )


def api_create_expense(request):
    """Создать тестовый расход"""
    from django.contrib.auth.models import User
    from django.db import connection

    # Проверяем есть ли пользователь
    user = User.objects.filter(username="admin").first()
    if not user:
        return JsonResponse(
            {
                "success": False,
                "error": "Сначала создайте пользователя: /api/test/create-user/",
            }
        )

    # Проверяем есть ли теги
    if not Tag.objects.exists():
        return JsonResponse(
            {
                "success": False,
                "error": "Сначала создайте пользователя для создания тегов",
            }
        )

    expense = Expense.objects.create(
        user=user,
        item=request.GET.get("item", "Тестовый расход"),
        amount=request.GET.get("amount", "100.00"),
        cashback=request.GET.get("cashback", "0"),
        category=request.GET.get("category", "food"),
        payment_method=request.GET.get("payment", "карта"),
    )

    return JsonResponse(
        {
            "success": True,
            "id": expense.id,
            "item": expense.item,
            "amount": float(expense.amount),
        }
    )


def api_list_expenses(request):
    """Список всех расходов"""
    from django.contrib.auth.models import User

    user = User.objects.filter(username="admin").first()
    if not user:
        return JsonResponse({"expenses": [], "message": "Нет пользователя"})

    expenses = Expense.objects.filter(user=user).order_by("-date")[:20]

    return JsonResponse(
        {
            "count": expenses.count(),
            "expenses": [
                {
                    "id": e.id,
                    "item": e.item,
                    "amount": float(e.amount),
                    "cashback": float(e.cashback) if e.cashback else 0,
                    "category": e.category,
                    "payment_method": e.payment_method,
                    "date": e.date.strftime("%Y-%m-%d"),
                }
                for e in expenses
            ],
        }
    )


@login_required
def game_view(request):
    """Страница развития персонажа"""
    profile, created = UserProfile.objects.get_or_create(user=request.user)

    level_names = {
        1: "Обезьянка",
        2: "Шимпанзе",
        3: "Горилла",
        4: "Орангутан",
        5: "Гиббон",
    }

    level_thresholds = {1: 0, 2: 100, 3: 300, 4: 600, 5: 1000}
    next_level = min(profile.level + 1, 5)
    exp_needed = level_thresholds[next_level] - profile.experience
    exp_progress = (
        (
            (profile.experience - level_thresholds[profile.level])
            / (level_thresholds[next_level] - level_thresholds[profile.level])
        )
        * 100
        if next_level > profile.level
        else 100
    )

    context = {
        "profile": profile,
        "level_name": level_names.get(profile.level, "Обезьянка"),
        "next_level_name": level_names.get(next_level, "Гиббон"),
        "exp_needed": max(exp_needed, 0),
        "exp_progress": min(exp_progress, 100),
    }
    return render(request, "expenses/game.html", context)


def api_reset_db(request):
    """Сбросить базу данных"""
    from django.core.management import call_command
    import os

    db_path = os.path.join(os.path.dirname(__file__), "..", "db.sqlite3")
    if os.path.exists(db_path):
        os.remove(db_path)

    call_command("migrate", verbosity=0)

    return JsonResponse({"success": True, "message": "База данных сброшена"})


@login_required
def import_expenses(request):
    """Импорт расходов из CSV"""
    from .csv_import import CSVImporter

    if request.method == "POST":
        if request.POST.get("confirm"):
            import_data = request.session.get("import_expenses_data")
            if not import_data:
                messages.error(request, "Сессия импорта истекла. Загрузите файл заново.")
                return redirect("import_expenses")

            saved = 0
            skipped = 0
            for row_data in import_data.get("rows", []):
                if row_data.get("errors"):
                    skipped += 1
                    continue
                try:
                    _save_expense_from_row(row_data, request.user)
                    saved += 1
                except Exception:
                    skipped += 1

            request.session.pop("import_expenses_data", None)
            messages.success(request, f"Импортировано: {saved}, пропущено: {skipped}")
            return redirect("expense_list")

        if "csv_file" not in request.FILES:
            messages.error(request, "Выберите CSV файл")
            return render(request, "expenses/import_expenses.html", {})

        delimiter = request.POST.get("delimiter", ",")
        encoding = request.POST.get("encoding", "utf-8")

        importer = CSVImporter(
            request.FILES["csv_file"],
            delimiter=delimiter,
            encoding=encoding,
            row_type="expense",
        )

        if not importer.parse():
            for error in importer.errors:
                messages.error(request, str(error))
            return render(request, "expenses/import_expenses.html", {"errors": importer.errors})

        importer.validate()

        valid_rows = [r for r in importer.rows if r.is_valid]
        invalid_rows = [r for r in importer.rows if not r.is_valid]

        request.session["import_expenses_data"] = {
            "rows": [
                {"data": r.data, "errors": r.errors, "row_num": r.row_num}
                for r in importer.rows
            ]
        }

        return render(
            request,
            "expenses/import_expenses.html",
            {
                "valid_rows": valid_rows,
                "invalid_rows": invalid_rows,
                "errors": importer.errors,
                "headers": importer.headers,
                "total": len(importer.rows),
                "valid_count": len(valid_rows),
                "invalid_count": len(invalid_rows),
                "delimiter": delimiter,
                "encoding": encoding,
            },
        )

    return render(request, "expenses/import_expenses.html", {})


def _save_expense_from_row(row_data, user):
    from .csv_import import CSVImporter
    from .models import Expense, Tag

    amount = str(row_data["data"]["amount"]).strip().replace(",", ".")
    date_str = str(row_data["data"]["date"]).strip()
    date = CSVImporter._parse_date(date_str)
    cashback = str(row_data["data"].get("cashback", "0")).strip().replace(",", ".")

    category = str(row_data["data"].get("category", "other")).strip().lower()
    if not category or category not in {k for k, v in Expense.CATEGORY_CHOICES}:
        category = "other"

    expense = Expense.objects.create(
        user=user,
        item=str(row_data["data"]["item"]).strip(),
        amount=float(amount),
        date=date,
        category=category,
        payment_method=str(row_data["data"].get("payment_method", "")).strip(),
        cashback=float(cashback) if cashback else 0,
        comment=str(row_data["data"].get("comment", "")).strip(),
    )

    tags = str(row_data["data"].get("tags", "")).strip()
    if tags:
        import re
        tag_names = [t.strip() for t in re.split(r"[,;|]", tags) if t.strip()]
        for tag_name in tag_names:
            tag, _ = Tag.objects.get_or_create(name=tag_name)
            expense.tags.add(tag)


@login_required
def import_incomes(request):
    """Импорт доходов из CSV"""
    from .csv_import import CSVImporter

    if request.method == "POST":
        if request.POST.get("confirm"):
            import_data = request.session.get("import_incomes_data")
            if not import_data:
                messages.error(request, "Сессия импорта истекла. Загрузите файл заново.")
                return redirect("import_incomes")

            saved = 0
            skipped = 0
            for row_data in import_data.get("rows", []):
                if row_data.get("errors"):
                    skipped += 1
                    continue
                try:
                    _save_income_from_row(row_data, request.user)
                    saved += 1
                except Exception:
                    skipped += 1

            request.session.pop("import_incomes_data", None)
            messages.success(request, f"Импортировано: {saved}, пропущено: {skipped}")
            return redirect("income_list")

        if "csv_file" not in request.FILES:
            messages.error(request, "Выберите CSV файл")
            return render(request, "expenses/import_incomes.html", {})

        delimiter = request.POST.get("delimiter", ",")
        encoding = request.POST.get("encoding", "utf-8")

        importer = CSVImporter(
            request.FILES["csv_file"],
            delimiter=delimiter,
            encoding=encoding,
            row_type="income",
        )

        if not importer.parse():
            for error in importer.errors:
                messages.error(request, str(error))
            return render(request, "expenses/import_incomes.html", {"errors": importer.errors})

        importer.validate()

        valid_rows = [r for r in importer.rows if r.is_valid]
        invalid_rows = [r for r in importer.rows if not r.is_valid]

        request.session["import_incomes_data"] = {
            "rows": [
                {"data": r.data, "errors": r.errors, "row_num": r.row_num}
                for r in importer.rows
            ]
        }

        return render(
            request,
            "expenses/import_incomes.html",
            {
                "valid_rows": valid_rows,
                "invalid_rows": invalid_rows,
                "errors": importer.errors,
                "headers": importer.headers,
                "total": len(importer.rows),
                "valid_count": len(valid_rows),
                "invalid_count": len(invalid_rows),
                "delimiter": delimiter,
                "encoding": encoding,
            },
        )

    return render(request, "expenses/import_incomes.html", {})


def _save_income_from_row(row_data, user):
    from .csv_import import CSVImporter
    from .models import Income, IncomeSource

    amount = str(row_data["data"]["amount"]).strip().replace(",", ".")
    date_str = str(row_data["data"]["date"]).strip()
    date = CSVImporter._parse_date(date_str)

    source_name = str(row_data["data"].get("source_name", "")).strip()
    source = None
    if source_name:
        source, _ = IncomeSource.objects.get_or_create(
            name=source_name,
            user=user,
            defaults={"icon": "💰", "color": "#28a745"},
        )

    return Income.objects.create(
        user=user,
        amount=float(amount),
        source=source,
        date=date,
        payment_method=str(row_data["data"].get("payment_method", "")).strip(),
        comment=str(row_data["data"].get("comment", "")).strip(),
        project=str(row_data["data"].get("project", "")).strip(),
    )
