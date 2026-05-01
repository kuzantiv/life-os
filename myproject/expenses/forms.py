from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from django.db import models

from .models import Expense, Tag, Income, IncomeSource


class TagForm(forms.ModelForm):
    class Meta:
        model = Tag
        fields = ["name", "color"]
        widgets = {
            "name": forms.TextInput(
                attrs={"class": "form-control", "placeholder": "Название тега"}
            ),
            "color": forms.TextInput(
                attrs={"type": "color", "class": "form-control form-control-color"}
            ),
        }
        labels = {"name": "Название тега", "color": "Цвет"}


class IncomeSourceForm(forms.ModelForm):
    class Meta:
        model = IncomeSource
        fields = ["name", "icon", "color"]
        widgets = {
            "name": forms.TextInput(
                attrs={"class": "form-control", "placeholder": "Название источника"}
            ),
            "icon": forms.TextInput(
                attrs={"class": "form-control", "placeholder": "💰", "maxlength": 20}
            ),
            "color": forms.TextInput(
                attrs={"type": "color", "class": "form-control form-control-color"}
            ),
        }
        labels = {"name": "Название", "icon": "Иконка", "color": "Цвет"}


class IncomeForm(forms.ModelForm):
    class Meta:
        model = Income
        fields = [
            "amount",
            "source",
            "date",
            "payment_method",
            "comment",
            "project",
        ]
        widgets = {
            "date": forms.DateInput(attrs={"type": "date", "class": "form-control"}),
            "amount": forms.NumberInput(
                attrs={"class": "form-control", "step": "0.01", "placeholder": "0.00"}
            ),
            "source": forms.Select(attrs={"class": "form-control"}),
            "payment_method": forms.Select(attrs={"class": "form-control"}),
            "comment": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 2,
                    "placeholder": "Комментарий",
                }
            ),
            "project": forms.TextInput(
                attrs={"class": "form-control", "placeholder": "Проект/клиент"}
            ),
        }
        labels = {
            "amount": "Сумма (₽)",
            "source": "Источник",
            "date": "Дата получения",
            "payment_method": "Способ получения",
            "comment": "Комментарий",
            "project": "Проект/клиент",
        }

    def __init__(self, *args, **kwargs):
        user = kwargs.pop("user", None)
        super().__init__(*args, **kwargs)
        if user:
            self.fields["source"].queryset = IncomeSource.objects.filter(
                models.Q(user=user) | models.Q(user__isnull=True)
            ).distinct()


class ExpenseForm(forms.ModelForm):
    tags = forms.ModelMultipleChoiceField(
        queryset=Tag.objects.all(),
        widget=forms.SelectMultiple(attrs={"class": "form-control"}),
        required=False,
        label="Теги",
    )

    class Meta:
        model = Expense
        fields = [
            "item",
            "amount",
            "cashback",
            "category",
            "payment_method",
            "tags",
            "date",
            "comment",
        ]
        widgets = {
            "date": forms.DateInput(attrs={"type": "date", "class": "form-control"}),
            "item": forms.TextInput(
                attrs={"class": "form-control", "placeholder": "Что куплено?"}
            ),
            "amount": forms.NumberInput(
                attrs={"class": "form-control", "step": "0.01", "placeholder": "0.00"}
            ),
            "cashback": forms.NumberInput(
                attrs={"class": "form-control", "step": "0.01", "placeholder": "0.00"}
            ),
            "category": forms.Select(attrs={"class": "form-control"}),
            "payment_method": forms.Select(attrs={"class": "form-control"}),
            "comment": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 2,
                    "placeholder": "Комментарий",
                }
            ),
        }
        labels = {
            "item": "Что куплено",
            "amount": "Стоимость (₽)",
            "cashback": "Кэшбек (₽)",
            "category": "Категория",
            "payment_method": "Способ оплаты",
            "tags": "Теги",
            "date": "Дата покупки",
            "comment": "Комментарий",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["tags"].queryset = Tag.objects.all()


class RegistrationForm(UserCreationForm):
    email = forms.EmailField(
        required=True, widget=forms.EmailInput(attrs={"class": "form-control"})
    )

    class Meta:
        model = User
        fields = ["username", "email", "password1", "password2"]

    def __init__(self, *args, **kwargs):
        super(RegistrationForm, self).__init__(*args, **kwargs)
        # Добавляем классы Bootstrap ко всем полям
        for fieldname in ["username", "password1", "password2"]:
            self.fields[fieldname].help_text = None
            self.fields[fieldname].widget.attrs.update({"class": "form-control"})

    def save(self, commit=True):
        user = super(RegistrationForm, self).save(commit=False)
        user.email = self.cleaned_data["email"]
        if commit:
            user.save()
        return user
