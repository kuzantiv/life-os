from django.contrib.auth.models import User
from django.db import models
from django.utils import timezone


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
