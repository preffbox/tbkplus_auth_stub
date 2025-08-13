from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from .forms import OrderCreateForm, OrderDocumentFormSet
from .models import Order, OrderDocument, AssignmentTable, AssignmentMember

@login_required
def create_order(request):
    if request.method == 'POST':
        order_form = OrderCreateForm(request.POST)
        formset = OrderDocumentFormSet(request.POST, request.FILES, queryset=OrderDocument.objects.none())
        if order_form.is_valid() and formset.is_valid():
            # 1. Сохраняем поручение, привязываем клиента (request.user)
            order = order_form.save(commit=False)
            order.client = request.user
            order.save()
            # 2. Сохраняем файлы, связываем с поручением и автором
            for doc_form in formset.cleaned_data:
                if doc_form and doc_form.get('file'):
                    doc = OrderDocument(
                        order=order,
                        file=doc_form['file'],
                        uploaded_by=request.user,
                        original_filename=doc_form.get('original_filename', '')
                    )
                    doc.save()
            # 3. (Опционально) — тут можно автоназначить основного менеджера/специалиста по закреплению
            # (реализуется отдельной функцией)
            return redirect('order_success')  # или куда нужно
    else:
        order_form = OrderCreateForm()
        formset = OrderDocumentFormSet(queryset=OrderDocument.objects.none())
    return render(request, 'orders/create_order.html', {
        'order_form': order_form,
        'formset': formset,
    })
