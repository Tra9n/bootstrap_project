import logging
from smtplib import SMTPException

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.views import LoginView
from django.core.mail import send_mail
from django.db import transaction
from django.urls import reverse_lazy
from django.views.generic import CreateView

from .forms import LoginForm, RegistrationForm

logger = logging.getLogger(__name__)


class RegisterView(CreateView):
    form_class = RegistrationForm
    template_name = "users/auth_form.html"
    success_url = reverse_lazy("users:login")
    extra_context = {"form_title": "Регистрация", "submit_label": "Зарегистрироваться"}

    def form_valid(self, form):
        response = super().form_valid(form)
        transaction.on_commit(self.send_welcome_email, using=self.object._state.db)
        return response

    def send_welcome_email(self):
        try:
            send_mail(
                "Добро пожаловать!",
                "Вы успешно зарегистрировались в нашем магазине.",
                settings.DEFAULT_FROM_EMAIL,
                [self.object.email],
            )
        except (SMTPException, OSError):
            logger.warning("Не удалось отправить приветственное письмо.", exc_info=True)
            messages.warning(self.request, "Аккаунт создан. Не удалось отправить приветственное письмо.")


class EmailLoginView(LoginView):
    authentication_form = LoginForm
    template_name = "users/auth_form.html"
    extra_context = {"form_title": "Вход", "submit_label": "Войти"}
