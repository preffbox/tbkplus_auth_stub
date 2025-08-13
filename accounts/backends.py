# accounts/backends.py
from django.contrib.auth.backends import ModelBackend
from django.contrib.auth import get_user_model
from django.db.models import Q

UserModel = get_user_model()

class EmailPriorityBackend(ModelBackend):
    """
    Логика входа:
      - Если введено значение, содержащее '@' → это email: ищем по email (без учёта регистра).
      - Если '@' нет → это username:
          * допускаем ЛИШЬ для superuser (по username);
          * для остальных пользователей логин по username запрещён.
    Дополнительно:
      - user_can_authenticate() соблюдаем (is_active и т.п.).
      - По email берём первый найденный (email у нас уникальный на уровне админки/форм).
    """

    def authenticate(self, request, username=None, password=None, **kwargs):
        if username is None:
            # совместимость с формами, которые шлют 'email' вместо 'username'
            username = kwargs.get(UserModel.USERNAME_FIELD) or kwargs.get("email")

        if not username or not password:
            return None

        login_value = username.strip().lower()
        user = None

        if "@" in login_value:
            # 1) Вход по email (для всех типов пользователей)
            user = UserModel.objects.filter(email__iexact=login_value).first()
        else:
            # 2) Вход по username:
            #    Разрешаем только суперпользователю (чтобы не ломать исторические учётки).
            candidate = UserModel.objects.filter(username__iexact=login_value).first()
            if candidate and candidate.is_superuser:
                user = candidate
            else:
                # Явно запрещаем логин по username для не‑суперов
                return None

        if user and user.check_password(password) and self.user_can_authenticate(user):
            return user
        return None
