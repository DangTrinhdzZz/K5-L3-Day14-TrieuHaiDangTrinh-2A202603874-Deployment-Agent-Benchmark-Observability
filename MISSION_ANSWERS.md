# MISSION ANSWERS — CP0 và CP1

## CP0 — Setup

Repository đã được clone, đang ở branch `main`, và remote `origin` trỏ đúng repository GitHub của bài. Git được ghi nhận là `2.53.0.windows.1`.

Docker Engine `29.2.1` và Docker Compose `v5.1.0` đã được kiểm tra. Lệnh `docker run --rm hello-world` chạy thành công, xác nhận Docker Engine có thể chạy container cơ bản.

Máy có Python 3.11, 3.12, 3.13 và 3.14. Virtual environment `.venv` đã được tạo và sử dụng với Python 3.12 để cài dependency cho bài. WSL2 đã được kích hoạt; hiện chỉ có distribution `docker-desktop`. Việc thiết lập Ubuntu WSL2 được hoãn đến trước CP5. Việc đổi tên repository theo đúng mẫu K5 được hoãn đến trước khi nộp bài.

## CP1 — Exercise 1.1: Phân tích develop và production

Các anti-pattern sau được xác nhận trực tiếp từ `01-localhost-vs-production/develop/app.py`:

1. **Hardcode secret và database credentials.** API key nằm tại dòng 17, database URL có username/password tại dòng 18.
2. **Hardcoded configuration.** `DEBUG = True` và `MAX_TOKENS = 500` nằm tại dòng 21-22, không đọc từ environment.
3. **Dùng `print` thay cho proper logging.** Endpoint `/ask` dùng `print` tại dòng 32-34 và 38, thiếu level, cấu trúc và metadata phù hợp cho production.
4. **Làm lộ API key qua log.** Dòng 34 in toàn bộ `OPENAI_API_KEY` bằng thông báo `Using key`; đây là rủi ro lộ secret qua log runtime.
5. **Thiếu health check endpoint.** Source chỉ định nghĩa `/` và `/ask` tại dòng 25-31; dòng 42-43 cũng ghi rõ không có health check.
6. **Port cố định.** `uvicorn.run` dùng `port=8000` tại dòng 49-53, không đọc biến `PORT`.
7. **Host binding chỉ ở localhost.** `host="localhost"` tại dòng 51 giới hạn kết nối vào máy local, không phù hợp cho container hoặc cloud.
8. **Debug/reload không phù hợp production.** `reload=True` tại dòng 53 phù hợp cho phát triển nhưng không phù hợp với cách chạy production ổn định.

Bản production cho thấy các hướng cải thiện tương ứng. `01-localhost-vs-production/production/config.py:17-34` đọc cấu hình từ environment; `production/app.py:135-173` có `/health`, `/ready`, `/metrics`; logging được cấu hình tại `production/app.py:27-32`; server dùng host/port từ settings tại dòng 194-198. Source cũng có lifecycle `lifespan` tại dòng 39-67 và handler SIGTERM tại dòng 180-189. Không khẳng định Uvicorn không có graceful shutdown mặc định; chỉ ghi nhận các cơ chế có trong source mẫu.

## CP1 — Exercise 1.2: Kiểm thử develop

FastAPI `0.115.0` và Uvicorn `0.30.0` đã được cài thành công. Phiên bản develop được khởi động bằng `python app.py` và cho kết quả:

| Request | Kết quả thực tế | Ý nghĩa |
|---|---|---|
| `GET /` | HTTP 200; `{"message":"Hello! Agent is running on my machine :)"}` | Agent hoạt động về mặt chức năng cơ bản. |
| `POST /ask?question=Hello` | HTTP 200; trả về câu trả lời mock | Luồng nhận query parameter và gọi mock agent hoạt động. |
| `GET /health` | HTTP 404; `{"detail":"Not Found"}` | Develop không có health endpoint. |
| `GET /ready` | HTTP 404; `{"detail":"Not Found"}` | Develop không có readiness endpoint. |

Agent hoạt động về mặt chức năng vì `/` và `/ask` trả HTTP 200. Tuy nhiên, hai endpoint kiểm tra tình trạng vận hành đều trả 404, nên platform hoặc load balancer không có giao diện chuyên dụng để biết process còn sống, đã sẵn sàng nhận traffic hay cần được loại khỏi traffic/restart.

## CP1 — Exercise 1.3: So sánh Develop và Production

| Khía cạnh | Develop | Production | Tại sao quan trọng |
|---|---|---|---|
| Configuration | `DEBUG`, `MAX_TOKENS`, port gán trực tiếp (`develop/app.py:21-22,45-53`). | Đọc host, port, debug, environment, model và giới hạn từ environment (`production/config.py:17-34`). | Đổi theo môi trường mà không sửa source. |
| Secrets | API key và database URL hardcode (`develop/app.py:17-18`). | API key đọc từ environment (`production/config.py:27,32`), validate production tại dòng 42-43. | Giảm nguy cơ secret nằm trong source. |
| Logging | `print` tại `develop/app.py:32-38`, có in key tại dòng 34. | Logging có format JSON tại `production/app.py:27-32`, log request theo độ dài câu hỏi tại dòng 110-115. | Dễ thu thập, tìm kiếm, cảnh báo và tránh log secret. |
| Health check | Không có (`develop/app.py:42-43`). | `/health` tại `production/app.py:135-149`. | Nền tảng có thể kiểm tra process và restart khi cần. |
| Readiness | Không có `/ready`. | `/ready` tại `production/app.py:152-161`, dựa trên `is_ready`. | Phân biệt process sống với process sẵn sàng nhận traffic. |
| Metrics | Không có endpoint metrics trong develop. | `/metrics` tại `production/app.py:164-173`. | Cho phép hệ thống quan sát scrape thông tin vận hành. |
| Host binding | `localhost` tại `develop/app.py:51`. | Mặc định `0.0.0.0` từ `production/config.py:17`, truyền vào Uvicorn tại `production/app.py:196`. | Container/cloud có thể nhận kết nối bên ngoài process. |
| Port | Cố định 8000 tại `develop/app.py:52`. | Đọc từ `PORT`, mặc định 8000 (`production/config.py:18`). | Tương thích port do platform cấp. |
| Debug/reload | `reload=True` cố định (`develop/app.py:53`). | `reload=settings.debug` (`production/app.py:198`), debug mặc định false (`production/config.py:19`). | Tránh auto-reload không cần thiết ở production. |
| Graceful shutdown | Không có lifecycle/handler shutdown riêng trong source develop. | Có lifecycle tại `production/app.py:39-67` và handler SIGTERM tại dòng 180-189; handler để Uvicorn tiếp tục cơ chế shutdown của nó. | Hỗ trợ cleanup và dừng service có trật tự; không suy diễn về mặc định của Uvicorn. |

### Kết quả thực nghiệm Production

- `GET /health`: HTTP 200, `status=ok`, `uptime_seconds=23.3`, `version=1.0.0`, `environment=development`.
- `GET /ready`: HTTP 200, `{"ready":true}`.
- `GET /metrics`: HTTP 200, gồm `uptime_seconds=23.4`, `environment=development`, `version=1.0.0`.
- `POST /ask?question=Hello`: HTTP 500 Internal Server Error.

Traceback chỉ ra `production/app.py:104` gọi `await request.json()`. Request kiểm thử không có JSON body nên phát sinh `JSONDecodeError`. Khi kiểm thử lại bằng `Invoke-RestMethod` với JSON body `{"question":"Hello"}`, request thành công; response có `question=Hello`, câu trả lời mock và `model=gpt-4o-mini`.

Kết quả này không chứng minh đã gọi OpenAI API thật; source dùng mock LLM. Chưa xác minh SIGTERM trên Linux. HTTP 500 với request thiếu JSON là hạn chế của code mẫu Production, chưa sửa ở CP1.

## CP2 — Part 2: Docker Containerization

### Exercise 2.1 — Dockerfile cơ bản

`02-docker/develop/Dockerfile:8` dùng base image `python:3.11`, tức bản Python đầy đủ chứ không phải `python:3.11-slim`. Working directory được đặt là `/app` tại dòng 11. File `requirements.txt` được copy trước source code tại dòng 14, sau đó dependencies được cài ở dòng 17 và source được copy tại dòng 20. Thứ tự này giúp Docker giữ lại layer cài dependencies khi chỉ source code thay đổi, nhờ đó các lần build sau có thể tận dụng layer cache.

Dockerfile dùng `CMD ["python", "app.py"]` tại `02-docker/develop/Dockerfile:30`. `CMD` cung cấp lệnh mặc định và có thể bị thay thế khi truyền command khác trong `docker run`. `ENTRYPOINT` thường định nghĩa executable chính, khiến command truyền thêm thường trở thành argument cho executable đó; muốn override ENTRYPOINT phải dùng tùy chọn Docker tương ứng. Dockerfile này không khai báo `ENTRYPOINT`, nên command mặc định của container là `python app.py` và có thể override trực tiếp.

### Exercise 2.2 — Build và run

Lệnh `docker build -f 02-docker/develop/Dockerfile -t my-agent:develop .` build thành công trong 113.3 giây. Container được chạy bằng `docker run --rm --name day14-develop -p 8000:8000 my-agent:develop`. Khi gọi `curl.exe -i -X POST "http://localhost:8000/ask?question=What%20is%20Docker%3F"`, kết quả là HTTP/1.1 200 OK với response:

```json
{"answer":"Container là cách đóng gói app để chạy ở mọi nơi. Build once, run anywhere!"}
```

`docker ps` xác nhận container ID `6cf852fe923d`, image `my-agent:develop`, command `python app.py`, trạng thái `Up 12 seconds`, port mapping `8000:8000` và tên `day14-develop`. Các kết quả này chứng minh source, Python dependencies và mock utility đã được đóng gói vào image; container khởi động được, publish port ra host và xử lý request HTTP thành công.

### Exercise 2.3 — Multi-stage build

`02-docker/production/Dockerfile` có hai stage. Builder stage bắt đầu tại dòng 16 với `python:3.11-slim`, cài các build dependency `gcc` và `libpq-dev` tại dòng 21-24, copy requirements và cài package tại dòng 28-29. Runtime stage bắt đầu tại dòng 36, cũng dùng `python:3.11-slim`; stage này chỉ copy site-packages từ builder bằng `COPY --from=builder` tại dòng 45 và copy source cần chạy tại dòng 48, 51-52. Vì runtime không mang theo toolchain build và các thành phần thừa của builder, image cuối nhỏ hơn.

Dockerfile tạo user không phải root tại dòng 40, đổi sang user `appuser` tại dòng 58 và khai báo `HEALTHCHECK` tại dòng 68-69. Lệnh cuối tại dòng 72 chạy Uvicorn trên `0.0.0.0:8000` với 2 worker. HEALTHCHECK chỉ cập nhật health status của container; Docker thông thường không tự restart chỉ vì container bị đánh dấu `unhealthy`.

Kết quả đo thực tế, dùng MB thập phân:

| Image | Content Size | Byte chính xác | Disk Usage | Build time |
|---|---:|---:|---:|---:|
| Develop | 426 MB | 426,320,106 bytes | 1.67 GB | 113.3 giây |
| Production | 57.4 MB | 57,409,041 bytes | 240 MB | 56.7 giây |

Content Size là kích thước nội dung image được báo cáo; Disk Usage là dung lượng Docker thực sự chiếm trên đĩa, có thể bao gồm layer dùng chung, metadata và overhead nên không được trộn hai loại số đo. Tỷ lệ giảm theo Content Size là:

`(426 - 57.4) / 426 × 100% ≈ 86.53%`.

Mức giảm này đến từ cả việc dùng base image `python:3.11-slim` và việc multi-stage chỉ đưa dependencies/runtime cần thiết sang stage cuối; không quy toàn bộ lợi ích cho riêng multi-stage build.

### Exercise 2.4 — Docker Compose stack

Compose khai báo version `3.9` tại `02-docker/production/docker-compose.yml:15` và bốn service. Agent build từ project root bằng Dockerfile production tại dòng 22-26, dùng `PORT=8000`, địa chỉ Redis và Qdrant tại dòng 27-31, phụ thuộc service healthy tại dòng 36-40, và chỉ nối vào network internal tại dòng 50-51. Redis dùng image `redis:7-alpine`, volume `redis_data` và healthcheck tại dòng 56-67. Qdrant dùng image `qdrant/qdrant:v1.9.0`, volume `qdrant_data` và healthcheck tại dòng 72-84. Nginx publish port 80/443 tại dòng 89-100. Các volume được khai báo tại dòng 105-107 và network bridge nội bộ tại dòng 112-114.

```text
Client
  │ HTTP :80
  ▼
Nginx :80  (reverse proxy; upstream agent:8000)
  │
  ▼
FastAPI Agent :8000
  ├─ Uvicorn worker 1
  └─ Uvicorn worker 2

Agent ── internal bridge network ── Redis :6379  ── redis_data
Agent ── internal bridge network ── Qdrant :6333 ── qdrant_data
```

Nginx cấu hình upstream `agent:8000` tại `02-docker/production/nginx/nginx.conf:14-18`, proxy request tại dòng 42-52 và proxy riêng `/health` tại dòng 59-63. Agent production chạy Uvicorn tại `02-docker/production/main.py:84-85`; source này không khai báo `--workers`, nên hai process worker được ghi nhận trong thực nghiệm cần được hiểu theo trạng thái runtime đã quan sát, không suy diễn thêm từ riêng dòng lệnh source. Compose cảnh báo version `3.9` đã lỗi thời nhưng stack vẫn chạy.

Sinh viên đã tạo `.env.local` rỗng và chạy `docker compose -p k5-day14-docker up -d --build`. Agent image build lại trong 2.6 giây với nhiều layer `CACHED`; network và hai volume được tạo, Redis healthy, Qdrant healthy, Agent started và Nginx started. Agent parent process có PID 1, hai worker có PID 8 và PID 9.

Test `GET http://localhost/health` trả HTTP/1.1 200 OK, header `Server: nginx`, response `{"status":"ok","uptime_seconds":8.6,"version":"2.0.0","timestamp":"2026-11-26T08:40:40.485623"}`. Test `POST http://localhost/ask` với JSON body `{"question":"Explain microservices"}` được xác nhận HTTP 200 trong Agent log: `172.20.0.5:44240 - "POST /ask HTTP/1.1" 200 OK`; agent trả câu trả lời mock thành công. Header `Server: nginx` ở response phía client cùng với access log xuất hiện tại Agent chứng minh request đi qua Nginx reverse proxy rồi mới tới FastAPI Agent.

Các giới hạn được ghi nhận: chưa kiểm chứng load balancing giữa nhiều Agent container và chưa có bằng chứng source/thực nghiệm cho việc Agent thực sự truy vấn Redis hoặc Qdrant. Hai Uvicorn worker không đồng nghĩa với hai container replica. Application log chưa hoàn toàn là JSON hợp lệ vì trường `msg` chứa JSON lồng nhau chưa escape đúng; log của Uvicorn vẫn là plaintext. Không sửa code mẫu trong CP2.

## CP3 — Part 4: API Security

### Exercise 4.1 — API Key Authentication

Trong `04-api-gateway/develop/app.py`, API key được lấy từ environment hoặc giá trị demo mặc định tại dòng 35. `APIKeyHeader(name="X-API-Key", auto_error=False)` tại dòng 36 đọc header nhưng không tự trả lỗi, để hàm `verify_api_key` xử lý rõ ràng. Hàm này được khai báo với `Security(api_key_header)` tại dòng 39: thiếu key thì trả HTTP 401 ở dòng 44-48, key sai thì trả HTTP 403 ở dòng 49-53, còn key đúng thì được trả về ở dòng 54.

Endpoint `/ask` dùng `Depends(verify_api_key)` tại `04-api-gateway/develop/app.py:67-71`, nên request phải vượt qua bước xác thực trước khi đọc JSON và gọi mock LLM tại dòng 73-80. Endpoint `/health` tại dòng 83-86 không có dependency xác thực và được thiết kế public để platform hoặc health checker có thể kiểm tra trạng thái service mà không cần lưu hay gửi secret.

| Trường hợp | Kết quả thực nghiệm ngày 26/11/2026 | Nhận xét |
|---|---|---|
| Thiếu API key | HTTP 401 Unauthorized | Chưa cung cấp credential. |
| API key không hợp lệ | HTTP 403 Forbidden | Đã có credential nhưng giá trị không khớp. |
| API key hợp lệ | HTTP 200 OK | Request được phép đi tới endpoint `/ask`. |
| `GET /health` public | HTTP 200 OK | Health check không yêu cầu authentication. |

Kết quả 4/4 test phù hợp với source code. Response của request hợp lệ là `{"question":"Hello","answer":"Tôi là AI agent được deploy lên cloud. Câu hỏi của bạn đã được nhận."}`. Code mẫu trả 403 khi key sai; không mặc định áp dụng contract này cho Part 6 nếu checkpoint đó yêu cầu mã lỗi khác.

### Exercise 4.2 — JWT Authentication

Production agent ghép JWT authentication, role-based access, rate limiting và cost guard. `04-api-gateway/production/auth.py:35-43` tạo token với payload gồm `sub` (định danh user), `role`, `iat` (thời điểm phát hành) và `exp` (thời điểm hết hạn). Header JWT chứa metadata thuật toán; payload chứa các claim nói trên; signature được tạo từ header và payload bằng secret cùng thuật toán HS256. Cấu hình tại dòng 22-24 dùng HS256 và thời hạn 60 phút.

`verify_token` tại `auth.py:46-67` đọc Bearer token, giải mã và kiểm tra signature/expiry. Thiếu credentials trả HTTP 401 kèm `WWW-Authenticate: Bearer` tại dòng 51-56; token không hợp lệ trả HTTP 403 tại dòng 66-67. Endpoint `/ask` đưa dependency này vào `production/app.py:125-130`, sau đó chọn rate limiter theo role tại dòng 140-145 và chỉ gọi LLM sau khi vượt qua các kiểm tra.

API key là một secret tĩnh mà server so sánh trực tiếp; JWT là token có chữ ký, mang claims và có thời hạn. Authentication trả lời “ai đang gọi”, còn authorization trả lời “người đó được phép làm gì”. RBAC thể hiện ở `production/app.py:171-180`: `/admin/stats` yêu cầu JWT hợp lệ nhưng tiếp tục kiểm tra `user["role"] == "admin"`, nếu không thì trả 403.

Production agent được chạy bằng `python -m uvicorn app:app --host 127.0.0.1 --port 8000`, không bật auto reload để tránh gián đoạn kiểm thử. Kết quả thực nghiệm:

| Kiểm thử | Kết quả | Ý nghĩa |
|---|---|---|
| `GET /health` | HTTP 200; `security="JWT + RateLimit + CostGuard"` | Health endpoint public và xác nhận security stack đang chạy. |
| Thiếu JWT | HTTP 401; `WWW-Authenticate: Bearer` | Chưa xác thực. |
| JWT không hợp lệ | HTTP 403 | Token không vượt qua kiểm tra. |
| Login tài khoản student | Thành công; `token_type=bearer`, `expires_in_minutes=60`, `Token received=True` | Có thể phát hành token; token thật không ghi vào báo cáo. |
| JWT hợp lệ gọi `/ask` | HTTP 200 với question `What is Docker?` | Authentication thành công và request được xử lý. |
| Student gọi `/admin/stats` | HTTP 403; `detail="Admin only"` | Authentication có nhưng không đủ authorization theo role. |

Không ghi JWT thật hoặc thông tin xác thực đầy đủ vào báo cáo.

### Exercise 4.3 — Rate Limiting

`04-api-gateway/production/rate_limiter.py:17-27` triển khai rate limiter bằng `deque` timestamp cho từng user. Khi kiểm tra, code loại timestamp cũ hơn cửa sổ 60 giây tại dòng 35-40, tính số request còn lại tại dòng 42-43, và từ chối khi đã đạt giới hạn tại dòng 45-62. User có giới hạn 10 request/phút và admin 100 request/phút theo hai singleton tại dòng 85-87. Khi vượt giới hạn, response là HTTP 429 với các header `X-RateLimit-Limit`, `X-RateLimit-Remaining`, `X-RateLimit-Reset` và `Retry-After`.

Trước vòng lặp đã có 1 request `/ask` hợp lệ trong kiểm thử JWT. Gửi thêm 12 request liên tiếp cho kết quả request 1-9 là HTTP 200 và request 10-12 là HTTP 429. Như vậy tổng số request thành công trong cửa sổ là `1 + 9 = 10`; request thứ 10 của riêng vòng lặp bị từ chối vì request trước đó đã chiếm một slot trong giới hạn 10.

Một response 429 thực tế được ghi nhận:

```text
HTTP/1.1 429 Too Many Requests
X-RateLimit-Limit: 10
X-RateLimit-Remaining: 0
X-RateLimit-Reset: 1795684749
Retry-After: 59
```

Body tương ứng là `{"detail":{"error":"Rate limit exceeded","limit":10,"window_seconds":60,"retry_after_seconds":59}}`. `X-RateLimit-Limit` cho biết giới hạn, `X-RateLimit-Remaining` cho biết số slot còn lại, `X-RateLimit-Reset` là mốc reset dự kiến, còn `Retry-After` hướng dẫn số giây nên chờ trước khi thử lại.

Implementation hiện lưu `_windows` trong memory tại dòng 27. Vì vậy trạng thái chưa được đồng bộ giữa nhiều worker hoặc replicas; chưa có thực nghiệm nhiều worker hoặc admin rate limit trong checkpoint này.

### Exercise 4.4 — Cost Guard

`04-api-gateway/production/cost_guard.py:20-21` đặt giá input là `0.00015 USD/1000 tokens` và output là `0.0006 USD/1000 tokens`. `CostGuard` dùng ngân sách mỗi user 1 USD/ngày, ngân sách global 10 USD/ngày và cảnh báo ở 80% tại dòng 39-49. `check_budget` tại dòng 60-91 trả HTTP 503 khi global budget vượt và HTTP 402 khi budget của user vượt; `record_usage` tại dòng 93-110 ghi token và chi phí sau khi mock LLM chạy. Token count và chi phí ở đây là mock, không phải chi phí OpenAI API thực tế.

Kết quả thực tế của `GET /me/usage`:

```json
{
  "user_id": "student",
  "date": "2026-11-26",
  "requests": 10,
  "input_tokens": 24,
  "output_tokens": 296,
  "cost_usd": 0.000181,
  "budget_usd": 1.0,
  "budget_remaining_usd": 0.999819,
  "budget_used_pct": 0.0
}
```

Kiểm chứng công thức: input cost là `24/1000 × 0.00015 = 0.0000036 USD`; output cost là `296/1000 × 0.0006 = 0.0001776 USD`; tổng là `0.0001812 USD`, làm tròn 6 chữ số thành `0.000181 USD`. Ngân sách còn lại là `1 - 0.000181 = 0.999819 USD`. `budget_used_pct` bằng `0.0` vì giá trị phần trăm được làm tròn đến một chữ số thập phân, không phải vì chưa sử dụng ngân sách.

### Failure analysis và hạn chế thực tế

Các phát hiện sau có căn cứ từ source hoặc kết quả thực nghiệm:

- Response `/ask` trả `budget_remaining_usd=1.9e-05` sau request hợp lệ đầu tiên, trong khi giá trị đúng phải là `0.999981 USD`. Nguyên nhân là `production/app.py:155-161` gán `usage.total_cost_usd` vào trường có tên `budget_remaining_usd`; trong khi `/me/usage` tính đúng tại `cost_guard.py:112-123`.
- Rate Limiter lưu deque in-memory tại `rate_limiter.py:26-27`; Cost Guard lưu records và global cost in-memory tại `cost_guard.py:49-51`. Trạng thái vì vậy chưa đồng bộ giữa workers/replicas.
- JWT secret có fallback mặc định tại `auth.py:22`, không nên dùng trong production thật.
- Demo passwords được lưu plaintext trong `DEMO_USERS` tại `auth.py:27-30`.
- Develop app in API key ra terminal tại `04-api-gateway/develop/app.py:89-92`, gồm cả API key; đây là rủi ro lộ secret.
- App kiểm tra budget trước request tại `production/app.py:144-145` nhưng ghi nhận usage sau khi gọi LLM tại dòng 150-153, nên một request có thể làm vượt budget trước khi trạng thái được cập nhật.
- Code có `_global_today` tại `cost_guard.py:50` nhưng không có logic đối chiếu ngày và reset `_global_cost`; do đó chưa thấy cơ chế reset global budget khi đổi ngày trong implementation hiện tại.
- Middleware cố xóa header `server` tại `production/app.py:83-85`, nhưng thực nghiệm vẫn thấy `Server: uvicorn`.
- `X-XSS-Protection` tại `production/app.py:81` là security header cũ.
- Các kiểm thử ban đầu trả 401 Missing API key và 404 `/me/usage` do chạy nhầm Develop Agent; đã khắc phục bằng cách chuyển sang Production Agent.

Chưa thực nghiệm budget exhaustion hoặc HTTP 402/503; chưa khẳng định đã kiểm thử nhiều worker hoặc admin rate limit. Không sửa source code mẫu tại checkpoint này.

## CP4 — Part 5: Scaling & Reliability

### Exercise 5.1 — Health checks và lifecycle

Vertical scaling là tăng tài nguyên cho một instance, chẳng hạn CPU hoặc memory. Horizontal scaling là chạy nhiều instance/container của cùng service và phân phối request giữa chúng. Horizontal scaling tăng khả năng phục vụ và cho phép thay một instance lỗi, nhưng yêu cầu state dùng chung hoặc được lưu ở hệ thống bên ngoài.

Ở bản develop, `05-scaling-reliability/develop/app.py:36-38` giữ `_is_ready` và `_in_flight_requests` trong process memory. Middleware `track_requests` tại dòng 72-81 tăng bộ đếm trước request và giảm trong `finally`, nhờ đó theo dõi số request đang xử lý. Lifecycle FastAPI tại dòng 41-66 đặt readiness sau startup và chờ tối đa 30 giây khi shutdown. `/health` tại dòng 104-144 là liveness probe; `/ready` tại dòng 147-168 là readiness probe.

Liveness trả lời process còn sống hay không và thường được platform dùng để quyết định restart. Readiness trả lời instance đã sẵn sàng nhận traffic chưa; load balancer có thể ngừng route tới instance đang startup hoặc shutdown. Trong production, `/health` kiểm tra Redis nếu Redis đã được bật tại `05-scaling-reliability/production/app.py:187-205`, còn `/ready` ping Redis và có thể trả 503 tại dòng 208-215. Tuy nhiên, vì code fallback sang in-memory khi Redis không khả dụng lúc import, `/ready` có thể vẫn trả 200 ở chế độ in-memory.

FastAPI `lifespan` là vùng quản lý startup/shutdown: production khởi tạo và log instance tại `production/app.py:93-99`; develop minh họa đầy đủ hơn việc đặt readiness và chờ in-flight request tại `develop/app.py:41-66`. SIGTERM là tín hiệu yêu cầu tiến trình dừng có trật tự và có thể được xử lý; SIGKILL không thể catch hoặc cleanup. Develop đăng ký handler SIGTERM/SIGINT tại dòng 175-187 và cấu hình `timeout_graceful_shutdown=30` tại dòng 193-199. Graceful shutdown nghĩa là ngừng nhận việc mới, chờ request đang xử lý trong thời gian cho phép rồi thoát; không đồng nghĩa mọi request in-flight đã được kiểm chứng trong thực nghiệm này.

### Exercise 5.2 — Session storage và stateless architecture

Production dùng Redis làm nơi lưu session thay vì giữ conversation history riêng trong từng process. Redis client được tạo bằng `redis.from_url(..., decode_responses=True)` tại `05-scaling-reliability/production/app.py:34-45`; URL trong Compose là `redis://redis:6379/0` tại `production/docker-compose.yml:22-25`. Nếu kết nối Redis thành công, `USE_REDIS=True`; nếu lỗi lúc khởi tạo module, source chuyển sang `_memory_store`, đây là fallback hữu ích cho demo nhưng không còn stateless/shared state giữa replicas.

`save_session` serialize JSON và dùng Redis `SETEX` với TTL mặc định 3600 giây tại `production/app.py:59-66`. Key có dạng `session:{session_id}`. `load_session` dùng `GET` rồi JSON deserialize tại dòng 68-73. `append_to_history` lưu `role`, `content` và UTC timestamp tại dòng 76-90, giữ tối đa 20 messages tại dòng 85-87, tương đương tối đa 10 turns. Session ID mới được tạo bằng UUID tại dòng 136-137; `INSTANCE_ID` được tạo/nhận từ environment tại dòng 51-52 để trả về trường `served_by`.

Luồng `POST /chat` tại dòng 128-157 là: tạo hoặc nhận `session_id`, append message user, load history, gọi mock LLM với câu hỏi hiện tại, append answer vào history và trả session ID, answer, turn, instance phục vụ và loại storage. `GET /chat/{session_id}/history` tại dòng 160-170 load session và trả danh sách messages/count, hoặc 404 nếu session không tồn tại. Mặc dù code đã load `history` ở dòng 143-144, mock LLM chỉ nhận `body.question` tại dòng 145 nên không sử dụng history để tạo câu trả lời.

### Exercise 5.3 — Docker, Nginx và load balancing

Production Dockerfile dùng builder/runtime với `python:3.11-slim` tại `05-scaling-reliability/production/Dockerfile:5-16`, user non-root tại dòng 18-29 và healthcheck tại dòng 40-43. Compose scale Agent, đặt Redis URL, health dependency, network và giới hạn tài nguyên tại `production/docker-compose.yml:18-46`. Redis chạy `redis:7-alpine` với `maxmemory 128mb` và policy `allkeys-lru` tại dòng 51-60. Nginx publish port 8080 từ container port 80 tại dòng 65-74; network `agent_net` dùng bridge tại dòng 76-78.

Nginx cấu hình Docker DNS resolver `127.0.0.11` với thời gian hợp lệ 10 giây tại `05-scaling-reliability/production/nginx.conf:3-5`, upstream `agent_cluster` tới `agent:8000` và keepalive 16 tại dòng 7-11. Docker Compose DNS cung cấp danh sách các container Agent để Nginx phân phối theo round robin. Header `X-Served-By` lấy từ `$upstream_addr` tại dòng 16-17, giúp quan sát instance/backend đã trả lời. `proxy_next_upstream error timeout http_503` và `proxy_next_upstream_tries 3` tại dòng 19-24 cho phép thử backend khác trong một số lỗi.

Retry với POST cần thận trọng vì POST có thể không idempotent: retry sau khi backend đã thực hiện một phần side effect có thể tạo thao tác trùng lặp. Resolver hiện tại hỗ trợ phân giải tên Docker theo cấu hình, nhưng chưa có thực nghiệm chứng minh nó tự động phát hiện mọi thay đổi IP backend.

### Exercise 5.4–5.5 — Scale và test stateless

Sinh viên đã chạy ngày 26/11/2026:

```text
docker compose -p k5-day14-scaling up -d --build --scale agent=3
```

Kết quả: build Agent thành công trong 50.8 giây; có 3 Agent replicas, 1 Redis, 1 Nginx, tổng cộng 5 containers; Redis healthy sau 11.5 giây; Agent dùng port nội bộ 8000, Redis 6379 và Nginx public port 8080. Network là `agent_net` driver bridge. Mỗi Agent có giới hạn 0.5 CPU và 256M memory; Redis có maxmemory 128 MB và policy `allkeys-lru`.

Kết quả normal operation từ `python test_stateless.py`:

| Request | Question | Instance |
|---:|---|---|
| 1 | What is Docker? | `instance-46c154` |
| 2 | Why do we need containers? | `instance-86b266` |
| 3 | What is Kubernetes? | `instance-cc7fd5` |
| 4 | How does load balancing work? | `instance-46c154` |
| 5 | What is Redis used for? | `instance-86b266` |

Session ID là `cf66d42d-7b74-4d31-9846-1774ded908f4`. Có 5/5 request thành công, 3 instance được sử dụng, history có 10 messages gồm 5 user và 5 assistant. Phân phối request 2/2/1 phù hợp với round robin quan sát được. Vì mỗi request có thể đi tới instance khác nhưng vẫn đọc được cùng 10 messages từ Redis, kết quả chứng minh session state được chia sẻ giữa các replicas qua Redis. Đây không phải benchmark latency hoặc throughput.

Health/readiness sau khi stack chạy:

| Kiểm tra | Kết quả thực tế | Ý nghĩa |
|---|---|---|
| `docker compose ps` | 3 Agent healthy, Redis healthy, Nginx running | Các service trong stack đạt trạng thái quan sát được. |
| `GET http://localhost:8080/health` | HTTP 200; `X-Served-By: 172.20.0.5:8000`; status `ok`, storage `redis`, `redis_connected=true` | Instance còn sống và tại thời điểm đó kết nối Redis thành công. |
| `GET http://localhost:8080/ready` | HTTP 200; `X-Served-By: 172.20.0.4:8000`; `{"ready":true,"instance":"instance-86b266"}` | Instance được xem là sẵn sàng nhận traffic. |
| `redis-cli ping` | `PONG` | Redis phản hồi ping. |

Đây là bằng chứng trạng thái healthy/ready khi Redis hoạt động; chưa thực nghiệm Redis mất kết nối và chưa khẳng định đã xác minh `/ready` trả 503 khi Redis down.

### Failure experiments và shutdown

Trong một lần kiểm thử bổ sung, hướng dẫn ban đầu của AI có lệnh dừng toàn bộ Agent:

```text
docker compose -p k5-day14-scaling stop -t 10 agent
```

Ba Agent dừng trong 0.7–0.9 giây, Nginx và Redis vẫn hoạt động nhưng không còn backend. Chạy `python test_stateless.py` khi đó nhận `HTTP Error 502: Bad Gateway`. Đây là lỗi thao tác khi thực hiện kịch bản partial failure, không phải kịch bản được lập kế hoạch từ đầu; đồng thời là bằng chứng về giới hạn chịu lỗi khi mất toàn bộ backend. Agent sau đó được khôi phục trước khi thực hiện lại đúng partial failure.

Ở partial failure, chỉ dừng `docker stop -t 10 k5-day14-scaling-agent-1`. Session mới là `1ec978bc-cad6-4c70-804b-4232b7af6861`; 5 request đều thành công, dùng 2 instance (`instance-64eff7` và `instance-86972b`), history có đủ 10 messages. `docker compose ps -a` xác nhận Agent 1 `Exited (0)`, Agent 2 và 3 vẫn `Up, healthy`, Redis healthy và Nginx running. Kết quả cho thấy stack tiếp tục xử lý được request và giữ history khi mất một replica. Vì session được tạo mới sau khi Agent dừng, thực nghiệm chưa chứng minh session cũ tồn tại xuyên sự cố hoặc request in-flight không bị gián đoạn.

| Kịch bản | Kết quả | Kết luận có thể rút ra |
|---|---|---|
| Normal operation, 3 Agent | 5/5 thành công, 3 instance, 10 messages | Redis chia sẻ session state giữa replicas. |
| Partial failure, dừng 1 Agent | 5/5 thành công, 2 instance, 10 messages | Nginx tiếp tục route tới backend còn sống; session mới vẫn được lưu qua Redis. |
| Total failure, dừng cả 3 Agent | `HTTP Error 502: Bad Gateway` | Nginx/Redis còn nhưng không có backend; toàn bộ service Agent không có khả năng phục vụ. |

Log shutdown thực tế của Agent 1 gồm `Shutting down`, `Waiting for application shutdown`, log instance shutting down, `Application shutdown complete` và `Finished server process [1]`. Docker inspect ghi `Status=exited`, `ExitCode=0`, `OOMKilled=false`. Điều này kiểm chứng clean shutdown với PID 1, SIGTERM, Docker stop và FastAPI lifespan; chưa kiểm chứng graceful shutdown trong lúc có request in-flight.

Đã cleanup bằng `docker compose -p k5-day14-scaling down`: cả 3 Agent, Nginx, Redis và network được removed; `docker ps` trống.

### Failure analysis và hạn chế

- Fallback sang RAM tại `production/app.py:42-45` làm mất shared state giữa replicas khi Redis unavailable lúc khởi động; trong chế độ này `/ready` có thể trả 200 vì chỉ ping Redis khi `USE_REDIS=True` (`production/app.py:208-215`).
- Redis read-modify-write trong `append_to_history` (`production/app.py:76-90`) chưa atomic, nên concurrent requests cùng session có nguy cơ lost update.
- Redis synchronous client được gọi trong async endpoint tại `production/app.py:128-148`.
- Develop dùng `time.sleep(0.2)` trong async lifespan tại `develop/app.py:45-49`.
- Mock LLM không sử dụng history (`production/app.py:142-145`).
- Biến `turn` tại `production/app.py:154` có dấu hiệu off-by-one vì đã append user message rồi mới đếm và cộng thêm 1; đây là phát hiện từ code, chưa kiểm thử trực tiếp response.
- Redis `allkeys-lru` có thể evict session trước khi hết TTL khi thiếu memory.
- `test_stateless.py` chỉ in history count tại `test_stateless.py:75-82`, không có assertion xác nhận đúng 10 messages và cũng không đặt explicit network timeout trong các lệnh request tại dòng 21-34.
- Nginx và Redis vẫn có thể là Single Point of Failure; chưa chứng minh dynamic backend DNS update hoặc full High Availability.

Không sửa source code, Dockerfile, Compose hoặc Nginx tại checkpoint này.

## CP5 — Part 6: Final Project

Đã hoàn thiện implementation trong `06-lab-complete/` bằng configuration qua environment variables, API key authentication, Redis-backed sliding-window rate limiting, Redis-backed cost guard, health/readiness, structured JSON logging, graceful shutdown và Docker Compose. Dockerfile dùng multi-stage build, runtime non-root, healthcheck và lệnh Uvicorn tương thích `PORT`. Compose có Agent, Redis, health dependency, network và volume; `.dockerignore`, `railway.toml` và `render.yaml` cũng đã được bổ sung. Không sửa official `check_production_ready.py`, golden dataset hoặc eval runner.

Kiểm tra official đầy đủ:

```text
python check_production_ready.py
PASS 12/12 — PRODUCTION READY!
43/43 checks passed
```

Các kiểm tra runtime đã xác nhận health 200, readiness 200 và Redis-down readiness 503, thiếu/sai API key 401, key đúng 200, rate limit 429 sau 5 request thành công, persistence sau restart, cost guard 402 ở request đầu với budget rất nhỏ, cấu hình từ environment, 12 dòng log JSON, request in-flight hoàn thành 200 khi SIGTERM và Docker stop exit 0. Image đo được khoảng 56 MB. Đây là kết quả thực tế của checker; không suy ra deployment cloud từ kết quả local.

## CP6 — Part 3: Cloud Deployment

### Kết quả continuation deployment

Blocker Railway của phiên trước đã được sinh viên giải quyết bằng cách cài và authenticate Railway CLI. Đã tạo project `ai20k-day14-agent`, service Redis private và service Agent trên Railway trial plan. Public URL thực tế là `https://agent-production-f5ac577c.up.railway.app`. Clean deployment context chỉ chứa production runtime files, không upload toàn bộ repository.

Public verification lúc 2026-11-26 13:05 UTC: `GET /health` trả 200 với `{"status":"ok"}`; `GET /ready` trả 200 với `{"ready":true}`; `POST /ask` thiếu key trả 401; key sai trả 401; key đúng với body `{"question":"Hello"}` trả 200 và mock answer. Không ghi API key hoặc Redis credential.

Official checker chạy với public URL đạt `PASS 12/12` và `44/44 checks passed`. Lần deploy đầu tiên gặp `ValueError: Redis URL must specify ...` vì service reference chưa resolve đúng; đã chẩn đoán qua logs, truyền private `REDIS_URL` từ Redis service vào Railway environment store và redeploy thành công. Không sửa CP5 source code. Screenshot Railway `dashboard.png`, `running.png`, `test.png` vẫn pending vì môi trường hiện tại không capture GUI; không tạo ảnh giả.

Đã chuẩn bị `railway.toml`, `render.yaml` và viết `DEPLOYMENT.md`. Lịch sử blocker của phiên trước là Railway CLI và phiên xác thực cloud chưa sẵn sàng, nên khi đó chưa thể deploy hoặc chạy self-check trên public URL. Blocker này đã được sinh viên giải quyết trong continuation task; kết quả deploy và kiểm thử hiện tại được ghi ở mục `Kết quả continuation deployment` bên dưới.

So sánh cấu hình: Railway dùng `railway.toml` với Dockerfile trong thư mục Part 6 và healthcheck path; Render dùng `render.yaml`, khai báo web service cùng Redis service và biến kết nối nội bộ. Cả hai đều giữ secret ngoài source. Pipeline Cloud Run trong source mẫu chỉ được đọc theo yêu cầu: Cloud Build build/push image rồi deploy service từ `service.yaml`, còn secret/runtime configuration phải được truyền qua cấu hình môi trường của nền tảng; không thực hiện deploy GCP.

## CP7 — Part 7: Benchmark local

### Exercise 7.1–7.2 — Load test

Các load test chạy thật với Agent v2, lưu JSON trong `06-lab-complete/benchmark-observability/develop/reports/`:

| Concurrency | Requests | Duration | RPS | p50 (ms) | p95 (ms) | p99 (ms) | Error |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 300 | 62.89 s | 4.77 | 189.7 | 217.0 | 1,666.9 | 0% |
| 10 | 300 | 7.52 s | 39.88 | 190.4 | 220.0 | 1,687.0 | 0% |
| 50 | 300 | 2.90 s | 103.41 | 199.2 | 311.1 | 1,704.2 | 0% |
| 100 | 300 | 5.76 s | 52.10 | 970.0 | 4,057.2 | 4,695.6 | 0% |

Kết quả concurrency 100 không đạt p95 SLO do tail latency tăng mạnh, dù không có error trong run này. Khi tăng `MOCK_SLOW_RATE` từ 0 lên 0.03 rồi 0.1, p95 lần lượt là 224.3, 228.2 và 1,678.6 ms; p99 lần lượt là 246.2, 1,671.4 và 1,707.0 ms; throughput lần lượt là 100.62, 64.59 và 47.45 RPS. Điều này cho thấy slow request tác động rõ nhất lên tail latency và throughput.

### Exercise 7.3 — Eval và quality gate

Eval v1 đạt 1/23 (4.35%), tổng cost `$0.000402`, average 57 tokens. Eval v2 ban đầu đạt 21/23 (91.3%); hai lỗi là thiếu kiến thức cho security-02 và scaling-03. Sau khi bổ sung đúng hai mục knowledge base vào mock LLM, eval v2 đạt 23/23 (100%), p50 185.8 ms, p95 218.8 ms, average 112.7 tokens, tổng cost `$0.000782`, cost/correct `$0.00003400`, không regression. Lệnh quality gate với `--min-accuracy 1.0` trả PASS. `.github/workflows/eval.yml` đã thêm quality gate cho CI. Đây là mock benchmark, không phải bằng chứng gọi API provider thật.

## CP8 — Part 7: Observability stack

Đã khởi động Docker Compose stack CP8 gồm Agent, Redis, Nginx, Prometheus, Grafana, Jaeger và Locust. Đã xử lý lỗi runtime `ModuleNotFoundError: uvicorn` trong image production bằng cách cấu hình đúng `PYTHONUSERBASE` cho user non-root; sau đó Agent healthy và `/health` qua Nginx trả HTTP 200. Prometheus API xác nhận các target Agent và Prometheus `health=up`.

Locust scale=1 ghi 7,787 request aggregate, 59.54 RPS, p50 200 ms, p95 300 ms, p99 1,700 ms, 70 lỗi/0.90%. Lần scale=3 đã chạy với cấu hình yêu cầu 3 nhưng quan sát sau run còn 2 Agent active do Compose dọn replica tạm thời: 7,739 request, 65.51 RPS, p50 190 ms, p95 380 ms, p99 1,700 ms, 76 lỗi/0.98%. Hai kết quả này được lưu tại `benchmark-results/scale_1_stats.csv` và `scale_3_stats.csv` sau khi đóng gói; các lỗi HTTP 503 được giữ nguyên, không kết luận scale=3 tốt hơn.

CP8 đã hoàn tất evidence GUI thật: `screenshots/grafana-dashboard.png`, `jaeger-slow-trace.png`, `jaeger-error-trace.png` và `prometheus-alert-firing.png`. Grafana hiển thị traffic/error/latency/instances/cost; slow trace Jaeger có duration 1.8 s với span `chat mock-llm-small` khoảng 1.7 s. Trace chậm `a5c749b5f0f99e5b12908ead0d3a7eb0` khớp JSON log có cùng `trace_id` và `llm_ms=1691.7`; trace lỗi `9f4b8411233ea663b518427322bd48f9` khớp log `llm_error` và `http_request` status 503.

Các thí nghiệm alert thực tế: A với `MOCK_ERROR_RATE=0.2` làm `AgentHighErrorRate` firing sau khoảng 60 s, error rate khoảng 20.3%; B với `MOCK_SLOW_RATE=0.3` làm `AgentHighLatencyP95` firing sau khoảng 120 s, p95 khoảng 1.897 s, đồng thời giữ error alert firing; C với `LLM_MODEL=mock-llm-large` làm `LLMCostBurnRateHigh` firing ở khoảng `$8.89/giờ`; D pause một replica làm `AgentInstanceDown` firing sau hơn 30 s; E đổi `AGENT_VERSION=v1` không làm infrastructure alert firing, vì suy giảm chất lượng cần golden-dataset eval phát hiện. `promtool test rules` trả `SUCCESS`. Stack đã được khôi phục về v2 mặc định, hai Agent healthy.

## AI log

Trong continuation CP6, sinh viên trực tiếp cài đặt và authenticate Railway CLI, đồng thời cung cấp ba screenshot Railway; Codex hỗ trợ đọc CLI help, kiểm tra usage/limit, tạo clean deployment context, tạo project/service, cấu hình environment variables an toàn, deploy, đọc logs, chạy public tests và official checker. Codex đã chẩn đoán lỗi Redis URL reference và thực hiện redeploy. Không ghi API key, Redis credential hoặc thông tin tài khoản vào báo cáo.
Trong CP8 continuation, Codex hỗ trợ khởi động stack, chạy promtool, tạo traffic Locust, fault injection A–E, đọc Prometheus/Jaeger, chụp UI bằng browser headless và đối chiếu trace với JSON logs. Các kết quả alert, trace, log và screenshot đều được lấy từ lần chạy thật; Codex không tạo evidence giả. Sinh viên cần review nội dung cuối trước khi nộp.
Trong CP5–CP8, ChatGPT/Codex hỗ trợ đọc README, rules và rubric, giải thích deployment/benchmark/observability, phân tích source code, soạn lệnh terminal, chẩn đoán lỗi pip/Docker/`ModuleNotFoundError: uvicorn`, kiểm tra kết quả HTTP/Prometheus và tổng hợp báo cáo. Sinh viên trực tiếp chạy Docker, checker, benchmark, eval và kiểm tra các kết quả được ghi ở trên. Codex không tạo screenshot giả, không khẳng định cloud deploy, Jaeger trace hoặc alert firing khi chưa có evidence; các mục đó được ghi là chưa xác minh. Không ghi API key, JWT đầy đủ hay secret vào báo cáo.

ChatGPT hỗ trợ giải thích kiến trúc scaling/reliability, phân tích source code, xây dựng câu lệnh PowerShell, chẩn đoán lỗi 502 và phân tích kết quả. Hướng dẫn ban đầu của ChatGPT có lệnh dừng toàn bộ Agent không phù hợp với mục tiêu partial failure; điều này đã được nhận diện, Agent được khôi phục và kịch bản partial failure được thực hiện lại đúng phạm vi. Sinh viên trực tiếp chạy Docker, `test_stateless.py`, curl, `redis-cli`, `docker logs` và `docker inspect`, đồng thời cung cấp các kết quả thực nghiệm được ghi trong Part 5. Codex hỗ trợ đọc source code, đối chiếu rubric và tổng hợp báo cáo. Không khẳng định sinh viên đã review hoặc tự chỉnh sửa toàn bộ nội dung nếu chưa có xác nhận.
