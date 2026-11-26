# Benchmark & Observability Report — CP7–CP8

## 1. Phạm vi và môi trường

Benchmark được chạy trên Agent v2 tại `http://localhost:8002` bằng venv Python 3.12 trong WSL2. Eval dùng golden dataset 23 câu hỏi. Observability stack chạy bằng Docker Compose gồm Agent, Redis, Nginx, Prometheus, Grafana, Jaeger và Locust. Các file CSV gốc nằm trong `benchmark-results/`; JSON eval/load nằm trong `reports/`.

## 2. Load test và SLO

Các lần chạy Locust dùng 100 users, spawn rate 10 users/s, thời lượng 2 phút, qua Nginx. SLO tham chiếu: error rate bằng 0 và p95 dưới 500 ms.

| Kịch bản | Requests | RPS | p50 (ms) | p95 (ms) | p99 (ms) | Error rate |
|---|---:|---:|---:|---:|---:|---:|
| Scale 1, aggregate | 7,787 | 59.54 | 200 | 300 | 1,700 | 0.90% (70) |
| Scale 3, aggregate thực tế 2 agent active | 7,739 | 65.51 | 190 | 380 | 1,700 | 0.98% (76) |

Hai run không đạt SLO error rate bằng 0 và cũng không nên được diễn giải là chứng minh scale=3 tốt hơn về latency; run scale=3 quan sát được hai agent active sau khi Compose dọn replica tạm thời và có tail latency tương tự. Các lỗi load test là HTTP 503 từ `/ask`, được giữ nguyên trong CSV và báo cáo.

So sánh `MOCK_SLOW_RATE` ở các run riêng của CP7:

| Slow rate | RPS | p50 (ms) | p95 (ms) | p99 (ms) | Error rate |
|---:|---:|---:|---:|---:|---:|
| 0 | 100.62 | 191.4 | 224.3 | 246.2 | 0% |
| 0.03 | 64.59 | 190.0 | 228.2 | 1,671.4 | 0% |
| 0.1 | 47.45 | 195.6 | 1,678.6 | 1,707.0 | 0% |

Kết quả cho thấy slow rate chủ yếu làm tăng tail latency và giảm throughput; p50 vẫn gần như ổn định hơn p95/p99.

## 3. Eval và quality gate

| Version | Passed / Total | Accuracy | p50 (ms) | p95 (ms) | Cost |
|---|---:|---:|---:|---:|---:|
| v1 | 1/23 | 4.35% | 159.9 | 202.1 | $0.000402 |
| v2 trước sửa KB | 21/23 | 91.3% | — | — | — |
| v2 sau sửa KB | 23/23 | 100% | 185.8 | 218.8 | $0.000782 |

Quality gate được chạy với `--min-accuracy 1.0` và baseline `eval_v2.json`: 23/23, không regression, gate PASS. Hai thiếu sót của v2 ban đầu là câu security-02 và scaling-03; đã bổ sung kiến thức mock tương ứng và chạy lại eval. Đây là mock LLM; kết quả không chứng minh đã gọi OpenAI API thật.

## 4. Observability evidence

Stack CP8 khởi động được; `/health` qua Nginx trả HTTP 200 với `status=ok`, `version=1.0.0`, `agent_version=v2`, và instance id. Prometheus API ghi nhận các target Agent và Prometheus ở trạng thái `health=up`, với endpoint scrape `/metrics`. Jaeger và Grafana đã chạy trong stack; Locust đã tạo tải và lưu CSV.

Evidence CP8 đã được chụp từ các UI thật bằng traffic và fault injection thật: `screenshots/grafana-dashboard.png`, `screenshots/jaeger-slow-trace.png`, `screenshots/jaeger-error-trace.png` và `screenshots/prometheus-alert-firing.png`. Grafana hiển thị traffic/error/latency/instances/cost; Jaeger slow trace có duration 1.8 s và span `chat mock-llm-small` khoảng 1.7 s; Jaeger error trace hiển thị HTTP 503 và error spans. Trace chậm `a5c749b5f0f99e5b12908ead0d3a7eb0` khớp dòng JSON log `llm_call`/`http_request` có cùng `trace_id`; trace lỗi `9f4b8411233ea663b518427322bd48f9` khớp dòng `llm_error`/`http_request` có status 503.

Ảnh CP6 `dashboard.png`, `running.png`, `test.png` cũng đã được sinh viên cung cấp và kiểm tra là PNG hợp lệ.

## 5. Hạn chế và diễn giải

Benchmark CP8 bị ảnh hưởng bởi HTTP 503 và khác biệt số agent active thực tế; không dùng nó để suy ra cải thiện scale tuyến tính. Các thí nghiệm C–E có nhiễu 502 trong giai đoạn Compose recreate; các lỗi này được giữ nguyên trong CSV và không dùng làm kết luận latency. Cloud deployment CP6 đã có public URL; các artifact JSON/CSV/screenshot là kết quả chạy thật.

## 6. CP8 alert experiments

| Experiment | Fault injection | Alert/evidence | Thời gian tới firing hoặc kết quả |
|---|---|---|---|
| A | `MOCK_ERROR_RATE=0.2` | `AgentHighErrorRate`, error rate khoảng 20.3% | Firing lúc 15:58:52Z, khoảng 60 s; screenshot Prometheus được chụp |
| B | `MOCK_SLOW_RATE=0.3` cùng error rate 0.2 | `AgentHighLatencyP95` cùng `AgentHighErrorRate` | Latency firing lúc 16:00:57Z, khoảng 120 s; p95 khoảng 1.897 s; ảnh thấy cả hai firing |
| C | `LLM_MODEL=mock-llm-large` | `LLMCostBurnRateHigh` | Firing sau khoảng 120 s; cost burn khoảng $8.89/giờ, ngưỡng $2/giờ |
| D | `docker pause` một Agent replica | `AgentInstanceDown` | Firing lúc 16:10:12Z sau hơn 30 s; sau đó `docker unpause` |
| E | `AGENT_VERSION=v1` | Không có infrastructure alert mới | Đúng kỳ vọng; lỗi chất lượng cần golden-dataset eval phát hiện, không dựa vào metric hạ tầng |

Prometheus alert rules unit test cũng đã chạy thành công với `promtool`: `SUCCESS`. Stack cuối cùng đã được khôi phục về Agent v2 mặc định và cả hai Agent healthy.
