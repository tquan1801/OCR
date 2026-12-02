import argparse
import json
from pathlib import Path

from paddleocr import PaddleOCR


def main():
    parser = argparse.ArgumentParser(description="Tìm và nhận diện chữ trong hình ảnh bằng PaddleOCR")
    parser.add_argument("image", help="Đường dẫn tới file ảnh")
    parser.add_argument("--search", "-s", help="Từ hoặc cụm từ cần tìm")
    parser.add_argument("--lang", "-l", default="ch", help="Ngôn ngữ OCR (mặc định: ch)")
    parser.add_argument("--output", "-o", default="ocr_output", help="Thư mục lưu kết quả")
    args = parser.parse_args()

    image_path = Path(args.image)
    if not image_path.is_file():
        raise FileNotFoundError(f"Không tìm thấy ảnh: {image_path}")

    ocr = PaddleOCR(
        lang=args.lang,
        use_doc_orientation_classify=False,
        use_doc_unwarping=False,
        use_textline_orientation=False,
        enable_mkldnn=False,
    )

    results = ocr.predict(str(image_path))
    output_dir = Path(args.output)
    output_dir.mkdir(parents=True, exist_ok=True)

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

    text_output = "\n".join(all_text)
    (output_dir / "ket_qua.txt").write_text(text_output, encoding="utf-8")

    summary = {
        "image": str(image_path.resolve()),
        "language": args.lang,
        "texts": all_text,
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
