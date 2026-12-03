"""Giao diện web: tìm sách từ ảnh bìa. Chạy: streamlit run app.py"""
import json
import os
import tempfile
from datetime import date
from pathlib import Path

import cv2
import numpy as np
import streamlit as st
from paddleocr import PaddleOCR

from keywords import build_query, extract_keywords, load_corpus, save_corpus
from ocr_search import preprocess_image
from serper_search import search_google

st.set_page_config(page_title="Tìm sách từ ảnh bìa", page_icon="📚", layout="wide")


@st.cache_resource(show_spinner="Đang tải mô hình OCR...")
def load_ocr(lang):
    return PaddleOCR(lang=lang, use_doc_orientation_classify=False,
                     use_doc_unwarping=False, use_textline_orientation=False,
                     enable_mkldnn=False)


def draw_boxes(img_path, results, min_score):
    """Vẽ khung quanh chữ: xanh = giữ lại, đỏ = bị loại do độ tin cậy thấp."""
    img = cv2.imdecode(np.fromfile(str(img_path), dtype=np.uint8), cv2.IMREAD_COLOR)
    t = max(2, img.shape[1] // 400)
    for res in results:
        boxes = res.get("rec_boxes")
        if boxes is None:
            continue
        for b, s in zip(boxes, res.get("rec_scores", [])):
            x1, y1, x2, y2 = map(int, b)
            color = (0, 200, 0) if float(s) >= min_score else (0, 0, 255)
            cv2.rectangle(img, (x1, y1), (x2, y2), color, t)
    return cv2.cvtColor(img, cv2.COLOR_BGR2RGB)


# ---------- Chế độ công khai: mật khẩu + giới hạn lượt tìm để bảo vệ API key ----------
PUBLIC = os.getenv("PUBLIC_MODE") == "1"                       # ẩn nút thêm corpus, bật giới hạn
DAILY_LIMIT = int(os.getenv("MAX_SEARCHES_PER_DAY", "100"))     # tổng lượt tìm Google mỗi ngày
SESSION_LIMIT = int(os.getenv("MAX_SEARCHES_PER_SESSION", "15"))  # lượt tìm mỗi người dùng
USAGE_FILE = Path("usage.json")


def require_password():
    pw = os.getenv("APP_PASSWORD")
    if not pw or st.session_state.get("auth"):
        return
    entered = st.text_input("Mật khẩu truy cập", type="password")
    if entered == pw:
        st.session_state.auth = True
        st.rerun()
    if entered:
        st.error("Sai mật khẩu")
    st.stop()


def try_consume_search():
    """Trả về (được phép, lý do từ chối). Chỉ giới hạn ở chế độ công khai."""
    if not PUBLIC:
        return True, ""
    try:
        data = json.loads(USAGE_FILE.read_text(encoding="utf-8"))
    except Exception:
        data = {}
    if data.get("date") != str(date.today()):
        data = {"date": str(date.today()), "count": 0}
    if data["count"] >= DAILY_LIMIT:
        return False, "Hệ thống đã hết lượt tìm Google trong hôm nay, vui lòng quay lại ngày mai."
    if st.session_state.get("n_search", 0) >= SESSION_LIMIT:
        return False, f"Bạn đã dùng hết {SESSION_LIMIT} lượt tìm Google trong phiên này."
    data["count"] += 1
    USAGE_FILE.write_text(json.dumps(data), encoding="utf-8")
    st.session_state.n_search = st.session_state.get("n_search", 0) + 1
    return True, ""


require_password()

# ---------- Thanh bên: cấu hình ----------
with st.sidebar:
    st.header("Cấu hình")
    lang = st.text_input("Ngôn ngữ OCR", "vi")
    preprocess = st.checkbox("Tiền xử lý ảnh (phóng to, xám, CLAHE)", True)
    top_k = st.slider("Số từ khóa TF-IDF", 2, 4, 3)
    min_score = st.slider("Ngưỡng tin cậy OCR", 0.0, 1.0, 0.6, 0.05)
    num = st.slider("Số kết quả Google", 3, 20, 10)
    use_cache = st.checkbox("Dùng cache Serper (tiết kiệm credit)", True)
    st.caption(f"Corpus hiện có {len(load_corpus())} tài liệu")

st.title("📚 Tìm sách từ ảnh bìa")
uploaded = st.file_uploader("Tải ảnh bìa sách", type=["png", "jpg", "jpeg", "webp", "bmp"])

if uploaded and st.button("Phân tích ảnh", type="primary"):
    tmp = Path(tempfile.mkdtemp())
    path = tmp / ("input" + Path(uploaded.name).suffix)
    path.write_bytes(uploaded.getvalue())
    try:
        ocr_in = preprocess_image(path, tmp) if preprocess else path
        with st.spinner("Đang nhận diện chữ..."):
            results = list(load_ocr(lang).predict(str(ocr_in)))
    except Exception as e:
        st.error(f"Lỗi OCR: {e}")
        st.stop()
    keywords, doc = extract_keywords(results, corpus=load_corpus(), k=top_k, min_score=min_score)
    lines = [{"Văn bản": t, "Độ tin cậy": f"{float(s):.1%}"}
             for r in results for t, s in zip(r.get("rec_texts", []), r.get("rec_scores", []))]
    st.session_state.update(
        run=st.session_state.get("run", 0) + 1, lines=lines, keywords=keywords, doc=doc,
        query=build_query(results, min_score=min_score),
        boxed=draw_boxes(ocr_in, results, min_score), google=None)

if "run" in st.session_state:
    ss = st.session_state
    left, right = st.columns(2)
    left.image(ss.boxed, caption="Xanh: chữ được giữ lại, đỏ: độ tin cậy thấp", use_container_width=True)
    right.subheader("Chữ nhận diện được")
    right.dataframe(ss.lines, use_container_width=True, hide_index=True)
    right.write("**Từ khóa (TF-IDF):** " + (", ".join(ss.keywords) or "không có"))

    st.subheader("Tìm trên Google")
    query = st.text_input("Truy vấn (có thể chỉnh trước khi tìm)", ss.query, key=f"q{ss.run}")
    c1, c2 = st.columns(2)
    if c1.button("🔍 Tìm trên Google"):
        allowed, reason = try_consume_search()
        if not allowed:
            st.warning(reason)
        else:
            try:
                with st.spinner("Đang tìm..."):
                    ss.google = search_google(query, num=num, use_cache=use_cache)
            except Exception as e:
                st.error(f"Lỗi Serper: {e}")
    if not PUBLIC and c2.button("➕ Thêm vào corpus", disabled=not ss.doc):
        corpus = load_corpus()
        if ss.doc in corpus:
            st.info("Tài liệu này đã có trong corpus.")
        else:
            save_corpus(corpus + [ss.doc])
            st.success("Đã thêm vào corpus.")

    if ss.google is not None:
        if not ss.google:
            st.warning("Google không trả về kết quả nào.")
        for r in ss.google:
            st.markdown(f"**[{r['title']}]({r['link']})**  \n{r.get('snippet') or ''}")
