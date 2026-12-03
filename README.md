# APINews – AI Analytics & Superset MCP (bản mở rộng TH2)

Hệ thống phân tích tin tức thông minh tích hợp Google Gemini API và Apache Superset MCP trên cơ sở dữ liệu PostgreSQL.

Pipeline xử lý:
`NewsAPI` → `Python ETL (requests)` → `PostgreSQL` → `Gemini API (REST)` → `PostgreSQL` → `Apache Superset / MCP`

## Thành phần

- `collect_news.py`: thu thập tin từ NewsAPI, chống trùng lặp theo URL, hỗ trợ giới hạn phân trang và lưu vào PostgreSQL.
- `gemini_client.py`: module gọi Gemini REST API với structured outputs (JSON schema), tự động retry exponential backoff khi gặp lỗi 429/5xx, bảo mật API key.
- `analyze_news.py`: phân tích cảm xúc, phân loại chủ đề và trích xuất từ khóa bằng Gemini API trong 1 request duy nhất mỗi bài viết.
- `evaluate_sentiment.py`: so sánh hiệu năng phân loại cảm xúc giữa Gemini API và VADER baseline trên tập dữ liệu do con người gán nhãn độc lập.
- `init.sql`: schema khởi tạo bảng `articles`, `article_ai_analysis` và các view phân tích.
- `superset_config.py` và service `mcp`: Superset MCP server chạy tại `http://localhost:5008/mcp`, hỗ trợ truy vấn dữ liệu phân tích.
- `docs/`: tài liệu ma trận checklist, hướng dẫn tạo dashboard và mẫu báo cáo kỹ thuật.

## A. Chuẩn bị trên Windows PowerShell

1. Cài đặt Docker Desktop và đảm bảo Docker Engine đang chạy.
2. Sao chép `.env.example` thành `.env` (nếu chưa có):

   ```powershell
   Copy-Item .env.example .env
   notepad .env
   ```

3. Điền các khóa bảo mật và API key vào `.env`:
   - `NEWSAPI_KEY`: Lấy từ [NewsAPI.org](https://newsapi.org/).
   - `GEMINI_API_KEY`: Lấy từ [Google AI Studio](https://aistudio.google.com/).
   - `GEMINI_MODEL`: Mặc định `gemini-3.5-flash-lite` (hoặc tùy chọn các model khác).
   - `POSTGRES_PASSWORD` và `SUPERSET_SECRET_KEY`: Khóa ngẫu nhiên mạnh của bạn.
   - **Bảo mật:** Không commit file `.env` lên Git. API key được gửi qua HTTP header `x-goog-api-key`, không xuất hiện trên URL hay terminal log.

## B. Khởi động Database, Superset và MCP

```powershell
docker compose up -d --build
```

Kiểm tra trạng thái các container:

```powershell
docker compose ps
docker compose logs --tail=50 superset
docker compose logs --tail=50 mcp
```

- Mở Superset Web: `http://localhost:8089`.
- Lần đầu khởi tạo tài khoản admin Superset (nếu là volume mới):

  ```powershell
  docker compose exec superset superset fab create-admin --username admin --firstname Admin --lastname User --email admin@example.com --password "CHOOSE_A_STRONG_PASSWORD"
  docker compose exec superset superset init
  ```

- Endpoint MCP: `http://localhost:5008/mcp`.

## C. Cài đặt môi trường Python (Không cần PyTorch/Transformers)

Hệ thống sử dụng REST API trực tiếp qua `requests`, giúp tiết kiệm dung lượng đĩa và cài đặt cực kỳ nhanh chóng:

```powershell
# Tạo môi trường ảo với Python 3.11 hoặc 3.12 (khuyến nghị dùng uv hoặc py launcher)
uv venv .venv --python 3.12
# Hoặc: py -3.12 -m venv .venv

# Kích hoạt venv
.\.venv\Scripts\Activate.ps1

# Cài đặt các gói phụ thuộc gọn nhẹ
pip install -r requirements-ai.txt
```

## D. Thu thập tin tức (Checklist 01)

Chạy script thu thập tin bài về Việt Nam:

```powershell
python collect_news.py
```

Tin tức sẽ được lọc trùng URL và lưu vào bảng `articles` trong PostgreSQL.

## E. Chạy Phân tích AI bằng Gemini API (Checklist 02)

Chạy phân tích AI cho các bài viết mới chưa có kết quả:

```powershell
# Phân tích thử nghiệm 1 bài mới
python analyze_news.py --limit 1

# Phân tích theo batch (ví dụ 20 bài)
python analyze_news.py --limit 20

# Phân tích lại các bài gần nhất (đã có kết quả)
python analyze_news.py --limit 5 --reprocess
```

**Đặc điểm nổi bật của Pipeline:**
- **Single Request per Article:** Mỗi bài báo chỉ gửi 1 request duy nhất đến Gemini API để nhận đồng thời `sentiment_label`, `sentiment_score`, `topic_label`, `topic_score` và `keywords`.
- **Structured JSON Schema:** Đảm bảo 100% định dạng trả về tuân thủ cấu trúc mong đợi.
- **Prompt Injection Defense:** System instruction tách biệt, hướng dẫn mô hình không tuân theo các chỉ lệnh ẩn bên trong nội dung bài báo.
- **Rate Limit & Quota Protection:** Xử lý lỗi 429 và 5xx bằng exponential backoff, có độ trễ giữa các request để bảo vệ quota Google AI Studio.
- **Lưu ý khoa học:** Điểm số confidence do LLM tự ước lượng là đánh giá chủ quan của mô hình, không phải xác suất đúng đã được hiệu chuẩn thống kê (calibrated probability).

## F. Đánh giá và so sánh mô hình (Checklist 06)

1. Chuẩn bị tập dữ liệu đánh giá độc lập (ví dụ `labeled_sentiment.csv`) gồm hai cột `text,sentiment` do con người gán nhãn khách quan (`positive`, `neutral`, `negative`). Khuyến nghị từ 50–100 mẫu.
2. Chạy script đánh giá so sánh Gemini API với VADER baseline:

   ```powershell
   python evaluate_sentiment.py labeled_sentiment.csv --limit 50
   ```

3. Báo cáo tự động tính toán Accuracy, Macro-F1, Precision, Recall và Ma trận nhầm lẫn (Confusion Matrix) và lưu vào `sentiment_evaluation.json`.
4. Không dùng nhãn dự đoán của Gemini làm ground-truth để báo cáo độ chính xác.

## G. Tạo Dashboard Superset (Checklist 04)

Làm theo [docs/DASHBOARD_GUIDE.md](file:///c:/Users/admin/Downloads/APINews_TH2/docs/DASHBOARD_GUIDE.md).
- Kết nối tới PostgreSQL: `postgresql+psycopg2://<DB_USER>:<DB_PASSWORD>@newsdb:5432/newsdb`.
- Tạo các chart từ các SQL view: `v_news_daily_volume`, `v_news_source_counts`, `v_news_sentiment_by_day`, `v_news_topic_counts`, `v_news_articles_ai`.

## H. Báo cáo kỹ thuật (Checklist 05)

Sử dụng khung báo cáo tại [docs/REPORT_TEMPLATE.md](file:///c:/Users/admin/Downloads/APINews_TH2/docs/REPORT_TEMPLATE.md) để tổng hợp kiến trúc, số liệu thực nghiệm và ảnh chụp minh chứng.
