import csv
import io
import re
from datetime import datetime

from django.contrib.auth.models import User
from django.core.files.uploadedfile import InMemoryUploadedFile
from django.utils import timezone

from .models import Expense, Income, IncomeSource, Tag


REQUIRED_EXPENSE_FIELDS = {"item", "amount", "date"}
REQUIRED_INCOME_FIELDS = {"amount", "date"}

VALID_CATEGORIES = {k for k, v in Expense.CATEGORY_CHOICES}
VALID_PAYMENT_METHODS = {k for k, v in Expense.PAYMENT_CHOICES}
VALID_INCOME_PAYMENT_METHODS = {k for k, v in Income.PAYMENT_CHOICES}


class ImportError:
    def __init__(self, row_num, field, message):
        self.row_num = row_num
        self.field = field
        self.message = message

    def __str__(self):
        return f"Строка {self.row_num}, поле '{self.field}': {self.message}"


class ImportRow:
    def __init__(self, row_num, data, errors=None):
        self.row_num = row_num
        self.data = data
        self.errors = errors or []
        self.is_valid = len(self.errors) == 0


class CSVImporter:
    def __init__(self, csv_file, delimiter=",", encoding="utf-8", row_type="expense"):
        self.csv_file = csv_file
        self.delimiter = delimiter
        self.encoding = encoding
        self.row_type = row_type
        self.headers = []
        self.rows = []
        self.errors = []

    def parse(self):
        try:
            self.csv_file.seek(0)
            content = self.csv_file.read().decode(self.encoding)
        except UnicodeDecodeError:
            self.errors.append(
                ImportError(0, "Файл", f"Неверная кодировка. Используйте UTF-8 или cp1251")
            )
            return False

        try:
            reader = csv.DictReader(io.StringIO(content), delimiter=self.delimiter)
            self.headers = reader.fieldnames or []
            self.rows = []

            for i, row in enumerate(reader, start=2):
                row_data = {k.strip(): v.strip() if v else "" for k, v in row.items()}
                self.rows.append(ImportRow(i, row_data))

            return True
        except Exception as e:
            self.errors.append(
                ImportError(0, "Файл", f"Ошибка чтения CSV: {str(e)}")
            )
            return False

    def validate(self):
        if self.row_type == "expense":
            self._validate_expenses()
        else:
            self._validate_incomes()

    def _validate_expenses(self):
        required = REQUIRED_EXPENSE_FIELDS
        missing = required - set(self.headers)
        if missing:
            self.errors.append(
                ImportError(0, "Заголовки", f"Отсутствуют обязательные колонки: {', '.join(missing)}")
            )
            return

        for row in self.rows:
            errors = []
            item = row.data.get("item", "").strip()
            if not item:
                errors.append("Поле 'item' обязательно")

            amount_str = row.data.get("amount", "").strip().replace(",", ".")
            try:
                float(amount_str)
                if float(amount_str) <= 0:
                    errors.append("Сумма должна быть больше 0")
            except (ValueError, TypeError):
                errors.append(f"Неверный формат суммы: '{row.data.get('amount', '')}'. Используйте число (например: 100.50)")

            date_str = row.data.get("date", "").strip()
            try:
                self._parse_date(date_str)
            except ValueError:
                errors.append(f"Неверный формат даты: '{date_str}'. Используйте YYYY-MM-DD или DD.MM.YYYY")

            category = row.data.get("category", "").strip().lower()
            if category and category not in VALID_CATEGORIES:
                errors.append(f"Неверная категория: '{category}'. Допустимые: {', '.join(sorted(VALID_CATEGORIES))}")

            payment = row.data.get("payment_method", "").strip()
            if payment and payment not in VALID_PAYMENT_METHODS:
                errors.append(f"Неверный способ оплаты: '{payment}'. Допустимые: {', '.join(VALID_PAYMENT_METHODS)}")

            cashback = row.data.get("cashback", "").strip().replace(",", ".")
            if cashback:
                try:
                    float(cashback)
                except (ValueError, TypeError):
                    errors.append(f"Неверный формат кэшбека: '{cashback}'")

            row.errors = errors
            row.is_valid = len(errors) == 0

    def _validate_incomes(self):
        required = REQUIRED_INCOME_FIELDS
        missing = required - set(self.headers)
        if missing:
            self.errors.append(
                ImportError(0, "Заголовки", f"Отсутствуют обязательные колонки: {', '.join(missing)}")
            )
            return

        for row in self.rows:
            errors = []
            amount_str = row.data.get("amount", "").strip().replace(",", ".")
            try:
                float(amount_str)
                if float(amount_str) <= 0:
                    errors.append("Сумма должна быть больше 0")
            except (ValueError, TypeError):
                errors.append(f"Неверный формат суммы: '{row.data.get('amount', '')}'. Используйте число (например: 100.50)")

            date_str = row.data.get("date", "").strip()
            try:
                self._parse_date(date_str)
            except ValueError:
                errors.append(f"Неверный формат даты: '{date_str}'. Используйте YYYY-MM-DD или DD.MM.YYYY")

            payment = row.data.get("payment_method", "").strip()
            if payment and payment not in VALID_INCOME_PAYMENT_METHODS:
                errors.append(f"Неверный способ получения: '{payment}'. Допустимые: {', '.join(VALID_INCOME_PAYMENT_METHODS)}")

            row.errors = errors
            row.is_valid = len(errors) == 0

    @staticmethod
    def _parse_date(date_str):
        for fmt in ("%Y-%m-%d", "%d.%m.%Y", "%d-%m-%Y", "%m/%d/%Y"):
            try:
                return datetime.strptime(date_str, fmt).date()
            except ValueError:
                continue
        raise ValueError(date_str)

    def save(self, user):
        saved = 0
        skipped = 0

        for row in self.rows:
            if not row.is_valid:
                skipped += 1
                continue

            if self.row_type == "expense":
                self._save_expense(row, user)
            else:
                self._save_income(row, user)
            saved += 1

        return saved, skipped

    def _save_expense(self, row, user):
        amount = row.data["amount"].strip().replace(",", ".")
        date_str = row.data["date"].strip()
        date = self._parse_date(date_str)
        cashback = row.data.get("cashback", "0").strip().replace(",", ".")

        category = row.data.get("category", "other").strip().lower()
        if not category or category not in VALID_CATEGORIES:
            category = "other"

        expense = Expense.objects.create(
            user=user,
            item=row.data["item"].strip(),
            amount=float(amount),
            date=date,
            category=category,
            payment_method=row.data.get("payment_method", "").strip(),
            cashback=float(cashback) if cashback else 0,
            comment=row.data.get("comment", "").strip(),
        )

        tags = row.data.get("tags", "").strip()
        if tags:
            tag_names = [t.strip() for t in re.split(r"[,;|]", tags) if t.strip()]
            for tag_name in tag_names:
                tag, _ = Tag.objects.get_or_create(name=tag_name)
                expense.tags.add(tag)

        return expense

    def _save_income(self, row, user):
        amount = row.data["amount"].strip().replace(",", ".")
        date_str = row.data["date"].strip()
        date = self._parse_date(date_str)

        source_name = row.data.get("source_name", "").strip()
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
            payment_method=row.data.get("payment_method", "").strip(),
            comment=row.data.get("comment", "").strip(),
            project=row.data.get("project", "").strip(),
        )
