import os
from PyPDF2 import PdfReader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS
from langchain_ollama import OllamaLLM
from langchain_classic.chains import RetrievalQA
from langchain_core.prompts import PromptTemplate
from langchain_core.documents import Document as LangDocument
from django.conf import settings

def process_pdf(pdf_path, doc_id):
    """Extracts text, preserves page numbers, and saves to FAISS"""
    reader = PdfReader(pdf_path)
    documents = []
    
    # Track page numbers so the AI can "cite" them later
    for i, page in enumerate(reader.pages):
        content = page.extract_text()
        if content:
            # We wrap each page in a LangChain Document object with metadata
            documents.append(LangDocument(
                page_content=content,
                metadata={"page": i + 1}
            ))

    # Split text while keeping metadata (page numbers) attached to each chunk
    text_splitter = RecursiveCharacterTextSplitter(chunk_size=1200, chunk_overlap=250)
    chunks = text_splitter.split_documents(documents)

    embeddings = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")
    vectorstore = FAISS.from_documents(chunks, embedding=embeddings)
    
    if not os.path.exists(settings.VECTOR_STORE_PATH):
        os.makedirs(settings.VECTOR_STORE_PATH)

    path = os.path.join(settings.VECTOR_STORE_PATH, f"index_{doc_id}")
    vectorstore.save_local(path)
    return "Success"

def ask_local_ai(doc_id, query, is_summary=False):
    """Retrieves context, answers with high logic, and tracks source pages"""
    path = os.path.join(settings.VECTOR_STORE_PATH, f"index_{doc_id}")
    embeddings = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")
    
    vectorstore = FAISS.load_local(path, embeddings, allow_dangerous_deserialization=True)
    
    # temperature 0.1 makes it stick to the facts
    llm = OllamaLLM(model="llama3.2:1b", temperature=0.1) 

    template = """
    You are a professional Document Intelligence System.
    Use the following pieces of retrieved context to answer the question.
    
    STRICT RULES:
    1. If the user asks about "Users", do NOT list Admin features.
    2. If the answer isn't in the context, say "Data not found in document."
    3. Use bullet points for lists.
    4. Be direct. No "Based on my analysis..." phrases.

    Context: {context}
    Question: {question}
    
    Answer:"""

    PROMPT = PromptTemplate(template=template, input_variables=["context", "question"])

    if is_summary:
        query = "Summarize the project purpose, tech stack, and differentiate between Admin and User roles."

    # return_source_documents=True is the key for Source Tracking
    qa_chain = RetrievalQA.from_chain_type(
        llm=llm,
        chain_type="stuff",
        retriever=vectorstore.as_retriever(search_kwargs={"k": 7}),
        return_source_documents=True, 
        chain_type_kwargs={"prompt": PROMPT}
    )
    
    response = qa_chain.invoke(query)
    answer = response['result']
    
    # Extract unique page numbers from the chunks used
    sources = set([doc.metadata['page'] for doc in response['source_documents']])
    source_pages = ", ".join(map(str, sorted(sources)))

    # Append the source tracker to the final answer
    final_response = f"{answer}\n\n📍 **Sources: Page(s) {source_pages}**"
    
    return final_response   