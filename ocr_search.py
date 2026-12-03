import argparse
import json
from pathlib import Path

import cv2                                   # MỚI
import numpy as np                           # MỚI
from paddleocr import PaddleOCR

from keywords import extract_keywords, load_corpus, save_corpus, build_query
from serper_search import keywords_to_query, search_google          # MỚI

def preprocess_image(image_path: Path, output_dir: Path) -> Path:   # MỚI
    """Phóng to 2x, chuyển xám, tăng tương phản. Lưu ra file tạm và trả về đường dẫn."""
    # Đọc bằng np.fromfile để không lỗi khi đường dẫn có ký tự tiếng Việt
    img = cv2.imdecode(np.fromfile(str(image_path), dtype=np.uint8), cv2.IMREAD_COLOR)
    if img is None:
        raise ValueError(f"Không đọc được ảnh: {image_path}")
    img = cv2.resize(img, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    out_path = output_dir / "tmp_pre.png"
    cv2.imwrite(str(out_path), clahe.apply(gray))
    return out_path


def main():
    parser = argparse.ArgumentParser(description="Tìm và nhận diện chữ trong hình ảnh bằng PaddleOCR")
    parser.add_argument("image", help="Đường dẫn tới file ảnh")
    parser.add_argument("--search", "-s", help="Từ hoặc cụm từ cần tìm")
    parser.add_argument("--lang", "-l", default="vi", help="Ngôn ngữ OCR (mặc định: vi)")
    parser.add_argument("--output", "-o", default="ocr_output", help="Thư mục lưu kết quả")
    parser.add_argument("--top-k", "-k", type=int, default=3,
                        help="Số từ khóa TF-IDF cần lấy, từ 2 đến 4 (mặc định: 3)")
    parser.add_argument("--min-score", type=float, default=0.6,
                        help="Ngưỡng độ tin cậy OCR để giữ lại dòng chữ (mặc định: 0.6)")
    parser.add_argument("--add-to-corpus", action="store_true",
                        help="Thêm văn bản của ảnh này vào corpus tham chiếu")
    parser.add_argument("--preprocess", action="store_true",
                        help="Tiền xử lý ảnh (phóng to, xám, CLAHE) trước khi OCR")   # MỚI
    parser.add_argument("--google", "-g", action="store_true",
                        help="Tìm trên Google (Serper) bằng truy vấn đề xuất")             # MỚI
    parser.add_argument("--num-results", type=int, default=10,
                        help="Số kết quả Google cần lấy (mặc định: 10)")                 # MỚI
    parser.add_argument("--no-cache", action="store_true",
                        help="Không dùng cache kết quả Serper")                          # MỚI
    args = parser.parse_args()

    image_path = Path(args.image)
    if not image_path.is_file():
        raise FileNotFoundError(f"Không tìm thấy ảnh: {image_path}")

    # MỚI: tạo thư mục output trước (vì cần lưu ảnh tiền xử lý vào đây)
    output_dir = Path(args.output)
    output_dir.mkdir(parents=True, exist_ok=True)

    ocr = PaddleOCR(
        lang=args.lang,
        use_doc_orientation_classify=False,
        use_doc_unwarping=False,
        use_textline_orientation=False,
        enable_mkldnn=False,
    )

    # MỚI: chọn ảnh đầu vào cho OCR (ảnh gốc hoặc ảnh đã tiền xử lý)
    ocr_input = preprocess_image(image_path, output_dir) if args.preprocess else image_path
    results = ocr.predict(str(ocr_input))

    all_text = []
    matches = []

    for index, result in enumerate(results):
        result.print()
        result.save_to_img(str(output_dir))
        result.save_to_json(str(output_dir))

        texts = result.get("rec_texts", []) or []
        scores = result.get("rec_scores", []) or []

        for i, text in enumerate(texts):
            score = float(scores[i]) if i < len(scores) else None
            all_text.append(text)
            print(f"[{index + 1}.{i + 1}] {text}" + (f" (độ tin cậy: {score:.2%})" if score is not None else ""))

            if args.search:
                if args.search.casefold() in text.casefold():
                    matches.append({"text": text, "score": score})

    # Xử lý văn bản -> TF-IDF -> Keywords
    corpus = load_corpus()
    keywords, doc = extract_keywords(
        results, corpus=corpus, k=args.top_k, min_score=args.min_score
    )
    print("\nTừ khóa (TF-IDF):", keywords if keywords else "Không trích xuất được từ khóa")
    if len(corpus) < 5:
        print(f"(Corpus hiện có {len(corpus)} tài liệu, dưới 5 nên dùng TF thay cho TF-IDF)")
    query = build_query(results, min_score=args.min_score)
    print("Truy vấn đề xuất:", query)
    if args.add_to_corpus and doc and doc not in corpus:
        corpus.append(doc)
        save_corpus(corpus)
        print(f"Đã thêm vào corpus (tổng: {len(corpus)} tài liệu)")

    # MỚI: tìm trên Google bằng truy vấn đề xuất (dự phòng: từ khóa TF-IDF)
    google_query = None
    google_results = []
    if args.google:
        # Dùng truy vấn đề xuất (build_query); nếu rỗng thì dự phòng bằng từ khóa TF-IDF
        google_query = query if query else keywords_to_query(keywords)
        if not google_query:
            print("\nKhông có từ khóa hay truy vấn để tìm trên Google.")
        else:
            print("\nTruy vấn Google:", google_query)
            try:
                google_results = search_google(
                    google_query, num=args.num_results, use_cache=not args.no_cache
                )
            except Exception as e:
                print("Lỗi khi gọi Serper:", e)
            if google_results:
                print("Kết quả Google:")
                for i, r in enumerate(google_results, 1):
                    print(f"{i}. {r['title']}\n   {r['link']}")
            else:
                print("Google không trả về kết quả nào.")

    text_output = "\n".join(all_text)
    (output_dir / "ket_qua.txt").write_text(text_output, encoding="utf-8")

    summary = {
        "image": str(image_path.resolve()),
        "language": args.lang,
        "preprocessed": args.preprocess,     # MỚI
        "texts": all_text,
        "keywords": keywords,
        "query": query,
        "google_query": google_query,            # MỚI
        "google_results": google_results,        # MỚI
        "search": args.search,
        "matches": matches,
    }
    (output_dir / "ket_qua.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

    if args.search:
        print("\nKết quả tìm kiếm:")
        if matches:
            for match in matches:
                print(match["text"])
        else:
            print("Không tìm thấy từ hoặc cụm từ cần tìm.")

    print(f"\nĐã lưu kết quả tại thư mục: {output_dir.resolve()}")


if __name__ == "__main__":
    main()