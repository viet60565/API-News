"""Collect English-language articles about Vietnam from NewsAPI into PostgreSQL.

The script is safe to rerun: articles are de-duplicated by URL.
Run from the APINews project directory after creating .env.
"""
import os
import time
from datetime import date, datetime, timedelta, timezone

import psycopg2
import requests
from dotenv import load_dotenv

load_dotenv()

API_URL = "https://newsapi.org/v2/everything"
PAGE_SIZE = int(os.getenv("PAGE_SIZE", "100"))
LOOKBACK_DAYS = int(os.getenv("LOOKBACK_DAYS", "28"))
MAX_PAGES_PER_DAY = max(1, int(os.getenv("MAX_PAGES_PER_DAY", "1")))

DB = {
    "host": os.getenv("DB_HOST", "localhost"),
    "port": int(os.getenv("DB_PORT", "5433")),
    "dbname": os.getenv("DB_NAME", os.getenv("POSTGRES_DB", "newsdb")),
    "user": os.getenv("DB_USER", os.getenv("POSTGRES_USER", "news_user")),
    "password": os.getenv("DB_PASSWORD", os.getenv("POSTGRES_PASSWORD", "")),
    "connect_timeout": 10,
}

INSERT_SQL = """
INSERT INTO articles
    (source_id, source_name, author, title, description, content, url, published_at)
VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
ON CONFLICT (url) DO NOTHING
"""


def as_utc_naive(value: str) -> datetime:
    """Parse NewsAPI ISO-8601 timestamps and store UTC in a TIMESTAMP column."""
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc).replace(tzinfo=None)


def fetch_page(day: date, page: int, api_key: str) -> dict:
    params = {
        "q": os.getenv("NEWS_QUERY", "Vietnam"),
        "language": os.getenv("NEWS_LANGUAGE", "en"),
        "from": f"{day.isoformat()}T00:00:00",
        "to": f"{day.isoformat()}T23:59:59",
        "sortBy": "publishedAt",
        "pageSize": PAGE_SIZE,
        "page": page,
    }
    # Send the key in a header so request URLs and error messages do not reveal it.
    response = requests.get(API_URL, params=params, headers={"X-Api-Key": api_key}, timeout=30)
    response.raise_for_status()
    payload = response.json()
    if payload.get("status") != "ok":
        raise RuntimeError(f"NewsAPI trả về trạng thái không hợp lệ: {payload.get('code', 'unknown')} - {payload.get('message', 'no message')}")
    return payload


def main() -> None:
    api_key = os.getenv("NEWSAPI_KEY", "").strip()
    if not api_key or api_key == "PUT_YOUR_NEWSAPI_KEY_HERE":
        raise SystemExit("Thiếu NEWSAPI_KEY. Hãy đặt khóa trong .env hoặc biến môi trường trước khi chạy.")
    if not DB["password"]:
        raise SystemExit("Thiếu DB_PASSWORD/POSTGRES_PASSWORD. Hãy cấu hình trong .env.")
    if PAGE_SIZE < 1 or PAGE_SIZE > 100:
        raise SystemExit("PAGE_SIZE phải nằm trong khoảng 1..100 theo giới hạn NewsAPI.")

    conn = psycopg2.connect(**DB)
    total_inserted = 0
    total_received = 0
    try:
        with conn.cursor() as cur:
            for offset in range(1, LOOKBACK_DAYS + 1):
                day = date.today() - timedelta(days=offset)
                try:
                    first_payload = fetch_page(day, 1, api_key)
                    first_articles = first_payload.get("articles", [])
                    total_results = int(first_payload.get("totalResults", len(first_articles)))
                    pages_available = max(1, (total_results + PAGE_SIZE - 1) // PAGE_SIZE)
                    pages_to_fetch = min(pages_available, MAX_PAGES_PER_DAY)
                    day_received = 0
                    day_inserted = 0

                    for page in range(1, pages_to_fetch + 1):
                        if page == 1:
                            articles = first_articles
                        else:
                            time.sleep(1)
                            articles = fetch_page(day, page, api_key).get("articles", [])
                        day_received += len(articles)
                        for article in articles:
                            if not article.get("title") or not article.get("url") or not article.get("publishedAt"):
                                continue
                            source = article.get("source") or {}
                            cur.execute(INSERT_SQL, (
                                source.get("id"),
                                source.get("name"),
                                article.get("author"),
                                article["title"],
                                article.get("description"),
                                article.get("content"),
                                article["url"],
                                as_utc_naive(article["publishedAt"]),
                            ))
                            day_inserted += cur.rowcount
                    conn.commit()
                    total_received += day_received
                    total_inserted += day_inserted
                    print(f"[{day}] nhận {day_received}/{total_results} bài trong giới hạn {pages_to_fetch} trang; mới lưu {day_inserted}; tổng mới lưu {total_inserted}")
                except (requests.RequestException, ValueError, RuntimeError, psycopg2.Error) as exc:
                    conn.rollback()
                    print(f"[{day}] lỗi, chuyển sang ngày tiếp theo: {exc}")
                time.sleep(1)
    finally:
        conn.close()
    print(f"Hoàn tất. Tổng nhận: {total_received}; tổng bài mới lưu: {total_inserted}.")


if __name__ == "__main__":
    main()
