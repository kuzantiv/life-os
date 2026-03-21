import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "myproject"))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "myproject.settings")


@pytest.fixture(scope="session")
def django_db_setup():
    """Configure database for testing."""
    from django.conf import settings

    settings.DATABASES["default"] = {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": ":memory:",
    }


@pytest.fixture
def home_page_url():
    """Return the home page URL."""
    return "/"


@pytest.fixture
def client():
    """Return a Django test client."""
    from django.test import Client

    return Client()
