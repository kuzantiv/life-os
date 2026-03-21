"""
Playwright UI Tests

These tests require a running Django server.
Run with: pytest tests/test_playwright.py --server-url=http://localhost:8000

First time setup:
1. pip install playwright pytest-playwright
2. playwright install chromium
"""

import pytest


@pytest.fixture
def server_url(request):
    """Get server URL from pytest command line or use default."""
    return request.config.getoption("--server-url", default="http://localhost:8000")


def pytest_addoption(parser):
    """Add custom command line options."""
    parser.addoption(
        "--server-url",
        action="store",
        default="http://localhost:8000",
        help="Base URL of the Django server",
    )


@pytest.mark.skip(
    reason="Requires running server. Run with: pytest tests/test_playwright.py --server-url=http://localhost:8000"
)
class TestPlaywrightHomePage:
    """UI tests using Playwright for real browser testing."""

    def test_home_page_loads_in_browser(self, page, server_url):
        """Test home page loads in a real browser."""
        page.goto(server_url)
        assert page.title() == "Трекер расходов" or "Трекер" in page.title()

    def test_home_page_has_navigation(self, page, server_url):
        """Test home page has navigation elements."""
        page.goto(server_url)
        assert page.locator("nav").count() > 0 or page.locator("navbar").count() > 0

    def test_home_page_social_buttons_visible(self, page, server_url):
        """Test that social media buttons are visible."""
        page.goto(server_url)
        telegram_button = page.locator('a[title="Telegram"], i.fab.fa-telegram')
        assert telegram_button.count() > 0 or page.locator("text=Telegram").count() > 0


@pytest.mark.skip(reason="Requires running server")
class TestPlaywrightAuth:
    """UI tests for authentication flows."""

    def test_login_page_loads(self, page, server_url):
        """Test login page loads."""
        page.goto(f"{server_url}/accounts/login/")
        assert "Войти" in page.content() or "login" in page.content().lower()

    def test_register_page_loads(self, page, server_url):
        """Test registration page loads."""
        page.goto(f"{server_url}/expenses/register/")
        assert "Регистрация" in page.content() or "register" in page.content().lower()
