# Báo cáo cá nhân Day26 · Release gate LogiX-VN

## 1. Thông tin

- Họ tên và MSSV — LeQuangVinh, `2A202603363`, K5 Track 2.
- Email — theo hồ sơ LMS. Báo cáo trên fork public dùng tên và MSSV.
- Môi trường — Windows 11, PowerShell, Python 3.12.10, Langfuse SDK 4.18.0 và Google ADK 2.16.1.
- Dataset chính `ds-f627a61916` có 20 ticket, 8 ticket cần tra cứu. Hàm chọn mẫu dùng MSSV làm seed và bảo đảm đủ ticket có tool call. Mock cố định ngẫu nhiên theo ID ticket nên có thể tái hiện các metric với cùng dữ liệu và bundle.
- [Fork dùng để nộp LMS](https://github.com/lequangvinh21/K5-Track2-DAY26-LeQuangVinh-2A202603363-LLMOps-AgentOps-Release-Observability)

## 2. CP1 — Trace agent ADK

Script CP1 đã chạy hết bằng Gemini và xác thực Langfuse Cloud. Tool `say_hello` và các generation có cùng trace với agent. Researcher dùng 428 token, writer dùng 862 token để tóm tắt hai ý về Langfuse. Score `c918f99fd529d8d8` có subject là trace `a1d0a2938dee2de3954910441e9dab89`, giá trị NUMERIC 1 và comment “The answer was helpful.”. Bảng cuối báo cáo liên kết trực tiếp bốn trace.

`Runner.run()` chạy agent trong worker thread, làm mất OTel context nơi `propagate_attributes()` đặt tên trace, tags và metadata. `run_async()` giữ context qua coroutine nên span của Example 2 nhận được tên `hello-agent-request`, tags `google-adk` và `cookbook`, cùng metadata `example=named-trace`. [Langfuse Google ADK Cookbook](https://langfuse.com/integrations/frameworks/google-adk)

## 3. CP2 — Bundle và baseline

- v1 có digest `sha256:417e8368e80dc27a`. Digest dùng JSON canonical của `model`, `params`, `prompt`, `tools`, sắp khóa cả ở cấu trúc lồng nhau rồi lấy 16 ký tự đầu của SHA-256. Tên, mô tả, commit message, số version và label phục vụ quản lý, nên không tham gia digest.
- Registry cấp version theo digest và có lịch sử dời nhãn. Đăng ký lại cùng digest trả về version cũ. Kiểm tra trên bản sao tạm xác nhận nội dung đổi nhận version mới và production tiếp tục trỏ version cũ. Khi file của production lệch digest đã lưu, CLI dừng trước eval để bảo vệ khả năng tái lập và rollback. [Registry](../../release/registry.json)
- Priority và escalate cùng đạt 60%. T025 trả P1/true so với gold P2/false. T033 trả P3/false so với gold P1/true. API Cloud trả về cùng output, ticket và version như report. [Report v1 có trace](../../submission/reports/eval-v1-cloud.json) · [`f87b8c37f09c8d0a6c46b1ef6d1dee06`](https://cloud.langfuse.com/project/cmxkl2cwv00aaad0eu8hxfexw/traces/f87b8c37f09c8d0a6c46b1ef6d1dee06) · [`35bc1b38aae000618fb4f38f1fb81980`](https://cloud.langfuse.com/project/cmxkl2cwv00aaad0eu8hxfexw/traces/35bc1b38aae000618fb4f38f1fb81980)

## 4. CP3 — Eval gate

Tạo report ứng viên v1 với `eval --bundle release/bundles/v1.yaml --limit 10`, rồi chạy `gate --baseline submission/reports/eval-v1-417e8368.json --candidate submission/reports/eval-v1-limit10-417e8368.json`. Candidate có 10 mẫu so với policy yêu cầu 15, nên gate trả INCONCLUSIVE, exit 2. Thiếu mẫu hoặc judge coverage khiến chưa có cơ sở quyết định chất lượng và release phải tạm dừng. [Log INCONCLUSIVE](../../submission/evidence/cp3-gate-inconclusive.txt)

Tạo report với `eval --bundle scratch/v1-temp.yaml`, rồi chạy `gate --baseline submission/reports/eval-v1-417e8368.json --candidate submission/reports/eval-v1-temp.json`. Temperature tăng từ 0.2 lên 1.2. JSON hợp lệ 95% vừa chạm sàn, tool error 0%, p95 và cost ratio đều 1.0. Score giảm từ 71,67% xuống 53,33%, tức giảm 18,33 điểm phần trăm so với ngân sách 2 điểm, nên FAIL, exit 1. So với baseline trên cùng mẫu giúp phát hiện phần chất lượng bị mất dù các ngưỡng tuyệt đối đều đạt. [Log thử temperature](../../submission/evidence/cp3-gate-scratch.txt)

## 5. CP4 — Candidate và phát hành

`v2` bổ sung quy tắc P1/P2/P3 và điều kiện chuyển cấp theo P1, giữ model `logix-mini` và schema `lookup_order`. Digest là `sha256:d4ac31fbd3aaefe8`.

| Metric | v1 | v2 | v3 hotfix |
|---|---:|---:|---:|
| Mẫu / judge coverage | 20 / 100% | 20 / 100% | 20 / 100% |
| Score | 71,67% | 91,67% | 86,67% |
| Category | 95% | 95% | 95% |
| Priority | 60% | 90% | 75% |
| Escalate | 60% | 90% | 90% |
| JSON hợp lệ | 100% | 100% | 100% |
| Tool error | 0% | 0% | 100% |
| p95 | 1.053,0 ms | 1.076,6 ms | 2.096,6 ms |
| Cost/item | $0,000064 | $0,000073 | $0,000073 |

- V2 PASS cả 5 check. P95 tăng 23,6 ms, tỷ lệ 1,0224 so với trần 1,30. Chi phí mỗi ticket tăng $0,000009, tỷ lệ 1,1406 so với trần 2,00. [Report candidate v2](../../submission/reports/rel-5d0fffed26-candidate.json)
- `rel-4f643ba25d` PAUSED ở `--judge-timeout 0.3`: cả hai report có 17/20 mẫu được chấm, coverage 85% dưới yêu cầu 90%. Production vẫn v1. `rel-5d0fffed26` PROMOTED sau lần chấm đủ 20/20. [Gate PAUSED](../../submission/reports/rel-4f643ba25d-gate.json), [gate PROMOTED](../../submission/reports/rel-5d0fffed26-gate.json), [audit](../../release/audit_log.jsonl)
- Trong lần promote có trace `rel-f91578c922`, cùng ticket T025 đổi từ P1/true ở v1 thành P2/false ở v2, khớp gold. [`1464beb9119e4ae316c4d185b5fd8825`](https://cloud.langfuse.com/project/cmxkl2cwv00aaad0eu8hxfexw/traces/1464beb9119e4ae316c4d185b5fd8825) · [`e2a21e9ae6024859bc96c808052f1a79`](https://cloud.langfuse.com/project/cmxkl2cwv00aaad0eu8hxfexw/traces/e2a21e9ae6024859bc96c808052f1a79)
- PR #1 đã merge sau gate chạy bằng dispatch. PR #3 kiểm chứng lại đúng SHA `e20e6c7` trên nhánh có registry production v1. GitHub ghi sự kiện `pull_request`, cả bước test và eval thành công. [PR #3](https://github.com/lequangvinh21/K5-Track2-DAY26-LeQuangVinh-2A202603363-LLMOps-AgentOps-Release-Observability/pull/3) · [Run tự động](https://github.com/lequangvinh21/K5-Track2-DAY26-LeQuangVinh-2A202603363-LLMOps-AgentOps-Release-Observability/actions/runs/48993638186) · [Ảnh Checks](../../submission/evidence/cp4-pr-green.png)

## 6. CP5 — Báo cáo sự cố

| Giờ VN, 12/12/2026 | Sự kiện | Release |
|---|---|---|
| 20:33:18 | v2 lên production, sau đó `make-fault` sinh hotfix từ v2 | `rel-5d0fffed26` |
| 20:34:37 | Gate FAIL, BLOCKED; production vẫn v2 | `rel-f8def2c52a` |
| 20:34:59 | OVERRIDE-PROMOTED trong diễn tập, production trỏ v3 | `rel-32f18f195b` |
| 20:34:59–20:35:00 | Eval nhãn production quan sát tool error 100% | `eval-v3-hotfix-6456ff30.json` |
| 20:35:00 | ROLLED-BACK về v2, eval xác nhận score 91,67% và tool error 0% | `rel-a0596d4ed9` |

- **Nguyên nhân gốc.** Hotfix `sha256:6456ff30ff78c70b` đổi `lookup_order.parameters.order_id` thành `orderId`. Trong lần BLOCKED có trace, 8/8 lookup lỗi. Span con của T025 và T039 đều báo `400 Bad Request: missing required parameter 'order_id'`. Priority T025 từ P2 thành P1, T039 từ P1 thành P2. Category và escalate giữ nguyên. [Diff](../../submission/evidence/cp5-hotfix-diff.txt) · [Report BLOCKED](../../submission/reports/rel-a02ef93777-candidate.json) · [`fb516a0ce9f9fa3e6af3c817be7cc370`](https://cloud.langfuse.com/project/cmxkl2cwv00aaad0eu8hxfexw/traces/fb516a0ce9f9fa3e6af3c817be7cc370) · [`25a1cfd39ff51202f9d7199df9c9d3e3`](https://cloud.langfuse.com/project/cmxkl2cwv00aaad0eu8hxfexw/traces/25a1cfd39ff51202f9d7199df9c9d3e3)
- **Gate.** Tool error 100% vượt trần tuyệt đối 5%, nên chỉ dùng ngưỡng tuyệt đối cũng bắt được sự cố này. Hai check tương đối bổ sung tín hiệu về mức độ ảnh hưởng: score drop 5 điểm phần trăm vượt trần 2 điểm và tỷ lệ p95 1,9474 vượt trần 1,30. JSON hợp lệ 100% và cost ratio 1,00 vẫn đạt. [Gate hotfix](../../submission/reports/rel-f8def2c52a-gate.json)
- **Override.** Dùng `emergency-promotion-v1`, ticket `INC-2601`, lý do “Diễn tập yêu cầu phát hành khẩn của Sales trong môi trường mô phỏng, với cửa sổ theo dõi và tiêu chí rollback đã đặt.” Nên yêu cầu người trực xác nhận, giới hạn thời hạn override, chỉ định người theo dõi và tiêu chí rollback được ghi trong ticket. [Audit](../../release/audit_log.jsonl), [eval v3 trên production mô phỏng](../../submission/reports/eval-v3-hotfix-6456ff30.json)
- **Rollback.** `python src/run.py rollback --to-version 2 --reason "Khôi phục lookup_order với order_id sau khi tỷ lệ lỗi tool lên 100%." --ticket INC-2601`. Lệnh mất 0,481 giây trên máy local, tính cả khởi động CLI. Registry giữ bản v2 và digest; lệnh chỉ dời label và ghi audit, nên tránh build và deploy lại. Nên kiểm tra hợp đồng schema của tool trước gate và theo dõi tool error theo digest. [Registry](../../release/registry.json), [eval sau rollback](../../submission/reports/eval-v2-after-rollback-d4ac31fb.json)
- **GitHub.** PR #2 dùng SHA `f51dea39d1c2707e1242d0e6463d854a0a92c4fb`. Run `workflow_dispatch` trên chính SHA này có bước test xanh và bước eval đỏ, exit 1. Sau khi đặt job `gate` là required check, GitHub API xác nhận PR `blocked` và giao diện hiện check đang chờ. Đã đóng PR mà không merge. Quyền bypass của admin được giữ để lưu bundle lỗi làm hiện vật bài nộp theo `SUBMISSION.md`. Production cuối cùng trỏ v2. [PR #2](https://github.com/lequangvinh21/K5-Track2-DAY26-LeQuangVinh-2A202603363-LLMOps-AgentOps-Release-Observability/pull/2), [run đỏ](https://github.com/lequangvinh21/K5-Track2-DAY26-LeQuangVinh-2A202603363-LLMOps-AgentOps-Release-Observability/actions/runs/48980454094), [ảnh Actions](../../submission/evidence/cp5-actions-red.png), [ảnh PR bị chặn](../../submission/evidence/cp5-pr-blocked.png)
- PR #4 kiểm chứng hotfix trên baseline v2 với SHA `f51dea3`. GitHub chạy tự động từ `pull_request`: test đạt, bước eval thất bại. [PR #4](https://github.com/lequangvinh21/K5-Track2-DAY26-LeQuangVinh-2A202603363-LLMOps-AgentOps-Release-Observability/pull/4) · [Run đỏ](https://github.com/lequangvinh21/K5-Track2-DAY26-LeQuangVinh-2A202603363-LLMOps-AgentOps-Release-Observability/actions/runs/48993644484) · [Ảnh Checks](../../submission/evidence/cp5-pr-red.png)

## 7. Bonus

- **B1.** Hai test kiểm tra stickiness qua ramp và abort/drain. Với tỷ lệ 25%, có 2.445/10.000 session mới vào canary. Bucket ổn định vẫn có thể cắt sang cohort khác khi tăng ngưỡng từ 5 lên 25, nên router lưu assignment đến lúc đóng session. Abort giữ cohort của session đang mở và đưa session mới về stable. [Tests](../../tests/test_my_canary.py)
- **B2.** PSI theo category là 0,7630, mức drift. Dataset cao điểm đầy đủ có tỷ trọng giao trễ 57,5% so với 25% trong tập chính; hàng hỏng giảm từ 30% xuống 5%. Eval v2 trên mẫu peak 20 ticket `ds-5387aafa8b` cho score 85%, giảm 6,67 điểm phần trăm so với tập chính; JSON hợp lệ giảm từ 100% xuống 95%. Bundle giữ cùng digest. Có thể đặt watch từ 0,1 và cảnh báo khi vượt 0,2 qua hai cửa sổ liên tiếp có đủ mẫu; theo dõi thêm metric chất lượng vì PSI mô tả phân phối đầu vào. [Log PSI](../../submission/evidence/b2-drift.txt), [report peak](../../submission/reports/eval-v2-peak-d4ac31fb.json)

## 8. Khó khăn và giới hạn

- Lượt CP1 đầu gặp Gemini 429 với giới hạn miễn phí 5 request/phút. Lượt thành công giãn cách thời điểm bắt đầu các lệnh gọi bằng wrapper cục bộ. Các trace nêu ở đây thuộc lượt hoàn thành.
- Giữ registry và audit của lần diễn tập đầu. Bản chạy có trace trong worktree riêng dùng CLI để init, pause, promote, block, override, eval production v3 và rollback. Registry mirror Langfuse ghi v1/v2/v3 tương ứng với ba digest, production trở lại v2. Đã đối chiếu 240 trace từ 12 report với Langfuse Cloud theo ID, version, session, user, output và liên kết generation–tool. [Audit có trace](../../submission/evidence/cloud-audit_log.jsonl) · [Registry có mirror](../../submission/evidence/cloud-registry.json) · [Quan sát production v3](../../submission/reports/eval-v3-production-cloud.json)
- Đã chạy lại 14 report eval và đối chiếu cả metric lẫn kết quả từng ticket. Cả 28 file khóa khớp Git blob của commit đề bài `3c5ba11`. SHA-256 của manifest tự kiểm tra `f594af745ebd9600671d4c6cb653c832c7650e3f890ab407dd3bd85694c83a61`.

## 9. Tự đánh giá

Tự đánh giá tạm thời **93/100** chính (C1 7/10, C2 14/15, C3 25/25, C4 19/20, C5 20/20, C6 8/10). Bonus dự kiến **10/10**. Đã có trace thật, hai ảnh PR và run tự động. Tám ảnh giao diện Langfuse và việc nộp LMS còn cần học viên hoàn tất. Điểm chính thức phụ thuộc giảng viên và test ẩn. Test local đạt 11/11.

Kết quả đáng chú ý nhất là v3 vẫn xuất JSON hợp lệ 100% trong lúc toàn bộ lượt tool cần tra cứu thất bại. Gate cần đo contract của tool và chất lượng phân loại cùng với định dạng đầu ra.

## 10. Tài liệu tham khảo và AI

- [CHECKPOINTS](../../CHECKPOINTS.md), [RUBRIC](../../RUBRIC.md), [Langfuse Google ADK Cookbook](https://langfuse.com/integrations/frameworks/google-adk), [Google ADK Workflow](https://github.com/google/adk-python/blob/main/docs/guides/workflow/workflow/index.md), [GitHub Branch Protection](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/managing-a-branch-protection-rule)
- OpenAI Codex hỗ trợ trực tiếp thiết kế và viết code, chạy kiểm thử và CLI, tạo PR/chạy Actions, thu ảnh và soạn báo cáo từ các kết quả thực tế. Các report JSON, registry và audit được sinh bằng CLI của lab.

## 11. Chụp 8 ảnh Langfuse

Đăng nhập đúng project, mở link trong bảng và lưu PNG vào `submission/evidence/`. Giữ trace ID hoặc URL trong khung ảnh. Các liên kết dùng quyền truy cập project hiện tại.

| File | Mở trên Langfuse | Nội dung cần thấy |
|---|---|---|
| cp1-trace-example1.png | [`7be1fec611bcf3d874acc243eb63cf18`](https://cloud.langfuse.com/project/cmxkl2cwv00aaad0eu8hxfexw/traces/7be1fec611bcf3d874acc243eb63cf18) | Mở cây `hello_agent`, chọn tool `say_hello`. Giữ trong khung cả hai generation và output chào. |
| cp1-trace-named.png | [`56ab26acf20093d1a360575cabe07c47`](https://cloud.langfuse.com/project/cmxkl2cwv00aaad0eu8hxfexw/traces/56ab26acf20093d1a360575cabe07c47) | Mở chi tiết trace `hello-agent-request`. Hiện tags `google-adk`, `cookbook` và metadata `example=named-trace`. |
| cp1-trace-pipeline.png | [`443a118021abcccf13485fe6d8b3ba6f`](https://cloud.langfuse.com/project/cmxkl2cwv00aaad0eu8hxfexw/traces/443a118021abcccf13485fe6d8b3ba6f) | Mở rộng `research-pipeline` để thấy researcher → writer và generation của mỗi agent (428 và 862 token). |
| cp1-trace-score.png | [`a1d0a2938dee2de3954910441e9dab89`](https://cloud.langfuse.com/project/cmxkl2cwv00aaad0eu8hxfexw/traces/a1d0a2938dee2de3954910441e9dab89) | Chọn `adk-request` → Scores. Giữ tên score `user-feedback`, giá trị 1 và comment `The answer was helpful.` trong ảnh. |
| cp2-langfuse-filter-v1.png | [Danh sách trace](https://cloud.langfuse.com/project/cmxkl2cwv00aaad0eu8hxfexw/traces) | Lọc user `2A202603363`, version `v1-417e8368` và session `eval-main-6640c0d8`. Hiện bộ lọc, cột version và danh sách ticket. |
| cp4-trace-v1-vs-v2.png | [`1464beb9119e4ae316c4d185b5fd8825`](https://cloud.langfuse.com/project/cmxkl2cwv00aaad0eu8hxfexw/traces/1464beb9119e4ae316c4d185b5fd8825) · [`e2a21e9ae6024859bc96c808052f1a79`](https://cloud.langfuse.com/project/cmxkl2cwv00aaad0eu8hxfexw/traces/e2a21e9ae6024859bc96c808052f1a79) | Mở hai cửa sổ cạnh nhau trên T025. Hiện version và output v1 `P1/true` so với candidate v2 `P2/false`. |
| cp5-trace-hotfix-1.png | [`fb516a0ce9f9fa3e6af3c817be7cc370`](https://cloud.langfuse.com/project/cmxkl2cwv00aaad0eu8hxfexw/traces/fb516a0ce9f9fa3e6af3c817be7cc370) | T025, version `cand-6456ff30`. Chọn span `lookup_order`, hiển thị ERROR và `missing required parameter 'order_id'`. |
| cp5-trace-hotfix-2.png | [`25a1cfd39ff51202f9d7199df9c9d3e3`](https://cloud.langfuse.com/project/cmxkl2cwv00aaad0eu8hxfexw/traces/25a1cfd39ff51202f9d7199df9c9d3e3) | T039, cùng version. Chọn span `lookup_order`, hiển thị lỗi 400 và ticket ID. Output bị hạ từ P1 xuống P2. |
