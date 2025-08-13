# accounts/views.py
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User, Group
from django.http import HttpResponseForbidden, HttpResponse
from django.contrib import messages
from django.urls import reverse
from django.utils.http import urlsafe_base64_decode
from django.utils.encoding import force_str
from django.contrib.auth.tokens import default_token_generator
from django.contrib.auth import get_user_model
from django.views.decorators.http import require_GET
from django.conf import settings

from .forms import ClientForm, ContractForm, ClientRegisterForm, AgentRegisterForm
from .models import Client, Contract, Agent, PendingRegistration
from .emails import (
    send_activation_email,
    send_company_review_email,
    send_applicant_denied_email,
)

import time

UserModel = get_user_model()

# ----- Редиректы по ролям -----
ROLE_TARGETS = {
    'client': 'accounts:client_dashboard',
    'agent': 'accounts:agent_dashboard',
    'manager': 'accounts:manager_dashboard',           # clients_dept
    'specialist': 'accounts:specialist_dashboard',     # customs_dept
    'head_customs': 'accounts:head_customs_dashboard',
    'head_clients': 'accounts:head_clients_dashboard',
    'accountant': 'accounts:accountant_dashboard',
    'legal': 'accounts:legal_dashboard',
    'internal_attractor': 'accounts:internal_attractor_dashboard',
    'director': 'accounts:director_dashboard',
}

def in_group(user, name: str) -> bool:
    return user.is_authenticated and user.groups.filter(name=name).exists()

@login_required
def switch_role(request, role: str):
    if not in_group(request.user, 'supervisor'):
        return HttpResponseForbidden("Недостаточно прав")
    if role in ROLE_TARGETS:
        request.session['act_as_role'] = role
    else:
        request.session.pop('act_as_role', None)
    return redirect('accounts:role_redirect')

@login_required
def role_redirect(request):
    u = request.user

    # Если supervisor выбрал "режим просмотра"
    act_as = request.session.get('act_as_role')
    if in_group(u, 'supervisor') and act_as in ROLE_TARGETS:
        return redirect(ROLE_TARGETS[act_as])

    # По умолчанию для supervisor
    if in_group(u, 'supervisor'):
        return redirect('accounts:director_dashboard')

    # Внешние пользователи
    if hasattr(u, 'agent_profile') or in_group(u, 'agents'):
        return redirect('accounts:agent_dashboard')
    if hasattr(u, 'client_profile') or in_group(u, 'clients'):
        return redirect('accounts:client_dashboard')

    # Руководители отделов
    if hasattr(u, 'profile'):
        if getattr(u.profile, 'is_head_of_customs_dept', False):
            return redirect('accounts:head_customs_dashboard')
        if getattr(u.profile, 'is_head_of_client_dept', False):
            return redirect('accounts:head_clients_dashboard')

    # Спец‑роли
    if in_group(u, 'internal_attractor'):
        return redirect('accounts:internal_attractor_dashboard')
    if in_group(u, 'legal_dept'):
        return redirect('accounts:legal_dashboard')

    # Отделы
    if in_group(u, 'accounts_dept'):
        return redirect('accounts:accountant_dashboard')
    if in_group(u, 'customs_dept'):
        return redirect('accounts:specialist_dashboard')
    if in_group(u, 'clients_dept'):
        return redirect('accounts:manager_dashboard')

    # Фолбэк
    return redirect('accounts:manager_dashboard')

@login_required
def profile(request):
    return role_redirect(request)

# ----- Активация аккаунта по ссылке -----
def activate_account(request, uidb64, token):
    """
    1) Проверяем токен и активируем пользователя;
    2) Перенаправляем на стандартную форму установки пароля (password_reset_confirm).
    """
    try:
        uid = force_str(urlsafe_base64_decode(uidb64))
        user = UserModel.objects.get(pk=uid)
    except (TypeError, ValueError, OverflowError, UserModel.DoesNotExist):
        user = None

    if user is not None and default_token_generator.check_token(user, token):
        if not user.is_active:
            user.is_active = True
            user.save(update_fields=["is_active"])
        reset_token = default_token_generator.make_token(user)
        return redirect(reverse('password_reset_confirm', args=[uidb64, reset_token]))
    else:
        messages.error(request, "Ссылка недействительна или устарела. Используйте «Забыли пароль?» для новой ссылки.")
        return redirect('login')

# ----- Повторная отправка письма активации (с антиспамом) -----
def resend_activation_request(request):
    """
    POST: принимает email (он же username), находит НЕактивного пользователя и отправляет
    ему активационное письмо ещё раз. Доступно без авторизации.
    Ограничение: не чаще, чем раз в settings.RESEND_COOLDOWN_MINUTES (по e‑mail).
    """
    if request.method != "POST":
        messages.error(request, "Неверный метод запроса.")
        return redirect('accounts:client_register')

    email = (request.POST.get("email") or "").strip().lower()
    if not email:
        email = (request.session.get('last_reg_email') or "").strip().lower()

    if not email:
        messages.error(request, "Укажите e‑mail и повторите.")
        return redirect('accounts:client_register')

    user = UserModel.objects.filter(username__iexact=email).first() or \
           UserModel.objects.filter(email__iexact=email).first()

    if not user:
        messages.error(request, "Пользователь с таким e‑mail не найден.")
        return redirect('accounts:client_register')

    if user.is_active:
        messages.info(request, "Пользователь уже активирован. Используйте вход или «Забыли пароль?» для восстановления пароля.")
        return redirect('accounts:client_register')

    # --- Антиспам по e‑mail ---
    cooldown_minutes = getattr(settings, 'RESEND_COOLDOWN_MINUTES', 5)
    now_epoch = int(time.time())
    resend_ts = request.session.get('resend_timestamps', {})  # dict: email -> epoch
    last_epoch = int(resend_ts.get(email, 0))
    remains = last_epoch + cooldown_minutes * 60 - now_epoch
    if remains > 0:
        mins_left = (remains + 59) // 60
        messages.error(request, f"Повторная отправка доступна через {mins_left} мин.")
        return redirect('accounts:client_register')

    try:
        send_activation_email(request, user)
        messages.success(request, "resend_sent")  # флаг для попапа
        # фиксируем время отправки
        resend_ts[email] = now_epoch
        request.session['resend_timestamps'] = resend_ts
        request.session.modified = True
    except Exception as e:
        messages.error(request, f"Не удалось отправить письмо: {e}")

    return redirect('accounts:client_register')

# ----- Регистрация -----
def agent_register(request):
    if request.method == "POST":
        form = AgentRegisterForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.email = form.cleaned_data["email"]
            user.save()
            agents_group, _ = Group.objects.get_or_create(name='agents')
            user.groups.add(agents_group)
            Agent.objects.create(
                user=user,
                name=form.cleaned_data["name"],
                address=form.cleaned_data["address"],
                inn=form.cleaned_data["inn"],
                kpp=form.cleaned_data["kpp"],
                contract_number=form.cleaned_data["contract_number"],
                contract_date=form.cleaned_data["contract_date"],
                note=form.cleaned_data["note"],
                is_current=True
            )
            return redirect("login")
    else:
        form = AgentRegisterForm()
    return render(request, "accounts/agent_register.html", {"form": form})

def client_register(request):
    ref_agent = None
    ref_code = request.GET.get('ref')
    if ref_code:
        try:
            ref_agent = User.objects.get(username=ref_code)
        except User.DoesNotExist:
            ref_agent = None

    if request.method == "POST":
        form = ClientRegisterForm(request.POST)
        if form.is_valid():
            # Создаём пользователя НЕактивным, логин = email (задаётся в форме save)
            user = form.save(commit=False)
            user.is_active = False
            user.save()
            request.session['last_reg_email'] = user.email  # запомним для повторной отправки

            # Группа клиентов
            clients_group, _ = Group.objects.get_or_create(name='clients')
            user.groups.add(clients_group)

            inn = form.cleaned_data["inn"]
            company_name = form.cleaned_data["company_name"]

            # Если ИНН уже существует — запускаем модерацию
            if Client.objects.filter(inn=inn).exists():
                pending = PendingRegistration.objects.create(
                    email=user.email,
                    first_name=user.first_name,
                    last_name=user.last_name,
                    company_name=company_name,
                    inn=inn,
                    user=user,
                )
                # Уже зарегистрированные пользователи этой компании (если у тебя есть ClientProfile с inn)
                existing_users = list(
                    UserModel.objects.filter(
                        is_active=True,
                        groups__name='clients',
                        client_profile__inn=inn
                    ).values('email', 'first_name', 'last_name', 'date_joined')
                ) if hasattr(UserModel, 'client_profile') else []

                review_to = getattr(settings, 'SUPPORT_EMAIL', 'v.vasilkov@tbkplus.ru')
                try:
                    send_company_review_email(request, pending, existing_users, review_to)
                except Exception as e:
                    messages.error(request, f"Не удалось уведомить модератора: {e}")
                messages.success(request, "moderation_sent")
                return redirect("accounts:client_register")

            # ИНН новый — создаём карточку клиента и шлём активацию сразу
            Client.objects.create(
                short_name=company_name,
                inn=inn,
                agent=ref_agent
            )
            try:
                send_activation_email(request, user)
                messages.success(request, "activation_sent")
            except Exception as e:
                messages.error(request, f"Не удалось отправить письмо: {e}")
            return redirect("accounts:client_register")
    else:
        form = ClientRegisterForm()

    last_email = request.session.pop('last_reg_email', '')
    return render(request, "accounts/client_register.html", {
        "form": form,
        "ref_agent": ref_agent,
        "last_email": last_email,
    })

# --- approve/deny регистрации по ИНН (по токену PendingRegistration) ---
@require_GET
def approve_company_registration(request, token):
    pending = get_object_or_404(PendingRegistration, token=token)
    if pending.status != 'pending':
        return HttpResponse("Заявка уже обработана.", status=400)

    user = pending.user
    if not user:
        return HttpResponse("Пользователь не найден.", status=404)

    pending.status = 'approved'
    pending.save(update_fields=['status'])
    try:
        send_activation_email(request, user)
        return HttpResponse("Одобрено. Письмо с активацией отправлено пользователю.")
    except Exception as e:
        return HttpResponse(f"Одобрено, но письмо не отправлено: {e}", status=500)

@require_GET
def deny_company_registration(request, token):
    pending = get_object_or_404(PendingRegistration, token=token)
    if pending.status != 'pending':
        return HttpResponse("Заявка уже обработана.", status=400)

    pending.status = 'denied'
    pending.save(update_fields=['status'])
    try:
        send_applicant_denied_email(request, pending)
        return HttpResponse("Отклонено. Пользователю отправлено уведомление.")
    except Exception as e:
        return HttpResponse(f"Отклонено, но письмо не отправлено: {e}", status=500)

# ----- Клиенты / Договоры -----
@login_required
def client_list(request):
    clients = Client.objects.all()
    return render(request, 'accounts/client_list.html', {'clients': clients})

@login_required
def client_detail(request, pk):
    client = get_object_or_404(Client, pk=pk)
    contracts = client.contracts.all()
    return render(request, 'accounts/client_detail.html', {'client': client, 'contracts': contracts})

@login_required
def client_create(request):
    if request.method == 'POST':
        form = ClientForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('accounts:client_list')
    else:
        form = ClientForm()
    return render(request, 'accounts/client_form.html', {'form': form})

@login_required
def contract_create(request, client_id):
    client = get_object_or_404(Client, pk=client_id)
    if request.method == 'POST':
        form = ContractForm(request.POST)
        if form.is_valid():
            contract = form.save(commit=False)
            contract.client = client
            contract.save()
            return redirect('accounts:client_detail', pk=client.id)
    else:
        form = ContractForm()
    return render(request, 'accounts/contract_form.html', {'form': form, 'client': client})

# ----- Дашборды -----
@login_required
def client_dashboard(request):
    return render(request, "accounts/client_dashboard.html")

@login_required
def agent_dashboard(request):
    return render(request, "accounts/agent_dashboard.html")

@login_required
def manager_dashboard(request):
    return render(request, "accounts/manager_dashboard.html")

@login_required
def specialist_dashboard(request):
    return render(request, "accounts/specialist_dashboard.html")

@login_required
def head_customs_dashboard(request):
    return render(request, "accounts/head_customs_dashboard.html")

@login_required
def head_clients_dashboard(request):
    return render(request, "accounts/head_clients_dashboard.html")

@login_required
def accountant_dashboard(request):
    return render(request, "accounts/accountant_dashboard.html")

@login_required
def director_dashboard(request):
    return render(request, "accounts/director_dashboard.html")

@login_required
def legal_dashboard(request):
    return render(request, "accounts/legal_dashboard.html")

@login_required
def internal_attractor_dashboard(request):
    return render(request, "accounts/internal_attractor_dashboard.html")
