import os, requests
import time
from typing import Optional, Callable, Tuple, List
from datetime import datetime

from langdetect import detect
from dotenv import load_dotenv
from PIL import Image
import pytesseract
import speech_recognition as sr
import pyttsx3
from docx import Document
from reportlab.pdfgen import canvas
from pdf2image import convert_from_path
from pypdf import PdfReader

# Load .env credentials
load_dotenv()
API_KEY = os.getenv("MS_TRANSLATOR_KEY")
REGION = os.getenv("MS_TRANSLATOR_REGION")
ENDPOINT = "https://api.cognitive.microsofttranslator.com/translate"

# Configure paths
pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
POPLER_PATH = r"C:\poppler-24.02.0\poppler-24.08.0\Library\bin"

# Text-to-speech engine
engine = pyttsx3.init()
engine.setProperty("rate", 180)
engine.setProperty("volume", 1.0)

class Translator:
    def __init__(self, api_key: str = API_KEY, region: str = REGION):
        self.api_key = api_key
        self.region = region
        self.endpoint = ENDPOINT

    def detect_language(self, text: str) -> str:
        try:
            return detect(text) if text.strip() else "auto"
        except Exception:
            return "auto"

    def get_stats(self, text: str) -> Tuple[int, int]:
        lines = text.strip().splitlines()
        words = text.strip().split()
        return len(lines), len(words)

    def translate_chunk(self, text: str, src: str, tgt: str) -> str:
        headers = {
            "Ocp-Apim-Subscription-Key": self.api_key,
            "Ocp-Apim-Subscription-Region": self.region,
            "Content-Type": "application/json"
        }
        params = {"api-version": "3.0", "from": src, "to": [tgt]}
        body = [{"Text": text}]

        max_retries = 3
        delay = 1  # Start with 1 second

        for attempt in range(max_retries):
            try:
                response = requests.post(self.endpoint, headers=headers, params=params, json=body)
                response.raise_for_status()
                return response.json()[0]["translations"][0]["text"]

            except requests.exceptions.HTTPError as e:
                if response.status_code == 429:
                    if attempt < max_retries - 1:
                        print(f"[Retry {attempt+1}] Rate limited. Waiting {delay}s...")
                        time.sleep(delay)
                        delay *= 2  # Exponential backoff
                        continue
                    else:
                        raise Exception("Too many requests. Retry limit reached.")
                else:
                    raise e  # Re-raise other HTTP errors

            except Exception as e:
                raise e  # Re-raise non-HTTP errors

    def translate_text(self, text: str, src: str, tgt: str,
                       update_progress: Optional[Callable[[int, int], None]] = None) -> str:
        if not text.strip():
            return "[No input to translate.]"

        if len(text) <= 4500:
            try:
                return self.translate_chunk(text, src, tgt)
            except Exception as e:
                return f"[Translation Error: {e}]"

        chunks = [text[i:i+4500] for i in range(0, len(text), 4500)]
        translated = []

        for i, chunk in enumerate(chunks):
            try:
                if not chunk.strip():
                    translated.append("[Skipped empty chunk]")
                    continue

                result = self.translate_chunk(chunk, src, tgt)
                translated.append(result)

                if update_progress:
                    update_progress(i + 1, len(chunks))

                time.sleep(1)  # 🕒 Add delay between requests

            except Exception as e:
                translated.append(f"[Translation Error in chunk {i+1}: {e}]")

        print(f"Translated {len(chunks)} chunks.")
        return "\n".join(translated)


# 🔊 Text-to-Speech Playback
def speak_text(text: str):
    try:
        engine.say(text)
        engine.runAndWait()
    except Exception as e:
        raise RuntimeError(f"TTS Playback Error: {e}")

# 📄 DOCX Extraction
def extract_text_docx(path: str) -> str:
    try:
        doc = Document(path)
        return "\n".join(p.text for p in doc.paragraphs if p.text.strip())
    except Exception as e:
        return f"[DOCX Error: {e}]"

# 📑 PDF Extraction with OCR Fallback
def extract_text_pdf(path: str) -> str:
    try:
        reader = PdfReader(path)
        raw = "\n".join(p.extract_text() or "" for p in reader.pages)
        if raw.strip(): return raw
        images = convert_from_path(path, dpi=300, poppler_path=POPLER_PATH)
        return "\n".join(pytesseract.image_to_string(img) for img in images)
    except Exception as e:
        return f"[PDF/OCR Error: {e}]"

# 🖼️ Image OCR
def extract_text_image(path: str) -> str:
    try:
        return pytesseract.image_to_string(Image.open(path))
    except Exception as e:
        return f"[Image OCR Error: {e}]"

# 🎤 Speech Recognition
def recognize_speech(timeout: int = 10, save_audio=False) -> str:
    recognizer = sr.Recognizer()
    mic = sr.Microphone()
    try:
        with mic as source:
            print("🎙️ Listening... Speak now.")
            recognizer.adjust_for_ambient_noise(source)
            audio = recognizer.listen(source, timeout=timeout)

        if save_audio:
            filename = f"speech_{datetime.now().strftime('%H%M%S')}.wav"
            with open(filename, "wb") as f:
                f.write(audio.get_wav_data())
            print(f"✅ Saved audio to {filename}")
        return recognizer.recognize_google(audio)

    except sr.WaitTimeoutError:
        return "[Speech Timeout]"
    except sr.UnknownValueError:
        return "[Could not understand audio]"
    except sr.RequestError as e:
        return f"[Speech Recognition Error: {e}]"
    except Exception as e:
        return f"[Mic Error: {e}]"


# 💾 Export to PDF
def export_to_pdf(text: str, path: str):
    try:
        c = canvas.Canvas(path)
        y = 800
        for line in text.splitlines():
            c.drawString(50, y, line[:110])
            y -= 15
            if y < 50:
                c.showPage()
                y = 800
        c.save()
    except Exception as e:
        raise RuntimeError(f"PDF Export Error: {e}")

# 💾 Export to DOCX
def export_to_docx(text: str, path: str):
    try:
        doc = Document()
        for line in text.splitlines():
            doc.add_paragraph(line)
        doc.save(path)
    except Exception as e:
        raise RuntimeError(f"DOCX Export Error: {e}")
