import json
import math
import re
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from underthesea import word_tokenize
from difflib import SequenceMatcher
CORPUS_PATH = Path("corpus/corpus.json")
MIN_CORPUS_DOCS = 5   # ít hơn số này thì IDF không đáng tin -> dùng fallback

STOPWORDS = {
    "và", "của", "là", "có", "cho", "những", "các", "một", "được", "trong",
    "với", "để", "này", "khi", "từ", "như", "về", "không", "cũng", "đã",
    "nxb", "nhà_xuất_bản", "xuất_bản", "tác_giả", "tái_bản", "dịch",
    "biên_soạn", "chủ_biên", "tập", "giá", "bản", "in", "lần", "isbn",
}


# ---------- Làm sạch & tách từ ----------
def clean_text(text: str) -> str:
    text = unicodedata.normalize("NFC", str(text)).lower()
    text = re.sub(r"[^\w\s]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def tokenize_line(text: str) -> list[str]:
    cleaned = clean_text(text)
    if not cleaned:
        return []
    tokens = word_tokenize(cleaned, format="text").split()
    return [t for t in tokens
            if t not in STOPWORDS and len(t) > 1 and not t.replace("_", "").isdigit()]


# ---------- Đọc kết quả PaddleOCR 3.x ----------
def extract_lines(ocr_result, min_score: float = 0.6):
    """Trả về list (text, độ lớn chữ 0..1) từ kết quả ocr.predict()."""
    lines = []
    for res in ocr_result or []:
        texts = list(res.get("rec_texts", []))
        scores = list(res.get("rec_scores", []))
        boxes = res.get("rec_boxes")
        if boxes is not None and len(boxes) == len(texts):
            heights = [float(b[3] - b[1]) for b in boxes]
        else:
            heights = [1.0] * len(texts)
        max_h = max(heights, default=1.0) or 1.0
        for t, s, h in zip(texts, scores, heights):
            if float(s) >= min_score and str(t).strip():
                lines.append((t, h / max_h))
    return lines


def build_document(lines):
    tokens, size_w = [], defaultdict(float)
    for text, h in lines:
        toks = tokenize_line(text)
        tokens.extend(toks)
        for t in toks:
            size_w[t] = max(size_w[t], h)
    return " ".join(tokens), size_w


# ---------- Corpus tham chiếu ----------
def load_corpus(path: Path = CORPUS_PATH) -> list[str]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError, OSError):
        return []
    return [d for d in data if isinstance(d, str) and d.strip()] if isinstance(data, list) else []


def save_corpus(docs: list[str], path: Path = CORPUS_PATH) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(docs, ensure_ascii=False, indent=2), encoding="utf-8")


# ---------- Trích xuất từ khóa ----------
def extract_keywords(ocr_result, corpus=None, k: int = 3,
                     min_score: float = 0.6, size_boost: float = 1.0):
    """Trả về (keywords, document). `document` dùng để thêm vào corpus nếu muốn."""
    k = max(2, min(4, k))
    doc, size_w = build_document(extract_lines(ocr_result, min_score))
    if not doc:
        return [], ""

    corpus = [d for d in (corpus or []) if isinstance(d, str) and d.strip()]
    scores = {}
    if len(corpus) >= MIN_CORPUS_DOCS:
        try:
            vec = TfidfVectorizer(tokenizer=str.split, token_pattern=None,
                                  lowercase=False, sublinear_tf=True)
            matrix = vec.fit_transform(corpus + [doc])
            vocab = vec.get_feature_names_out()
            row = matrix[matrix.shape[0] - 1]
            scores = {vocab[j]: v for j, v in zip(row.indices, row.data)}
        except ValueError:      # vocabulary rỗng...
            scores = {}
    if not scores:              # fallback: chỉ dùng TF (corpus rỗng/quá nhỏ)
        scores = {t: 1 + math.log(c) for t, c in Counter(doc.split()).items()}

    ranked = sorted(((t, s * (1 + size_boost * size_w.get(t, 0))) for t, s in scores.items()),
                    key=lambda x: x[1], reverse=True)
    return [t.replace("_", " ") for t, _ in ranked[:k]], doc



# ---------- Tạo truy vấn tìm kiếm từ kết quả OCR ----------
def strip_accents(text: str) -> str:
    """Bỏ dấu tiếng Việt và ký tự lạ do OCR đọc sai: 'rừng' -> 'rung', 'ð' -> ''."""
    text = unicodedata.normalize("NFD", text.replace("đ", "d").replace("Đ", "D"))
    text = "".join(c for c in text if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9\s]", "", text.lower())


PUBLISHER_MARKERS = ("nha xuat ban", "nxb")


def is_publisher_line(plain: str) -> bool:
    """Nhận ra dòng nhà xuất bản kể cả khi OCR đọc sai vài ký tự."""
    words = plain.split()
    if not words:
        return False
    if words[0] == "nxb":
        return True
    head = " ".join(words[:3])        # ví dụ 'nha xukt gan'
    return SequenceMatcher(None, head, "nha xuat ban").ratio() >= 0.7


# Cụm quảng cáo/giải thưởng hay in trên bìa, không thuộc tên sách (đã bỏ dấu)
NOISE_PHRASES = (
    "binh chon", "bia sach cua nam", "best seller", "bestseller",
    "ban chay", "giai thuong", "tai ban", "an pham",
)
# Nhà xuất bản phổ biến (không có chữ "NXB" trên bìa), đã bỏ dấu
KNOWN_PUBLISHERS = (
    "nha nam", "kim dong", "alphabooks", "first news", "thai ha", "dong a",
    "omega plus", "1980 books", "skybooks", "bach viet", "pace books", "mcbooks",
)
VOWELS = set("aeiouy")


def is_known_publisher(plain: str, threshold: float = 0.65) -> bool:
    """So khớp mờ cả dòng với tên nhà xuất bản phổ biến (chịu được OCR đọc sai)."""
    flat = plain.replace(" ", "")
    if not 6 <= len(flat) <= 14:
        return False
    return any(SequenceMatcher(None, flat, p.replace(" ", "")).ratio() >= threshold
               for p in KNOWN_PUBLISHERS)


def clean_plain(plain: str) -> str:
    """Bỏ cụm quảng cáo và token rác ngắn không có nguyên âm (ví dụ 'rp')."""
    for phrase in NOISE_PHRASES:
        plain = plain.replace(phrase, " ")
    return " ".join(w for w in plain.split()
                    if len(w) > 3 or set(w) & VOWELS)


def build_query(ocr_result, min_score: float = 0.6) -> str:
    """Ghép các dòng chữ đủ tin cậy thành truy vấn không dấu, đã bỏ nhiễu và nhà xuất bản."""
    parts = []
    for text, _ in extract_lines(ocr_result, min_score):
        plain = strip_accents(text)
        if not plain or is_publisher_line(plain) or is_known_publisher(plain):
            continue
        plain = clean_plain(plain)
        if plain:
            parts.append(plain)
    return re.sub(r"\s+", " ", " ".join(parts)).strip()
