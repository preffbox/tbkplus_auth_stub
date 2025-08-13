# core/urls.py
from django.urls import path
from . import views

urlpatterns = [
    path('', views.index, name='index'),
    path('documents/', views.documents, name='documents'),
    path('news/', views.news, name='news'),
    path('contacts/', views.contacts, name='contacts'),
    path('partnership/', views.partnership, name='partnership'),
]
