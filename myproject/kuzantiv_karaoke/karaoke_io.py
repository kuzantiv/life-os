import csv
import io
import re
from datetime import datetime

from .models import Category, Song

FIELDS = [
    ("title", "Название"),
    ("artist", "Исполнитель"),
    ("lyrics", "Текст песни"),
    ("video_url", "Ссылка на видео"),
    ("key", "Тональность"),
    ("difficulty", "Сложность (1-5)"),
    ("rating", "Оценка (0-5)"),
    ("categories", "Категории (через запятую)"),
    ("is_private", "Только для меня (да/нет)"),
]

REQUIRED_FIELDS = {"title", "artist"}

COLUMN_SYNONYMS = {
    "title": ["title", "название", "песня", "song", "name"],
    "artist": ["artist", "исполнитель", "автор", "группа", "band", "performer"],
    "lyrics": ["lyrics", "текст", "text", "слова", "words"],
    "video_url": ["video_url", "video", "url", "ссылка", "youtube", "видео", "link"],
    "key": ["key", "тональность", "tonality", "tone"],
    "difficulty": ["difficulty", "сложность", "hard", "level"],
    "rating": ["rating", "оценка", "rate", "stars"],
    "categories": ["categories", "category", "категории", "категория", "tags", "genre"],
    "is_private": ["is_private", "private", "приватность", "мой"],
}


def normalize_header(value):
    """Привести заголовок к нижнему регистру без пробелов и спецсимволов."""
    return re.sub(r"[^a-zа-я0-9]", "", str(value).strip().lower())


def detect_column_map(headers):
    """Определить соответствие колонок файла полям модели."""
    mapping = {}
    for header in headers:
        norm = normalize_header(header)
        for field, synonyms in COLUMN_SYNONYMS.items():
            if norm in synonyms:
                mapping[field] = header
                break
    return mapping


def normalize_value(value):
    return str(value).strip() if value is not None else ""


def parse_bool(value):
    v = normalize_value(value).lower()
    return v in ("да", "yes", "1", "true", "истина", "y", "+")


def parse_int(value, default=0, max_val=None):
    v = normalize_value(value)
    if not v:
        return default
    try:
        n = int(float(v))
        if max_val:
            n = min(n, max_val)
        return n
    except (ValueError, TypeError):
        return default


class ImportRow:
    def __init__(self, row_num, data):
        self.row_num = row_num
        self.data = data
        self.errors = []
        self.is_valid = True


class SongImporter:
    def __init__(self, user, rows_data=None):
        self.user = user
        self.rows = []
        self.errors = []
        self.mapping = {}
        self._existing = set(
            Song.objects.filter(
                user=user
            ).values_list("artist", "title")
        )

    def load(self, headers, raw_rows):
        """Загрузить данные и определить маппинг колонок."""
        self.mapping = detect_column_map(headers)

        missing = REQUIRED_FIELDS - set(self.mapping.keys())
        if missing:
            self.errors.append(
                f"Не удалось найти обязательные колонки: {', '.join(missing)}. "
                f"Найдите их в селекторе ниже или используйте шаблон."
            )
            return False

        self.load_from_mapping(headers, raw_rows, self.mapping)
        return True

    def load_from_mapping(self, headers, raw_rows, mapping):
        """Загрузить данные с заданным маппингом колонок."""
        self.mapping = mapping
        self.rows = []
        for i, raw in enumerate(raw_rows, start=2):
            row_data = {}
            for field, header in mapping.items():
                if header is None:
                    continue
                try:
                    idx = headers.index(header)
                except ValueError:
                    continue
                value = raw[idx] if idx < len(raw) else ""
                row_data[field] = normalize_value(value)
            row = self._make_row(i, row_data)
            self.rows.append(row)
        return self.rows

    def _make_row(self, row_num, data):
        row = ImportRow(row_num, data)
        row.is_valid = self._validate(row)
        return row

    def _validate(self, row):
        errors = []

        if not row.data.get("title"):
            errors.append("Не указано название песни")
        if not row.data.get("artist"):
            errors.append("Не указан исполнитель")

        artist = row.data.get("artist", "").strip()
        title = row.data.get("title", "").strip()
        if (artist, title) in self._existing:
            errors.append("Песня уже есть в вашей коллекции (пропущена)")

        video = row.data.get("video_url", "")
        if video and not video.startswith(("http://", "https://")):
            errors.append("Ссылка на видео должна начинаться с http(s)://")

        diff = parse_int(row.data.get("difficulty"), 1, 5)
        rating = parse_int(row.data.get("rating"), 0, 5)
        if not 1 <= diff <= 5:
            errors.append("Сложность должна быть от 1 до 5")

        row.errors = errors
        return len(errors) == 0

    def save(self):
        saved = 0
        for row in self.rows:
            if not row.is_valid:
                continue

            artist = row.data["artist"].strip()
            title = row.data["title"].strip()
            if (artist, title) in self._existing:
                continue

            song = Song.objects.create(
                user=self.user,
                title=title,
                artist=artist,
                lyrics=row.data.get("lyrics", "").strip(),
                video_url=row.data.get("video_url", "").strip(),
                key=row.data.get("key", "").strip(),
                difficulty=parse_int(row.data.get("difficulty"), 1, 5),
                rating=parse_int(row.data.get("rating"), 0, 5),
                is_private=parse_bool(row.data.get("is_private")),
            )

            categories = [c.strip() for c in re.split(r"[,;|]", row.data.get("categories", "")) if c.strip()]
            for cat_name in categories:
                cat, _ = Category.objects.get_or_create(
                    name=cat_name, defaults={"category_type": "genre"}
                )
                song.categories.add(cat)

            self._existing.add((artist, title))
            saved += 1
        return saved


def parse_csv(content_bytes, encoding="utf-8", delimiter=","):
    try:
        text = content_bytes.decode(encoding)
    except UnicodeDecodeError:
        text = content_bytes.decode("utf-8", errors="replace")
    reader = csv.reader(io.StringIO(text), delimiter=delimiter)
    rows = [r for r in reader if any(cell.strip() for cell in r)]
    if not rows:
        return None, None
    return rows[0], rows[1:]


def parse_xlsx(content_bytes):
    import openpyxl

    wb = openpyxl.load_workbook(io.BytesIO(content_bytes), read_only=True)
    ws = wb.active
    rows = []
    for row in ws.iter_rows(values_only=True):
        if row and any(cell is not None and str(cell).strip() for cell in row):
            rows.append(["" if cell is None else str(cell).strip() for cell in row])
    wb.close()
    if not rows:
        return None, None
    return rows[0], rows[1:]


def parse_buffer(text):
    """Разобрать текст из буфера: «Исполнитель - Название» на строках."""
    rows_data = []
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        if " - " in line or " — " in line:
            parts = re.split(r"\s[-—]\s", line, maxsplit=1)
            artist, title = parts[0].strip(), parts[1].strip()
        else:
            artist, title = "", line.strip()
        rows_data.append({"artist": artist, "title": title})

    headers = ["artist", "title"]
    mapping = {"artist": "artist", "title": "title"}
    return headers, rows_data, mapping


def export_songs_csv(songs):
    """Сформировать CSV-файл с песнями."""
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([label for _, label in FIELDS])
    for song in songs:
        writer.writerow(
            [
                song.title,
                song.artist,
                song.lyrics,
                song.video_url,
                song.key,
                song.difficulty,
                song.rating,
                ", ".join(song.categories.values_list("name", flat=True)),
                "да" if song.is_private else "нет",
            ]
        )
    return output.getvalue()


def build_template_csv():
    """Сформировать шаблон для заполнения."""
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([label for _, label in FIELDS])
    writer.writerow(
        [
            "Песня о любви",
            "Иван Иванов",
            "Куплет 1: ...\nПрипев: ...",
            "https://www.youtube.com/watch?v=example",
            "Am",
            "3",
            "4",
            "Русский, Хит",
            "нет",
        ]
    )
    return output.getvalue()
