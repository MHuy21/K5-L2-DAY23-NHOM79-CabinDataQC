# Báo cáo cá nhân · Day 23

- MSSV: 2A202603307
- Họ và tên: Phạm Minh Quân
- Tên nhóm: NHOM79

## Phần việc và bằng chứng

**Quy tắc đã viết** (mô-đun `src/qc_bai3.py`, `src/qc_oms.py`; `src/kiem_cabin.py` chỉ gọi lại, dùng chung `src/qc_chung.py`):

- TODO-5 cấu trúc Bài 3: trùng `point_id` trong cùng (clip, frame), skeleton thiếu hẳn, điểm vừa occluded vừa outside, đảo trái/phải theo ảnh (trung bình x của `mattrai`/`longmaytrai` phải nhỏ hơn `matphai`/`longmayphai`), gộp frame liền nhau bằng `gop_frame`.
- TODO-6 mặt nạ dây: `belt=fastened` mà ghế không có mặt nạ `part=diagonal` (bỏ qua người bị che; lấy ghế theo trung điểm hông khi seat dán sai để khỏi cờ nhầm), cổ tay Visible (điểm 10, 11) nằm trong mặt nạ diagonal, hai mặt nạ diagonal trùng quá 30% diện tích mặt nạ nhỏ hơn (raster polygon bằng PIL và numpy).
- TODO-7 pose: person không có dòng nào trong `pose_points`, điểm vừa occluded vừa outside, dưới 6 điểm Visible mà thiếu `UNCERTAIN_SCOPE`, đảo trái/phải theo ảnh cho vai (6/7) và hông (12/13). Không kiểm cổ tay vì khoanh tay là hợp lệ.
- Tùy chọn: vị trí Bài 3 (`diem_ngoai_hop`, `nhay_diem`, `thu_tu_doc` mức thấp) và OMS nâng cao (`seat_theo_hong`, `belt_khong_can_cu`, `ghe_tre_lech`, `ghe_tre_khong_tre` mức thấp).
- Test: `tests/test_qc_bai3_oms.py`, 26 test, mỗi quy tắc chính có 5 ca sai ra đúng 5 cờ và 5 ca đúng ra 0 cờ. Toàn bộ 59 test của repo đạt.
- Kết quả trên lô luyện CAB-L01: bản khởi đầu precision 26,7%, recall 30,8% (8/26); sau khi làm đủ 7 TODO cùng phần của A là 100%/100% (26/26) bắt buộc, 40/40 điểm. Luật được chỉnh trên đúng lô này nên không ngoại suy được sang lô chấm.

**Prompt AI:** `ket-qua/prompt_ai.md` cho quy tắc `pose_dao_lr` (TODO-7), đủ 4 phần, chỉ dán schema và dữ liệu giả danh hóa. 5 ca sai ra 5/5 cờ, 5 ca đúng ra 0 cờ (lớp `Todo7PoseTest`). AI viết đúng hướng nhưng phải sửa tay 3 chỗ: ngưỡng `>` thành `>=` (x bằng nhau cũng sai), lọc `outside == "0"` (tránh ép float trên tọa độ rỗng), và dùng `.get()` thay vì truy cập trực tiếp điểm có thể thiếu.

**Tích hợp:** chạy lại `ket-qua/report_CAB-B01.csv` độc lập để đối chiếu với bản của A; hai lần chạy cho kết quả giống nhau (69 cờ: hồ sơ 29, DMS 21, OMS 19).

**Cờ đã kiểm:** mở hết 19 cờ OMS của phần mình bằng `xem.py` (ảnh `ket-qua/issue/oms_*.png`, `pose_*.png`) và đối chiếu lại bằng số trên `instances_default.json` và `pose_points.csv`, gộp thành 15 issue (I-101 đến I-115, cột `ma_issue` dùng dải I-1xx để không trùng phần A). 9 cờ OMS mức cao đều có issue: hai người lớn cùng ghế S5 (I-101, ảnh 3), trẻ ở ghế lái (I-102, ảnh 9), thiếu thuộc tính belt (I-103, ảnh 12), `belt=fastened` không có mặt nạ diagonal (I-104, ảnh 17), mặt nạ diagonal phủ cổ tay điểm 10 (I-105, ảnh 21), pose đảo trái/phải cả vai lẫn hông (I-106, ảnh 23: x(7)=391,1 > x(6)=219,1), điểm vừa occluded vừa outside (I-107, ảnh 26), dưới 6 điểm Visible mà scope rỗng (I-108, ảnh 28), person không có skeleton pose (I-109, ảnh 31). Mức trung bình: seat lệch so với hông (I-110, I-111), belt không có căn cứ nhìn thấy (I-112), thiếu nhãn trẻ trong ghế trẻ em (I-113).

**Ca hợp lệ đối chứng:** 4 cờ `ghe_tre_khong_tre` là ghế trẻ em trống (I-114 ảnh 10, I-115 ảnh 39, cùng loại ở ảnh 18 và ảnh 37), giữ nguyên không sửa. Mẫu kiểm tay ngoài cờ: 6 trong 23 ảnh không có cờ (seed 79: ảnh 6, 7, 11, 19, 24, 32) cộng ảnh 14, không thấy lỗi mới; ảnh 7 là bế trẻ (hai hộp person cùng S3) và ảnh 14 là trẻ trong ghế trẻ em, cả hai không bị cờ đúng như mong muốn. Cỡ mẫu nhỏ, 0/7 ảnh chỉ chặn trên khoảng 39% (quy tắc ba, tin cậy 95%).

**Báo cáo nhóm:** viết phần OMS cho mục 1–3 của `report/team/group_report.md` (rủi ro lọt và quy tắc còn báo nhầm).

## Điều rút ra

Cờ cần kiểm tay nhất là `ghe_tre_khong_tre`. Luật chỉ biết ghế trẻ em nào không có nhãn person trẻ, không phân biệt được ghế trống thật với ghế có trẻ mà bị thiếu nhãn. Trên CAB-B01, 5 cờ thì 4 là ghế trống hợp lệ (I-114, I-115 và hai ảnh cùng loại) và chỉ 1 là lỗi thật (I-113, ảnh 36, trong ghế #237 thấy rõ đầu và thân trẻ nhưng không có box person). Trên lô luyện nó cũng cờ nhầm ghế trống CAB-L01-029. Kết luận chỉ có sau khi mở ảnh; nếu sửa theo cờ thì sẽ thêm nhãn trẻ vào ghế trống.

Lỗi có thể bỏ lọt: box lỏng (người ngồi đúng ghế nhưng bbox quá rộng hoặc hẹp), nhãn `belt=unknown` đúng hay sai (phụ thuộc góc che khuất thật), và sai lệch điểm pose nhỏ hơn khoảng cách giữa các điểm liền kề mà không làm L/R đổi chiều. Script không có tín hiệu nào cho ba loại này. Ngoài ra `seat_theo_hong` tạo thêm 1 cờ trên lô luyện không khớp đáp án mà chưa xác định được nguyên nhân, nên luật này cần xem lại trước khi tin số của nó.
