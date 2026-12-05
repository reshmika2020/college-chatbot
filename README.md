# 🎓 College Enquiry Chatbot

An AI powered college enquiry chatbot built with Flask and Ollama. It answers student questions about the college and supports file uploads.

## Features
- Interactive chatbot interface for college enquiries
- Answers powered by a local LLM through Ollama
- Custom college knowledge base (`knowledge.json`)
- File upload support

## Tech Stack
- **Language:** Python
- **Backend:** Flask
- **LLM:** Ollama
- **Frontend:** HTML, CSS, JavaScript

## Project Structure
```
college-chatbot/
├── templates/            # HTML pages
├── uploads/              # Uploaded files
├── app.py                # Main Flask application
├── knowledge.json        # College knowledge base
├── requirements.txt      # Python dependencies
└── README.md
```

## Screenshots

### Chatbot Page
![Chatbot Page](chat_bot_page.png)

### File Uploading
![File Uploading](file_uploading.png)

### File Uploaded
![File Uploaded](uploaded.png)

## How to Run

1. Install Ollama from https://ollama.com and pull a model
```
ollama pull llama3.2:3b
```

2. Clone the repository
```
git clone https://github.com/reshmika2020/college-chatbot.git
cd college-chatbot
```

3. Create a virtual environment and install dependencies
```
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

4. Run the application
```
python app.py
```

5. Open your browser and go to `http://127.0.0.1:5000`

## Author
**reshmika2020**
- GitHub: [@reshmika2020](https://github.com/reshmika2020)
