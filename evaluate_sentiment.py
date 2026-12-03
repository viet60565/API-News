"""Compare Gemini API sentiment classifier with the VADER lexicon baseline.

Input CSV must be manually labeled and have columns: text,sentiment.
Allowed sentiment values: positive, neutral, negative.
"""
import argparse
import csv
import json
import os
import sys
import time
from pathlib import Path

# Ensure UTF-8 output on Windows console
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

from dotenv import load_dotenv
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

from gemini_client import GeminiClient, GeminiAPIError

load_dotenv()
LABELS = ["negative", "neutral", "positive"]
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")


def normalize_label(label: str) -> str:
    label = label.strip().lower()
    if label in {"positive", "pos", "2", "label_2"} or "positive" in label:
        return "positive"
    if label in {"negative", "neg", "0", "label_0"} or "negative" in label:
        return "negative"
    if label in {"neutral", "1", "label_1"} or "neutral" in label:
        return "neutral"
    raise ValueError(f"Nhãn không hợp lệ: {label}")


def compute_metrics(y_true, y_pred):
    return {
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
        "macro_f1": round(float(f1_score(y_true, y_pred, labels=LABELS, average="macro", zero_division=0)), 4),
        "confusion_matrix_labels_order": LABELS,
        "confusion_matrix": confusion_matrix(y_true, y_pred, labels=LABELS).tolist(),
        "classification_report": classification_report(y_true, y_pred, labels=LABELS, output_dict=True, zero_division=0),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv_path", help="Đường dẫn CSV có cột text,sentiment")
    parser.add_argument("--output", default="sentiment_evaluation.json", help="Đường dẫn file kết quả JSON")
    parser.add_argument("--limit", type=int, default=100, help="Số mẫu tối đa đánh giá (mặc định 100 để kiểm soát quota)")
    args = parser.parse_args()

    rows = []
    with open(args.csv_path, "r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if not {"text", "sentiment"}.issubset(reader.fieldnames or []):
            raise SystemExit("CSV cần có hai cột: text,sentiment")
        for row in reader:
            text = (row.get("text") or "").strip()
            label = (row.get("sentiment") or "").strip()
            if text and label:
                try:
                    rows.append((text, normalize_label(label)))
                except ValueError as err:
                    print(f"Bỏ qua dòng có nhãn không hợp lệ: {err}")

    if not rows:
        raise SystemExit("Không tìm thấy dữ liệu hợp lệ trong file CSV.")
    if len(rows) < 10:
        raise SystemExit(f"Tìm thấy {len(rows)} dòng. Cần ít nhất 10 dòng đã gán nhãn (khuyến nghị 50–100 bài) để đánh giá có ý nghĩa.")

    if len(rows) > args.limit:
        print(f"Giới hạn đánh giá {args.limit}/{len(rows)} mẫu theo tham số --limit...")
        rows = rows[:args.limit]

    # Initialize clients
    try:
        gemini = GeminiClient(model=GEMINI_MODEL)
    except ValueError as exc:
        raise SystemExit(str(exc))

    vader = SentimentIntensityAnalyzer()

    print(f"Bắt đầu đánh giá {len(rows)} mẫu trên:")
    print(f"  1. Gemini API ({gemini.model})")
    print("  2. VADER Baseline (Lexicon)")

    y_true = [label for _, label in rows]
    gemini_preds = []
    vader_preds = []

    for idx, (text, true_label) in enumerate(rows, start=1):
        print(f"[{idx}/{len(rows)}] Đang dự đoán (True: {true_label})...", end=" ", flush=True)

        # 1. Gemini API prediction
        try:
            g_pred = gemini.analyze_sentiment(text)
        except GeminiAPIError as exc:
            print(f"\nLỗi Gemini API tại mẫu {idx}: {exc}")
            g_pred = "neutral"  # Fallback on unrecoverable API error
        gemini_preds.append(g_pred)

        # 2. VADER Baseline prediction
        compound = vader.polarity_scores(text)["compound"]
        v_pred = "positive" if compound >= 0.05 else "negative" if compound <= -0.05 else "neutral"
        vader_preds.append(v_pred)

        print(f"Gemini: {g_pred} | VADER: {v_pred}")
        time.sleep(0.5)  # Rate limit control

    gemini_metrics = compute_metrics(y_true, gemini_preds)
    vader_metrics = compute_metrics(y_true, vader_preds)

    result = {
        "dataset_rows": len(rows),
        "label_order": LABELS,
        "gemini_model": gemini.model,
        "gemini_api": gemini_metrics,
        "vader_baseline": vader_metrics,
        "interpretation_note": (
            "Đánh giá độc lập trên tập mẫu gán nhãn thủ công. "
            "Không sử dụng nhãn của LLM làm ground-truth. "
            "Hiệu quả thực tế cần dựa trên số liệu thực nghiệm (Accuracy, Macro-F1) được ghi nhận trong báo cáo."
        ),
    }

    Path(args.output).write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nĐã lưu báo cáo đánh giá vào: {args.output}")
    print(f"Gemini API ({gemini.model}): Accuracy = {gemini_metrics['accuracy']:.3f}, Macro-F1 = {gemini_metrics['macro_f1']:.3f}")
    print(f"VADER Baseline:             Accuracy = {vader_metrics['accuracy']:.3f}, Macro-F1 = {vader_metrics['macro_f1']:.3f}")


if __name__ == "__main__":
    main()
