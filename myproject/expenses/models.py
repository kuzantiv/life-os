from django.contrib.auth.models import User
from django.db import models
from django.utils import timezone


class UserProfile(models.Model):
    """Профиль пользователя для геймификации"""

    LEVEL_CHOICES = [
        (1, "Обезьянка"),
        (2, "Шимпанзе"),
        (3, "Горилла"),
        (4, "Орангутан"),
        (5, "Гиббон"),
    ]

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="profile")
    level = models.IntegerField(
        default=1, choices=LEVEL_CHOICES, verbose_name="Уровень"
    )
    experience = models.IntegerField(default=0, verbose_name="Опыт")
    coins = models.IntegerField(default=0, verbose_name="Монеты")
    streak_days = models.IntegerField(default=0, verbose_name="Дней подряд")
    last_activity_date = models.DateField(
        null=True, blank=True, verbose_name="Последняя активность"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Профиль игрока"
        verbose_name_plural = "Профили игроков"

    def __str__(self):
        return f"{self.user.username} - Level {self.level}"

    def check_and_update_streak(self):
        """Проверить и обновить серию"""
        today = timezone.now().date()

        if self.last_activity_date:
            days_diff = (today - self.last_activity_date).days

            if days_diff == 1:
                self.streak_days += 1
            elif days_diff > 1:
                self.streak_days = 1
        else:
            self.streak_days = 1

        self.last_activity_date = today
        self.save()

    def add_experience(self, amount):
        """Добавить опыт и проверить повышение уровня"""
        self.experience += amount
        self.coins += amount // 10

        level_thresholds = {1: 0, 2: 100, 3: 300, 4: 600, 5: 1000}

        for level in [5, 4, 3, 2, 1]:
            if self.experience >= level_thresholds[level]:
                if self.level < level:
                    self.level = level
                break

        self.save()


class Tag(models.Model):
    """Модель для тегов (категорий)"""

    name = models.CharField(max_length=50, unique=True, verbose_name="Название тега")
    color = models.CharField(max_length=7, default="#6c757d", verbose_name="Цвет")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class IncomeSource(models.Model):
    """Модель для источников доходов"""

    name = models.CharField(max_length=100, verbose_name="Название источника")
    icon = models.CharField(max_length=20, default="💰", verbose_name="Иконка")
    color = models.CharField(max_length=7, default="#28a745", verbose_name="Цвет")
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        verbose_name="Пользователь",
    )

    class Meta:
        ordering = ["name"]
        unique_together = ["name", "user"]

    def __str__(self):
        return f"{self.icon} {self.name}"


class Income(models.Model):
    """Модель для доходов"""

    PAYMENT_CHOICES = [
        ("наличные", "Наличные"),
        ("карта", "Карта"),
        ("счет", "Банковский счет"),
    ]

    user = models.ForeignKey(
        User, on_delete=models.CASCADE, verbose_name="Пользователь"
    )
    amount = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Сумма")
    source = models.ForeignKey(
        IncomeSource,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="Источник",
    )
    date = models.DateField(default=timezone.now, verbose_name="Дата получения")
    payment_method = models.CharField(
        max_length=20,
        choices=PAYMENT_CHOICES,
        blank=True,
        default="",
        verbose_name="Способ получения",
    )
    comment = models.TextField(blank=True, verbose_name="Комментарий")
    project = models.CharField(max_length=100, blank=True, verbose_name="Проект/клиент")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-date", "-created_at"]
        verbose_name = "Доход"
        verbose_name_plural = "Доходы"

    def __str__(self):
        return f"{self.amount}₽ от {self.source}"


class Expense(models.Model):
    CATEGORY_CHOICES = [
        ("food", "Еда"),
        ("transport", "Транспорт"),
        ("entertainment", "Развлечения"),
        ("shopping", "Покупки"),
        ("bills", "Счета"),
        ("health", "Здоровье"),
        ("bad_habits", "Вредные привычки"),
        ("other", "Другое"),
    ]

    PAYMENT_CHOICES = [
        ("наличные", "Наличные"),
        ("карта", "Карта"),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE)
    item = models.CharField(max_length=200, verbose_name="Что куплено")
    amount = models.DecimalField(
        max_digits=10, decimal_places=2, verbose_name="Стоимость"
    )
    cashback = models.DecimalField(
        max_digits=10, decimal_places=2, default=0, verbose_name="Кэшбек"
    )
    date = models.DateField(default=timezone.now, verbose_name="Дата покупки")
    category = models.CharField(
        max_length=50,
        choices=CATEGORY_CHOICES,
        default="other",
        verbose_name="Категория",
    )
    payment_method = models.CharField(
        max_length=20,
        choices=PAYMENT_CHOICES,
        blank=True,
        default="",
        verbose_name="Способ оплаты",
    )
    comment = models.TextField(blank=True, verbose_name="Комментарий")
    created_at = models.DateTimeField(auto_now_add=True)
    tags = models.ManyToManyField(Tag, blank=True, verbose_name="Теги")

    class Meta:
        ordering = ["-date", "-created_at"]

    def __str__(self):
        return f"{self.item} - {self.amount}₽"

    def net_amount(self):
        return self.amount - self.cashback
