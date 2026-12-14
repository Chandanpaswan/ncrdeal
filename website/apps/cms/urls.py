from django.urls import path

from . import views

app_name = "cms"

urlpatterns = [
    path("contact/", views.contact, name="contact"),
    path("faqs/", views.faqs, name="faqs"),
    path("sitemap/", views.html_sitemap, name="sitemap"),
    path("about/", views.page, {"slug": "about"}, name="about"),
    path("careers/", views.page, {"slug": "careers"}, name="careers"),
    path("privacy-policy/", views.page, {"slug": "privacy-policy"}, name="privacy"),
    path("terms/", views.page, {"slug": "terms"}, name="terms"),
    path("disclaimer/", views.page, {"slug": "disclaimer"}, name="disclaimer"),
    path("page/<slug:slug>/", views.page, name="page"),
]
