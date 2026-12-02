import json
import os
import re

import requests
from flask import Flask, jsonify, render_template, request
from pypdf import PdfReader
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from werkzeug.utils import secure_filename

# ---------- Settings (change these) ----------
MODEL = os.environ.get("OLLAMA_MODEL", "llama3.2:3b")
OLLAMA_URL = "http://localhost:11434/api/chat"
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "admin123")
COLLEGE_NAME = "Xavier's College"
OFFICE_CONTACT = "0462-123456"   # e.g. "the office at 0462-XXXXXXX"
CHUNK_SIZE = 800      # characters per chunk
CHUNK_OVERLAP = 150
TOP_K = 3             # chunks sent to the model per question
# ---------------------------------------------

BASE = os.path.dirname(os.path.abspath(__file__))
UPLOAD_DIR = os.path.join(BASE, "uploads")
KB_FILE = os.path.join(BASE, "knowledge.json")
os.makedirs(UPLOAD_DIR, exist_ok=True)

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 25 * 1024 * 1024  # 25 MB


def load_kb():
    if os.path.exists(KB_FILE):
        with open(KB_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return []


def save_kb(chunks):
    with open(KB_FILE, "w", encoding="utf-8") as f:
        json.dump(chunks, f, ensure_ascii=False)


def pdf_to_text(path):
    reader = PdfReader(path)
    pages = [(p.extract_text() or "") for p in reader.pages]
    return re.sub(r"[ \t]+", " ", "\n".join(pages)).strip()


def split_text(text):
    chunks, start = [], 0
    while start < len(text):
        piece = text[start:start + CHUNK_SIZE].strip()
        if piece:
            chunks.append(piece)
        start += CHUNK_SIZE - CHUNK_OVERLAP
    return chunks


def find_context(question):
    kb = load_kb()
    if not kb:
        return []
    texts = [c["text"] for c in kb]
    vec = TfidfVectorizer(stop_words="english").fit(texts + [question])
    scores = cosine_similarity(vec.transform([question]), vec.transform(texts))[0]
    best = scores.argsort()[::-1][:TOP_K]
    return [texts[i] for i in best if scores[i] > 0]


def check_admin():
    return request.form.get("password") == ADMIN_PASSWORD


@app.route("/")
def index():
    return render_template("index.html", college=COLLEGE_NAME)


@app.route("/chat", methods=["POST"])
def chat():
    data = request.get_json(force=True)
    question = (data.get("message") or "").strip()
    history = data.get("history", [])[-6:]
    if not question:
        return jsonify(error="Please type a question."), 400

    context = find_context(question)
    if not context:
        return jsonify(answer=f"I don't have that information yet. Please contact {OFFICE_CONTACT}.")

    system = (
        f"You are the enquiry assistant for {COLLEGE_NAME}. "
        "Answer the student's question using ONLY the information below. "
        "Be short, clear and friendly. "
        f"If the answer is not in the information, say you don't know and ask them to contact {OFFICE_CONTACT}. "
        "Never guess fees, dates or rules.\n\nINFORMATION:\n" + "\n---\n".join(context)
    )
    messages = [{"role": "system", "content": system}] + history + [{"role": "user", "content": question}]

    try:
        r = requests.post(
            OLLAMA_URL,
            json={
                "model": MODEL,
                "messages": messages,
                "stream": False,
                "options": {"num_ctx": 2048, "temperature": 0.2},
                "keep_alive": "10m",
            },
            timeout=180,
        )
        r.raise_for_status()
        return jsonify(answer=r.json()["message"]["content"])
    except requests.exceptions.ConnectionError:
        return jsonify(error="Cannot reach Ollama. Open the Ollama app and try again."), 503
    except Exception as e:
        return jsonify(error=f"Model error: {e}"), 500


@app.route("/upload", methods=["POST"])
def upload():
    if not check_admin():
        return jsonify(error="Wrong admin password."), 403
    f = request.files.get("file")
    if not f or not f.filename.lower().endswith(".pdf"):
        return jsonify(error="Choose a PDF file."), 400

    name = secure_filename(f.filename)
    path = os.path.join(UPLOAD_DIR, name)
    f.save(path)
    try:
        text = pdf_to_text(path)
    except Exception as e:
        os.remove(path)
        return jsonify(error=f"Could not read this PDF: {e}"), 400
    if len(text) < 50:
        os.remove(path)
        return jsonify(error="No text found. This looks like a scanned PDF; use a text-based PDF."), 400

    kb = [c for c in load_kb() if c["source"] != name]  # re-upload replaces old version
    kb += [{"source": name, "text": t} for t in split_text(text)]
    save_kb(kb)
    return jsonify(ok=True, files=sorted({c["source"] for c in kb}))


@app.route("/files")
def files():
    return jsonify(files=sorted({c["source"] for c in load_kb()}))


@app.route("/delete", methods=["POST"])
def delete():
    if not check_admin():
        return jsonify(error="Wrong admin password."), 403
    name = secure_filename(request.form.get("name", ""))
    kb = [c for c in load_kb() if c["source"] != name]
    save_kb(kb)
    path = os.path.join(UPLOAD_DIR, name)
    if os.path.exists(path):
        os.remove(path)
    return jsonify(ok=True, files=sorted({c["source"] for c in kb}))


if __name__ == "__main__":
    app.run(debug=True)
