from django.db import migrations


def seed_catalog(apps, schema_editor):
    Category = apps.get_model("kuzantiv_karaoke", "Category")
    Song = apps.get_model("kuzantiv_karaoke", "Song")

    def get_category(name, category_type, icon):
        return Category.objects.get_or_create(
            name=name,
            defaults={"category_type": category_type, "icon": icon},
        )[0]

    genre = {
        "Поп": get_category("Поп", "genre", "🎧"),
        "Рок": get_category("Рок", "genre", "🎸"),
        "Шансон": get_category("Шансон", "genre", "🎻"),
        "Эстрада": get_category("Эстрада", "genre", "🎶"),
        "Хип-хоп": get_category("Хип-хоп", "genre", "🎤"),
    }
    mood = {
        "Весёлая": get_category("Весёлая", "mood", "😄"),
        "Грустная": get_category("Грустная", "mood", "😢"),
        "Романтика": get_category("Романтика", "mood", "❤️"),
        "Драйв": get_category("Драйв", "mood", "🔥"),
        "Ностальгия": get_category("Ностальгия", "mood", "📻"),
    }
    lang = {
        "Русский": get_category("Русский", "language", "🇷🇺"),
        "English": get_category("English", "language", "🇬🇧"),
        "Украинский": get_category("Украинский", "language", "🇺🇦"),
    }
    group = {
        "Соло": get_category("Соло", "group", "👤"),
        "Дуэт": get_category("Дуэт", "group", "👥"),
        "Хор": get_category("Хор", "group", "👨‍👩‍👧"),
    }

    def seed(title, artist, cats, key="", difficulty=1, rating=3, lyrics=""):
        defaults = {
            "title": title,
            "artist": artist,
            "key": key,
            "difficulty": difficulty,
            "rating": rating,
            "lyrics": lyrics,
            "is_catalog": True,
            "is_private": False,
            "user": None,
        }
        song, created = Song.objects.get_or_create(
            title=title, artist=artist, is_catalog=True, defaults=defaults
        )
        if created:
            song.categories.set(cats)
        return song

    seed("Звезда по имени Солнце", "Кино", [genre["Рок"], mood["Ностальгия"], lang["Русский"], group["Соло"]], "Am", 2, 4)
    seed("Кукушка", "Кино", [genre["Рок"], mood["Ностальгия"], lang["Русский"], group["Соло"]], "Am", 2, 4)
    seed("Группа крови", "Кино", [genre["Рок"], mood["Драйв"], lang["Русский"], group["Соло"]], "Am", 2, 4)
    seed("Конь", "Любэ", [genre["Шансон"], mood["Ностальгия"], lang["Русский"], group["Соло"]], "Em", 2, 4)
    seed("Что такое осень", "ДДТ", [genre["Рок"], mood["Грустная"], lang["Русский"], group["Соло"]], "Am", 3, 4)
    seed("Выхода нет", "Сплин", [genre["Рок"], mood["Грустная"], lang["Русский"], group["Соло"]], "Em", 3, 4)
    seed("Полковнику никто не пишет", "Би-2", [genre["Рок"], mood["Драйв"], lang["Русский"], group["Соло"]], "Em", 3, 4)
    seed("Моя оборона", "Гражданская Оборона", [genre["Рок"], mood["Драйв"], lang["Русский"], group["Соло"]], "Em", 3, 4)
    seed("Песня о тревожной молодости", "Николай Добронравов", [genre["Эстрада"], mood["Ностальгия"], lang["Русский"], group["Хор"]], "Dm", 2, 3)
    seed("Катюша", "Народная", [genre["Эстрада"], mood["Весёлая"], lang["Русский"], group["Хор"]], "Dm", 1, 3)
    seed("Миллион алых роз", "Алла Пугачёва", [genre["Поп"], mood["Романтика"], lang["Русский"], group["Соло"]], "Am", 2, 4)
    seed("А напоследок я скажу", "Алла Пугачёва", [genre["Эстрада"], mood["Грустная"], lang["Русский"], group["Соло"]], "Am", 3, 4)
    seed("Владимирский централ", "Михаил Круг", [genre["Шансон"], mood["Ностальгия"], lang["Русский"], group["Соло"]], "Em", 2, 3)
    seed("Я люблю тебя до слёз", "Сергей Трофимов", [genre["Шансон"], mood["Романтика"], lang["Русский"], group["Соло"]], "Em", 2, 3)
    seed("Как упоительны в России вечера", "Белый Орёл", [genre["Шансон"], mood["Ностальгия"], lang["Русский"], group["Соло"]], "Em", 2, 3)
    seed("Смуглянка", "Народная", [genre["Эстрада"], mood["Весёлая"], lang["Русский"], group["Хор"]], "Dm", 1, 3)
    seed("Казачья", "Любэ", [genre["Шансон"], mood["Драйв"], lang["Русский"], group["Соло"]], "Em", 2, 3)
    seed("Скажи, не молчи", "Серебро", [genre["Поп"], mood["Драйв"], lang["Русский"], group["Соло"]], "Em", 2, 3)
    seed("Романс", "Мельница", [genre["Поп"], mood["Романтика"], lang["Русский"], group["Соло"]], "Am", 3, 3)
    seed("Невеста", "Мельница", [genre["Поп"], mood["Романтика"], lang["Русский"], group["Соло"]], "Am", 3, 3)
    seed("Чёрный ворон", "Народная", [genre["Эстрада"], mood["Грустная"], lang["Русский"], group["Хор"]], "Em", 2, 3)
    seed("Очи чёрные", "Народная", [genre["Эстрада"], mood["Романтика"], lang["Русский"], group["Дуэт"]], "Em", 2, 3)
    seed("Давай за…", "Любэ", [genre["Шансон"], mood["Драйв"], lang["Русский"], group["Соло"]], "Em", 2, 3)
    seed("Малиновый звон", "А. Новиков", [genre["Шансон"], mood["Весёлая"], lang["Русский"], group["Соло"]], "Am", 2, 3)
    seed("Ария", "Ария", [genre["Рок"], mood["Драйв"], lang["Русский"], group["Соло"]], "Em", 4, 4)
    seed("Heroes", "David Bowie", [genre["Рок"], mood["Драйв"], lang["English"], group["Соло"]], "Dm", 4, 4)
    seed("Nothing Else Matters", "Metallica", [genre["Рок"], mood["Грустная"], lang["English"], group["Соло"]], "Em", 4, 4)
    seed("Yesterday", "The Beatles", [genre["Рок"], mood["Грустная"], lang["English"], group["Соло"]], "F", 3, 4)
    seed("Let It Be", "The Beatles", [genre["Рок"], mood["Романтика"], lang["English"], group["Соло"]], "C", 2, 4)
    seed("Wind of Change", "Scorpions", [genre["Рок"], mood["Ностальгия"], lang["English"], group["Соло"]], "G", 2, 4)
    seed("Hotel California", "Eagles", [genre["Рок"], mood["Ностальгия"], lang["English"], group["Соло"]], "Bm", 4, 4)
    seed("Zombie", "The Cranberries", [genre["Рок"], mood["Грустная"], lang["English"], group["Соло"]], "Em", 3, 4)
    seed("Червона рута", "Софія Ротару", [genre["Эстрада"], mood["Романтика"], lang["Украинский"], group["Дуэт"]], "Am", 2, 3)
    seed("Ніч яка місячна", "Народная", [genre["Эстрада"], mood["Романтика"], lang["Украинский"], group["Дуэт"]], "Em", 2, 3)
    seed("Ой у лузі червона калина", "Народная", [genre["Эстрада"], mood["Драйв"], lang["Украинский"], group["Хор"]], "Em", 2, 4)


def unseed_catalog(apps, schema_editor):
    Song = apps.get_model("kuzantiv_karaoke", "Song")
    Song.objects.filter(is_catalog=True).delete()


class Migration(migrations.Migration):

    dependencies = [
        ("kuzantiv_karaoke", "0003_song_is_catalog_alter_song_user"),
    ]

    operations = [
        migrations.RunPython(seed_catalog, unseed_catalog),
    ]
