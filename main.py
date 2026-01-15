import os, tkinter as tk
from PIL import Image, ImageTk
import customtkinter as ctk
from tkinter import filedialog, messagebox
from datetime import datetime
from translator_utils import (
    Translator,
    extract_text_docx,
    extract_text_pdf,
    extract_text_image,
    recognize_speech,
    speak_text,
    export_to_pdf,
    export_to_docx
)

ASSETS_DIR = os.path.join(os.path.dirname(__file__), "assets")
logo_path = os.path.join(ASSETS_DIR, "logo.png")

# App config
ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")
app = ctk.CTk()
app.title("🌍 LangBridge — Multilingual Studio")
app.geometry("1280x800")

# Language dictionary
language_dict = {"English": "en", "Tamil": "ta", "Telugu": "te", "Hindi": "hi", "Kannada": "kn"}
language_names = list(language_dict.keys())

# Translator instance
translator = Translator()
pages = {}
current_tab = tk.StringVar(value="Text")

# Sidebar
sidebar = ctk.CTkFrame(app, width=280)
sidebar.pack(side="left", fill="y", padx=10, pady=10)

logo_image = ctk.CTkImage(
    light_image=Image.open(logo_path),
    dark_image=Image.open(logo_path),
    size=(160, 60)  
)

logo_label = ctk.CTkLabel(sidebar, image=logo_image, text="")
logo_label.pack(pady=(20, 10))

ctk.CTkLabel(sidebar, text="🌐 LangBridge", font=("Montserrat", 24, "bold")).pack(pady=(20, 10))
ctk.CTkLabel(sidebar, text="Multimodal • Smart • Scalable", font=("Poppins", 14, "bold")).pack()

nav_tabs = {
    "Text": "📝", "DOCX": "📄", "PDF": "📑",
    "Image": "🖼️", "Speech": "🎤", "History": "🕘"
}

def switch_tab(name):
    current_tab.set(name)
    for tab in pages.values():
        tab.pack_forget()
    pages[name].pack(fill="both", expand=True, padx=10, pady=10)

for name, icon in nav_tabs.items():
    ctk.CTkButton(sidebar, text=f"{icon} {name}", font=("Poppins", 14),
                  fg_color="#264653", hover_color="#2A9D8F", corner_radius=10,
                  command=lambda n=name: switch_tab(n)).pack(fill="x", pady=8, padx=15)

theme_toggle = ctk.CTkOptionMenu(sidebar, values=["Dark", "Light"], command=ctk.set_appearance_mode)
theme_toggle.set("Dark")
theme_toggle.pack(pady=25, padx=15)

# Main canvas
main_frame = ctk.CTkFrame(app)
main_frame.pack(side="left", fill="both", expand=True)

# Shared utility functions
def show_stats(label, text):
    try:
        lang = translator.detect_language(text)
        lines, words = translator.get_stats(text)
        label.configure(text=f"📊 {lang.upper()} • {words} words • {lines} lines")
        return lang
    except:
        label.configure(text="📊 Language/Stats unavailable")
        return "auto"

def translate_and_display(input_widget, output_widget, menu_widget, stats_widget, live=False):
    try:
        raw = input_widget.get("1.0", "end").strip()
        if not raw:
            output_widget.delete("1.0", "end")
            return

        # Show stats
        lang = show_stats(stats_widget, raw)
        target = language_dict[menu_widget.get()]

        # Start spinner
        text_progress.start()

        # Translate
        result = translator.translate_text(raw, lang, target)

        # Stop spinner
        text_progress.stop()
        text_progress.set(0)

        # Display result
        output_widget.delete("1.0", "end")
        output_widget.insert("1.0", result)
        if not live:
            log_translation(result)

    except Exception as e:
        text_progress.stop()
        text_progress.set(0)
        messagebox.showerror("Translation Error", str(e))

def speak_output(widget):
    text = widget.get("1.0", "end").strip()
    if not text:
        messagebox.showinfo("Nothing to Speak", "Output is empty.")
        return
    try:
        speak_text(text)
    except Exception as e:
        messagebox.showerror("Playback Error", str(e))

def save_translation(widget):
    content = widget.get("1.0", "end").strip()
    if not content:
        messagebox.showwarning("Empty Output", "Nothing to save.")
        return
    try:
        path = filedialog.asksaveasfilename(defaultextension=".pdf",
                    filetypes=[("PDF", "*.pdf"), ("DOCX", "*.docx")])
        if path.endswith(".pdf"):
            export_to_pdf(content, path)
        else:
            export_to_docx(content, path)
        messagebox.showinfo("Saved", f"Exported to:\n{path}")
    except Exception as e:
        messagebox.showerror("Export Error", str(e))

def enable_live_translation(input_widget, output_widget, menu_widget, stats_widget):
    def on_type(event):
        translate_and_display(input_widget, output_widget, menu_widget, stats_widget, live=True)
    input_widget.bind("<KeyRelease>", on_type)

# ---------------- TEXT TAB ----------------
text_tab = ctk.CTkFrame(main_frame)
pages["Text"] = text_tab

ctk.CTkLabel(text_tab, text="📝 Text Translation", font=("Poppins", 20, "bold")).pack(pady=(20, 5))
text_input = ctk.CTkTextbox(text_tab, height=120)
text_input.pack(padx=20, pady=5, fill="x")

text_lang_menu = ctk.CTkOptionMenu(text_tab, values=language_names)
text_lang_menu.set("English")
text_lang_menu.pack(pady=5)

text_stats = ctk.CTkLabel(text_tab, text="📊 Waiting for input...")
text_stats.pack()

text_output = ctk.CTkTextbox(text_tab, height=160)
text_output.pack(padx=20, pady=10, fill="x")

text_progress = ctk.CTkProgressBar(text_tab, mode="indeterminate")
text_progress.pack(pady=(5, 10))
text_progress.set(0)
text_progress.stop()

ctk.CTkButton(text_tab, text="Translate", command=lambda: translate_and_display(text_input, text_output, text_lang_menu, text_stats)).pack(pady=5)
ctk.CTkButton(text_tab, text="🔊 Play", command=lambda: speak_output(text_output)).pack(pady=5)
ctk.CTkButton(text_tab, text="💾 Save", command=lambda: save_translation(text_output)).pack(pady=5)
ctk.CTkCheckBox(text_tab, text="Enable Live Translation", command=lambda: enable_live_translation(text_input, text_output, text_lang_menu, text_stats)).pack(pady=5)

# ---------------- DOCX TAB ----------------
docx_tab = ctk.CTkFrame(main_frame)
pages["DOCX"] = docx_tab

ctk.CTkLabel(docx_tab, text="📄 DOCX Translation", font=("Poppins", 20, "bold")).pack(pady=(20, 5))
docx_lang_menu = ctk.CTkOptionMenu(docx_tab, values=language_names)
docx_lang_menu.set("English")
docx_lang_menu.pack(pady=5)

docx_stats = ctk.CTkLabel(docx_tab, text="📊 Waiting for DOCX...")
docx_stats.pack()

docx_output = ctk.CTkTextbox(docx_tab, height=260)
docx_output.pack(padx=20, pady=10, fill="both", expand=True)

docx_progress = ctk.CTkProgressBar(docx_tab, mode="indeterminate")
docx_progress.pack(pady=(5, 10))
docx_progress.set(0)
docx_progress.stop()

def translate_docx():
    try:
        docx_progress.start()
        path = filedialog.askopenfilename(filetypes=[("Word Documents", "*.docx")])
        if not path: return
        raw = extract_text_docx(path)
        lang = show_stats(docx_stats, raw)
        target = language_dict[docx_lang_menu.get()]
        result = translator.translate_text(raw, lang, target)
        docx_output.delete("1.0", "end")
        docx_output.insert("1.0", result)
        log_translation(result)
    except Exception as e:
        messagebox.showerror("DOCX Error", str(e))
    finally:
        docx_progress.stop()
        docx_progress.set(0)

ctk.CTkButton(docx_tab, text="📂 Upload DOCX", command=translate_docx).pack(pady=5)
ctk.CTkButton(docx_tab, text="🔊 Play", command=lambda: speak_output(docx_output)).pack(pady=5)
ctk.CTkButton(docx_tab, text="💾 Save", command=lambda: save_translation(docx_output)).pack(pady=5)

# ---------------- PDF TAB ----------------
pdf_tab = ctk.CTkFrame(main_frame)
pages["PDF"] = pdf_tab

ctk.CTkLabel(pdf_tab, text="📑 PDF Translation", font=("Poppins", 20, "bold")).pack(pady=(20, 5))
pdf_lang_menu = ctk.CTkOptionMenu(pdf_tab, values=language_names)
pdf_lang_menu.set("English")
pdf_lang_menu.pack(pady=5)

pdf_stats = ctk.CTkLabel(pdf_tab, text="📊 Waiting for PDF...")
pdf_stats.pack()

pdf_output = ctk.CTkTextbox(pdf_tab, height=260)
pdf_output.pack(padx=20, pady=10, fill="both", expand=True)

pdf_progress = ctk.CTkProgressBar(pdf_tab, mode="indeterminate")
pdf_progress.pack(pady=(5, 10))
pdf_progress.set(0)
pdf_progress.stop()


def translate_pdf():
    try:
        pdf_progress.start()
        path = filedialog.askopenfilename(filetypes=[("PDF Files", "*.pdf")])
        if not path: return
        raw = extract_text_pdf(path)
        lang = show_stats(pdf_stats, raw)
        target = language_dict[pdf_lang_menu.get()]
        result = translator.translate_text(raw, lang, target)
        pdf_output.delete("1.0", "end")
        pdf_output.insert("1.0", result)
        log_translation(result)
    except Exception as e:
        messagebox.showerror("PDF Error", str(e))
    finally:
        pdf_progress.stop()
        pdf_progress.set(0)


ctk.CTkButton(pdf_tab, text="📂 Upload PDF", command=translate_pdf).pack(pady=5)
ctk.CTkButton(pdf_tab, text="🔊 Play", command=lambda: speak_output(pdf_output)).pack(pady=5)
ctk.CTkButton(pdf_tab, text="💾 Save", command=lambda: save_translation(pdf_output)).pack(pady=5)

# ---------------- IMAGE TAB ----------------
image_tab = ctk.CTkFrame(main_frame)
pages["Image"] = image_tab

ctk.CTkLabel(image_tab, text="🖼️ Image Translation", font=("Poppins", 20, "bold")).pack(pady=(20, 5))
img_lang_menu = ctk.CTkOptionMenu(image_tab, values=language_names)
img_lang_menu.set("English")
img_lang_menu.pack(pady=5)

img_stats = ctk.CTkLabel(image_tab, text="📊 Waiting for image...")
img_stats.pack()

img_output = ctk.CTkTextbox(image_tab, height=260)
img_output.pack(padx=20, pady=10, fill="both", expand=True)

image_progress = ctk.CTkProgressBar(image_tab, mode="indeterminate")
image_progress.pack(pady=(5, 10))
image_progress.set(0)
image_progress.stop()

def translate_image():
    try:
        image_progress.start()
        path = filedialog.askopenfilename(filetypes=[("Image Files", "*.png *.jpg *.jpeg *.bmp")])
        if not path: return
        raw = extract_text_image(path)
        lang = show_stats(img_stats, raw)
        target = language_dict[img_lang_menu.get()]
        result = translator.translate_text(raw, lang, target)
        img_output.delete("1.0", "end")
        img_output.insert("1.0", result)
        log_translation(result)
    except Exception as e:
        messagebox.showerror("Image Error", str(e))
    finally:
        image_progress.stop()
        image_progress.set(0)

ctk.CTkButton(image_tab, text="📂 Upload Image", command=translate_image).pack(pady=5)
ctk.CTkButton(image_tab, text="🔊 Play", command=lambda: speak_output(img_output)).pack(pady=5)
ctk.CTkButton(image_tab, text="💾 Save", command=lambda: save_translation(img_output)).pack(pady=5)

# ---------------- SPEECH TAB ----------------
speech_tab = ctk.CTkFrame(main_frame)
pages["Speech"] = speech_tab

ctk.CTkLabel(speech_tab, text="🎤 Speech Translation", font=("Poppins", 20, "bold")).pack(pady=(20, 5))
speech_lang_menu = ctk.CTkOptionMenu(speech_tab, values=language_names)
speech_lang_menu.set("English")
speech_lang_menu.pack(pady=5)

speech_stats = ctk.CTkLabel(speech_tab, text="📊 Waiting for speech...")
speech_stats.pack()

speech_output = ctk.CTkTextbox(speech_tab, height=260)
speech_output.pack(padx=20, pady=10, fill="both", expand=True)

speech_progress = ctk.CTkProgressBar(speech_tab, mode="indeterminate")
speech_progress.pack(pady=(5, 10))
speech_progress.set(0)
speech_progress.stop()

def translate_speech():
    try:
        messagebox.showinfo("Recording", "🎙️ Listening now — please speak clearly...")
        speech_progress.start()
        raw = recognize_speech(timeout=10, save_audio=True)
        lang = show_stats(speech_stats, raw)
        target = language_dict[speech_lang_menu.get()]
        result = translator.translate_text(raw, lang, target)
        speech_output.delete("1.0", "end")
        speech_output.insert("1.0", result)
        log_translation(result)
    except Exception as e:
        messagebox.showerror("Speech Error", str(e))
    finally:
        speech_progress.stop()
        speech_progress.set(0)

ctk.CTkButton(speech_tab, text="🎙️ Record & Translate", command=translate_speech).pack(pady=5)
ctk.CTkButton(speech_tab, text="🔊 Play", command=lambda: speak_output(speech_output)).pack(pady=5)
ctk.CTkButton(speech_tab, text="💾 Save", command=lambda: save_translation(speech_output)).pack(pady=5)

# ---------------- HISTORY TAB ----------------
history_tab = ctk.CTkFrame(main_frame)
pages["History"] = history_tab
history_log = []

ctk.CTkLabel(history_tab, text="🕘 Translation History", font=("Poppins", 20, "bold")).pack(pady=(20, 5))
search_var = tk.StringVar()
search_box = ctk.CTkEntry(history_tab, textvariable=search_var, placeholder_text="Search history...")
search_box.pack(padx=20, pady=(0,10), fill="x")

history_listbox = tk.Listbox(history_tab, font=("Segoe UI", 12))
history_listbox.pack(padx=20, pady=5, fill="both", expand=True)

def update_history():
    history_listbox.delete(0, tk.END)
    query = search_var.get().lower()
    for i, entry in enumerate(history_log):
        if query in entry["preview"].lower():
            history_listbox.insert(tk.END, f"{i+1}. {entry['timestamp']} — {entry['preview']}")

def log_translation(text):
    if text.strip():
        entry = {
            "timestamp": datetime.now().strftime("%H:%M • %d-%b"),
            "preview": text[:60].replace("\n", " "),
            "full": text
        }
        history_log.append(entry)
        update_history()

search_box.bind("<KeyRelease>", lambda e: update_history())

def use_selected():
    try:
        idx = int(history_listbox.get(history_listbox.curselection()).split(".")[0]) - 1
        messagebox.showinfo("Reuse", history_log[idx]["full"])
    except:
        pass

def copy_selected():
    try:
        idx = int(history_listbox.get(history_listbox.curselection()).split(".")[0]) - 1
        app.clipboard_clear()
        app.clipboard_append(history_log[idx]["full"])
        messagebox.showinfo("Copied", "Translation copied to clipboard.")
    except:
        pass

def clear_history():
    history_log.clear()
    history_listbox.delete(0, tk.END)

ctk.CTkButton(history_tab, text="📋 Reuse", command=use_selected).pack(side="left", padx=20, pady=10)
ctk.CTkButton(history_tab, text="📎 Copy", command=copy_selected).pack(side="left", padx=20, pady=10)
ctk.CTkButton(history_tab, text="🗑️ Clear", command=clear_history).pack(side="right", padx=20, pady=10)

# ---------------- ABOUT DIALOG ----------------
def show_about_dialog():
    msg = """
🔷 LangBridge Translator
Multimodal Language Assistant

🔧 Features:
• Text, DOCX, PDF, Image, Speech Translation
• OCR + Speech Recognition + Playback
• History Log
• Export to PDF/DOCX

👨‍💻 Developer: Naveen with BONTON softwares
🧠 Powered by Microsoft Translator API
"""
    messagebox.showinfo("About LangBridge", msg)

ctk.CTkButton(sidebar, text="ℹ️ About", command=show_about_dialog).pack(pady=10, padx=15)

# ---------------- LAUNCH DEFAULT TAB ----------------
pages["Text"].pack(fill="both", expand=True, padx=10, pady=10)
app.mainloop()

