from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
import os
from flask import Flask, render_template, request, jsonify
from dotenv import load_dotenv
from groq import Groq

load_dotenv()

app = Flask(__name__)
# ---------- Phase 4: Database setup ----------
# Use an absolute path so the database is always found, no matter how the app is started.
BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DB_DIR = os.path.join(BASE_DIR, "instance")
os.makedirs(DB_DIR, exist_ok=True)
DB_PATH = os.path.join(DB_DIR, "translations.db")
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + DB_PATH.replace('\\', '/')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)
# ---------- Phase 4: History table ----------
class Translation(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    source_lang = db.Column(db.String(10))
    target_lang = db.Column(db.String(10))
    input_text = db.Column(db.Text)
    output_text = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
client = Groq(api_key=os.getenv("GROQ_API_KEY"))

LANG_NAMES = {
    "en": "English",
    "hi": "Hindi",
    "kn": "Kannada",
    "te": "Telugu",
    "ta": "Tamil",
    "ml": "Malayalam",
}

# ---------- Phase 6: auto-detect the language ----------
def detect_language(text):
    """Ask Groq to detect the language and return its code (en/hi/kn/te)."""
    prompt = (
        "Detect the language of the text below. "
        "Reply with ONLY one of these codes, nothing else: "
        "en (English), hi (Hindi), kn (Kannada), te (Telugu), "
        "ta (Tamil), ml (Malayalam).\n\n"
        f"{text}"
    )
    response = client.chat.completions.create(
        model="openai/gpt-oss-120b",
        messages=[{"role": "user", "content": prompt}],
    )
    code = response.choices[0].message.content.strip().lower()[:2]
    return code if code in LANG_NAMES else "en"

@app.route("/")
def home():
    return render_template("index.html")

@app.route("/api/translate", methods=["POST"])
def translate():
    data = request.get_json()
    text = data.get("text", "")
    source = data.get("source", "en")
    target = data.get("target", "hi")

    # ---------- Phase 6: if "Auto Detect" was chosen, find the language ----------
    if source == "auto":
        source = detect_language(text)

    prompt = (
        f"Translate the following text from {LANG_NAMES[source]} "
        f"to {LANG_NAMES[target]}. "
        f"Return only the translation, with no extra words.\n\n{text}"
    )

    response = client.chat.completions.create(
        model="openai/gpt-oss-120b",
        messages=[{"role": "user", "content": prompt}],
    )
    result = response.choices[0].message.content.strip()

    # ---------- Phase 4: save to history ----------
    # If saving history fails, still return the translation so the app never "breaks".
    try:
        new_entry = Translation(
            source_lang=source,
            target_lang=target,
            input_text=text,
            output_text=result
        )
        db.session.add(new_entry)
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        print("Could not save to history:", e)

    return jsonify({"translation": result})
@app.route("/api/history", methods=["GET"])
def history():
    entries = Translation.query.order_by(Translation.created_at.desc()).limit(20).all()
    return jsonify([
        {
            "source": e.source_lang,
            "target": e.target_lang,
            "input": e.input_text,
            "output": e.output_text,
            "time": e.created_at.strftime("%d %b %Y, %I:%M %p")
        }
        for e in entries
    ])
# Create the database table if it doesn't exist
# (runs both locally and when deployed with gunicorn)
with app.app_context():
    db.create_all()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
