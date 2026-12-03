# Checklist 04 – Hướng dẫn tạo dashboard trong Superset

Kết nối database phân tích với SQLAlchemy URI dạng:

```text
postgresql+psycopg2://<DB_USER>:<DB_PASSWORD>@newsdb:5432/newsdb
```

Thay `<DB_USER>` và `<DB_PASSWORD>` bằng giá trị trong `.env`; không chụp ảnh để lộ mật khẩu.

Đăng ký các view sau thành dataset:

| Dataset/view | Chart khuyến nghị | Ý nghĩa |
|---|---|---|
| `v_news_daily_volume` | Time-series line/bar | Số tin theo ngày |
| `v_news_source_counts` | Horizontal bar | Nguồn đăng nhiều tin nhất |
| `v_news_sentiment_by_day` | Stacked bar/area | Cơ cấu cảm xúc theo ngày |
| `v_news_topic_counts` | Bar/pie | Chủ đề được đề cập nhiều |
| `v_news_articles_ai` | Table | Tiêu đề, nguồn, ngày, cảm xúc, chủ đề, từ khóa |

Dashboard nên có bộ lọc `published_date`/`published_at`, `source_name`, `sentiment_label`, `topic_label`. Thêm KPI cho tổng bài viết, bài đã phân tích và tỷ lệ tích cực/tiêu cực bằng calculated metrics hoặc SQL tùy chart.

Lưu ý: các view dựa trên bài đã phân tích có thể chưa có dữ liệu trước khi chạy `analyze_news.py`. Hãy dùng số liệu thực tế của database, không điền số minh họa vào báo cáo.
