# Nhờ trợ lý AI viết quy tắc kiểm — `pose_dao_lr` (Bài 4 · Day 23)

## 1. Dữ liệu vào

Tệp `oms/pose_points.csv` (một dòng mỗi điểm):

| Cột | Kiểu | Mô tả |
|---|---|---|
| `image_id` | int | ID ảnh OMS |
| `person_ann_id` | int | ID annotation person trong COCO |
| `point` | int (1–17) | Số hiệu điểm theo Human Pose 17 |
| `x`, `y` | float hoặc rỗng | Toạ độ pixel (gốc trên-trái) |
| `occluded` | "0"/"1" | Điểm bị che |
| `outside` | "0"/"1" | Điểm nằm ngoài ảnh (toạ độ luôn rỗng) |
| `scope` | chuỗi | "UNCERTAIN_SCOPE" hoặc rỗng |

Quy ước trái/phải (guideline Bài 4): **L = số lẻ = bên trái ảnh; R = số chẵn = bên phải ảnh.** Vì camera nhìn thẳng vào người, vai trái thật ở bên phải ảnh. x tăng từ trái sang phải ảnh, nên điểm L hợp lệ có x **nhỏ hơn** điểm R.

Các cặp cần kiểm: **vai (6 = R, 7 = L)** và **hông (12 = R, 13 = L)**. Không kiểm cổ tay (10/11): khoanh tay là hợp lệ.

## 2. Quy tắc (chép từ guideline)

Cờ `pose_dao_lr` (mức `cao`) khi:
- `x(điểm 7) >= x(điểm 6)` — vai_L không nằm bên trái vai_R, **hoặc**
- `x(điểm 13) >= x(điểm 12)` — hang_L không nằm bên trái hang_R.

Chỉ so điểm nào không phải Outside (`outside == "0"` và `x != ""`). Nếu thiếu một trong hai điểm của cặp thì bỏ qua cặp đó. Mỗi person chỉ cần một cờ dù cả hai cặp đều sai.

## 3. Kết quả ra

Thêm dòng vào `ket-qua/report_CAB-B01.csv`:

```
phan,doi_tuong,vi_tri,quy_tac,muc,bai,chi_tiet
oms,<image_id>,ann=<person_ann_id>,pose_dao_lr,cao,Bài 4,điểm 7(L) x=<x7> >= điểm 6(R) x=<x6>
```

## 4. Ràng buộc

Chỉ thư viện chuẩn (`csv`, `collections`). Dưới 15 dòng mỗi hàm. Không đọc ảnh.

---

## Prompt đã gửi AI (rút gọn, dữ liệu đã giả danh hoá)

```
Viết hàm Python kiểm đảo trái/phải pose Bài 4 cho ảnh OMS cabin.
Đọc pose_points.csv (các cột: image_id, person_ann_id, point, x, y, occluded, outside).
Quy tắc: L = số lẻ = trái ảnh, x(L) phải < x(R).
Kiểm cặp vai (6=R, 7=L) và hông (12=R, 13=L). Không kiểm cổ tay.
Chỉ so điểm không Outside. Mỗi person ra tối đa 1 cờ.
```

---

## 5 ca SAI → phải ra đúng 5 cờ `pose_dao_lr`

| Ca | person_ann_id | x(pt6=vai_R) | x(pt7=vai_L) | x(pt12=hông_R) | x(pt13=hông_L) | Lý do sai |
|---|---|---|---|---|---|---|
| 1 | 160 | 219.1 | 391.1 | 247.9 | 359.5 | vai và hông đều đảo |
| 2 | 201 (giả) | 300.0 | 500.0 | — | — | chỉ vai đảo, hông thiếu |
| 3 | 202 (giả) | — | — | 280.0 | 420.0 | chỉ hông đảo, vai thiếu |
| 4 | 203 (giả) | 350.0 | 350.0 | 350.0 | 350.0 | x bằng nhau = không L < R |
| 5 | 204 (giả) | 400.0 | 600.0 | 400.0 | 600.0 | cả hai cặp đảo |

Kết quả chạy test: **5/5 cờ**. Xem `tests/test_qc_bai3_oms.py` lớp `Todo7PoseTest.test_pose_dao_lr_five_wrong`.

## 5 ca ĐÚNG → phải ra 0 cờ

| Ca | person_ann_id | Mô tả | Lý do hợp lệ |
|---|---|---|---|
| 1 | 157 | ann=157 img 23, S1 | x(7)=... < x(6)=... hợp lệ |
| 2 | 101 (giả) | khoanh tay | cổ tay (10/11) bắt chéo nhưng không kiểm cổ tay |
| 3 | 102 (giả) | vai R nằm ngoài ảnh | outside=1 → bỏ qua cặp vai, hông hợp lệ |
| 4 | 103 (giả) | thiếu điểm hông | không đủ điểm để so → không cờ |
| 5 | 104 (giả) | x(7)=580 < x(6)=700 | trái ảnh < phải ảnh, đúng quy ước |

Kết quả chạy test: **0 cờ**. Xem `tests/test_qc_bai3_oms.py` lớp `Todo7PoseTest.test_pose_dao_lr_five_right`.

---

## Chỗ phải sửa code AI viết

AI viết đúng logic nhưng mắc 3 lỗi phải sửa tay:

1. **Dùng ngưỡng `x_L > x_R` thay vì `x_L >= x_R`**: trường hợp x bằng nhau cũng là sai (không có độ lệch trái/phải) nhưng AI không cờ. Sửa thành `>=`.
2. **Không lọc `outside == "0"`**: AI so cả điểm đã đánh dấu Outside (toạ độ rỗng hoặc không đáng tin) gây lỗi `ValueError` khi ép float. Thêm điều kiện `pt["outside"] == "0" and pt["x"] != ""`.
3. **Không xử lý thiếu điểm trong từng cặp**: AI dùng `pose[ann_id][6]` trực tiếp, gây `KeyError` khi điểm không tồn tại. Phải dùng `.get()` và bỏ qua cặp nếu thiếu một điểm.
