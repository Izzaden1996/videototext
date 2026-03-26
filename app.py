import streamlit as st
import tempfile
import subprocess
import whisper
from docx import Document
import os
from deep_translator import GoogleTranslator

# =============================
# إعداد الصفحة
# =============================
st.set_page_config(page_title="🎬 Video to Text Pro", layout="centered")
st.title("🎧 Video to Text Pro - Whisper AI")

# =============================
# تحميل النموذج (Cache)
# =============================
@st.cache_resource
def load_model(model_size):
    return whisper.load_model(model_size)

# =============================
# إعدادات المستخدم
# =============================
model_size = st.selectbox("🧠 نموذج Whisper", ["tiny", "base", "small", "medium"])
language = st.selectbox("🌐 اللغة", ["auto", "ar", "en"])

show_timestamps = st.checkbox("⏱️ عرض التوقيت")
generate_srt = st.checkbox("🎬 إنشاء SRT")
translate_to_ar = st.checkbox("🌍 ترجمة إلى العربية")

# =============================
# رفع الفيديو
# =============================
uploaded_video = st.file_uploader("📤 اختر فيديو", type=["mp4", "mkv", "mov", "avi"])

if uploaded_video:

    with tempfile.NamedTemporaryFile(delete=False, suffix=".mp4") as temp_video:
        temp_video.write(uploaded_video.read())
        video_path = temp_video.name

    audio_path = tempfile.NamedTemporaryFile(delete=False, suffix=".wav").name

    try:
        st.info("⏳ استخراج الصوت...")

        subprocess.run(
            ["ffmpeg", "-y", "-i", video_path,
             "-ar", "16000",
             "-ac", "1",
             "-vn",
             "-loglevel", "error",
             audio_path],
            check=True
        )

        st.success("✅ تم استخراج الصوت")

        model = load_model(model_size)

        with st.spinner("🔍 تحويل الصوت إلى نص..."):
            if language == "auto":
                result = model.transcribe(audio_path, fp16=False)
            else:
                result = model.transcribe(audio_path, fp16=False, language=language)

        text_output = result["text"]

        st.success("✅ تم التحويل")

        # =============================
        # النص الأصلي
        # =============================
        st.subheader("📝 النص الأصلي")
        st.text_area("", text_output, height=250)

        # =============================
        # التوقيت
        # =============================
        if show_timestamps:
            st.subheader("⏱️ التوقيت")
            for seg in result["segments"]:
                st.write(f"[{seg['start']:.2f} - {seg['end']:.2f}] {seg['text']}")

        # =============================
        # الترجمة
        # =============================
        translated_text = None

        if translate_to_ar:
            with st.spinner("🌍 جاري الترجمة..."):
                translated_text = GoogleTranslator(source='auto', target='ar').translate(text_output)

            st.subheader("🌍 الترجمة العربية")
            st.text_area("", translated_text, height=250)

        # =============================
        # Word
        # =============================
        doc = Document()
        doc.add_heading("النص المستخرج", 0)
        doc.add_paragraph(text_output)

        if translated_text:
            doc.add_heading("الترجمة العربية", 1)
            doc.add_paragraph(translated_text)

        docx_path = os.path.join(tempfile.gettempdir(), "output.docx")
        doc.save(docx_path)

        with open(docx_path, "rb") as f:
            st.download_button("⬇️ تحميل Word", f, file_name="video_text.docx")

        # =============================
        # SRT
        # =============================
        if generate_srt:
            srt_path = os.path.join(tempfile.gettempdir(), "output.srt")

            with open(srt_path, "w", encoding="utf-8") as f:
                for i, seg in enumerate(result["segments"], 1):
                    f.write(f"{i}\n")
                    f.write(f"{seg['start']:.2f} --> {seg['end']:.2f}\n")
                    f.write(f"{seg['text']}\n\n")

            with open(srt_path, "rb") as f:
                st.download_button("⬇️ تحميل SRT", f, file_name="subtitles.srt")

    except Exception as e:
        st.error(f"❌ خطأ: {e}")

    finally:
        for path in [video_path, audio_path]:
            try:
                os.remove(path)
            except:
                pass