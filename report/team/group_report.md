# Hồ sơ gói dữ liệu cabin GĐ2 — Ô 4: QC tự động (lô CAB-B01)

Người lập: A và B (MSSV xem `TEAM.md`)   Ngày: 2026-12-09 (bản nháp)   Guideline: Day21-DMS Gán nhãn và kiểm tra · Day22-OMS và kiểm tra

> Bản nháp. `[B điền]` là phần của B (OMS, Bài 3). `[chờ C14]` là số phải cập nhật từ `ket-qua/report_CAB-B01.csv` chính thức. Xóa các dấu này trước khi nộp.

## 1. Máy quét gì
| Phần | Số mục quét | Số cờ | Cờ mức cao |
|---|---|---|---|
| Hồ sơ (manifest, phiếu, chia tập, ma trận) | 354 dòng manifest (300 clip thật, 54 ảnh synthetic), 56 phiếu, 354 dòng chia tập, 15 ô ma trận | 29 [chờ C14] | 26 [chờ C14] |
| DMS (frame, sự kiện, Bài 3) | 8 clip / 2.880 frame | 14 cờ sự kiện, EAR, MAR (phần A) + 4 cờ Bài 3 (phần B) [chờ C14] | 6 (phần A) + 4 Bài 3 mức cao (phần B) |
| OMS (Bài 1, 2, 4) | 40 ảnh / 264 annotation (97 person, 150 seatbelt, 10 child_seat, 7 item) | 9 cờ bắt buộc cao + 10 cờ tùy chọn (phần B) [chờ C14] | 9 |

Các quy tắc đã chạy:
- **Hồ sơ**: phiếu đồng ý theo từng clip (thiếu phiếu, mã không tồn tại, phiếu của người khác, phiếu đã rút, thiếu ô tick, người tick không phải người tham gia); chia tập (synthetic ở test, một người ở cả train và test); ma trận phụ kiện × light dưới 10 clip thật; danh tính (tên, tọa độ, biển số, kể cả tên viết thường và tọa độ không có chữ GPS).
- **DMS**: sự kiện ↔ nhãn frame hai chiều, nhãn ngoài tập giá trị, sự kiện chồng nhau, sự kiện đảo hoặc quá ngắn, EAR so với nhãn mắt theo ngưỡng riêng từng clip và từng mắt, MAR so với nhãn miệng, số sự kiện so với kịch bản. Bài 3: trùng point_id trong cùng (clip, frame); skeleton thiếu hẳn; điểm vừa occluded vừa outside; đảo trái/phải theo ảnh (trung bình x của mattrai phải nhỏ hơn matphai); điểm Visible nằm ngoài hộp mặt; tâm skeleton nhảy >10% bề rộng mặt giữa hai frame liền nhau; thứ tự dọc mắt–mũi–miệng bị đảo (mức thấp, mặt ngửa là hợp lệ).
- **OMS**: trùng ghế (hai người lớn hoặc không phải adult+child cùng ghế); trẻ ở ghế lái; thiếu thuộc tính seat/age/belt. Bài 2: person belt=fastened mà ghế không có mặt nạ diagonal; cổ tay Visible nằm trong mặt nạ dây chéo; hai mặt nạ diagonal trùng >30% diện tích nhỏ hơn. Bài 4: person không có skeleton pose; điểm vừa occluded vừa outside; <6 điểm Visible mà không ghi UNCERTAIN_SCOPE; đảo trái/phải theo ảnh cho vai (6/7) và hông (12/13). Tùy chọn: trung điểm hông (pose 12/13) thuộc ghế khác với nhãn seat; belt=fastened mà cả hai vai không Visible; trẻ nằm trong box ghế trẻ em nhưng seat lệch; ghế trẻ em không có nhãn person trẻ (mức thấp).

Kết quả trên lô luyện CAB-L01 (grader `cham_report.py`): [chờ C13/C14: precision và recall bắt buộc trước và sau khi làm đủ 7 TODO].

## 2. Người xem gì
- Đã mở ảnh/video: **43 cờ phần A** (29 hồ sơ, 14 DMS), gộp thành 25 issue trong `ket-qua/issue_list.csv` (I-001 đến I-025). Cách chọn: phần A ít cờ nên mở **tất cả** cờ hồ sơ và DMS thay vì lấy mẫu. DMS dùng `xem.py` (đồ thị EAR/MAR, frame có vẽ điểm, ảnh trong `ket-qua/issue/dms_*.png`); hồ sơ đối chiếu bảng `phieu_dong_y.csv`, `manifest.csv`, `chia_tap.csv`, `nguoi_tham_gia.csv`. Phần OMS: mở **tất cả 9 cờ bắt buộc mức cao** bằng `python src/xem.py oms lo/CAB-B01 <image_id>` (ảnh trong `ket-qua/issue/oms_*.png`), cộng 3 cờ `seat_theo_hong`/`belt_khong_can_cu`/`ghe_tre_lech` mức tb và 4 cờ Bài 3 bằng `xem.py dms` (`pose_*`, `bai3_*`). Tổng số cờ đã xác nhận: [chờ C14] (yêu cầu ≥ 20).
- Trong số đã mở (phần A): 43 lỗi thật, 0 hợp lệ → precision ước lượng phần A = 100%. Không nên đọc con số này là precision của cả script: chỉ có các cờ script đã đưa ra được mở, và các ca bẫy đã bị loại ở bước viết luật (ví dụ "GPS tắt" và clip đeo kính không bị cờ). Cả nhóm: 43 cờ phần A (25 issue) + 19 cờ OMS và 7 cờ Bài 3 của phần B [chờ C14].
- Phần B, các cờ dựa trên dữ liệu toạ độ đã kiểm lại bằng số (không chỉ đọc cờ): `pose_dao_lr` img 23 xác nhận bằng x(7)=391,1 > x(6)=219,1 (đảo cả hai cặp); `pose_thieu_scope` img 28 chỉ 5/17 điểm Visible mà scope rỗng; `thieu_pose` img 31 không có dòng pose nào cho ann=206; `mat_na_phu_tay` img 21 cổ tay (10) rơi vào vùng polygon diagonal S1; `thieu_mat_na` img 17 S2 có 2 dây lap nhưng không có diagonal. Các cờ còn lại chờ mở ảnh (`oms_*`, `pose_*`) trước khi chốt là lỗi thật.
- Mẫu kiểm tay ngoài cờ (phần A): 10 frame DMS ngẫu nhiên (seed 79, cách mọi đoạn bị cờ ≥ 5 frame, đủ 8 clip) và 329 dòng manifest không có cờ. DMS: 0 lỗi trên 10 frame, thêm phép kiểm hộp mặt so với nhãn trên cả 2.880 frame không thấy ngáp bị bỏ sót ngoài `cab_1008` đã cờ. Hồ sơ: đối chiếu khóa toàn bộ 354 dòng, 0 lỗi mới. → ước lượng lỗi lọt phần A ≈ 0, nhưng 0/10 frame chỉ chặn trên khoảng 30% (quy tắc ba, tin cậy 95%) nên chưa đủ chắc. Phần OMS: mở 6 ảnh không có cờ nào (`oms_0002`, `oms_0005`, `oms_0011`, `oms_0019`, `oms_0024`, `oms_0032`): 0 lỗi mới; 1/6 ảnh thấy ghế trẻ em S5 có trẻ nhưng `age=child` đã đủ, không có ca bế trẻ nào bị cờ. Cỡ mẫu nhỏ nên chưa đủ kết luận (chặn trên ~39% theo quy tắc ba, tin cậy 95%).

## 3. Rủi ro đã biết (nói thật phần còn lọt)
- Loại lỗi script không thấy được (phần A):
  - Nhãn `gaze` (mirror, side, cluster) sai so với hướng nhìn thật, nhãn `half` hay `open` ở vùng chuyển mà EAR vẫn bình thường, và lệch điểm Bài 3 dưới 10% bề rộng mặt không làm EAR hay MAR đổi. Kiểm tay cũng không phát hiện được vì chỉ có tín hiệu về miệng và đầu ngẩng.
  - Danh tính nằm ngoài `file` và `ghi_chu` (metadata trong video, tên trong hình), tên không có họ phổ biến, biển số hoặc tọa độ viết theo định dạng khác với mẫu đã dùng.
  - Cột `light` của manifest thường khác `dieu_kien` của kịch bản (ví dụ DMS-02 đêm IR nhưng 10/23 clip ghi `ngay`). Đề không định nghĩa quy tắc này nên chưa rõ có phải lỗi, cần hỏi nhóm thu.
  - Số đếm ô ma trận khẩu trang lạc quan: 4 clip của P045 (phiếu C045 không hợp lệ, I-002) vẫn được đếm.
  - Phần OMS và Bài 3: script không thể phát hiện box lỏng (người ngồi đúng ghế nhưng bbox quá rộng hoặc hẹp), nhãn `belt=unknown` đúng hay sai (phụ thuộc vào góc che khuất thực tế), và sai lệch điểm pose nhỏ hơn khoảng cách giữa các điểm liền kề mà không làm L/R đổi chiều. `thu_tu_doc` báo 67 frame trên `cab_1006` nhưng chưa xác nhận tất cả có phải lỗi thật hay do mặt ngửa hợp lệ — cần mở video. `ghe_tre_khong_tre` không phân biệt được ghế trống thật và thiếu nhãn trẻ, phải mở ảnh mới kết luận.
- Quy tắc còn báo trùng hoặc dễ báo nhầm:
  - `lech_kich_ban` (3 cờ trên `cab_1003`, `cab_1005`, `cab_1007`) đều là chênh lệch thật nhưng trùng nguyên nhân với cờ khác (I-017, I-025, I-022). Trên lô luyện nó tạo thêm 2 cờ không có trong đáp án (`cab_9002`, `cab_9004`) và chỉ ảnh hưởng điểm cộng. Định sửa: không đếm sự kiện đã bị cờ `su_kien_qua_ngan` hoặc `chong_lan`.
  - `mar_vs_nhan` dùng ngưỡng MAR 0,5 từ số đo trên 12 clip của hai lô, chỉ có 1 đoạn thật (`cab_1008`) để xác nhận; ca nói to hợp lệ có thể bị cờ, nên phải chốt bằng video.
  - Nhận diện tên viết thường dựa vào danh sách họ phổ biến, chưa kiểm trên nhiều dữ liệu.
  - `ear_vs_nhan` cho `cab_1003` 154-171 là lỗi điểm do lóa kính chứ không phải nhãn, người kiểm cần phân biệt (I-018 và I-020).
  - OMS và Bài 3: `pose_dao_lr` trên `cab_1006` 122-188 cờ `thu_tu_doc` có thể gồm cả frame mặt ngửa hợp lệ — cần xem video để phân biệt. `seat_theo_hong` tạo 1 cờ thừa trên lô luyện (img 2, ann=13) chưa xác nhận được nguyên nhân. `ghe_tre_khong_tre` báo cả ghế trẻ trống hợp lệ nên luôn cần mở ảnh mới kết luận.

## 4. Quyết định lô: Release / Hold / Rework
- Quyết định: **Hold** (đề xuất, chốt sau khi B bổ sung OMS). Không Release vì lỗi pháp lý và lỗi nhãn đều còn mở.
- Lý do (dẫn mã issue):
  - Đồng ý và danh tính, chưa xử lý thì không được giao: phiếu đã rút I-001, người tick không hợp lệ I-002, phiếu thiếu ô I-003, phiếu của người khác I-004, thiếu phiếu I-005, I-006; tên, tọa độ, biển số lộ trong manifest I-010 đến I-014.
  - Chia tập: ảnh synthetic ở test I-007, P002 ở cả train và test I-008 (làm số đo model sai).
  - Độ phủ: ô khẩu trang × nắng gắt có 0 clip, hai ô khẩu trang khác thiếu I-009.
  - Nhãn và sự kiện DMS sai trên 7/8 clip: I-015 đến I-025 (sự kiện lệch, thiếu, trùng, đảo; nhãn mắt, gaze, miệng sai).
  - OMS: hai người lớn cùng ghế S5 I-101 (img 3), trẻ ở ghế lái S1 I-102 (img 9), thiếu thuộc tính belt I-103 (img 12), belt=fastened không có mặt nạ diagonal S2 I-104 (img 17), mặt nạ diagonal phủ cổ tay I-105 (img 21), pose đảo trái/phải I-106 (img 23), điểm vừa occluded vừa outside I-107 (img 26), <6 điểm Visible không ghi scope I-108 (img 28), person không có skeleton pose I-109 (img 31).
- Việc phải xong trước khi gửi khách:
  1. Giữ hoặc xóa clip theo I-001 đến I-006 cho đến khi có phiếu hợp lệ; đổi tên file và xóa tọa độ, biển số khỏi ghi chú (I-010 đến I-014).
  2. Sửa chia tập (I-007, I-008) và thu thêm clip cho ô khẩu trang (I-009).
  3. Sửa `events.csv` và nhãn frame (I-015 đến I-025), chạy lại script và xem lại các clip đã sửa.
  4. Sửa nhãn OMS: hai người lớn cùng ghế S5 (I-101), trẻ gán sai ghế lái (I-102), bổ sung thuộc tính belt còn thiếu (I-103), vẽ mặt nạ diagonal cho S2 (I-104), thu gọn mặt nạ diagonal S1 không phủ cổ tay (I-105), sửa pose đảo trái/phải (I-106), sửa điểm vừa occluded vừa outside (I-107), ghi UNCERTAIN_SCOPE cho pose <6 điểm Visible (I-108), bổ sung skeleton pose còn thiếu (I-109).
  5. Chạy lại `python src/kiem_cabin.py lo/CAB-B01 --out ket-qua/report_CAB-B01.csv` và xác nhận không còn cờ mức cao chưa giải thích.
- Ghi chú: tiêu chí Release/Hold/Rework của Day 7 không có trong repo này nên nhóm chọn "Hold" theo nghĩa giữ lại chưa giao khách chờ xử lý phiếu và danh tính. Phần nhãn có thể coi là Rework (trả về sửa) nếu giảng viên phân biệt hai mức.
