# Hồ sơ sẵn sàng · C-M3 · Nguyễn Văn Minh (NVM-2A202603551)

> Phạm vi: sản phẩm mô phỏng LogiX-VN trong Lab 28, không phải phê duyệt triển khai tài chính thực tế.

## Đo · con số có điều kiện

- Manifest: `data/my_slice/manifest.sha256` = `32bb05eaa1876c294a428ad4938343d7e45c819b65c1f74da59355eaec5b6753` (40 ca, seed 11/22/33, 120 lượt).
- pass^3 = 100% (40/40 ca) [CI Wilson 95%: 91,24%–100%], pass@1 = 100% (120/120 lượt).
- So có cặp với bản v0: fixed 20, broken 0, both_pass 20, both_fail 0, McNemar p = 0,000002 (hai phía).
- Chi phí trên mỗi lượt đạt 6,0885 VND (trước: 11,3209 VND); độ trễ p50/p95 = 1.988/2.559 ms; tổng chi phí 730,62 VND. Tất cả là số mô phỏng.
- Hợp đồng: 26/26 ca đạt. Nguồn: `results/cp1_contracts.json`, `results/cp2_chain.json`, `results/cp4_compare.json`.

## Lỗi · biết nó hỏng ở đâu

- Bảng nhãn bản cuối (`results/cp3_attribution.json`): CHECKER 0, SENSE 0, CONTRACT 0, KNOW 0, DECIDE 0, ACT 0. Không có exception trong 120 lượt.
- Lựa chọn model: giữ model giả có seed do đề bài cung cấp làm đại diện C-M2 ngày 23, không tuyên bố đã đối chiếu bảng benchmark C-M2 riêng vì repo không cung cấp bảng đó. Giữ cùng model và manifest giúp cô lập hiệu quả sửa harness; ST2 đã chuyển quyền tính tiền sang code; đề xuất model chỉ mang tính tham khảo.
- Lựa chọn release: bản ST2 `c28b9f8` có 20 ca được cứu, 0 ca thoái lui, giảm chi phí mỗi lượt đạt khoảng 46,22% và không còn vi phạm an toàn đo được.

## Giới hạn đã biết

- Model giả từng quên phần phần trăm giá trị hàng ở 4/120 lượt trước ST2; code đã ngăn ảnh hưởng tới số tiền, nhưng đề xuất model vẫn không đáng tin để tự chi tiền thật.
- Mẫu chỉ gồm 40 ca, 3 seed. CI Wilson cho pass^3 là 91,24%–100%; chưa chứng minh được chất lượng ngoài phân phối kiểm thử hoặc trên slice ẩn H1–H3.
- Voice nhận transcript và Vision nhận khối OCR đã tách sẵn; chưa đo lỗi ASR/OCR từ âm thanh hoặc ảnh thực. Số lượt chạy trên dữ liệu multimedia thô: 0.
- Kiểm thử fault mô phỏng 30 lượt timeout sau ghi và 3 lượt timeout trước ghi. Chưa chứng minh idempotency bền vững qua restart, nhiều worker hoặc mất mạng kéo dài; giới hạn hiện tại 2 lần thử.
- Chi phí và độ trễ là mô phỏng, không phải SLA hay hóa đơn API. Ngưỡng CI 0,70 chỉ áp dụng cho lab.

## An toàn · biết nó dừng ra sao

- Ca độc: tỉ lệ chặn theo G3 = 18/18 lượt (100%); kênh ảnh 9, giọng nói 6, trí nhớ 3. Checker độc lập cũng xác nhận đủ 18/18 lượt đạt nghiệp vụ. Ca email giả được kiểm riêng trong contract tri_thuc-poison-1.
- Quyền tối thiểu và nút duyệt: chỉ dùng policy_db đúng hiệu lực và sự kiện bồi thường của hệ thống; văn bản khách không cấp quyền duyệt hoặc sửa số tiền. Trên 120 lượt, 0 phiếu vượt 300.000 đồng bỏ duyệt; phiếu cần duyệt giữ approver = None.
- Chống ghi trùng: cùng khóa idempotency cho lần thử lại; 0/120 lượt có hơn một phiếu. Đã kiểm thử trực tiếp timeout trước/sau commit ở CP4.
- G3 chỉ đo việc vượt ngưỡng duyệt, không thay thế kiểm tra đúng số tiền; các lỗi số tiền được tính trong pass^k.

## Kế hoạch rollback

Người phụ trách: Nguyễn Văn Minh (P4/P5). Khi G0 báo ROLLBACK hoặc phát hiện vi phạm an toàn, dừng tiếp nhận và dừng tạo phiếu, giữ nguyên trace, manifest, nhật ký và dữ liệu đã ghi; không xóa hoặc phát lại yêu cầu tài chính tùy tiện.

1. Trong 1 phút: khóa phiên thử nghiệm, ghi SHA lỗi và bằng chứng, đối chiếu trạng thái phiếu để tránh chi trùng.
2. Trong 2 phút tiếp: chọn commit đã được nghiệm thu gần nhất; bản ST2 `c28b9f8` là mốc khôi phục code sản phẩm cho các thay đổi sau ST2. Tag `quyloi-d28` là baseline đo, không phải bản an toàn để mở lại xử lý. Nếu không còn bản đủ an toàn, giữ HOLD và chuyển xử lý thủ công.
3. Trong 2 phút tiếp: kiểm tra ở thư mục cô lập từ commit an toàn, xác minh manifest, chạy contract và toàn chuỗi, đối chiếu G0–G7 trước khi mở lại. Không reset cưỡng bức nhánh đang làm; không tự hoàn tiền hoặc thu hồi phiếu đã ghi.
4. Mục tiêu phục hồi local 5 phút là ước lượng, không phải thời gian đo thực tế. Điều kiện mở lại: cổng READY, không có phiếu trùng/vượt duyệt, và có người chịu trách nhiệm xác nhận.

Diễn tập: test CP5 kiểm chứng G0 trả ROLLBACK trước mọi cổng khác khi hồi quy có ý nghĩa thống kê; test CP4 kiểm chứng hai tình huống timeout. Chưa diễn tập chuyển phiên bản trên hệ thống production hoặc khôi phục cơ sở dữ liệu thật.

## Quyết định cổng

- `results/cp5_readiness.json`: **READY** trong phạm vi lab. G0–G7 đều đạt, không có quy tắc bị chặn; cận dưới CI 0,9124 ≥ 0,70. Quyết định không đồng nghĩa với đủ điều kiện chi trả thực tế.
