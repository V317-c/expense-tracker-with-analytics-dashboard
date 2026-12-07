from datetime import date
from decimal import Decimal

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import Category, Expense


class ExpenseTrackerTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("alice", password="pass12345")
        self.other = User.objects.create_user("bob", password="pass12345")
        self.food = Category.objects.create(user=self.user, name="Food")
        self.client.login(username="alice", password="pass12345")

    def _add(self, amount="100", note="lunch"):
        return self.client.post(
            reverse("add_expense"),
            {
                "category": self.food.id,
                "amount": amount,
                "date": date.today().isoformat(),
                "note": note,
            },
        )

    def test_login_required(self):
        self.client.logout()
        resp = self.client.get(reverse("dashboard"))
        self.assertEqual(resp.status_code, 302)

    def test_register_creates_default_categories(self):
        self.client.logout()
        self.client.post(
            reverse("register"),
            {"username": "carol", "password1": "Str0ngPass!xyz", "password2": "Str0ngPass!xyz"},
        )
        carol = User.objects.get(username="carol")
        self.assertTrue(Category.objects.filter(user=carol).count() >= 5)

    def test_add_expense_ajax(self):
        resp = self._add()
        self.assertEqual(resp.status_code, 200)
        self.assertTrue(resp.json()["ok"])
        self.assertEqual(Expense.objects.filter(user=self.user).count(), 1)

    def test_rejects_non_positive_amount(self):
        resp = self._add(amount="-5")
        self.assertEqual(resp.status_code, 400)
        self.assertEqual(Expense.objects.count(), 0)

    def test_user_cannot_delete_others_expense(self):
        exp = Expense.objects.create(
            user=self.other, amount=Decimal("50"), date=date.today()
        )
        resp = self.client.post(reverse("delete_expense", args=[exp.id]))
        self.assertEqual(resp.status_code, 404)
        self.assertTrue(Expense.objects.filter(id=exp.id).exists())

    def test_delete_own_expense(self):
        self._add()
        exp = Expense.objects.get()
        resp = self.client.post(reverse("delete_expense", args=[exp.id]))
        self.assertTrue(resp.json()["ok"])
        self.assertEqual(Expense.objects.count(), 0)

    def test_search_filter(self):
        self._add(note="pizza")
        self._add(note="bus ticket")
        resp = self.client.get(reverse("expense_list"), {"q": "pizza"})
        html = resp.json()["html"]
        self.assertIn("pizza", html)
        self.assertNotIn("bus ticket", html)

    def test_summary_and_budget_alert(self):
        self._add(amount="500")
        self.client.post(
            reverse("set_budget"), {"category": self.food.id, "budget": "200"}
        )
        data = self.client.get(reverse("summary")).json()
        self.assertEqual(data["month_total"], "500.00")
        self.assertEqual(len(data["alerts"]), 1)

    def test_csv_export(self):
        self._add(note="export me")
        resp = self.client.get(reverse("export_csv"))
        self.assertEqual(resp["Content-Type"], "text/csv")
        self.assertIn("export me", resp.content.decode())
