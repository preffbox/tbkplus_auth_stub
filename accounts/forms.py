# accounts/forms.py
from django import forms
from .models import Client, Contract
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User

class ClientRegisterForm(forms.ModelForm):
    email = forms.EmailField(label="E‑mail", required=True)
    first_name = forms.CharField(label="Имя", required=True)
    last_name  = forms.CharField(label="Фамилия", required=True)
    company_name = forms.CharField(label="Краткое название компании", required=True)
    inn = forms.CharField(label="ИНН", required=True)

    class Meta:
        model = User
        fields = ("email", "first_name", "last_name")

    def clean_email(self):
        email = (self.cleaned_data.get("email") or "").strip().lower()
        if User.objects.filter(email__iexact=email).exists() or \
           User.objects.filter(username__iexact=email).exists():
            raise forms.ValidationError("Пользователь с таким e‑mail уже зарегистрирован.")
        return email

    def clean_inn(self):
        inn = (self.cleaned_data.get("inn") or "").strip()
        if not inn.isdigit() or len(inn) not in (10, 12):
            raise forms.ValidationError("ИНН должен содержать 10 или 12 цифр.")
        return inn

    def save(self, commit=True):
        user = super().save(commit=False)
        email = self.cleaned_data["email"].strip().lower()
        user.username = email
        user.email = email
        user.set_unusable_password()
        if commit:
            user.save()
        return user

class ClientForm(forms.ModelForm):
    class Meta:
        model = Client
        fields = [
            'short_name', 'full_name', 'inn', 'payer_name', 'payer_inn', 'agent_name',
            'main_manager', 'backup_manager', 'main_specialist', 'backup_specialist'
        ]

from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User

class AgentRegisterForm(UserCreationForm):
    email = forms.EmailField(required=True)
    name = forms.CharField(label="Название агента", max_length=255)
    address = forms.CharField(label="Адрес", max_length=255, required=False)
    inn = forms.CharField(label="ИНН", max_length=12, required=False)
    kpp = forms.CharField(label="КПП", max_length=10, required=False)
    contract_number = forms.CharField(label="№ договора", max_length=10, required=False)
    contract_date = forms.DateField(label="Дата договора", required=False, widget=forms.DateInput(attrs={"type": "date"}))
    note = forms.CharField(label="Примечание", max_length=50, required=False)

    class Meta:
        model = User
        fields = ("username", "email", "name", "address", "inn", "kpp", "contract_number", "contract_date", "note", "password1", "password2")

class ContractForm(forms.ModelForm):
    class Meta:
        model = Contract
        exclude = ('client',)  # клиент передаётся вьюхой
