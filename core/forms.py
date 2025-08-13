from django import forms

class ContactForm(forms.Form):
    name = forms.CharField(max_length=100, label="Имя")
    email = forms.EmailField(label="Email")
    phone = forms.CharField(max_length=20, required=False, label="Телефон")
    message = forms.CharField(widget=forms.Textarea, label="Сообщение")