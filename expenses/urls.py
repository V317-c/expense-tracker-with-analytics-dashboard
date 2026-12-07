from django.urls import path

from . import views

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("register/", views.register, name="register"),
    path("expenses/add/", views.add_expense, name="add_expense"),
    path("expenses/<int:pk>/edit/", views.edit_expense, name="edit_expense"),
    path("expenses/<int:pk>/delete/", views.delete_expense, name="delete_expense"),
    path("budget/", views.set_budget, name="set_budget"),
    path("expenses/list/", views.expense_list, name="expense_list"),
    path("api/summary/", views.summary, name="summary"),
    path("export/csv/", views.export_csv, name="export_csv"),
]
