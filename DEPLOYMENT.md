# CP6 — Railway Deployment

## Trạng thái

CP6 đã deploy thành công trên Railway bằng project dedicated `ai20k-day14-agent`. Railway CLI 5.75.0 đã được sinh viên cài đặt và xác thực thủ công. Agent và Redis đang chạy trên environment `production`; public HTTPS URL là:

`https://agent-production-f5ac577c.up.railway.app`

Thông tin tài khoản, API key và Redis credential không được ghi vào báo cáo.

## Kiến trúc

- Railway project: `ai20k-day14-agent`.
- Service `Redis`: Redis managed/private service, private domain `redis.railway.internal`.
- Service `agent`: build bằng Dockerfile production từ clean deployment context chỉ gồm `app/`, `utils/`, `requirements.txt`, `Dockerfile`, `railway.toml` và `.dockerignore`.
- Agent nhận `REDIS_URL` từ Railway environment, không expose Redis public.
- Agent dùng 2 Uvicorn workers, lắng nghe `PORT` do Railway cấp và healthcheck `/health`.
- Variables đã cấu hình: `AGENT_API_KEY`, `REDIS_URL`, `RATE_LIMIT_PER_MINUTE=60`, `DAILY_BUDGET_USD=1.0`, `ENVIRONMENT=production`.

## Public API verification

| Timestamp (UTC) | Request | Result | Sanitized response |
|---|---|---:|---|
| 2026-11-26 13:05 | `GET /health` | 200 | `{"status":"ok"}` |
| 2026-11-26 13:05 | `GET /ready` | 200 | `{"ready":true}` |
| 2026-11-26 13:05 | `POST /ask` without key | 401 | `{"detail":"Invalid or missing API key"}` |
| 2026-11-26 13:05 | `POST /ask` with invalid key | 401 | `{"detail":"Invalid or missing API key"}` |
| 2026-11-26 13:05 | `POST /ask` with valid key | 200 | question `Hello`, mock answer returned |

Request body cho `/ask` là `{"question":"Hello"}`. Valid key không được ghi lại.

## Official verification

Đã chạy:

```text
python check_production_ready.py --public-url https://agent-production-f5ac577c.up.railway.app
Result: 12/12 tiêu chí đạt · 44/44 checks passed
PASS 12/12 — PRODUCTION READY!
```

Checker xác nhận public health check 200 cùng toàn bộ các kiểm tra local production: Redis readiness, authentication, rate limiting, cost guard, structured logging, graceful shutdown và Docker build.

## Deployment commands

Các thao tác chính đã thực hiện bằng Railway CLI: tạo project dedicated, thêm Redis, thêm Agent service, đặt variables qua Railway secret/environment store, upload clean context bằng `railway up`, tạo Railway-provided domain bằng `railway domain`, rồi chạy public tests và official checker. Không upload toàn bộ repository.

## Troubleshooting

Lần deploy đầu tiên crash vì `REDIS_URL` service reference không resolve thành URL hợp lệ; logs ghi `ValueError: Redis URL must specify ...`. Đã chẩn đoán qua deployment logs và truyền nội bộ giá trị `REDIS_URL` từ Redis service vào Agent variable store, sau đó redeploy thành công. Không sửa CP5 source code.

Previous CP6 blocker trong phiên trước là Railway CLI/account chưa sẵn sàng; blocker đó đã được giải quyết bởi sinh viên trước continuation task. Không kích hoạt paid subscription, không nhập payment information. Usage preflight là `$0.00`; sau deployment, Railway báo current usage `$0.0017655314564390436`, vẫn dưới trial hard limit `$1.50`.

## Railway và Render

Railway đã được dùng cho deployment thực tế vì CLI/authentication đã sẵn sàng và hỗ trợ private service variables nhanh cho lab. `render.yaml` vẫn được giữ làm phương án thay thế: Render khai báo web service và Redis service trong blueprint, còn Railway dùng project/service riêng và biến private networking. Cả hai đều không ghi secret trong source.

## Screenshots

Sinh viên đã cung cấp và Codex đã kiểm tra ba PNG hợp lệ: `screenshots/dashboard.png` thể hiện Redis và Agent Online trong project; `screenshots/running.png` thể hiện Agent deployment successful và domain; `screenshots/test.png` thể hiện `/ready` 200, thiếu/sai key 401 và valid key trả response. Các ảnh không ghi API key đầy đủ, Redis credential hoặc Railway token. Ba ảnh này đã hoàn tất evidence CP6.

## Google Cloud Run

Theo yêu cầu rubric, pipeline Cloud Run được mô tả từ source mẫu: Cloud Build build/push container image, sau đó deploy service theo `service.yaml` với runtime environment configuration. Không thực hiện deploy GCP và không cần tài khoản GCP cho Exercise 3.3.
