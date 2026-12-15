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
