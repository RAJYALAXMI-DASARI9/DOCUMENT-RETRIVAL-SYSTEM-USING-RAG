from django.shortcuts import render
from django.http import HttpResponse
from datetime import date
import os
import torch
import traceback
from transformers import pipeline
from sentence_transformers import SentenceTransformer, util
from .models import Register, Document

# 🔹 Models Global State (Lazy Loaded)
generator = None
embedder = None

def get_generator():
    global generator
    if generator is None:
        print("Loading GPT-2 model...")
        try:
            generator = pipeline('text-generation', model="gpt2")
        except Exception as e:
            print(f"Error loading generator: {e}")
    return generator

def get_embedder():
    global embedder
    if embedder is None:
        print("Loading SentenceTransformer model...")
        try:
            embedder = SentenceTransformer('all-MiniLM-L6-v2')
        except Exception as e:
            print(f"Error loading embedder: {e}")
    return embedder

# Global user session (simple)
uname = ""

# -------------------- BASIC PAGES --------------------

def index(request):
    return render(request, 'index.html', {'uname': uname})

def UserLogin(request):
    return render(request, 'UserLogin.html', {})

def RegisterView(request):
    return render(request, 'Register.html', {})

def Aboutus(request):
    return render(request, 'Aboutus.html', {})

def Contactus(request):
    location = "Ameerpet, Hyderabad"
    map_html = f'<iframe width="625" height="350" src="https://maps.google.com/maps?q={location}&output=embed"></iframe>'
    return render(request, 'Contactus.html', {'data1': map_html})

# -------------------- AUTH --------------------

def UserLoginAction(request):
    global uname
    if request.method == 'POST':
        username = request.POST.get('t1', '').strip()
        password = request.POST.get('t2', '').strip()

        try:
            user = Register.objects.get(username=username, password=password)
            uname = username
            return render(request, 'UserScreen.html', {'data': f'Welcome {username}'})
        except:
            return render(request, 'UserLogin.html', {'data': 'Invalid login'})

    return UserLogin(request)

def RegisterAction(request):
    if request.method == 'POST':
        username = request.POST.get('t1', '').strip()
        password = request.POST.get('t2', '').strip()
        contact = request.POST.get('t3', '').strip()
        email = request.POST.get('t4', '').strip()
        address = request.POST.get('t5', '').strip()

        if Register.objects.filter(username=username).exists():
            return render(request, 'Register.html', {'data': 'Username already exists'})

        try:
            Register.objects.create(
                username=username,
                password=password,
                contact_no=contact,
                email=email,
                address=address
            )
            return render(request, 'Register.html', {'data': 'Registration successful'})
        except Exception as e:
            return render(request, 'Register.html', {'data': str(e)})

    return RegisterView(request)

# -------------------- UPLOAD --------------------

def UploadDocument(request):
    return render(request, 'UploadDocument.html', {})

def UploadDocumentAction(request):
    global uname
    if request.method == 'POST':
        if not uname:
            return render(request, 'UserLogin.html', {'data': 'Login required'})

        try:
            file = request.FILES['t1']
            fname = file.name
            folder = 'RagApp/static/files'

            if not os.path.exists(folder):
                os.makedirs(folder)

            path = os.path.join(folder, fname)

            with open(path, "wb") as f:
                for chunk in file.chunks():
                    f.write(chunk)

            Document.objects.create(
                username=uname,
                document_name=fname,
                upload_date=date.today()
            )

            return render(request, 'UploadDocument.html', {'data': 'File uploaded successfully'})

        except Exception as e:
            return render(request, 'UploadDocument.html', {'data': str(e)})

    return UploadDocument(request)

# -------------------- RETRIEVAL --------------------

def Retrieval(request):
    return render(request, 'Retrieval.html', {})

def RetrievalAction(request):
    if request.method == 'POST':
        query = request.POST.get('t1', '').strip()

        if not query:
            return render(request, 'Retrieval.html', {'data': 'Enter query'})

        folder = 'RagApp/static/files'

        if not os.path.exists(folder) or len(os.listdir(folder)) == 0:
            return render(request, 'Retrieval.html', {'data': 'No files uploaded yet.'})

        documents = []
        file_names = []

        for file_name in os.listdir(folder):
            path = os.path.join(folder, file_name)
            try:
                # Basic text extraction
                if file_name.endswith('.txt'):
                    with open(path, "r", encoding="utf-8", errors="ignore") as f:
                        documents.append(f.read())
                        file_names.append(file_name)
                # Note: Expand here for .docx, .pdf if needed
            except:
                continue

        if not documents:
            return render(request, 'Retrieval.html', {'data': 'No readable documents (.txt) found.'})

        # 🔹 Semantic Ranking
        model_emb = get_embedder()
        if model_emb is None:
             return render(request, 'Retrieval.html', {'data': 'Error: Semantic model not loaded.'})
             
        query_embedding = model_emb.encode(query, convert_to_tensor=True)
        doc_embeddings = model_emb.encode(documents, convert_to_tensor=True)
        
        # Calculate cosine similarity
        similarities = util.cos_sim(query_embedding, doc_embeddings)[0]
        
        results = []
        for idx, score in enumerate(similarities):
            if score > 0.1: # Threshold for relevance
                results.append((file_names[idx], round(float(score), 4)))

        results.sort(key=lambda x: x[1], reverse=True)

        if not results:
            return render(request, 'Retrieval.html', {'data': "<p style='text-align: center;'>No semantically relevant documents found.</p>"})

        table = "<table class='result-table'><tr><th>Document</th><th>Semantic Score</th><th>Action</th></tr>"
        for name, score in results:
            table += f"<tr><td>{name}</td>"
            table += f"<td><span style='background: var(--primary); color: white; padding: 2px 10px; border-radius: 10px;'>{score}</span></td>"
            table += f"<td><a href='/DownloadFile?name={name}' class='btn' style='padding: 5px 15px; font-size: 12px;'>Download</a></td></tr>"
        table += "</table>"

        return render(request, 'Retrieval.html', {'data': table})

    return Retrieval(request)

# -------------------- GENERATION --------------------

def Generation(request):
    return render(request, 'Generation.html', {})

def GenerationAction(request):
    if request.method == 'POST':
        query = request.POST.get('t1', '').strip()

        if not query:
            return render(request, 'Generation.html', {'data': 'Enter query'})

        try:
            folder = 'RagApp/static/files'

            if not os.path.exists(folder) or len(os.listdir(folder)) == 0:
                return render(request, 'Generation.html', {'data': 'No documents uploaded'})

            # 1. 🔹 Extract all text into chunks
            chunks = []
            for file_name in os.listdir(folder):
                path = os.path.join(folder, file_name)
                try:
                    if file_name.endswith('.txt'):
                        with open(path, "r", encoding="utf-8", errors="ignore") as f:
                            text = f.read()
                            # Simple chunking by paragraph/newline
                            file_chunks = [c.strip() for c in text.split('\n') if len(c.strip()) > 30]
                            chunks.extend(file_chunks)
                except:
                    continue

            if not chunks:
                 return render(request, 'Generation.html', {'data': 'No readable text found in documents'})

            # 2. 🔹 Semantic Retrieval
            model_emb = get_embedder()
            if model_emb is None:
                return render(request, 'Generation.html', {'data': 'Error: Semantic model not loaded.'})

            query_embedding = model_emb.encode(query, convert_to_tensor=True)
            chunk_embeddings = model_emb.encode(chunks, convert_to_tensor=True)

            # Compute cosine similarity
            cos_scores = util.cos_sim(query_embedding, chunk_embeddings)[0]
            top_results = torch.topk(cos_scores, k=min(3, len(chunks)))
            
            # Combine top 3 relevant chunks
            best_context = ""
            for score, idx in zip(top_results[0], top_results[1]):
                best_context += chunks[idx] + " "

            # 3. 🔹 Use GPT for Generation
            gen = get_generator()
            if gen is None:
                return render(request, 'Generation.html', {'data': 'Error: Generation model not loaded.'})
            
            # Create a more structured prompt
            prompt = f"Context: {best_context[:800]}\n\nQuestion: {query}\nAnswer:"

            result = gen(prompt, max_new_tokens=100, num_return_sequences=1, truncation=True)
            output_text = result[0]['generated_text']

            # Extract answer after the prompt
            if "Answer:" in output_text:
                answer = output_text.split("Answer:")[-1].strip()
            else:
                answer = output_text

            output = f"""
                <div class='output-container' style='padding: 20px; text-align: left;'>
                    <h3 style='margin-top:0; color: var(--primary);'>AI Generated Answer</h3>
                    <p style='color: var(--text-muted); font-size: 13px; margin-bottom: 15px;'>Based on your search for: <i>"{query}"</i></p>
                    <div style='background: white; padding: 25px; border-radius: 12px; border: 1px solid var(--border-glass); line-height: 1.8; color: var(--text-main);'>
                        {answer}
                    </div>
                </div>
            """

            return render(request, 'Generation.html', {'data': output})

        except Exception as e:
            print(traceback.format_exc())
            return render(request, 'Generation.html', {'data': f"Error: {str(e)}"})

    return render(request, 'Generation.html')

# -------------------- LOGOUT --------------------

def LogoutAction(request):
    global uname
    uname = ""
    return render(request, 'index.html', {'uname': uname, 'data': 'Logged out successfully'})

# -------------------- DOWNLOAD --------------------

def DownloadFile(request):
    name = request.GET.get('name', '')
    if not name:
        return HttpResponse("Filename missing")

    path = os.path.join('RagApp/static/files', name)

    if os.path.exists(path):
        with open(path, "rb") as f:
            response = HttpResponse(f.read(), content_type='application/octet-stream')
            response['Content-Disposition'] = f'attachment; filename="{name}"'
            return response

    return HttpResponse("File not found")
