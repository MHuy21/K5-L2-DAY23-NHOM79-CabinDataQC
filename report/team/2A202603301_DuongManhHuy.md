# Báo cáo cá nhân · Day 23

- MSSV: 2A202603301
- Họ và tên: Dương Mạnh Huy
- Tên nhóm: NHOM79

## Phần việc và bằng chứng

**Quy tắc đã viết** (mô-đun `src/qc_hoso.py`, `src/qc_dms_su_kien.py`, dùng chung `src/qc_chung.py`; `src/kiem_cabin.py` chỉ gọi lại):

- TODO-1 phiếu đồng ý: thiếu phiếu, mã không tồn tại, phiếu của người khác, phiếu không hợp lệ (đã rút, thiếu ô tick, người tick không phải người tham gia). Chỉ xét clip thật.
- TODO-2 chia tập và ma trận: ảnh synthetic nằm ở test, một người ở cả train và test, ô `<phu_kien>|<light>` dưới 10 clip thật.
- TODO-3 sự kiện so với nhãn frame hai chiều, nhãn ngoài tập giá trị, sự kiện chồng nhau.
- TODO-4 EAR so với nhãn mắt: ngưỡng riêng từng clip (45% trung vị lúc mở) và từng mắt, đoạn tối thiểu 5 frame.
- Tùy chọn: danh tính nâng cao (tên viết thường, tọa độ không có chữ GPS, biển số; không cờ "GPS tắt"), MAR so với nhãn miệng, số sự kiện so với kịch bản.
- Test: `tests/test_qc_hoso_dms.py` (25 test, mỗi quy tắc chính có ca sai và ca đúng). Toàn bộ 59 test của repo đạt.
- Kết quả trên lô luyện CAB-L01: bản khởi đầu precision 26,7%, recall 30,8% (8/26); sau khi làm đủ 7 TODO cùng phần của B là 100% / 100% (26/26) bắt buộc, 40/40 điểm. Số này chỉnh trên lô luyện nên không ngoại suy được.

**Tích hợp:** nối các mô-đun vào `kiem_cabin.py`, bỏ checker thiếu phiếu cơ bản khỏi `main()`, chạy `ket-qua/report_CAB-B01.csv` (69 cờ: hồ sơ 29, DMS 21, OMS 19; chạy hai lần cho kết quả giống nhau).

**Cờ đã kiểm:** mở hết 29 cờ hồ sơ và 14 cờ DMS của phần mình, cộng 7 cờ Bài 3 do mô-đun của B tạo (I-026 đến I-032). Hồ sơ kiểm bằng bảng `phieu_dong_y.csv`, `manifest.csv`, `chia_tap.csv`, `nguoi_tham_gia.csv` (khóa dòng và tên cột ghi trong `ket-qua/issue_list.csv`, I-001 đến I-014). DMS kiểm bằng `xem.py` (đồ thị EAR/MAR, frame vẽ điểm; ảnh `ket-qua/issue/dms_*.png`) và `face_points.csv` (I-015 đến I-032). Kết quả của phần mình: 49 lỗi thật quy về 31 issue lỗi thật, 1 ca hợp lệ (I-032, `thu_tu_doc` ở `cab_1006`, mặt ngửa).

**Ô 4 và issue list:** soạn `report/team/group_report.md`, gộp `ket-qua/issue_list.csv` (47 issue, I-001 đến I-032 của A và I-101 đến I-115 của B, đủ 9 cờ OMS mức cao). Mẫu kiểm tay ngoài cờ: 10 frame DMS ngẫu nhiên (seed 79) và đối chiếu khóa 329 dòng manifest không có cờ: 0 lỗi mới.

## Điều rút ra

Cờ cần kiểm tay nhất là `ear_vs_nhan` ở `cab_1003` frame 154-171 (I-018). EAR mắt trái chỉ 0,03-0,06 trong khi mắt phải 0,2, trông như nhãn `eye=open` sai. Nhưng khi mở frame 160 thì mắt vẫn mở, tròng kính có vệt lóa làm các điểm `mattrai` (14-21) bị xẹp. Vậy lỗi nằm ở điểm Bài 3, không phải ở nhãn: phải sửa điểm chứ không sửa nhãn. Ngược lại ở `cab_1004` frame 92-109 (I-020) EAR thấp ở cả hai mắt nên nhãn mới là lỗi. Phân biệt hai ca này chỉ dựa vào việc đo từng mắt riêng và mở ảnh; nếu chỉ đọc cờ thì sẽ sửa nhầm.

Lỗi có thể bỏ lọt: nhãn `gaze` (mirror, side, cluster) sai so với hướng nhìn thật, nhãn `half` hoặc `open` ở vùng chuyển mà EAR vẫn bình thường, và danh tính nằm ngoài cột `file` và `ghi_chu` (metadata video, chữ trong hình). Mẫu ngoài cờ 0/10 frame chỉ chặn trên khoảng 30% (quy tắc ba, tin cậy 95%) nên chưa đủ để nói lỗi lọt gần 0. Cách xử lý: nếu lô được giữ ở Hold, cần người xem lại bằng video các đoạn chuyển nhãn mắt và gaze trước khi Release.
