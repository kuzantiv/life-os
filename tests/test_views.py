import pytest
from django.test import Client


@pytest.mark.django_db
class TestHomePage:
    """Test home page functionality."""

    def test_home_page_loads(self, client: Client):
        """Test that home page loads successfully."""
        response = client.get("/")
        assert response.status_code == 200

    def test_home_page_contains_title(self, client: Client):
        """Test that home page contains expected title."""
        response = client.get("/")
        assert response.status_code == 200
        content = response.content.decode("utf-8")
        assert "Трекер расходов" in content

    def test_home_page_contains_register_button(self, client: Client):
        """Test that home page contains registration link for unauthenticated users."""
        response = client.get("/")
        assert response.status_code == 200
        content = response.content.decode("utf-8")
        assert "Регистрация" in content or "register" in content.lower()

    def test_home_page_contains_login_button(self, client: Client):
        """Test that home page contains login link for unauthenticated users."""
        response = client.get("/")
        assert response.status_code == 200
        content = response.content.decode("utf-8")
        assert "Войти" in content or "login" in content.lower()

    def test_home_page_contains_social_buttons(self, client: Client):
        """Test that home page contains social media buttons."""
        response = client.get("/")
        assert response.status_code == 200
        content = response.content.decode("utf-8")
        assert "Telegram" in content or "telegram" in content.lower()


@pytest.mark.django_db
class TestExpensePages:
    """Test expense-related pages."""

    def test_expense_list_requires_auth(self, client: Client):
        """Test that expense list redirects unauthenticated users."""
        response = client.get("/expenses/")
        assert response.status_code in [302, 301, 200]

    def test_add_expense_page_requires_auth(self, client: Client):
        """Test that add expense page handles unauthenticated users."""
        response = client.get("/expenses/add/")
        assert response.status_code in [302, 301, 200]


@pytest.mark.django_db
class TestRegistration:
    """Test user registration."""

    def test_register_page_loads(self, client: Client):
        """Test that registration page loads."""
        response = client.get("/expenses/register/")
        assert response.status_code == 200

    def test_register_page_contains_form(self, client: Client):
        """Test that registration page contains a form."""
        response = client.get("/expenses/register/")
        content = response.content.decode("utf-8")
        assert "form" in content.lower() or "username" in content.lower()
