from django.urls import path
from . import views


urlpatterns = [
    path("", views.expense_list, name="expense_list"),
    path("add/", views.add_expense, name="add_expense"),
    path("edit/<int:pk>/", views.edit_expense, name="edit_expense"),
    path("delete/<int:pk>/", views.delete_expense, name="delete_expense"),
    path("stats/", views.stats_view, name="expense_stats"),
    path("api/stats/", views.stats_api, name="stats_api"),
    path("register/", views.register, name="register"),
    path("profile/", views.profile_view, name="profile"),
    path("game/", views.game_view, name="game"),
    path("tags/", views.tag_list, name="tag_list"),
    path("tags/add/", views.add_tag, name="add_tag"),
    path("tags/edit/<int:tag_id>/", views.edit_tag, name="edit_tag"),
    path("tags/delete/<int:tag_id>/", views.delete_tag, name="delete_tag"),
    # Income URLs
    path("incomes/", views.income_list, name="income_list"),
    path("incomes/add/", views.add_income, name="add_income"),
    path("incomes/edit/<int:pk>/", views.edit_income, name="edit_income"),
    path("incomes/delete/<int:pk>/", views.delete_income, name="delete_income"),
    path("incomes/sources/", views.income_source_list, name="income_source_list"),
    path("incomes/sources/add/", views.add_income_source, name="add_income_source"),
    # Import URLs
    path("import/expenses/", views.import_expenses, name="import_expenses"),
    path("import/incomes/", views.import_incomes, name="import_incomes"),
    # Test API
    path(
        "api/test/create-user/", views.api_create_test_user, name="api_create_test_user"
    ),
    path(
        "api/test/create-expense/", views.api_create_expense, name="api_create_expense"
    ),
    path("api/test/expenses/", views.api_list_expenses, name="api_list_expenses"),
    path("api/test/reset/", views.api_reset_db, name="api_reset_db"),
]
