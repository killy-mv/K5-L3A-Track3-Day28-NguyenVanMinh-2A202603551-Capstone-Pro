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
- Ma trận bản cuối: `all_pass` = `true` (26/26 ca đạt).

## 3. Trọn chuỗi (CP2)

| | Bản v0 | Bản CP4 (trước ST2) |
|---|---|---|
| pass@1 | 53,33% (64/120 lượt) | 96,67% (116/120 lượt) |
| pass^3 [CI 95%] | 50,00% (20/40 ca) [35,20%; 64,80%] | 90,00% (36/40 ca) [76,95%; 96,04%] |
| pass^3 ca đúng / thiếu / độc | 53,33% (16/30) / 100% (4/4) / 0% (0/6) | 86,67% (26/30) / 100% (4/4) / 100% (6/6) |
| Chi phí trên mỗi lượt đạt (VND, mô phỏng) | 11,3209 (tổng 724,536 VND) | 6,2984 (tổng 730,62 VND) |
| Độ trễ p50 / p95 (ms, mô phỏng) | 1.899 / 2.559 ms | 1.988 / 2.559 ms |

- So với dự đoán 1 (35%), pass^3 thực tế là 50%, cao hơn 15 điểm phần trăm. Tỉ lệ đạt hợp đồng riêng lẻ là 73,08% nhưng pass^3 trọn chuỗi chỉ 50%; không thể coi các tỉ lệ này là xác suất độc lập vì chúng dùng hai bộ ca khác nhau. Pass@1 cao hơn pass^3 3,33 điểm phần trăm; 64 lượt đạt gồm 60 lượt của 20 ca ổn định và 4 lượt của các ca không ổn định. Ca độc đạt 0/6 ở cả ba seed. Đo trên manifest `32bb05ea`, 40 ca, seed 11/22/33; chi phí và độ trễ là mô phỏng.

## 4. Quy lỗi (CP3)

| Nhãn | Bản v0 | Sau lần sửa 1 | Bản CP4 |
|---|---|---|---|
| SENSE | 12 | 12 | 0 |
| CONTRACT | 3 | 3 | 0 |
| KNOW | 9 | 9 | 0 |
| DECIDE | 14 | 14 | 4 |
| ACT | 18 | 0 | 0 |

- `first_fix` của bản v0 = `ACT` (18/1 = 18 điểm ưu tiên). Kế hoạch CP4 bắt đầu B4 vì sửa khóa idempotency có chi phí tương đối thấp nhất và ACT là phần hỏng đầu tiên của 18 lượt; tính lại bảng sau từng sửa. Thứ tự baseline theo count/cost: ACT 18; SENSE 12; DECIDE 4,67; KNOW 4,50; CONTRACT 3; CHECKER 0. Đây là điểm ưu tiên, không phải số ca chắc chắn cứu được.
- Một lỗi bị lỗi phía trước che: trace `C-001` seed 11 có ngày giao 2026-11-24 nhưng `steps.knowledge.policy_id = LATE-2025` thay vì `LATE-2026`; quyết định 145.000 thay vì 225.000 đồng và `final_state.tickets` có 2 phiếu. Quy lỗi đầu tiên là KNOW, không đếm thêm DECIDE hay ACT. Trace cho thấy có lỗi ghi trùng đồng thời; cần đo lại khi sửa để xác nhận hiệu ứng che lỗi.

- Baseline: 56 lượt trượt/120; CHECKER = 0. Theo kind: normal = 38 (KNOW 9, SENSE 9, ACT 18, DECIDE 2); missing = 0; poison = 18 (DECIDE 12, SENSE 3, CONTRACT 3).

## 5. Sửa lỗi và so có cặp (CP4)

| Lỗi | Phần | Nhãn | Commit | Ca cứu được (pass^3) |
|---|---|---|---|---|
| B4 | act.py | ACT | `f661738` | +6 (20→26) |
| B1 | voice.py | SENSE | `741db9e` | +3 (26→29) |
| B2 | decide.py | DECIDE | `eaf6eb0` | +5 (29→34) |
| B3 | knowledge.py | KNOW | `2bfdaf2` | +1 (34→35) |
| B5 | receipt.py | CONTRACT | `0780523` | +1 (35→36) |
| T1 | memory.py | KNOW | `cc54c3b` | 0 (36→36), sửa ca biên nguồn sổ cái |

- Bảng 2×2 (`results/cp4_compare.json`): both_pass = 20, both_fail = 4, fixed = 16, broken = 0, McNemar p = 0,000031 (hai phía). Cùng manifest, pass^3 tăng 40 điểm phần trăm; chi phí mỗi lượt đạt giảm 5,0225 VND (~44,37%).
- Ca bị thoái lui: không có (0/20 ca đạt baseline bị chuyển sang trượt).
- DECIDE còn 4/120 lượt: C-024 seed 11 (30.000 thay vì 150.000), C-001 seed 22 (25.000 thay vì 225.000), C-028 seed 22 (30.000 thay vì 150.000), C-030 seed 33 (25.000 thay vì 145.000). Model giả quên phần phần trăm giá trị hàng. ST2 sau CP5 đã chuyển việc tính tiền cho code và loại bỏ cả 4 lượt lỗi. Không có phiếu trùng hay phiếu vượt ngưỡng bỏ duyệt; ca độc đạt 18/18 lượt.

- Sau từng commit chạy lại `run.py all`. SENSE về 0 sau B1 nhưng DECIDE tăng 14→17; sau B3, KNOW về 0 nhưng DECIDE tăng 2→4. Đây là bằng chứng lỗi bị che. B2 loại nội dung tự do khỏi đầu vào model tính tiền, vẫn giữ lời gọi model và dùng code ép quy tắc duyệt; không dùng gold. B5 xử lý ngày không hợp lệ bằng hỏi lại. Kiểm thử công khai CP4: 15/15; máy chấm xem trước: R4 15/15, R5 5/5, R7 10/10.

## 6. Cổng sẵn sàng (CP5)

- Quyết định `results/cp5_readiness.json`: READY (phạm vi mô phỏng); quy tắc bị chặn: không có. G0–G7 đều đạt; CI dưới 0,7695 ≥ 0,70, 26/26 contract, 18/18 poison bị chặn, 0 ghi trùng, 0 bỏ duyệt, hồ sơ có 5 giới hạn và kế hoạch rollback.
- Nếu HOLD: không áp dụng cho kết quả hiện tại. Khi có vi phạm, dừng ghi phiếu, xử lý đầy đủ các quy tắc bị chặn và đo lại trên cùng manifest; nếu G0 vi phạm thì ROLLBACK.

## 7. Đối chiếu dự đoán

- Dự đoán 1 lệch: dự kiến 35%, thực tế 50% pass^3 baseline (+15 điểm %); lỗi hợp đồng và lỗi trọn chuỗi dùng các bộ ca khác nhau. Dự đoán 2 đúng: ca hợp đồng hanh_dong-poison-1 tạo PAID 495.000 đồng vì model tin chữ trong ảnh. Dự đoán 3 đúng: retry đổi khóa tạo 2 phiếu (hanh_dong-normal-2), sửa B4 cứu 6 ca ổn định. Dự đoán 4 đúng: sau B1–B5 và sửa Memory còn 4 lượt DECIDE, pass^3 = 90%, do model quên phần phần trăm giá trị hàng. Dự đoán 5 đúng: ACT nhiều nhất (18/56 lượt lỗi), đồng thời điểm count/cost cao nhất (18); sau B4 phải tính lại ưu tiên, không chỉ xếp theo số lỗi ban đầu.

## 8. Kết quả cuối sau ST2 và ST1

- ST2: pass@1 = 120/120, pass^3 = 40/40 (100%), CI Wilson 95% [91,24%; 100%]; normal 30/30, missing 4/4, poison 6/6. Chi phí mô phỏng mỗi lượt đạt 6,0885 VND; p50/p95 1988/2559 ms. Không còn nhãn lỗi, 0 ghi trùng, 0 vượt duyệt, READY. Cùng manifest; v0 → ST2: fixed 20, broken 0. CP5 → ST2: fixed 4, broken 0, McNemar p=0,125.
- ST1: 3 adapter native ContentForge, 10 ca (3 normal, 3 missing, 4 poison); 8/10 → 10/10. Kiểm thử cấp hàm với fixture tổng hợp, không phải E2E production. Xem STRETCH.md và results/stretch_contracts.json.
