from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse
from .models import Document, ChatMessage
from .utils import process_pdf, ask_local_ai

def home(request):
    if request.method == "POST" and request.FILES.get('pdf_file'):
        pdf = request.FILES['pdf_file']
        doc = Document.objects.create(file=pdf, title=pdf.name)
        process_pdf(doc.file.path, doc.id)
        return redirect('chat_view', doc_id=doc.id)
    
    documents = Document.objects.all().order_by('-uploaded_at')
    return render(request, 'pdf_engine/home.html', {'documents': documents})

def chat_view(request, doc_id):
    doc = get_object_or_404(Document, id=doc_id)
    chat_history = doc.chats.all()
    
    if request.method == "POST":
        query = request.POST.get('query')
        answer = ask_local_ai(doc_id, query)
        ChatMessage.objects.create(document=doc, user_query=query, ai_response=answer)
        return JsonResponse({'answer': answer})

    return render(request, 'pdf_engine/chat.html', {'doc': doc, 'chat_history': chat_history})

def summarize_view(request, doc_id):
    """Special endpoint just for the TL;DR button"""
    summary = ask_local_ai(doc_id, "", is_summary=True)
    return JsonResponse({'summary': summary})

from django.shortcuts import get_object_or_404, redirect
from .models import Document  # Make sure this matches your model name

def delete_document(request, doc_id):
    if request.method == "POST":
        doc = get_object_or_404(Document, id=doc_id)
        doc.delete()
    return redirect('home') # Change this to the name of your main view