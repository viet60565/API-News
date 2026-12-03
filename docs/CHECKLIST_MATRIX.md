# Ma trận nghiệm thu 6 checklist – APINews (Gemini API)

Đây là tiêu chí kiểm tra, không phải tuyên bố rằng tất cả đã được chạy thành công. Đánh dấu hoàn thành sau khi đã thu được minh chứng trên máy triển khai.

| Checklist | Thành phần trong source | Tiêu chí nghiệm thu | Minh chứng cần chụp/lưu |
|---|---|---|---|
| 01 – Kiến trúc dữ liệu | `collect_news.py`, `init.sql`, `migrations/001_ai_analysis.sql`, `docs/` | Collector ghi bài vào PostgreSQL; chạy lại không tạo URL trùng; bảng/view được tạo và truy vấn được | Sơ đồ kiến trúc, `SELECT COUNT(*) FROM articles`, kiểm tra trùng URL và danh sách view |
| 02 – Mô hình AI (Gemini API) | `analyze_news.py`, `gemini_client.py`, `requirements-ai.txt` | Phân tích bài báo thật qua Gemini REST API (structured output); lưu cảm xúc, điểm số, chủ đề, từ khóa và tên mô hình | Log chạy terminal; vài hàng `article_ai_analysis`; ví dụ kết quả JSON từ API |
| 03 – Superset MCP | `Dockerfile.superset`, `superset_config.py`, `docker-compose.yml`, `.mcp.json.example` | Superset mở được; service MCP sống; client kết nối và gọi ít nhất một công cụ thực tế được cấp quyền | `docker compose ps`, log MCP, cấu hình client đã che thông tin nhạy cảm, kết quả `tools/list`/gọi tool |
| 04 – Dashboard | `docs/DASHBOARD_GUIDE.md`, các view SQL | Dataset đọc được; ít nhất 4 chart và 1 dashboard dùng dữ liệu database, gồm dữ liệu AI sau khi chạy phân tích | Ảnh dashboard, ảnh dataset, bộ lọc và chi tiết bài báo |
| 05 – Báo cáo | `docs/REPORT_TEMPLATE.md` | Báo cáo giải thích được luồng ETL, kiến trúc Gemini API, tích hợp MCP, đánh giá, kết quả và hạn chế | File báo cáo cuối cùng, sơ đồ, bảng metrics và danh sách ảnh minh chứng |
| 06 – So sánh phương pháp AI | `evaluate_sentiment.py`, `gemini_client.py`, `labeled_sentiment_template.csv` | So sánh Gemini API với baseline VADER trên tập bài được con người gán nhãn độc lập | CSV gán nhãn, `sentiment_evaluation.json`, Accuracy, Macro-F1, Precision/Recall và ma trận nhầm lẫn |

## Quy tắc nghiệm thu quan trọng

- Không sử dụng số liệu minh họa làm kết quả thực nghiệm.
- Không gọi checklist 03 là xong chỉ vì container MCP đã khởi động; phải kiểm thử một client và ít nhất một công cụ.
- Không báo cáo độ chính xác AI dựa trên nhãn do chính mô hình Gemini tạo ra (phải dùng ground-truth do con người gán nhãn).
- Điểm confidence score do LLM tự sinh không phải là xác suất đúng đã được hiệu chuẩn thống kê.
- Nếu có lỗi, lưu log lỗi, sửa, chạy lại và chụp minh chứng thành công cuối cùng.
