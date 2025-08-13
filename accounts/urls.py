# accounts/urls.py
from django.urls import path
from . import views
from django.urls import reverse_lazy
from django.contrib.auth.views import (
    PasswordResetView, PasswordResetDoneView,
    PasswordResetConfirmView, PasswordResetCompleteView
)
from django.conf import settings


app_name = 'accounts'

urlpatterns = [
    # профиль/редирект
    path('profile/', views.profile, name='profile'),
    path('switch/<str:role>/', views.switch_role, name='switch_role'),
    path('role-redirect/', views.role_redirect, name='role_redirect'),

    # активация
    path('activate/<uidb64>/<token>/', views.activate_account, name='activate'),

    # регистрация
    path('register/', views.client_register, name='client_register'),
    path('register/agent/', views.agent_register, name='agent_register'),

    # модерация
    path('approve/<uuid:token>/', views.approve_company_registration, name='approve_company_registration'),
    path('deny/<uuid:token>/', views.deny_company_registration, name='deny_company_registration'),


    # Активация и повторная отправка письма активации
    path('register/resend/', views.resend_activation_request, name='resend_activation'),
    path('activate/<uidb64>/<token>/', views.activate_account, name='activate'),

    # клиенты/договоры
    path('clients/', views.client_list, name='client_list'),
    path('clients/<int:pk>/', views.client_detail, name='client_detail'),
    path('clients/add/', views.client_create, name='client_create'),
    path('clients/<int:client_id>/contracts/add/', views.contract_create, name='contract_create'),

    # дашборды
    path('dashboard/client/', views.client_dashboard, name='client_dashboard'),
    path('dashboard/agent/', views.agent_dashboard, name='agent_dashboard'),
    path('dashboard/manager/', views.manager_dashboard, name='manager_dashboard'),
    path('dashboard/specialist/', views.specialist_dashboard, name='specialist_dashboard'),
    path('dashboard/head-customs/', views.head_customs_dashboard, name='head_customs_dashboard'),
    path('dashboard/head-clients/', views.head_clients_dashboard, name='head_clients_dashboard'),
    path('dashboard/accountant/', views.accountant_dashboard, name='accountant_dashboard'),
    path('dashboard/director/', views.director_dashboard, name='director_dashboard'),
    path('dashboard/internal-attractor/', views.internal_attractor_dashboard, name='internal_attractor_dashboard'),
    path('dashboard/legal/', views.legal_dashboard, name='legal_dashboard'),

    # === Сброс пароля с HTML-письмом ===
    path(
        'password_reset/',
        PasswordResetView.as_view(
            template_name='registration/password_reset_form.html',
            email_template_name='registration/password_reset_email.txt',
            html_email_template_name='registration/password_reset_email.html',  # ВАЖНО
            subject_template_name='registration/password_reset_subject.txt',
            from_email=getattr(settings, 'DEFAULT_FROM_EMAIL', None),
            success_url=reverse_lazy('password_reset_done'),
        ),
        name='password_reset',
    ),
    path(
        'password_reset/done/',
        PasswordResetDoneView.as_view(
            template_name='registration/password_reset_done.html'
        ),
        name='password_reset_done',
    ),
    path(
        'reset/<uidb64>/<token>/',
        PasswordResetConfirmView.as_view(
            template_name='registration/password_reset_confirm.html',
            success_url=reverse_lazy('password_reset_complete'),
        ),
        name='password_reset_confirm',
    ),
    path(
        'reset/done/',
        PasswordResetCompleteView.as_view(
            template_name='registration/password_reset_complete.html'
        ),
        name='password_reset_complete',
    ),
]
