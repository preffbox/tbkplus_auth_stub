from django.contrib import admin
from .models import (
    Order, AssignmentTable, AssignmentMember, AssignmentHistory,
    ChatThread, ChatMessage, OrderDocument
)
from django import forms
from django.core.exceptions import ValidationError
from django.forms.models import BaseInlineFormSet


# OrderDocument admin (как раньше)
class OrderDocumentAdmin(admin.ModelAdmin):
    list_display = ('order', 'file', 'uploaded_by', 'uploaded_at', 'original_filename')
    readonly_fields = ('uploaded_at',)

admin.site.register(OrderDocument, OrderDocumentAdmin)

# Инлайн для сообщений в чате
class ChatMessageInline(admin.TabularInline):
    model = ChatMessage
    extra = 0

# ChatThread admin с инлайном сообщений
@admin.register(ChatThread)
class ChatThreadAdmin(admin.ModelAdmin):
    list_display = ('order', 'topic', 'created')
    inlines = [ChatMessageInline]

# --- Главное: инлайн для AssignmentMember в AssignmentTable ---
class AssignmentMemberInlineFormSet(BaseInlineFormSet):
    def clean(self):
        super().clean()
        # Для каждой роли по клиенту должен быть только один основной и активный
        # Валидация на уровне всей формы (batch edit)
        for role in ['manager', 'specialist']:
            primary_active = [
                form for form in self.forms
                if not form.cleaned_data.get('DELETE', False) and
                form.cleaned_data.get('role') == role and
                form.cleaned_data.get('is_primary', False) and
                form.cleaned_data.get('is_active', True)
            ]
            if len(primary_active) > 1:
                raise ValidationError(
                    f'Для роли "{dict(AssignmentMember.ROLE_CHOICES)[role]}" '
                    f'может быть только один основной и активный исполнитель!'
                )

class AssignmentMemberInline(admin.TabularInline):
    model = AssignmentMember
    extra = 0
    fields = ('user', 'role', 'is_primary', 'is_active')
    verbose_name = 'Исполнитель'
    verbose_name_plural = 'Исполнители'
    formset = AssignmentMemberInlineFormSet  # Используем кастомный formset!

@admin.register(AssignmentTable)
class AssignmentTableAdmin(admin.ModelAdmin):
    list_display = ('client', 'comment')
    inlines = [AssignmentMemberInline]

# Order admin (стандартно)
@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ('topic', 'client', 'status', 'created', 'assigned_by', 'assigned_at')

# AssignmentHistory admin (стандартно)
@admin.register(AssignmentHistory)
class AssignmentHistoryAdmin(admin.ModelAdmin):
    list_display = ('order', 'changed_by', 'old_member', 'new_member', 'changed_at', 'comment')

# ChatMessage отдельно (если хочешь видеть список всех сообщений вне чата)
@admin.register(ChatMessage)
class ChatMessageAdmin(admin.ModelAdmin):
    list_display = ('thread', 'author', 'direction', 'status', 'created', 'text')
    list_filter = ('status', 'direction', 'author')
    search_fields = ('text',)

