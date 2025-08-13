# accounts/emails.py
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.template import TemplateDoesNotExist
from django.utils.http import urlsafe_base64_encode
from django.utils.encoding import force_bytes
from django.contrib.auth.tokens import default_token_generator
from django.conf import settings
from django.urls import reverse


def _render_subject(path: str, context: dict, default: str) -> str:
    try:
        s = render_to_string(path, context).strip()
        return s or default
    except TemplateDoesNotExist:
        return default


def _render_body(html_path: str, txt_path: str, context: dict) -> tuple[str, str]:
    # HTML
    try:
        html_body = render_to_string(html_path, context)
    except TemplateDoesNotExist:
        html_body = ""
    # TXT (fallback обязателен)
    try:
        text_body = render_to_string(txt_path, context)
    except TemplateDoesNotExist:
        text_body = ""
    # Запасной txt, если шаблона нет вовсе
    if not text_body and html_body:
        # на крайний случай выдернем текст из контекста, чтобы письмо не было пустым
        text_body = "Пожалуйста, откройте это письмо в HTML-формате."
    return html_body, text_body


def _send_html_email(subject_tmpl: str, html_tmpl: str, txt_tmpl: str, context: dict, to_email: str, subject_fallback: str):
    subject = _render_subject(subject_tmpl, context, subject_fallback)
    html_body, text_body = _render_body(html_tmpl, txt_tmpl, context)

    from_email = getattr(settings, "DEFAULT_FROM_EMAIL", None) or getattr(settings, "EMAIL_HOST_USER", None)
    msg = EmailMultiAlternatives(subject, text_body or subject, from_email, [to_email])
    if html_body:
        msg.attach_alternative(html_body, "text/html")
    msg.send()


def send_activation_email(request, user):
    """
    HTML-письмо для активации аккаунта.
    Шаблоны:
      templates/email/activation_subject.txt
      templates/email/activation_email.html
      templates/email/activation_email.txt
    """
    uidb64 = urlsafe_base64_encode(force_bytes(user.pk))
    token = default_token_generator.make_token(user)
    activate_url = request.build_absolute_uri(
        reverse("accounts:activate", args=[uidb64, token])
    )

    context = {
        "user": user,
        "activate_url": activate_url,
    }

    _send_html_email(
        subject_tmpl="email/activation_subject.txt",
        html_tmpl="email/activation_email.html",
        txt_tmpl="email/activation_email.txt",
        context=context,
        to_email=user.email,
        subject_fallback="Подтверждение e‑mail — ТБК Плюс",
    )


def send_company_review_email(request, pending, existing_users, to_email):
    """
    Письмо модератору: заявка по уже существующему ИНН.
    Шаблоны:
      templates/email/company_review_subject.txt
      templates/email/company_review.html
      templates/email/company_review.txt
    """
    approve_url = request.build_absolute_uri(
        reverse("accounts:approve_company_registration", args=[str(pending.token)])
    )
    deny_url = request.build_absolute_uri(
        reverse("accounts:deny_company_registration", args=[str(pending.token)])
    )

    context = {
        "pending": pending,
        "existing_users": existing_users,
        "approve_url": approve_url,
        "deny_url": deny_url,
    }

    _send_html_email(
        subject_tmpl="email/company_review_subject.txt",
        html_tmpl="email/company_review.html",
        txt_tmpl="email/company_review.txt",
        context=context,
        to_email=to_email,
        subject_fallback=f"Проверка регистрации по ИНН {pending.inn} — {pending.company_name}",
    )


def send_applicant_denied_email(request, pending):
    """
    Письмо соискателю об отказе.
    Шаблоны:
      templates/email/company_deny_subject.txt
      templates/email/company_deny.html
      templates/email/company_deny.txt
    """
    context = {"pending": pending}

    _send_html_email(
        subject_tmpl="email/company_deny_subject.txt",
        html_tmpl="email/company_deny.html",
        txt_tmpl="email/company_deny.txt",
        context=context,
        to_email=pending.email,
        subject_fallback="Регистрация отклонена — ТБК Плюс",
    )
