# core/views.py
from django.shortcuts import render
from .models import News
from django.core.mail import send_mail
from django.conf import settings
from django.contrib import messages
from .forms import ContactForm

def index(request):
    # последние 4 новости для главной страницы
    news_list = News.objects.all()[:4]
    return render(request, 'core/index.html', {'news_list': news_list})

def documents(request):
    return render(request, 'core/documents.html')

def news(request):
    # все новости для отдельной страницы
    news_list = News.objects.all()
    return render(request, 'core/news.html', {'news_list': news_list})

def contacts(request):
    if request.method == 'POST':
        form = ContactForm(request.POST)
        if form.is_valid():
            try:
                subject = f"Сообщение с сайта от {form.cleaned_data['name']}"
                message = f"""
Имя: {form.cleaned_data['name']}
Email: {form.cleaned_data['email']}
Телефон: {form.cleaned_data['phone']}
Сообщение:
{form.cleaned_data['message']}
                """
                send_mail(
                    subject=subject,
                    message=message,
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    recipient_list=['info@tbkplus.ru'],  # Куда приходит письмо
                    fail_silently=False,
                )
                messages.success(request, "Спасибо! Ваше сообщение отправлено.")
                # Сбрасываем форму после успешной отправки
                form = ContactForm()
            except Exception as e:
                messages.error(request, f"Ошибка при отправке: {e}")
        else:
            messages.error(request, "Пожалуйста, исправьте ошибки в форме.")
    else:
        form = ContactForm()

    return render(request, 'core/contacts.html', {'form': form})

def partnership(request):
    return render(request, 'core/partnership.html')