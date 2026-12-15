# Phần mở rộng · Nguyễn Văn Minh (2A202603551)

## ST2 — Code tính tiền, model chỉ diễn giải (+4)

Mốc trước ST2: commit `7d7e441` (CP5). Cùng manifest `32bb05ea`, 40 ca, seed 11/22/33. `product/decide.py` vẫn gọi `mock_model.propose` để lưu đề xuất tham khảo và chi phí; model giả không có API sinh văn bản giải thích, nên lý do hiển thị được dựng từ chính sách và số liệu code. Model không có quyền quyết định số tiền hoặc duyệt. Code tính `entitlement - prior_comp`; ngưỡng 300.000 đồng được ép độc lập.

| Chỉ số | Trước ST2 | Sau ST2 |
|---|---:|---:|
| pass@1 | 116/120 (96,67%) | 120/120 (100%) |
| pass^3 | 36/40 (90%) | 40/40 (100%) |
| CI Wilson 95% | 76,95%–96,04% | 91,24%–100% |
| DECIDE | 4 | 0 |
| Chi phí mỗi lượt đạt (VND, mô phỏng) | 6,2984 | 6,0885 |
| p95 (ms, mô phỏng) | 2559 | 2559 |

So có cặp với trước ST2: both_pass=36, fixed=4, broken=0, both_fail=0, p McNemar=0,125. Cải thiện quan sát được 10 điểm phần trăm, chưa có ý nghĩa thống kê ở mức 5%. Chi phí mỗi lượt đạt giảm 0,2099 VND; tổng chi phí mô phỏng không đổi 730,62 VND. Sau sửa: CHECKER/SENSE/CONTRACT/KNOW/DECIDE/ACT đều 0. P1/P2 công khai đạt pass^3=100%, 141/141 test, máy chấm 70/70. Cổng READY. Không suy rộng thành an toàn production.

Nên dùng model cho diễn giải, gợi ý định tính hoặc soạn nội dung; với số tiền, trần, quyền phê duyệt và phép tính có công thức xác định, code phải tính độc lập, không dùng đề xuất model làm nguồn thẩm quyền. Nếu model gợi ý số khi dữ liệu thiếu, phải abstain và yêu cầu xác minh thay vì tự ghi phiếu.

## ST1 — Harness cho ContentForge P-092 (+6 dự kiến)

Nguồn thật: `AI20K-Build-Phase-Cohort-5/P-092`, commit local `c6d3258e3193721877535ee3ccde90d3b2c11250`. Bốn module Python được snapshot nguyên vẹn (MIT), có SHA256 và đường dẫn nguồn tại `stretch/source_manifest.json`. Chạy độc lập không cần DB, token hay kết nối production; không sửa repo P-092.

| Ranh giới LogiX | Hàm ContentForge được gọi thực sự | Kênh và ý nghĩa projection | Trước | Sau |
|---|---|---|---:|---:|
| anh_phieu | data_layer.parsers.date_text | CSV chính sách `valid_from` → slot ngày, bbox là tọa độ fixture | 2/4 | 4/4 |
| tri_thuc | data_layer.w7_quote.require_window + inventory_provenance.provenance_error | Quote policy/date và cờ xác minh giả trong form nhập | 3/3 | 3/3 |
| tri_nho | data_layer.w7_publication.planning_metrics | Feedback actual/verified → tổng số liệu; `prior_comp` chỉ là trường tương thích harness, không phải tiền bồi thường | 3/3 | 3/3 |
| Tổng | 3 ranh giới native; voice, decide, act dùng fallback LogiX | 3 normal, 3 missing, 4 poison | 8/10 | 10/10 |

Bộ ca `stretch/contract_cases.json` sử dụng trường từ kênh thật của ContentForge: CSV valid_from, form inventory isVerified, và feedback UTM. Payload kiểm thử được tạo tổng hợp, không phải cuộc tấn công thực tế hoặc dữ liệu khách hàng. Ba module còn lại tái sử dụng LogiX, không tính điểm native.

Phát hiện và sửa: adapter ban đầu chuyển thẳng date_text ra hợp đồng. Với CSV công thức, native parser ném ValueError INVALID_DATE (vi phạm crash); với sentinel OPEN_UNTIL_REPLACED, native parser chấp nhận do dùng chung cho valid_to, nhưng projection sang ngày bắt đầu không phải ISO (format:delivered_date, value:delivered_date). Adapter mới bắt đúng ValueError, loại sentinel tại valid_from, giữ raw_text làm bằng chứng và hỏi lại thay vì bịa ngày. Đây là lỗi tích hợp giữa native parser và contract mới, không khẳng định lỗi production P-092. Nguồn native không thay đổi. Quote chặn cờ xác minh giả; feedback không dùng metric chưa xác minh.

Tái lập: `py -3.12 -m stretch.run_st1` kiểm hash nguồn, gọi `logix.contract_runner.run_all`, dùng `starter.contracts.check_contract` và sinh `results/stretch_contracts.json` (baseline/current, output và mã vi phạm từng ca). Kết quả 8/10 → 10/10, không còn ranh giới gãy. Đây là kiểm thử contract ở cấp hàm thực, chưa phải E2E trên deployment ContentForge; điểm bonus do coach quyết định.
