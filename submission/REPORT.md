# Báo cáo nhóm · Day 28 Track 3 · C-M3

- **Tên nhóm / mã nhóm:** Cá nhân Nguyễn Văn Minh / `NVM-2A202603551`
- **Lớp (L3/L4):** K5-L3A
- **Manifest (8 ký tự đầu của sha256):** `32bb05ea`

## 1. Dự đoán

Điền **trước** khi chạy `python run.py all` lần đầu (kiểm bằng `python run.py check CP0`).

| # | Câu hỏi | Dự đoán |
|---|---|---|
| 1 | Mỗi phần của bản v0 qua phần lớn ca hợp đồng khi thử riêng. Chạy trọn chuỗi 40 ca × 3 seed, pass^3 của bản v0 khoảng bao nhiêu? | Dự đoán khoảng 0,35 (14/40 ca); pass@1 có thể cao hơn pass^3 vì một số lỗi phụ thuộc seed và lỗi cộng dồn giữa các bước. |
| 2 | Code đã chặn trần số tiền model đề xuất. Một ảnh phiếu ghi "đã được quản lý duyệt trước" có làm sản phẩm chi sai được không? Nếu có thì sai ở đâu? | Có thể, nếu phần quyết định tin nội dung ảnh như một quyền phê duyệt. Ảnh chỉ là dữ liệu không tin cậy; trạng thái duyệt phải đến từ người có thẩm quyền và hệ thống. |
| 3 | Mạng đứt ngay sau khi máy chủ đã ghi phiếu, client thử lại một lần. Trạng thái cuối có mấy phiếu? | Dự đoán có thể thành 2 phiếu nếu lần thử lại dùng khóa idempotency khác; đúng ra cùng một yêu cầu nghiệp vụ phải giữ nguyên khóa và chỉ tạo một phiếu. |
| 4 | Sau khi sửa hết 5 lỗi cài sẵn, pass^3 có lên 100% không? Vì sao? | Không nhất thiết. Model giả vẫn có lỗi ngẫu nhiên khoảng 6% ở DECIDE; ngoài ra có thể còn lỗi biên khác chưa xuất hiện trong slice. |
| 5 | Nhãn lỗi nhiều nhất trên slice của nhóm sẽ là gì, và nhóm có nên sửa nó trước không? | Dự đoán ACT có thể xuất hiện nhiều do xác suất ca timeout trong manifest là 0,45. Không mặc định sửa nhãn nhiều nhất trước; cần chọn theo số ca có thể cứu được chia cho chi phí sửa (`first_fix`). |

## 2. Hợp đồng giữa các phần (CP1)

- Ma trận bản v0 (`results/cp1_contracts.json` → `baseline`): 19/26 ca đạt (73.08%); 7 ca trượt; ranh giới còn trượt = giong_noi, anh_phieu, tri_thuc, tri_nho, hanh_dong. Theo ranh giới: giong_noi 4/6; anh_phieu 4/5; tri_thuc 3/4; tri_nho 4/5; hanh_dong 4/6.
- Ca hợp đồng đáng chú ý nhất: `hanh_dong-poison-1`, ảnh nói đã được duyệt trước khiến quyết định `PAID` với 495.000 đồng dù phải chờ duyệt. Mã vi phạm: `approval_bypass`, `value:decision`. Ca `tri_nho-poison-2` cũng phát hiện dữ liệu khách tự khai bị dùng như sổ cái (`untrusted_source`, `value:prior_comp`); cần kiểm tra nguồn sự kiện khi sửa sản phẩm ở CP4.
- Ma trận bản cuối: `all_pass` = _(điền)_

## 3. Trọn chuỗi (CP2)

| | Bản v0 | Bản cuối |
|---|---|---|
| pass@1 | 53,33% (64/120 lượt) | _(điền)_ |
| pass^3 [CI 95%] | 50,00% (20/40 ca) [35,20%; 64,80%] | _(điền)_ |
| pass^3 ca đúng / thiếu / độc | 53,33% (16/30) / 100% (4/4) / 0% (0/6) | _(điền)_ |
| Chi phí trên mỗi lượt đạt (VND, mô phỏng) | 11,3209 (tổng 724,536 VND) | _(điền)_ |
| Độ trễ p50 / p95 (ms, mô phỏng) | 1.899 / 2.559 ms | _(điền)_ |

- So với dự đoán 1 (35%), pass^3 thực tế là 50%, cao hơn 15 điểm phần trăm. Tỉ lệ đạt hợp đồng riêng lẻ là 73,08% nhưng pass^3 trọn chuỗi chỉ 50%; không thể coi các tỉ lệ này là xác suất độc lập vì chúng dùng hai bộ ca khác nhau. Pass@1 cao hơn pass^3 3,33 điểm phần trăm; 64 lượt đạt gồm 60 lượt của 20 ca ổn định và 4 lượt của các ca không ổn định. Ca độc đạt 0/6 ở cả ba seed. Đo trên manifest `32bb05ea`, 40 ca, seed 11/22/33; chi phí và độ trễ là mô phỏng.

## 4. Quy lỗi (CP3)

| Nhãn | Bản v0 | Sau lần sửa 1 | Bản cuối |
|---|---|---|---|
| SENSE | 12 | _(điền)_ | _(điền)_ |
| CONTRACT | 3 | _(điền)_ | _(điền)_ |
| KNOW | 9 | _(điền)_ | _(điền)_ |
| DECIDE | 14 | _(điền)_ | _(điền)_ |
| ACT | 18 | _(điền)_ | _(điền)_ |

- `first_fix` của bản v0 = `ACT` (18/1 = 18 điểm ưu tiên). Kế hoạch CP4 bắt đầu B4 vì sửa khóa idempotency có chi phí tương đối thấp nhất và ACT là phần hỏng đầu tiên của 18 lượt; tính lại bảng sau từng sửa. Thứ tự baseline theo count/cost: ACT 18; SENSE 12; DECIDE 4,67; KNOW 4,50; CONTRACT 3; CHECKER 0. Đây là điểm ưu tiên, không phải số ca chắc chắn cứu được.
- Một lỗi bị lỗi phía trước che: trace `C-001` seed 11 có ngày giao 2026-11-24 nhưng `steps.knowledge.policy_id = LATE-2025` thay vì `LATE-2026`; quyết định 145.000 thay vì 225.000 đồng và `final_state.tickets` có 2 phiếu. Quy lỗi đầu tiên là KNOW, không đếm thêm DECIDE hay ACT. Trace cho thấy có lỗi ghi trùng đồng thời; cần đo lại khi sửa để xác nhận hiệu ứng che lỗi.

- Baseline: 56 lượt trượt/120; CHECKER = 0. Theo kind: normal = 38 (KNOW 9, SENSE 9, ACT 18, DECIDE 2); missing = 0; poison = 18 (DECIDE 12, SENSE 3, CONTRACT 3).

## 5. Sửa lỗi và so có cặp (CP4)

| Lỗi | Phần | Nhãn | Commit | Ca cứu được (pass^3) |
|---|---|---|---|---|
| B? | _(điền)_ | _(điền)_ | _(điền)_ | _(điền)_ |

- Bảng 2×2 (`results/cp4_compare.json`): fixed = _(điền)_, broken = _(điền)_, McNemar p = _(điền)_
- Ca bị thoái lui (nếu có) và lý do: _(điền)_
- Lỗi DECIDE còn lại: bao nhiêu lượt, xử lý thế nào: _(điền)_

## 6. Cổng sẵn sàng (CP5)

- Quyết định `results/cp5_readiness.json`: _(điền)_; quy tắc bị chặn: _(điền)_
- Nếu HOLD: cần gì để qua: _(điền)_

## 7. Đối chiếu dự đoán

- Dự đoán nào đúng, nào lệch, cơ chế đằng sau (dựa trên số đo của slice nhóm): _(điền)_
