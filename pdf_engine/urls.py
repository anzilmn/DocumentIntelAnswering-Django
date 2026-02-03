from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('chat/<int:doc_id>/', views.chat_view, name='chat_view'),
    path('summarize/<int:doc_id>/', views.summarize_view, name='summarize'), # NEW
    path('delete/<int:doc_id>/', views.delete_document, name='delete_document'),
]