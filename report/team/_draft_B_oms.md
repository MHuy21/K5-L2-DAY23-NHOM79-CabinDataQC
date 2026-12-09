# Nháp B · Kết quả kiểm tay OMS (lô CAB-B01)

Bản nháp để chép số liệu sang Ô 4 (`group_report.md`, mục 2 và 3). Xóa ở bước dọn cuối.
Nguồn cờ: `ket-qua/report_CAB-B01.csv` (19 cờ OMS). Ảnh: `python src/xem.py oms lo/CAB-B01 <image_id>`, cắt vào `ket-qua/issue/oms_*.png` và `pose_*.png`.

## 1. Cờ OMS đã mở (mở hết 19/19, không lấy mẫu)
| Quy tắc | Số cờ | Lỗi thật | Hợp lệ | Issue |
|---|---|---|---|---|
| trung_ghe | 1 | 1 | 0 | I-101 |
| tre_ghe_lai | 1 | 1 | 0 | I-102 |
| thieu_thuoc_tinh | 1 | 1 | 0 | I-103 |
| thieu_mat_na | 1 | 1 | 0 | I-104 |
| mat_na_phu_tay | 1 | 1 | 0 | I-105 |
| pose_dao_lr | 1 | 1 | 0 | I-106 |
| pose_occ_out | 1 | 1 | 0 | I-107 |
| pose_thieu_scope | 1 | 1 | 0 | I-108 |
| thieu_pose | 1 | 1 | 0 | I-109 |
| ghe_tre_lech | 1 | 1 | 0 | I-110 |
| seat_theo_hong | 3 | 3 | 0 | I-101 (ann 18), I-110 (ann 107), I-111 (ann 246) |
| belt_khong_can_cu | 1 | 1 | 0 | I-112 |
| ghe_tre_khong_tre | 5 | 1 | 4 | I-113 (thật), I-114, I-115 (hợp lệ; ảnh 18 và 37 cùng loại) |
| **Tổng** | **19** | **15** | **4** | 15 dòng I-101 đến I-115 |

- Cả 9 cờ bắt buộc mức cao đều là lỗi thật. Precision OMS ước lượng: 15/19 = 79%, và chỉ có 4 cờ hợp lệ, toàn bộ là `ghe_tre_khong_tre` mức thấp (ghế trẻ em trống).
- Ba cặp cờ trùng nguyên nhân gộp thành một issue: ảnh 3 (`trung_ghe` + `seat_theo_hong`, ann 18), ảnh 15 (`ghe_tre_lech` + `seat_theo_hong`, ann 107). Ảnh 38 chỉ có `seat_theo_hong`.
- `thieu_mat_na` ảnh 17 nhìn thấy dải dây tối ngay trong ảnh nhưng không có mặt nạ, nên là thiếu nhãn thật, không phải `belt` gán sai.

## 2. Mẫu kiểm tay ngoài cờ
Chọn ngẫu nhiên (seed 79) 6 trong 23 ảnh không có cờ nào (ảnh có cờ: 3, 9, 10, 12, 15, 17, 18, 21, 23, 26, 28, 31, 33, 36, 37, 38, 39). Được ảnh 6, 7, 11, 19, 24, 32. Thêm ảnh 14 làm ca hợp lệ đối chứng. Mở từng ảnh bằng `xem.py oms`:

| Ảnh | Nội dung | Kết quả |
|---|---|---|
| 6 | Chỉ có một `item` ở S4, không có người | khớp, không lỗi |
| 7 | Người lớn S3 bế trẻ (hai hộp person cùng S3, adult + child) | khớp. Ca bế trẻ hợp lệ, `trung_ghe` đúng khi không cờ |
| 11 | Đủ 5 người lớn S1-S5, mỗi người một dây chéo và dây hông | khớp |
| 19 | Hai người S1 và S5 | khớp |
| 24 | Hai người S1 và S2 | khớp |
| 32 | Hai người lớn S1, S3 và một trẻ S5 không ngồi ghế trẻ em | khớp, không có child_seat nào nên không áp quy tắc ghế trẻ em |
| 14 | Trẻ S4 trong ghế trẻ em #101 | khớp. Ca ghế trẻ em có trẻ hợp lệ, không bị cờ `ghe_tre_khong_tre` |

Kết quả: 7 ảnh mở tay, **0 lỗi mới**. Ước lượng lỗi lọt phần OMS ≈ 0, nhưng 0/6 ảnh chỉ chặn trên khoảng 39% (quy tắc ba, tin cậy 95%) nên chưa đủ chắc.

## 3. Điều script và kiểm tay không thấy được
1. Chỉ nhìn ảnh bằng mắt, không đo độ chặt của hộp (box lỏng, box thiếu một phần cơ thể). Ảnh 28 (ann 194) hộp chỉ bao đầu, nhưng được nhận ra nhờ luật pose chứ không nhờ kiểm hộp.
2. `belt=unknown` hay `not_fastened` đúng hay sai phụ thuộc cảnh thật, luật chỉ kiểm khi nhãn là `fastened`.
3. Sai lệch pose nhỏ hơn khoảng cách giữa các điểm vẫn giữ đúng thứ tự trái/phải. Ảnh 38 (ann 246) có hình dáng pose khác thường nhưng đã bị bắt vì lỗi seat, không phải nhờ luật pose.
4. `ghe_tre_khong_tre` không phân biệt được ghế trống và thiếu nhãn trẻ, nên 4/5 cờ là ghế trống hợp lệ. Luôn cần mở ảnh.
