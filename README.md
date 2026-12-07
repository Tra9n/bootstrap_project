# Интернет-магазин (Django)

Учебный проект интернет-магазина.

## Запуск
1. `python -m venv .venv`
2. `.venv\Scripts\activate` (Windows)
3. `pip install -r requirements.txt`
4. `python manage.py migrate`
5. `python manage.py runserver`

По умолчанию приветственное письмо выводится в терминал сервера. Для отправки
на почту задайте в локальном `.env` параметры `EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend`,
`EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`,
`EMAIL_USE_TLS` и `DEFAULT_FROM_EMAIL`.

## Модерация товаров

После `python manage.py migrate` выполните `python manage.py create_moderator_group`.
В админке добавьте нужного пользователя в группу «Модератор продуктов».
Новые товары создаются как черновики с текущим пользователем в качестве владельца.
Для публикации администратор выставляет флаг «Опубликован» у товара в админке.
Модератор может снять товар с публикации или удалить его с карточки товара.
У товаров, созданных до этой миграции, владелец не задан и статус — черновик.
