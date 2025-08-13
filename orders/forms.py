from django import forms
from .models import Order, OrderDocument
from django.forms import modelformset_factory

class OrderCreateForm(forms.ModelForm):
    class Meta:
        model = Order
        fields = ['topic']

class OrderDocumentForm(forms.ModelForm):
    class Meta:
        model = OrderDocument
        fields = ['file', 'original_filename']
        widgets = {
            'original_filename': forms.TextInput(attrs={'placeholder': 'Оригинальное имя файла (опционально)'}),
        }

# Формсет для документов
OrderDocumentFormSet = modelformset_factory(
    OrderDocument,
    form=OrderDocumentForm,
    extra=2,  # по умолчанию 2 пустые формы для файлов
    can_delete=True
)
