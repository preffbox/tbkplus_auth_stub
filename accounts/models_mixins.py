from django.db import models
from django.contrib.auth.models import User

class TimeStampedModel(models.Model):
    created = models.DateTimeField(auto_now_add=True, verbose_name="Создано")
    updated = models.DateTimeField(auto_now=True, verbose_name="Изменено")
    created_by = models.ForeignKey(
        User, null=True, blank=True, on_delete=models.SET_NULL,
        related_name="%(class)s_created", verbose_name="Кем создано"
    )
    updated_by = models.ForeignKey(
        User, null=True, blank=True, on_delete=models.SET_NULL,
        related_name="%(class)s_updated", verbose_name="Кем изменено"
    )

    class Meta:
        abstract = True  # Не будет отдельной таблицы, только как "примесь"
