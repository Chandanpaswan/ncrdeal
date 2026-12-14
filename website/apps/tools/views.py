from django.shortcuts import render

from .models import StampDutyRate

TOOLS = [
    ("emi-calculator", "EMI Calculator", "bi-calculator", "Monthly EMI, total interest and a year-by-year schedule."),
    ("home-loan-eligibility", "Home Loan Eligibility", "bi-bank", "How much you can borrow from your income and existing EMIs."),
    ("stamp-duty-calculator", "Stamp Duty Calculator", "bi-receipt", "Stamp duty and registration for Delhi, UP and Haryana."),
    ("area-converter", "Area Converter", "bi-arrows-angle-expand", "Convert sq ft, sq yd, sq m, acre, hectare and bigha."),
]


def index(request):
    return render(request, "tools/index.html", {
        "tools": TOOLS, "meta_title": "Property Calculators – EMI, Loan Eligibility, Stamp Duty | NCR Deal",
        "meta_description": "Free property tools for Delhi NCR: EMI calculator, home loan eligibility, stamp duty calculator and area converter.",
        "breadcrumbs": [("Home", "/"), ("Tools", None)],
    })


def tool(request, slug):
    meta = next((t for t in TOOLS if t[0] == slug), None)
    if not meta:
        from django.http import Http404
        raise Http404
    ctx = {
        "tool": meta, "tools": TOOLS,
        "meta_title": f"{meta[1]} – Delhi NCR | NCR Deal",
        "meta_description": meta[3],
        "breadcrumbs": [("Home", "/"), ("Tools", "/tools/"), (meta[1], None)],
    }
    if slug == "stamp-duty-calculator":
        rates = {}
        for r in StampDutyRate.objects.select_related("state"):
            rates.setdefault(r.state.code, {"name": r.state.name, "rates": {}})["rates"][r.buyer] = {
                "sd": float(r.stamp_duty_pct), "reg": float(r.registration_pct),
                "cap": float(r.registration_cap) if r.registration_cap else None,
                "flat": float(r.registration_flat) if r.registration_flat else None, "notes": r.notes}
        ctx["rates"] = rates
    return render(request, f"tools/{slug.replace('-', '_')}.html", ctx)
