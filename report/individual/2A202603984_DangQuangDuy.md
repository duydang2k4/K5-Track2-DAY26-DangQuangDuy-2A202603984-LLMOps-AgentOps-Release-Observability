# Day26 · Release gate cho LogiX-VN

## 1. Thông tin

- Họ tên: Đặng Quang Duy
- MSSV (trùng `student.yaml`): 2A202603984
- Email: dqduy4444@gmail.com
- Link repository: https://github.com/duydang2k4/K5-Track2-DAY26-DangQuangDuy-2A202603984-LLMOps-AgentOps-Release-Observability.git
- Dataset version (in ra khi chạy `eval`): ds-14494468b0 (bộ ticket chính, 20 ticket)
- Hệ điều hành / Python: Windows / Python 3.11.9

**Kết luận.** Trên 20 ticket của `ds-14494468b0`, v2 tăng từ 44 lên 54 trường đúng trên 60 trường được chấm. Sáu cải thiện đến từ priority, bốn từ escalate. JSON hợp lệ vẫn ở sát ngưỡng 19/20. Cần theo dõi riêng lỗi định dạng và lỗi chuyển cấp ngay cả khi điểm trung bình đạt 90%.

MSSV cố định cách chọn mẫu và lỗi mô phỏng. Mock dùng seed theo ticket và loại quyết định nên có thể đối chiếu từng output khi chạy lại. ID lần chạy, thời gian và ID trace là thông tin của từng lần đo.

## 2. CP1 · Theo dõi agent

[Đầu ra ADK](../../submission/evidence/adk.log) · [Span, token và score lấy từ API Langfuse](../../submission/evidence/adk-spans.log). [Trích xuất trace_context](../../submission/evidence/trace-context.log) xác nhận tên trace, tag và phiên bản trên máy chủ. Ảnh trong repo dùng cho người chấm không có quyền vào project.

| Ví dụ | Trace ID | Quan sát |
|---|---|---|
| [1 · Tool](../../submission/evidence/hello.jpg) | `b41a377f4e777140b4b20ad0cd12915c` | Hai lần gọi LLM, ở giữa có tool say_hello. Đầu ra là “Hello Langfuse 👋”. |
| [2 · hello-agent-request](../../submission/evidence/metadata.jpg) | `984d65c585275f8f8284c016d5f7cad8` | Tag google-adk và cookbook. Cả 5 span đều có example = named-trace. |
| [3 · research-pipeline](../../submission/evidence/pipeline.jpg) | `ca35750d3fe0c3aa97e6520c53796b7b` | researcher dùng 378 token, ghi hai ý vào research_facts. writer dùng 993 token, gộp chức năng quan sát và theo dõi chi phí, độ trễ, chất lượng thành một câu. |
| [4 · adk-request](../../submission/evidence/feedback.jpg) | `3ae47ca8d0b5c731d2b1f66631f28046` | Score user-feedback, NUMERIC, 1, “The answer was helpful.” ID tạo trước được dùng cho cả span cha và score. |

**Vì sao dùng run_async?** `propagate_attributes` đặt thuộc tính vào context OpenTelemetry hiện hành. Duyệt luồng sự kiện bằng `async for` ngay bên trong khối này giữ quá trình tạo span trong cùng ngữ cảnh. Với `run()`, ADK chạy vòng lặp bất đồng bộ ở luồng khác. Nếu thiếu bước sao chép context, span có thể mất tag và metadata. Bản ADK 2.16.1 trên máy đã dùng `contextvars.copy_context().run` trong runners.py, nên không thể kết luận mọi bản đồng bộ đều mất context. Ví dụ 1 cũng không đặt thuộc tính như ví dụ 2. Bằng chứng trực tiếp ở đây là metadata của ví dụ 2 đi tới cả tool và hai generation.

## 3. CP2 · Baseline

[v1](../../submission/reports/eval-v1-417e8368.json) có digest `sha256:417e8368e80dc27a`, version `v1-417e8368`. Digest lấy 16 ký tự hex đầu của SHA-256 trên JSON UTF-8 chuẩn hóa, sắp xếp key lồng nhau và giữ thứ tự danh sách. Chỉ model, params, prompt và tools có mặt mới tham gia vì chúng chi phối hành vi. Đổi tên hay commit_message không làm thay đổi dự đoán. Nếu sửa nội dung đã ghim, CLI tính lại digest và dừng khi khác registry. Điều này giữ cho việc chuyển nhãn về version cũ khôi phục đúng cấu hình.

**Priority yếu nhất**, sai 8/20, so với escalate sai 7 và category sai 1. Đối chiếu với [nhãn chuẩn](../../data/tickets.jsonl) và [report v2](../../submission/reports/eval-v2-00040ef1.json) cho thấy hai kiểu lỗi.

| Ticket | v1 | v2 | Nhận xét |
|---|---|---|---|
| T002 | [P3](../../submission/evidence/v1-T002.jpg) · `87e3127bbc44d931dbd3115c75487807` | [P2](../../submission/evidence/v2-T002.jpg) · `7780b3226a3df408760fd483bab5a6a9` | Ghi sai số nhà, hàng bị giữ. Cần xử lý đơn nên P2. Hai bản đều gọi lookup_order. |
| T012 | [P3](../../submission/evidence/v1-T012.jpg) · `577a7f47df59db8afb07682e0e5ef3d7` | P1 · `bf5117b36b775d07ec3dbee8a43ace69` | Màn hình hỏng, khách đề cập báo chí. V2 sửa đúng P1 nhưng vẫn trả escalate=false dù gold là true. |

## 4. CP3 · Gate

- [Lệnh và log mẫu nhỏ](../../submission/evidence/gate-small.log). Chạy `eval --bundle release/bundles/v1.yaml --limit 10` với đường dẫn riêng để giữ baseline. Cùng score 73,33% nhưng 10 < 15 nên INCONCLUSIVE, mã thoát 2. Chấm đủ 10/10 chưa bảo đảm đủ mẫu. Cần bổ sung dữ liệu trước khi kết luận.
- [Lệnh và log thử nhiệt độ](../../submission/evidence/gate-temp.log). [Bản thử](../../scratch/v1-temp.yaml) chỉ tăng temperature từ 0,2 lên 1,2. Chấm đủ 20/20, FAIL, mã thoát 1. JSON hợp lệ 85% < 95%, score 48,33% giảm 25 điểm phần trăm, vượt mức cho phép 2 điểm. Tool error bằng 0, p95 bằng 0,9968 lần và cost bằng 1 lần baseline đều đạt.
- Cả hai trạng thái đều phải chặn tự động phát hành. FAIL có đủ dữ liệu chỉ ra vi phạm. INCONCLUSIVE cần đo thêm. So với baseline giúp phát hiện cả khi một chỉ số vẫn vượt sàn giả định, chẳng hạn từ 90% xuống 86% vẫn vượt sàn 85% nhưng mất 4 điểm, gấp đôi mức cho phép.

## 5. CP4 · Phát hành v2

[Prompt v2](../../release/bundles/v2.yaml) ưu tiên P1 khi có VIP, nguy cơ truyền thông hoặc thiệt hại lớn, P2 cho sự cố đơn và P3 cho hỏi đáp. Quy tắc chuyển cấp đi cùng P1. Ví dụ sai địa chỉ làm rõ ranh giới P2/P3. Giữ nguyên logix-mini, tool và tham số. Đây là hiệu quả tổng hợp của cả prompt, chưa tách được đóng góp của từng câu.

| Metric | v1 | v2 | Chênh lệch |
|---|---:|---:|---:|
| Score | 73,33% | 90% | +16,67 điểm % |
| Category | 95% | 95% | 0 |
| Priority | 60% | 90% | +30 điểm % |
| Escalate | 65% | 85% | +20 điểm % |
| JSON hợp lệ | 95% | 95% | 0 |
| Tool error | 0% | 0% | 0 |
| p95 | 1.047,2 ms | 1.060,4 ms | +13,2 ms |
| USD mỗi ticket | 0,000064 | 0,000069 | +0,000005 |

[Gate](../../submission/evidence/ci-v2.log) đo p95 tăng 1,26% so với trần tăng 30%, cost tăng 7,81% so với trần tăng 100%. Chi phí tăng tương đương khoảng 5 USD trên một triệu ticket theo số liệu làm tròn của mock.

- [rel-a76b9241a0](../../submission/reports/rel-a76b9241a0-gate.json) lúc 22:15:44 GMT+7 ngày 12/12/2026. Với `--judge-timeout 0.3`, cả hai chỉ chấm 14/20, coverage 70% < 90%. Dù candidate đạt 95,2% trên phần đã chấm, production vẫn ở v1.
- [rel-db44bdc59a](../../submission/reports/rel-db44bdc59a-gate.json) lúc 22:15:53. Chấm lại đủ 20/20, đạt cả năm check. Nhãn chuyển sang v2 `sha256:00040ef16f8972f6`. [Registry](../../release/registry.json) chỉ đăng ký một v2 cho cả hai lần.
- [PR #1](https://github.com/duydang2k4/K5-Track2-DAY26-DangQuangDuy-2A202603984-LLMOps-AgentOps-Release-Observability/pull/1)
  · [Ảnh check xanh](../../submission/evidence/pr-v2.png) · [Workflow của commit 8ff3093](https://github.com/duydang2k4/K5-Track2-DAY26-DangQuangDuy-2A202603984-LLMOps-AgentOps-Release-Observability/actions/runs/48991833176). CI dùng registry v1 trên nhánh PR. Vì fork ban đầu chưa bật Actions, release mô phỏng ở máy chạy sau khi CI cục bộ đạt. Check GitHub xanh được ghi nhận sau khi bật workflow và đẩy commit ảnh. Bằng chứng sau khi chuyển nhãn được lưu riêng để giữ nguyên phép so sánh.

## 6. CP5 · Sự cố hotfix INC-26012

**Tác động trong mô phỏng.** Hotfix làm 6/20 ticket không đọc được JSON so với 1/20 ở v2. Số trường đúng giảm từ 54 xuống 33 trên 60. Category giảm từ 95% xuống 65%, priority từ 90% xuống 50%, escalate từ 85% xuống 50%. Không có dữ liệu khách hàng thật trong diễn tập này.

### Diễn biến ngày 12/12/2026

Mốc giờ theo GMT+7, chuyển từ UTC trong [audit](../../release/audit_log.jsonl) và report. Mốc 23h trong đề là bối cảnh giả lập.

| Giờ | Bằng chứng | Kết quả |
|---|---|---|
| 22:16:29 | [make-fault](../../submission/evidence/make-fault.log), giờ ghi log cục bộ | Sinh v3 `sha256:cc15234aca484671` từ v2. |
| PR hotfix | [PR #2](https://github.com/duydang2k4/K5-Track2-DAY26-DangQuangDuy-2A202603984-LLMOps-AgentOps-Release-Observability/pull/2) · [Ảnh đỏ](../../submission/evidence/pr-hotfix.png) · [Actions](https://github.com/duydang2k4/K5-Track2-DAY26-DangQuangDuy-2A202603984-LLMOps-AgentOps-Release-Observability/actions/runs/48991970791) | Pytest đạt, bước eval gate thất bại. Giữ PR mở, không merge. |
| 22:32:10 | [rel-aae15bfe78](../../submission/reports/rel-aae15bfe78-gate.json) | BLOCKED, giữ v2. |
| 22:32:18 | [rel-8ccd4694cf](../../submission/evidence/override.log) | Gate vẫn FAIL. Override chuyển nhãn sang v3. |
| 22:32:24 | [Eval production](../../submission/reports/eval-v3-hotfix-cc15234a.json) | Tái hiện score 55%, JSON hợp lệ 70%. T002 có trace `61989b89a84b720dfc32ee270ec720ac`. |
| 22:32:28 | [rel-3f3d44c14e](../../submission/evidence/rollback.log) | Khôi phục production v2. [Trạng thái cuối](../../submission/evidence/status.log). |

### Vì sao chỉ sửa summary mà phân loại cũng hỏng?

[Diff](../../submission/evidence/diff.log) cho thấy thay đổi hành vi duy nhất là temperature 0,2 → 1,3. Model dùng chung cấu hình giải mã cho cả JSON, kể cả các trường phân loại. Theo [mock](../../src/lab/mock_llm.py), ở 1,3 xác suất dự đoán đúng mỗi trường bị trừ 0,20 và xác suất JSON lỗi tăng từ 0,01 lên 0,19. Đây là xác suất mô phỏng. Tỷ lệ thực đo trên 20 ticket là 30% lỗi. Judge tính sai cả ba trường khi không phân tích được JSON.

Trong [report candidate](../../submission/reports/rel-aae15bfe78-candidate.json), phiên bản `cand-cc15234a` có hai ví dụ rõ ràng.

| Ticket và ảnh | Trace ID | Dấu hiệu |
|---|---|---|
| [T002](../../submission/evidence/v3-T002.jpg) | `4d1f98693e0faee4dc298e406b3fcf11` | `"priority": P3"` thiếu dấu nháy mở, trong khi v2 trả chuỗi P2 hợp lệ. |
| [T011](../../submission/evidence/v3-T011.jpg) | `5a73afcd970359d7d5d74c81cd1961a9` | `"priority": P2"` lỗi cùng vị trí, json_valid và field_accuracy cùng bằng 0. |

Hai trace cùng có lookup_order thành công và finish_reason=stop. Không có dấu hiệu cắt output do giới hạn 256 token. [Gate](../../submission/evidence/blocked.log) bắt được lỗi bằng **cả ngưỡng tuyệt đối và tương đối**. Chỉ kiểm tuyệt đối vẫn chặn được vì 70% < 95%, dù tool error 0% đạt. Score giảm 0,35 > 0,02. Tỷ lệ p95 và cost đều bằng 1.

### Xử lý và phòng ngừa

- Override `emergency-promotion-v1`, ticket `INC-26012`, lý do “Diễn tập CP5 theo yêu cầu Sales, đo tác động của summary mới trên 20 ticket rồi hoàn tác”. Nên yêu cầu người duyệt độc lập, giới hạn thời gian và cohort, đặt điều kiện rollback trước khi cấp ngoại lệ và giữ nguyên quyết định FAIL trong audit.
- `python src/run.py rollback --to-version 2 --reason "JSON hợp lệ chỉ 70%, score giảm 35 điểm phần trăm, khôi phục v2" --ticket INC-26012` mất **4,125 giây** tính cả khởi động CLI và đồng bộ. Khoảng cách hai mốc audit override và rollback là **10 giây**, bao gồm lần đo production. Chỉ cần version cũ bất biến, registry, quyền chuyển nhãn và thông tin sự cố. Không cần build hay deploy lại code.
- Tách phần sinh summary khỏi bước phân loại theo schema. Thêm kiểm tra P1 đi cùng escalate=true, chặn đầu ra không parse được trước khi chuyển xuống hệ thống xử lý đơn. Đưa T002, T011 và T012 vào bộ kiểm tra hồi quy.

## 7. Bonus

### B1 · Giữ cohort theo session

[Hai kiểm thử](../../tests/test_my_canary.py) bắt trường hợp bucket thuộc [5,25). Nếu chỉ giữ hash, ở mức 5% ticket nằm trong stable nhưng khi tăng lên 25% cùng hash lại thỏa điều kiện canary. Router lưu quyết định từ lượt đầu qua cả 25% và 50%, chỉ xét lại khi ticket đã đóng. Test thứ hai kiểm tra abort trả đúng danh sách canary đang mở theo thứ tự, không đổi session cũ và ngăn session mới vào canary kể cả khi tăng lại phần trăm.

### B2 · Drift có thể bị che bởi điểm trung bình

[PSI = 1,0297](../../submission/evidence/drift.log) vượt 0,2. Tỷ trọng giao trễ tăng 15% → 57,5%, hàng hỏng giảm 25% → 5%. Lệnh drift so 20 ticket thường với **toàn bộ 40 ticket cao điểm**. [Eval peak](../../submission/reports/eval-v2-peak.json) chấm **20 ticket được chọn** của `ds-48b0b60962`, giữ nguyên digest v2.

| Chỉ số | Thường | Cao điểm |
|---|---:|---:|
| Score | 90% | 90% |
| Category / priority / escalate | 95 / 90 / 85% | 80 / 90 / 100% |
| JSON hợp lệ / tool error | 95 / 0% | 100 / 0% |
| p95 | 1.060,4 ms | 1.083,3 ms |
| USD mỗi ticket | 0,000069 | 0,000069 |

Category sai thêm 3 ticket, đúng bằng số lỗi escalate giảm đi. Bốn lỗi category ở P001, P016, P024 và P034. PSI phát hiện thay đổi phân phối, tự nó không chứng minh nguyên nhân của từng lỗi. Đề xuất theo dõi từ 0,1, điều tra nếu trên 0,2 trong hai cửa sổ liên tiếp có ít nhất 100 ticket mỗi cửa sổ, so cùng mùa và cùng khung giờ. Báo trực ngay nếu đồng thời vi phạm gate hoặc bỏ sót P1. Với mẫu lab nhỏ nên xem trực tiếp các lỗi trước khi kết luận.

## 8. Khó khăn và cách xử lý

Lúc 22:14:20, Example 4 gặp [429 RESOURCE_EXHAUSTED](../../submission/evidence/quota.log) vì hạn mức 5 yêu cầu/phút. Một lượt có tool có thể cần hai lần gọi LLM. Lần chạy thành công dùng trình chạy cục bộ chờ 65 giây trước Example 3, giữ nguyên luồng xử lý của bài. Khi tái hiện với cùng hạn mức, có thể dừng ở breakpoint trước Example 3 trong 65 giây. Lần đánh giá giới hạn 10 ticket dùng `--out` riêng để tránh ghi đè report v1 có cùng digest.

## 9. Tự đánh giá theo rubric

Ước tính kỹ thuật trước khi coach chấm test ẩn và kiểm tra phần trình bày cá nhân.

| Mục | Tự đối chiếu | Căn cứ |
|---|---:|---|
| C1 | 9/10 | Bốn ảnh và log span, API xác nhận tên trace và tag, màn hình chi tiết hiển thị ID. |
| C2 | 15/15 | Digest, [lọc version](../../submission/evidence/filter1.jpg), hai lỗi priority và report. |
| C3 | 25/25 | Kiểm tra đủ năm tiêu chí, hai kết quả khác nhau, test biên. |
| C4 | 20/20 | Cải thiện đo được, audit, ảnh so sánh và PR xanh. |
| C5 | 20/20 | PR đỏ, hai trace lỗi, override và rollback cùng ticket. |
| C6 | 6/10 | Đủ bằng chứng trên nhánh bài làm. Chưa tính phần đưa lên main và nộp LMS. |
| Bonus | 5 + 5 | Test canary và phân tích drift, chờ test ẩn. |

Điểm cần nhớ khi vận hành là tách độ đầy đủ của phép đo khỏi chất lượng kết quả. V2 đạt 95,2% khi thiếu sáu ticket nhưng chỉ còn 90% sau khi chấm đủ. Tương tự, điểm trung bình không đổi ở mùa cao điểm che mất ba lỗi category tăng thêm.

## 10. Tài liệu và công cụ

- [Đề bài](../../CHECKPOINTS.md), [rubric](../../RUBRIC.md), [policy](../../release/policy.yaml), mã mock, evaluator và dữ liệu giả lập do lab cung cấp.
- [Langfuse Cookbook cho Google ADK](https://colab.research.google.com/github/langfuse/langfuse-docs/blob/main/cookbook/integration_google_adk.ipynb) dẫn trong starter. Đối chiếu thêm mã nguồn ADK 2.16.1 đã cài, [quyền API Langfuse](https://langfuse.com/changelog/2026-10-16-project-api-key-permissions) và [hướng dẫn Google AI Studio](https://ai.google.dev/gemini-api/docs/api-key).
- OpenAI Codex hỗ trợ triển khai code và test, thiết kế v2, chạy CLI, kiểm tra trace, thao tác GitHub, phân tích số liệu và soạn bản thảo báo cáo. Các report JSON, registry và audit được CLI của lab tạo trực tiếp.
