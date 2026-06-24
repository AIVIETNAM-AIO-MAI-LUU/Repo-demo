import streamlit as st
import langcodes
from deep_translator import GoogleTranslator
from langdetect import detect, DetectorFactory, LangDetectException
from nltk.tokenize import TreebankWordDetokenizer, TreebankWordTokenizer, wordpunct_tokenize
from spellchecker import SpellChecker

# Cố định seed để langdetect cho kết quả ổn định giữa các lần chạy
DetectorFactory.seed = 0
MIN_INPUT_LENGTH = 3  # độ dài tối thiểu của input

# Tập ngôn ngữ mà pyspellchecker hỗ trợ (LƯU Ý: không có tiếng Việt)
SPELL_LANGS = {
    "en", "es", "fr", "pt", "de",
    "ru", "ar", "eu", "lv", "nl",
}
# Bản đồ "Tên hiển thị" -> "mã ngôn ngữ" cho chức năng dịch
TARGET_LANGS = {
    "Vietnamese": "vi",
    "English": "en",
    "French": "fr",
    "Japanese": "ja",
    "Chinese": "zh-CN",
    "Korean": "ko",
    "Spanish": "es",
    "German": "de",
}

# Câu ví dụ cho từng tab
EXAMPLES_T = [
    "Every morning, I drink a cup of coffee.",
    "Bonjour, comment allez-vous?",
    "Xin chào, hôm nay trời đẹp quá.",
]
 
EXAMPLES_S = [
    "Yesturday, I recieveed a mesage from my freind.",
    "Definately a great oppurtunity.",
    "Je voudraiis allerr au marchee.",
]

# CÁC HÀM HỖ TRỢ
# ----------------------------------------------------------------------
 
@st.cache_resource(show_spinner=False)
def get_spellchecker(code):
    # @st.cache_resource: chỉ khởi tạo SpellChecker một lần, các rerun sau dùng lại cache
    return SpellChecker(language=code)

def language_name(code):
    # Đổi mã ngôn ngữ (vd: "en") sang tên dễ đọc (vd: "English")
    try:
        return langcodes.Language.get(code).display_name()
    except Exception:
        return code or "Unknown"
    

def detect_language(raw):
    # Nhận diện ngôn ngữ; nếu thất bại trả về None thay vì gây lỗi
    try:
        return detect(raw)
    except LangDetectException:
        return None
    
def fix_typos(text, code):
    # Tách câu -> sửa từng từ -> ghép lại
    spell = get_spellchecker(code)
    tokens = wordpunct_tokenize(text)
    fixed = []
    for token in tokens:
        # Chỉ sửa token là chữ cái và dài hơn 1 ký tự (giữ lại dấu câu, số, "I"...)
        if token.isalpha() and len(token) > 1:
            suggestion = spell.correction(token.lower()) or token
            # Giữ lại kiểu viết hoa của từ gốc
            suggestion = suggestion.title() if token.istitle() else suggestion
            suggestion = suggestion.upper() if token.isupper() else suggestion
            fixed.append(suggestion)
        else:
            fixed.append(token)
    # Trả về (câu đã sửa, có thay đổi hay không)
    return TreebankWordDetokenizer().detokenize(fixed), fixed != tokens

#----------------------------------------------------------------------
# PIPELINE DỊCH VĂN BẢN
# ----------------------------------------------------------------------
 
def run_translation(text, target_code):
    raw = text.strip()
 
    # Cửa 1: độ dài tối thiểu
    if len(raw) < MIN_INPUT_LENGTH:
        return {"ok": False, "error": f"Nhập tối thiểu {MIN_INPUT_LENGTH} ký tự."}
 
    # Cửa 2: nhận diện ngôn ngữ nguồn
    source = detect_language(raw)
    if source is None:
        return {"ok": False, "error": "Không nhận diện được ngôn ngữ."}
 
    # Nếu nguồn đã trùng đích thì không cần dịch
    if source == target_code:
        return {
            "ok": True,
            "source": language_name(source),
            "target": language_name(target_code),
            "translated": raw,
            "note": "Câu đã ở ngôn ngữ đích, không cần dịch.",
        }
 
    # Gọi dịch (cần internet) — bọc try/except phòng khi lỗi mạng/API
    try:
        translated = GoogleTranslator(source=source, target=target_code).translate(raw)
    except Exception as e:
        return {"ok": False, "error": f"Lỗi dịch: {e}"}
 
    return {
        "ok": True,
        "source": language_name(source),
        "target": language_name(target_code),
        "translated": translated,
    }

# ----------------------------------------------------------------------
# PIPELINE SỬA LỖI CHÍNH TẢ
# ----------------------------------------------------------------------
 
def run_spellcheck(text):
    raw = text.strip()
 
    # Cửa 1: độ dài tối thiểu
    if len(raw) < MIN_INPUT_LENGTH:
        return {"ok": False, "error": f"Nhập tối thiểu {MIN_INPUT_LENGTH} ký tự."}
 
    # Cửa 2: nhận diện ngôn ngữ
    code = detect_language(raw)
    if code is None:
        return {"ok": False, "error": "Không nhận diện được ngôn ngữ."}
 
    # Cửa 3: ngôn ngữ phải được pyspellchecker hỗ trợ
    if code not in SPELL_LANGS:
        return {
            "ok": False,
            "error": f"pyspellchecker chưa hỗ trợ {language_name(code)} ({code}).",
        }
 
    fixed, changed = fix_typos(raw, code)
    return {
        "ok": True,
        "language": language_name(code),
        "fixed": fixed,
        "changed": changed,
    }

# GIAO DIỆN CHÍNH
# ----------------------------------------------------------------------
 
st.set_page_config(page_title="NLP Pipeline Demo", layout="centered")
st.title("Streamlit NLP Pipeline Demo")
st.caption("Hai ứng dụng: Dịch văn bản - Sửa lỗi chính tả")
 
tab_t, tab_s = st.tabs(["Dịch văn bản", "Sửa lỗi chính tả"])
 
# --- TAB 1: DỊCH VĂN BẢN ---
with tab_t:
    st.session_state.setdefault("res_t", None)
 
    with st.expander("Ví dụ"):
        for ex in EXAMPLES_T:
            st.markdown(f"- {ex}")
 
    with st.form("form_translate"):
        text_t = st.text_area(
            "Câu cần dịch",
            height=90,
            placeholder="Nhập câu ở bất kỳ ngôn ngữ nào...",
        )
        target = st.selectbox("Dịch sang", list(TARGET_LANGS.keys()))
        submitted_t = st.form_submit_button("Dịch", type="primary")
 
        if submitted_t:
            # >>> Your Code Here: lưu kết quả vào session_state
            st.session_state.res_t = run_translation(text_t, TARGET_LANGS[target])
 
    res = st.session_state.res_t
 
    if res:
        if res["ok"]:
            st.caption(f"Nguồn: {res['source']} -> Đích: {res['target']}")
            # >>> Your Code Here: hiển thị câu đã dịch
            st.success(res["translated"])
 
            if res.get("note"):
                st.info(res["note"])
        else:
            st.warning(res["error"])
 
# --- TAB 2: SỬA LỖI CHÍNH TẢ ---
with tab_s:
    st.session_state.setdefault("res_s", None)
 
    with st.expander("Ví dụ"):
        for ex in EXAMPLES_S:
            st.markdown(f"- {ex}")
 
    st.caption(f"Hỗ trợ: {', '.join(sorted(SPELL_LANGS))}")
 
    with st.form("form_spell"):
        text_s = st.text_area(
            "Câu cần kiểm tra",
            height=90,
            placeholder="Nhập câu để kiểm tra chính tả...",
        )
        submitted_s = st.form_submit_button("Kiểm tra", type="primary")
 
        if submitted_s:
            # >>> Your Code Here: lưu kết quả vào session_state
            st.session_state.res_s = run_spellcheck(text_s)
 
    res = st.session_state.res_s
 
    if res:
        if res["ok"]:
            # >>> Your Code Here: hiển thị ngôn ngữ + câu đã sửa
            st.caption(f"Ngôn ngữ: {res['language']}")
            st.success(res["fixed"])
            st.caption("Có sửa lỗi chính tả" if res["changed"] else "Không phát hiện lỗi")
        else:
            # >>> Your Code Here: báo lỗi
            st.warning(res["error"])