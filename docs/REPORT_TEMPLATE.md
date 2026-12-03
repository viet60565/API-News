# Báo cáo kỹ thuật – APINews AI Analytics (Gemini API & Superset MCP)

## 1. Mục tiêu và phạm vi
- Bài toán phân tích tin tức quốc tế về chủ đề Việt Nam.
- Phạm vi dữ liệu, gói NewsAPI, giới hạn tỷ lệ gọi và thời gian thu thập.
- Động lực chuyển đổi sang Cloud LLM (Google Gemini API): tối ưu hóa tài nguyên phần cứng, loại bỏ các thư viện nặng (PyTorch, Transformers), đồng thời tăng tính linh hoạt và khả năng phân tích đa tác vụ trong 1 request.

## 2. Kiến trúc hệ thống (Checklist 01)
- Sơ đồ luồng dữ liệu: NewsAPI → Python ETL (requests) → PostgreSQL (apinews_th2_db) → Gemini API (REST, Structured Output) → PostgreSQL → Apache Superset & Superset MCP.
- Cấu trúc bảng cơ sở dữ liệu: `articles`, `article_ai_analysis` và các SQL view phục vụ phân tích.
- Cơ chế chống trùng lặp dữ liệu (`ON CONFLICT (url) DO NOTHING`), xử lý lỗi mạng và quản lý bảo mật biến môi trường.

## 3. Mô hình AI và Thiết kế Phân tích (Checklist 02)
- Pipeline tích hợp Gemini API qua REST (`requests`):
  - Lựa chọn mô hình: `gemini-3.5-flash-lite` (nhẹ, độ trễ thấp, chi phí tối ưu).
  - Tích hợp đa tác vụ (Multi-task in single request): Phân tích cảm xúc (`positive`, `neutral`, `negative`), Phân loại chủ đề theo danh sách ứng viên `TOPIC_LABELS`, Trích xuất top 5 từ khóa/cụm từ nổi bật.
  - Định dạng phản hồi có cấu trúc (Structured JSON Schema) đảm bảo tính toàn vẹn dữ liệu.
  - Cơ chế phòng vệ chống Prompt Injection từ văn bản bài báo (System Instruction tách biệt).
  - Cơ chế Retry với Exponential Backoff xử lý mã lỗi HTTP 429 (Rate Limit) và lỗi 5xx.
- Lưu ý khoa học: Điểm số confidence do mô hình ước lượng không phải là xác suất đúng đã được hiệu chuẩn thống kê.

## 4. Tích hợp Superset MCP (Checklist 03)
- Cấu hình kiến trúc container: Superset Web và FastMCP Service (`Dockerfile.superset`, `docker-compose.yml`).
- Endpoint MCP (`http://localhost:5008/mcp`), phân quyền và kiểm thử tương tác qua MCP Client (gọi tool kiểm tra dataset/chart).

## 5. Thiết kế Dashboard và Trực quan hóa (Checklist 04)
- Các chỉ số KPI chính: Tổng số bài viết, số bài đã phân tích AI, tỷ lệ cảm xúc (Tích cực / Tiêu cực / Trung tính).
- Hệ thống biểu đồ trực quan hóa (tối thiểu 4 biểu đồ):
  - Biểu đồ khối lượng tin tức theo thời gian (`v_news_daily_volume`).
  - Biểu đồ phân bổ nguồn tin hàng đầu (`v_news_source_counts`).
  - Xu hướng cảm xúc theo từng ngày (`v_news_sentiment_by_day`).
  - Cơ cấu các chủ đề tin tức phổ biến (`v_news_topic_counts`).
  - Bảng chi tiết tin tức tích hợp AI (`v_news_articles_ai`) với bộ lọc tương tác.

## 6. Đánh giá và so sánh thực nghiệm (Checklist 06)
- Xây dựng tập dữ liệu kiểm thử độc lập (Ground-Truth): do con người gán nhãn thủ công (tối thiểu 10 mẫu, khuyến nghị 50–100 mẫu).
- So sánh hiệu năng giữa phương pháp học sâu Gemini API và baseline luật từ vựng VADER.
- Các chỉ số đo lường định lượng: Accuracy, Macro-F1, Precision/Recall theo từng lớp cảm xúc, và Ma trận nhầm lẫn (Confusion Matrix).
- Phân tích các trường hợp phân loại sai (Error Analysis), giới hạn về ngữ cảnh văn hóa và sắc thái biểu cảm.

## 7. Kết quả, Hạn chế và Hướng phát triển
- Thống kê định lượng: Số bài thu thập, số bài phân tích thành công, thời gian đáp ứng trung bình của API.
- Hạn chế: Giới hạn độ dài bản trích từ NewsAPI gói miễn phí, quota API theo phút, phụ thuộc kết nối Internet.
- Hướng phát triển: Cơ chế lập lịch tự động hàng ngày (cron job/Airflow), hỗ trợ tin tức đa ngôn ngữ, cảnh báo sớm tin tiêu cực.

## Phụ lục minh chứng
- Ảnh chụp Docker Compose containers (`docker compose ps`).
- Dữ liệu các bảng trong PostgreSQL (`articles`, `article_ai_analysis`).
- Log chạy terminal của `collect_news.py`, `analyze_news.py`, `evaluate_sentiment.py`.
- Ảnh chụp Dashboard Superset và kết quả gọi công cụ qua MCP client.
