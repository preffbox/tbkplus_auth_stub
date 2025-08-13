# core/models.py
import bleach
from django.utils.safestring import mark_safe
from django.db import models
from django.core.exceptions import ValidationError
from django.utils import timezone
from datetime import date as date_type

class News(models.Model):
    STATUS_CHOICES = [
        ('good', 'Это здорово!'),
        ('sad', 'Это грустно!'),
        ('info', 'Для сведения'),
        ('legal', 'Советуют наши юристы'),
    ]
    title = models.CharField('Кратко', max_length=120)
    content = models.TextField('Текст новости')
    date = models.DateField('Дата публикации', default=timezone.now)
    status = models.CharField('Статус', max_length=12, choices=STATUS_CHOICES, default='info')
    image = models.ImageField('Фото (опционально)', upload_to='news_img/', blank=True, null=True)
    pdf = models.FileField('PDF-файл (опционально)', upload_to='news_pdf/', blank=True, null=True)

    class Meta:
        ordering = ['-date']

    def clean(self):
        news_date = self.date
        if hasattr(news_date, 'date'):
            news_date = news_date.date()
        today = timezone.now().date()
        if news_date > today:
            raise ValidationError({'date': 'Дата новости не может быть позже сегодняшней!'})

    def get_content_safe(self):
        """
        Возвращает очищенный HTML-контент с поддержкой ссылок.
        Разрешены: <a>, <p>, <br>, <strong>, <em>, <ul>, <ol>, <li>
        Разрешён атрибут: href, target (только у <a>)
        """
        allowed_tags = [
            'a', 'p', 'br', 'strong', 'em', 'ul', 'ol', 'li', 'span', 'div'
        ]
        allowed_attributes = {
            'a': ['href', 'target'],  # target="_blank" разрешён
            'span': ['style'],
            'div': ['style']
        }
        cleaned = bleach.clean(
            self.content,
            tags=allowed_tags,
            attributes=allowed_attributes,
            strip=True  # Удаляет неразрешённые теги (не оставляет как текст)
        )
        return mark_safe(cleaned)  # Помечаем как безопасный HTML

    def __str__(self):
        return f"[{self.get_status_display()}] {self.title}"
