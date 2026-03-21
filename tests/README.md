# Testing Guide

## Installation

```bash
# Install test dependencies
pip install pytest pytest-django pytest-asyncio

# For Playwright tests (optional)
pip install playwright pytest-playwright
playwright install chromium
```

## Running Tests

### Django Tests (no server needed)

```bash
# Run all tests
pytest

# Run specific test file
pytest tests/test_views.py

# Run with verbose output
pytest -v
```

### Playwright Tests (requires running server)

```bash
# Start the Django server
python manage.py runserver

# In another terminal, run Playwright tests
pytest tests/test_playwright.py --server-url=http://localhost:8000
```

## Test Structure

- `conftest.py` - pytest configuration and fixtures
- `test_views.py` - Django view tests using test client
- `test_playwright.py` - Browser-based UI tests (requires running server)
