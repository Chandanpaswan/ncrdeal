from django.shortcuts import render

from apps.core.utils import emi, loan_eligibility

from .models import StampDutyRate

TOOLS = [
    ("emi-calculator", "EMI calculator", "bi-calculator", "Monthly EMI, total interest and a year-by-year schedule."),
    ("loan-eligibility", "Home loan eligibility", "bi-bank", "How much you can borrow based on your income."),
    ("stamp-duty-calculator", "Stamp duty calculator", "bi-file-earmark-text", "Delhi, UP and Haryana stamp duty + registration."),
    ("area-converter", "Area converter", "bi-arrows-angle-expand", "sq ft, sq yd, sq m, acre, hectare and bigha."),
]


def _num(value, default):
    try:
        return float(str(value).replace(",", ""))
    except (TypeError, ValueError):
        return default


def index(request):
    return render(request, "tools/index.html", {"tools": TOOLS})


def emi_calculator(request):
    amount = _num(request.GET.get("amount"), 5000000)
    rate = _num(request.GET.get("rate"), 8.5)
    years = int(_num(request.GET.get("years"), 20))
    monthly = emi(amount, rate, years * 12)
    return render(request, "tools/emi.html", {
        "tools": TOOLS, "amount": int(amount), "rate": rate, "years": years, "emi": monthly,
        "total_interest": monthly * years * 12 - amount, "total": monthly * years * 12,
    })


def loan_eligibility_view(request):
    income = _num(request.GET.get("income"), 100000)
    existing = _num(request.GET.get("existing"), 0)
    rate = _num(request.GET.get("rate"), 8.5)
    years = int(_num(request.GET.get("years"), 20))
    return render(request, "tools/eligibility.html", {
        "tools": TOOLS, "income": int(income), "existing": int(existing), "rate": rate, "years": years,
        "eligible": loan_eligibility(income, existing, rate, years * 12),
    })


def stamp_duty(request):
    rates = StampDutyRate.objects.select_related("state")
    data = {}
    for r in rates:
        data.setdefault(r.state.code, {"name": r.state.name, "rates": {}})["rates"][r.buyer] = {
            "stamp": float(r.stamp_duty_percent), "reg": float(r.registration_percent),
            "cap": r.registration_cap, "notes": r.notes}
    return render(request, "tools/stamp_duty.html", {"tools": TOOLS, "rates": data})


def area_converter(request):
    return render(request, "tools/area_converter.html", {"tools": TOOLS})
