import csv
from datetime import date
from decimal import Decimal, InvalidOperation

from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.db.models import Q, Sum
from django.db.models.functions import TruncMonth
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.template.loader import render_to_string
from django.views.decorators.http import require_POST

from .forms import ExpenseForm, RegisterForm
from .models import Category, Expense

DEFAULT_CATEGORIES = ["Food", "Transport", "Rent", "Shopping", "Bills", "Other"]


def register(request):
    if request.method == "POST":
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            for name in DEFAULT_CATEGORIES:
                Category.objects.create(user=user, name=name)
            login(request, user)
            return redirect("dashboard")
    else:
        form = RegisterForm()
    return render(request, "registration/register.html", {"form": form})


def _filtered_expenses(request):
    """Apply category / date range / search filters from the query string."""
    qs = Expense.objects.filter(user=request.user).select_related("category")
    category = request.GET.get("category")
    date_from = request.GET.get("from")
    date_to = request.GET.get("to")
    search = request.GET.get("q", "").strip()
    if category:
        qs = qs.filter(category_id=category)
    if date_from:
        qs = qs.filter(date__gte=date_from)
    if date_to:
        qs = qs.filter(date__lte=date_to)
    if search:
        qs = qs.filter(Q(note__icontains=search) | Q(category__name__icontains=search))
    return qs


@login_required
def dashboard(request):
    form = ExpenseForm(user=request.user, initial={"date": date.today()})
    return render(
        request,
        "expenses/dashboard.html",
        {
            "form": form,
            "categories": Category.objects.filter(user=request.user),
            "expenses": _filtered_expenses(request)[:50],
        },
    )


@login_required
@require_POST
def add_expense(request):
    form = ExpenseForm(request.POST, user=request.user)
    if not form.is_valid():
        return JsonResponse({"ok": False, "errors": form.errors}, status=400)
    expense = form.save(commit=False)
    expense.user = request.user
    expense.save()
    row_html = render_to_string("expenses/_row.html", {"e": expense})
    return JsonResponse({"ok": True, "row_html": row_html})


@login_required
def edit_expense(request, pk):
    expense = get_object_or_404(Expense, pk=pk, user=request.user)
    if request.method == "POST":
        form = ExpenseForm(request.POST, instance=expense, user=request.user)
        if form.is_valid():
            form.save()
            return redirect("dashboard")
    else:
        form = ExpenseForm(instance=expense, user=request.user)
    return render(request, "expenses/edit.html", {"form": form, "expense": expense})


@login_required
@require_POST
def set_budget(request):
    """Set or clear the monthly budget for one of the user's categories."""
    category = get_object_or_404(
        Category, pk=request.POST.get("category"), user=request.user
    )
    raw = request.POST.get("budget", "").strip()
    try:
        category.monthly_budget = Decimal(raw) if raw else None
    except InvalidOperation:
        return JsonResponse({"ok": False, "error": "Invalid amount"}, status=400)
    category.save()
    return JsonResponse({"ok": True})


@login_required
@require_POST
def delete_expense(request, pk):
    expense = get_object_or_404(Expense, pk=pk, user=request.user)
    expense.delete()
    return JsonResponse({"ok": True})


@login_required
def expense_list(request):
    """Filtered rows as an HTML fragment (used by jQuery live filtering)."""
    html = render_to_string(
        "expenses/_rows.html",
        {"expenses": _filtered_expenses(request)[:100]},
    )
    total = _filtered_expenses(request).aggregate(t=Sum("amount"))["t"] or 0
    return JsonResponse({"html": html, "total": str(total)})


@login_required
def summary(request):
    """JSON for the dashboard charts and budget alerts."""
    expenses = Expense.objects.filter(user=request.user)
    today = date.today()

    by_category = (
        expenses.filter(date__year=today.year, date__month=today.month)
        .values("category__name")
        .annotate(total=Sum("amount"))
        .order_by("-total")
    )
    monthly = (
        expenses.annotate(month=TruncMonth("date"))
        .values("month")
        .annotate(total=Sum("amount"))
        .order_by("month")
    )
    month_total = sum(r["total"] for r in by_category)

    alerts = []
    for cat in Category.objects.filter(user=request.user, monthly_budget__isnull=False):
        spent = next(
            (r["total"] for r in by_category if r["category__name"] == cat.name), 0
        )
        if spent > cat.monthly_budget:
            alerts.append(
                f"{cat.name}: spent {spent} of {cat.monthly_budget} budget this month"
            )

    return JsonResponse(
        {
            "month_total": f"{month_total:.2f}",
            "categories": [
                {"name": r["category__name"] or "Uncategorized", "total": float(r["total"])}
                for r in by_category
            ],
            "monthly": [
                {"month": r["month"].strftime("%b %Y"), "total": float(r["total"])}
                for r in monthly
            ],
            "alerts": alerts,
        }
    )


@login_required
def export_csv(request):
    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = 'attachment; filename="expenses.csv"'
    writer = csv.writer(response)
    writer.writerow(["Date", "Category", "Amount", "Note"])
    for e in _filtered_expenses(request):
        writer.writerow([e.date, e.category.name if e.category else "", e.amount, e.note])
    return response
