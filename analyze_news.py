"""Run sentiment, zero-shot topic classification and keyword extraction on news articles using Gemini API."""
import argparse
import os
import sys
import time
from typing import Any

# Ensure UTF-8 output on Windows console
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

import psycopg2
from dotenv import load_dotenv
from psycopg2.extras import Json

from gemini_client import GeminiClient, GeminiAPIError

load_dotenv()

DB = {
    "host": os.getenv("DB_HOST", "localhost"),
    "port": int(os.getenv("DB_PORT", "5433")),
    "dbname": os.getenv("DB_NAME", os.getenv("POSTGRES_DB", "newsdb")),
    "user": os.getenv("DB_USER", os.getenv("POSTGRES_USER", "news_user")),
    "password": os.getenv("DB_PASSWORD", os.getenv("POSTGRES_PASSWORD", "")),
    "connect_timeout": 10,
}

GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")

DEFAULT_TOPICS = [
    "Politics", "Economy and business", "Technology and science", "Education",
    "Health and medicine", "Environment and climate", "Sports", "Entertainment",
    "Society and culture", "International relations", "Travel and tourism", "Crime and security",
]
TOPIC_LABELS = [x.strip() for x in os.getenv("TOPIC_LABELS", "").split(";") if x.strip()] or DEFAULT_TOPICS


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--limit",
        type=int,
        default=int(os.getenv("AI_BATCH_LIMIT", "50")),
        help="Số bài tối đa xử lý trong lần chạy",
    )
    parser.add_argument(
        "--reprocess",
        action="store_true",
        help="Phân tích lại cả bài đã có kết quả trong database",
    )
    args = parser.parse_args()

    if args.limit < 1:
        parser.error("--limit phải lớn hơn 0")
    if not DB["password"]:
        raise SystemExit("Thiếu DB_PASSWORD/POSTGRES_PASSWORD. Hãy cấu hình trong .env.")

    # Initialize Gemini client
    try:
        client = GeminiClient(model=GEMINI_MODEL)
    except ValueError as exc:
        raise SystemExit(str(exc))

    conn = psycopg2.connect(**DB)
    try:
        with conn.cursor() as cur:
            if args.reprocess:
                cur.execute(
                    """
                    SELECT id, title, description, content
                    FROM articles
                    ORDER BY published_at DESC
                    LIMIT %s
                    """,
                    (args.limit,),
                )
            else:
                cur.execute(
                    """
                    SELECT a.id, a.title, a.description, a.content
                    FROM articles a
                    LEFT JOIN article_ai_analysis ai ON ai.article_id = a.id
                    WHERE ai.article_id IS NULL
                    ORDER BY a.published_at DESC
                    LIMIT %s
                    """,
                    (args.limit,),
                )
            rows = cur.fetchall()

        if not rows:
            print("Không có bài viết cần phân tích. Hãy chạy collect_news.py hoặc tăng --limit / thêm --reprocess.")
            return

        print(f"Đang sử dụng Gemini API model: {client.model}")
        print(f"Tìm thấy {len(rows)} bài viết cần phân tích...")

        processed = 0
        failed = 0
        with conn.cursor() as cur:
            for idx, row in enumerate(rows, start=1):
                article_id, title, description, content = row
                print(f"[{idx}/{len(rows)}] Đang phân tích bài ID {article_id}: {(title or '')[:60]}...")

                try:
                    analysis = client.analyze_article(
                        title=title or "",
                        description=description or "",
                        content=content or "",
                        candidate_topics=TOPIC_LABELS,
                    )
                except GeminiAPIError as exc:
                    print(f"  -> Lỗi gọi Gemini API cho bài {article_id}: {exc}")
                    failed += 1
                    continue
                except Exception as exc:
                    print(f"  -> Lỗi không xác định khi phân tích bài {article_id}: {exc}")
                    failed += 1
                    continue

                cur.execute(
                    """
                    INSERT INTO article_ai_analysis
                        (article_id, sentiment_label, sentiment_score, topic_label, topic_score,
                         keywords, sentiment_model, topic_model, analyzed_at)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, NOW())
                    ON CONFLICT (article_id) DO UPDATE SET
                        sentiment_label = EXCLUDED.sentiment_label,
                        sentiment_score = EXCLUDED.sentiment_score,
                        topic_label = EXCLUDED.topic_label,
                        topic_score = EXCLUDED.topic_score,
                        keywords = EXCLUDED.keywords,
                        sentiment_model = EXCLUDED.sentiment_model,
                        topic_model = EXCLUDED.topic_model,
                        analyzed_at = NOW()
                    """,
                    (
                        article_id,
                        analysis["sentiment_label"],
                        analysis["sentiment_score"],
                        analysis["topic_label"],
                        analysis["topic_score"],
                        Json(analysis["keywords"]),
                        client.model,
                        client.model,
                    ),
                )
                conn.commit()
                processed += 1
                print(
                    f"  -> Thành công: sentiment={analysis['sentiment_label']} ({analysis['sentiment_score']:.2f}), "
                    f"topic={analysis['topic_label']} ({analysis['topic_score']:.2f}), "
                    f"keywords={analysis['keywords'][:3]}"
                )

                # Small polite delay between API requests to respect rate limits
                time.sleep(0.5)

        print(f"\nHoàn tất phân tích. Thành công: {processed}, Thất bại: {failed}.")
        print("Lưu ý: điểm số confidence do LLM tự ước lượng không phải xác suất đúng đã được hiệu chuẩn.")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
