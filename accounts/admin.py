# accounts/admin.py
from django.contrib import admin
from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import (
    UserProfile, ClientProfile, Client, Contract,
    Agent, InternalAttractorLink, PendingRegistration,
)

# --- User (кадровая учётка сотрудников) ---

class UserChangeForm(forms.ModelForm):
    class Meta:
        model = User
        fields = "__all__"

    def clean_email(self):
        email = (self.cleaned_data.get("email") or "").strip().lower()
        if not email:
            return email
        qs = User.objects.filter(email__iexact=email)
        if self.instance.pk:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise forms.ValidationError("Пользователь с таким e‑mail уже существует.")
        return email


class UserAdmin(BaseUserAdmin):
    """
    - Показываем и ищем по email.
    - При сохранении подставляем username = email (для НЕ суперпользователей),
      чтобы не ломать вход суперпользователя неожиданно.
    """
    form = UserChangeForm

    list_display = ("username", "email", "first_name", "last_name", "is_staff", "is_superuser")
    list_filter = ("is_staff", "is_superuser", "is_active", "groups")
    search_fields = ("username", "email", "first_name", "last_name")
    ordering = ("username",)

    def save_model(self, request, obj, form, change):
        email = (obj.email or "").strip().lower()
        if email and not obj.is_superuser:
            obj.username = email
        super().save_model(request, obj, form, change)


# Перерегистрируем User
admin.site.unregister(User)
admin.site.register(User, UserAdmin)


# --- Agent ---

@admin.register(Agent)
class AgentAdmin(admin.ModelAdmin):
    list_display = ("name", "inn", "is_current", "user")
    search_fields = ("name", "inn", "user__username", "user__email")
    list_filter = ("is_current",)


# --- UserProfile ---

@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "department", "position", "phone",
                    "is_head_of_client_dept", "is_head_of_customs_dept")
    list_filter = ("department", "is_head_of_client_dept", "is_head_of_customs_dept")
    search_fields = ("user__username", "user__email", "department", "position")


# --- ClientProfile ---

@admin.register(ClientProfile)
class ClientProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "company_name", "inn", "kpp", "phone", "email")
    search_fields = ("company_name", "inn", "user__username", "user__email")


# --- Client + InternalAttractorLink inline ---

class InternalAttractorLinkInline(admin.TabularInline):
    model = InternalAttractorLink
    extra = 1
    autocomplete_fields = ["user"]
    fields = ("user", "active", "comment")

    # В выборе пользователя показываем только сотрудников компании (is_staff)
    def formfield_for_foreignkey(self, db_field, request=None, **kwargs):
        if db_field.name == "user":
            kwargs["queryset"] = User.objects.filter(is_staff=True).order_by("username")
        return super().formfield_for_foreignkey(db_field, request, **kwargs)


@admin.register(Client)
class ClientAdmin(admin.ModelAdmin):
    list_display = (
        "short_name", "full_name", "inn",
        "payer_name", "payer_inn",
        "attracted_by",  # кто привлёк (внутр. привлеченец или агент)
        "main_manager", "backup_manager",
        "main_specialist", "backup_specialist",
    )
    search_fields = ("short_name", "full_name", "inn")
    list_filter = ("main_manager", "main_specialist")
    inlines = [InternalAttractorLinkInline]
    list_select_related = ("main_manager", "backup_manager", "main_specialist", "backup_specialist")

    @admin.display(description="Кто привлёк")
    def attracted_by(self, obj: Client) -> str:
        # Приоритет — активные внутренние привлеченцы
        links = obj.internal_attractors.filter(active=True).select_related("user")
        if links.exists():
            return ", ".join(link.user.get_username() for link in links)
        # Иначе — агент (User / строка)
        if getattr(obj, "agent", None):
            # если заполняете agent_name — показываем его, иначе логин агента
            return getattr(obj, "agent_name", None) or obj.agent.get_username()
        return "—"


# --- Contract ---

@admin.register(Contract)
class ContractAdmin(admin.ModelAdmin):
    list_display = ("client", "number", "date", "manager", "sales_specialist",
                    "expiry_date", "auto_prolongation")
    search_fields = ("number", "client__short_name", "manager", "sales_specialist")
    list_filter = ("date", "auto_prolongation", "expiry_date")


# --- PendingRegistration ---

@admin.register(PendingRegistration)
class PendingRegistrationAdmin(admin.ModelAdmin):
    list_display = ("email", "inn", "company_name", "status", "created_at")
    list_filter = ("status",)
    search_fields = ("email", "inn", "company_name", "first_name", "last_name")
