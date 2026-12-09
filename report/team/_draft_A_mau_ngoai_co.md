# Nháp A · Mẫu kiểm tay ngoài cờ (hồ sơ + DMS, lô CAB-B01)

Bản nháp để A chép số liệu sang Ô 4 (`group_report.md`, mục 2 và 3). Xóa ở bước dọn cuối.
Nguồn cờ: script trên nhánh `feat/a-hoso-dms`, chạy với checker thiếu phiếu cơ bản đã bỏ (như sẽ làm ở C13).
Tái tạo: ảnh dùng `python src/xem.py dms lo/CAB-B01 <clip> <frame>`.

## 1. Quy mô cờ của phần A
| Phần | Số mục quét | Số cờ | Ghi chú |
|---|---|---|---|
| Hồ sơ | 354 dòng manifest | 29 cờ trên 25 dòng manifest + ma trận + người | 329 dòng manifest không có cờ nào |
| DMS | 8 clip, 2.880 frame | 14 cờ có vị trí | 465 frame nằm trong đoạn bị cờ, 2.415 frame ngoài cờ; 7/8 clip có ít nhất một cờ |

## 2. Mẫu DMS ngoài cờ (mở ảnh từng frame)
Chọn ngẫu nhiên (seed 79) 10 frame, mỗi frame cách mọi đoạn bị cờ của clip ít nhất 5 frame, lấy ít nhất một frame mỗi clip (thêm 2 frame ở `cab_1006` và `cab_1002`). `cab_1006` là clip duy nhất không có cờ nào.

| Clip | Frame | Nhãn hiển thị | Kết quả |
|---|---|---|---|
| cab_1001 | 37 | eye=open mouth=closed head=front gaze=road | khớp hình, điểm đúng chỗ |
| cab_1002 | 16 | như trên | khớp |
| cab_1002 | 112 | như trên (ảnh đêm IR) | khớp |
| cab_1003 | 206 | như trên (kính) | khớp, điểm mắt không lệch |
| cab_1004 | 348 | như trên (đêm IR) | khớp |
| cab_1005 | 83 | eye=open mouth=talk head=front gaze=road | khớp |
| cab_1006 | 79 | eye=open mouth=closed head=front gaze=road | nghi ngờ đầu đã ngẩng; **loại**: hộp mặt cao 222 như các frame front, nhãn đổi sang up đúng frame 119 khi hộp mặt co lại |
| cab_1006 | 123 | head=up | khớp (hộp mặt co ~22%) |
| cab_1007 | 125 | mouth=occluded (khẩu trang) | khớp, điểm môi Occluded đúng |
| cab_1008 | 315 | eye=open mouth=closed head=front gaze=road | khớp |

Kết quả: 10 mục mở tay, **0 lỗi**.

## 3. Kiểm thêm bằng số, ngoài các quy tắc của script
- **Hộp mặt so với nhãn** (cả 2.880 frame): chiều cao hộp mặt phình > 5% đúng ở các đoạn há miệng. `cab_1001` 44-105 và 224-290 (nhãn yawn 46-103, 226-288), `cab_1004` 204-275 (nhãn yawn 206-273), `cab_1008` 124-175 (không có nhãn yawn, đã cờ I-023). Không clip nào khác có đoạn phình mà thiếu nhãn yawn: không thấy ngáp bị bỏ sót ngoài `cab_1008`.
- Hộp mặt co ~22% đúng khi head=up (`cab_1006` 119-190). Với head=down/right hộp mặt không đổi, nên phép kiểm này **không** xác nhận được các đoạn đó.
- Nhãn head và gaze cùng đoạn khớp nhau: nhìn điện thoại luôn đi với head=down (`cab_1002` 120-269, `cab_1008` 30-99 và 200-274), `cab_1005` gaze=side cùng head=right (330-354), `cab_1006` gaze=cluster cùng head=down (260-289).
- Chỉ có `cab_1007` bật `can_review` (4 frame: 0, 97, 194, 291). Không cờ vì đây là hàng chờ, không phải lỗi.

## 4. Hồ sơ ngoài cờ
Đối chiếu toàn bộ 354 dòng, không lấy mẫu:
- Không trùng file; mọi `person_id`, `scenario` trong manifest tồn tại trong `nguoi_tham_gia.csv` và `kich_ban.csv`; `manifest` và `chia_tap` cùng tập 354 file.
- 56 người thật có đúng 56 phiếu, không người nào có hai phiếu; mọi phiếu thuộc `v2`; mọi người tham gia từ 18 tuổi (không cần người giám hộ tick).
- Synthetic: 54 ảnh `.png`, không có `consent_id`; 51 ảnh ở train, 3 ảnh ở test (đã cờ I-007).
- Kết quả: **0 lỗi mới** ngoài các cờ đã có.

## 5. Điều chưa xác định (ghi vào mục "phần có thể bỏ lọt" của Ô 4)
1. Cột `light` trong manifest thường khác `dieu_kien` của kịch bản (ví dụ DMS-02 đêm IR nhưng 10/23 clip ghi `ngay`; DMS-08 trong hầm nhưng chỉ 4/25 ghi `ham`). Đề không định nghĩa quy tắc này và dữ liệu phân bố đều nên có vẻ do thiết kế ma trận, không phải lỗi. Cần hỏi nhóm thu. Ảnh đã xem khớp `light` đã ghi (`cab_1004` và `cab_1002` tối vì đêm IR, `cab_1001` và `cab_1003` sáng vì ban ngày).
2. Cỡ mẫu nhỏ: 0 lỗi trên 10 frame chỉ cho cận trên khoảng 30% theo quy tắc ba (3/n) ở mức tin cậy 95%, nên không đủ để khẳng định tỷ lệ lỗi lọt thấp. Phép kiểm bằng số ở mục 3 phủ cả 2.880 frame nhưng chỉ cho tín hiệu về miệng và đầu ngẩng.
3. Script và phép kiểm tay đều **không** thấy được: sai số điểm Bài 3 nhỏ hơn 10% bề rộng mặt mà không làm EAR/MAR lệch, nhãn `half` hay `open` ở vùng chuyển mà EAR vẫn bình thường, nhãn gaze (mirror, side, cluster) sai so với hướng nhìn thật, độ chính xác hộp mặt.
4. Phiếu `C045` đã không hợp lệ nên 4 clip của P045 (một người đeo khẩu trang) làm số đếm ô ma trận `khau_trang` lạc quan hơn thực tế.
