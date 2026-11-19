from django.urls import path

from . import views

app_name = "tools"

urlpatterns = [
    path("", views.index, name="index"),
    path("emi-calculator/", views.emi_calculator, name="emi"),
    path("loan-eligibility/", views.loan_eligibility_view, name="eligibility"),
    path("stamp-duty-calculator/", views.stamp_duty, name="stamp_duty"),
    path("area-converter/", views.area_converter, name="area"),
]
