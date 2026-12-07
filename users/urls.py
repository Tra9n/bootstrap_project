from django.contrib.auth.views import LogoutView
from django.urls import path

from .views import EmailLoginView, RegisterView

app_name = "users"
urlpatterns = [
    path("register/", RegisterView.as_view(), name="register"),
    path("login/", EmailLoginView.as_view(), name="login"),
    path("logout/", LogoutView.as_view(), name="logout"),
]
