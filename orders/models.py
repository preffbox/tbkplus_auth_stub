# orders/models.py

from django.db import models
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError


# Поручение (основная бизнес-сущность)
class Order(models.Model):
    topic = models.CharField("Тема/описание", max_length=255)
    client = models.ForeignKey(User, related_name='client_orders', on_delete=models.CASCADE)
    status = models.CharField(max_length=50, default='new')
    created = models.DateTimeField(auto_now_add=True)
    main_manager = models.ForeignKey(User, related_name='main_manager_orders', on_delete=models.SET_NULL, null=True, blank=True)
    main_specialist = models.ForeignKey(User, related_name='main_specialist_orders', on_delete=models.SET_NULL, null=True, blank=True)
    assigned_by = models.ForeignKey(User, related_name='assigned_orders', on_delete=models.SET_NULL, null=True, blank=True)
    assigned_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"{self.topic} (#{self.id})"
        
# Таблица закрепления исполнителей по клиенту
class AssignmentTable(models.Model):
    client = models.ForeignKey(User, related_name='assignments_client', on_delete=models.CASCADE)
    comment = models.TextField(blank=True)

    def __str__(self):
        return f"Закрепление для {self.client}"

# Исполнитель (менеджер/специалист) в рамках закрепления по клиенту
class AssignmentMember(models.Model):
    assignment = models.ForeignKey(AssignmentTable, related_name='members', on_delete=models.CASCADE)
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    ROLE_CHOICES = [
        ('manager', 'Менеджер'),
        ('specialist', 'Специалист'),
    ]
    role = models.CharField(max_length=20, choices=ROLE_CHOICES)
    is_primary = models.BooleanField(default=False)  # True — основной, False — запасной
    is_active = models.BooleanField(default=True)    # False — временно не участвует (отпуск, болезнь)

    def clean(self):
    # Проверка: только один основной и активный по клиенту и роли
        if self.is_primary and self.is_active:
            qs = AssignmentMember.objects.filter(
                assignment=self.assignment,
                role=self.role,
                is_primary=True,
                is_active=True
            ).exclude(pk=self.pk)
            if qs.exists():
                raise ValidationError(
                    f'Для клиента "{self.assignment.client}" и роли "{self.get_role_display()}" уже есть основной и активный исполнитель.'
                )


    def __str__(self):
        return f"{self.user} ({self.get_role_display()}) {'[основной]' if self.is_primary else '[запасной]'}"

# История изменений исполнителей по поручению
class AssignmentHistory(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE)
    changed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    old_member = models.ForeignKey(AssignmentMember, related_name='old_member_history', on_delete=models.SET_NULL, null=True, blank=True)
    new_member = models.ForeignKey(AssignmentMember, related_name='new_member_history', on_delete=models.SET_NULL, null=True, blank=True)
    changed_at = models.DateTimeField(auto_now_add=True)
    comment = models.TextField(blank=True)

    def __str__(self):
        return f"История изменений для {self.order}"

# Переписка по поручению (чат)
class ChatThread(models.Model):
    order = models.OneToOneField(Order, on_delete=models.CASCADE, related_name='chat_thread')
    created = models.DateTimeField(auto_now_add=True)
    topic = models.CharField(max_length=255, blank=True)

    def __str__(self):
        return f"Чат по поручению {self.order}"

# Сообщение в чате
class ChatMessage(models.Model):
    thread = models.ForeignKey(ChatThread, on_delete=models.CASCADE, related_name='messages')
    author = models.ForeignKey(User, on_delete=models.CASCADE)
    text = models.TextField(blank=True)
    created = models.DateTimeField(auto_now_add=True)
    direction = models.CharField(max_length=30, choices=[
        ('client_to_manager', 'Клиент → Менеджер'),
        ('manager_to_specialist', 'Менеджер → Специалист'),
        ('specialist_to_manager', 'Специалист → Менеджер'),
        ('manager_to_client', 'Менеджер → Клиент'),
    ])
    status = models.CharField(max_length=20, choices=[
        ('pending', 'На модерации'),
        ('approved', 'Одобрено'),
        ('declined', 'Отклонено/редактировано'),
        ('sent', 'Отправлено'),
    ], default='pending')
    parent = models.ForeignKey('self', null=True, blank=True, on_delete=models.SET_NULL)

    def __str__(self):
        return f"{self.author} ({self.direction}): {self.text[:30]}"

# Документы по поручению
class OrderDocument(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="documents")
    file = models.FileField(upload_to="orders/%Y/%m/%d/")
    uploaded_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)
    original_filename = models.CharField(max_length=255, blank=True)

    def save(self, *args, **kwargs):
        if not self.original_filename and self.file:
            self.original_filename = self.file.name
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.order} - {self.original_filename or self.file.name}"
