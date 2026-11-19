from django.urls import path

from . import views

app_name = "core"

urlpatterns = [
    path("", views.home, name="home"),
    path("about/", views.page, {"slug": "about"}, name="about"),
    path("contact/", views.contact, name="contact"),
    path("faqs/", views.faqs, name="faqs"),
    path("careers/", views.page, {"slug": "careers"}, name="careers"),
    path("privacy-policy/", views.page, {"slug": "privacy-policy"}, name="privacy"),
    path("terms/", views.page, {"slug": "terms"}, name="terms"),
    path("disclaimer/", views.page, {"slug": "disclaimer"}, name="disclaimer"),
    path("newsletter/", views.newsletter, name="newsletter"),
    path("robots.txt", views.robots_txt, name="robots"),
    path("health/", views.health, name="health"),
]
