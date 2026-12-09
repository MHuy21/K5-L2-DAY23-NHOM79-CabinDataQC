# Nhóm Day 23 · Cabin Data QC

- Tên nhóm: NHOM79
- Level/lớp: L2
- URL fork public: [github.com/MHuy21/K5-L2-DAY23-NHOM79-CabinDataQC.git](https://github.com/MHuy21/K5-L2-DAY23-NHOM79-CabinDataQC.git)

| MSSV        | Họ và tên          | Phần việc                                                                                                                    | Người kiểm chéo |
| ----------- | ------------------ | ---------------------------------------------------------------------------------------------------------------------------- | --------------- |
| 2A202603301 | Dương Mạnh Huy (A) | Hồ sơ (TODO-1, 2) và DMS sự kiện/EAR (TODO-3, 4); tùy chọn: danh tính nâng cao, MAR/kịch bản; Ô 4; gộp issue list; soát fork | B               |
| 2A202603307 | Phạm Minh Quân (B) | Bài 3 (TODO-5), mặt nạ dây (TODO-6), pose (TODO-7); tùy chọn: OMS nâng cao, vị trí Bài 3; prompt AI; kiểm cờ OMS mức cao     | A               |

| Việc                           | Người phụ trách                                                                      | Bằng chứng                                                     |
| ------------------------------ | ------------------------------------------------------------------------------------ | -------------------------------------------------------------- |
| Setup và tích hợp script       | A (nối mô-đun, bỏ checker cơ bản, chạy report cuối); B chạy lại độc lập để đối chiếu | `src/qc_chung.py`, `src/qc_*.py`, `ket-qua/report_CAB-B01.csv` |
| Đối chiếu cờ DMS, OMS và hồ sơ | A: hồ sơ + DMS; B: OMS + pose + Bài 3                                                | `ket-qua/issue_list.csv`, `ket-qua/issue/`                     |
| Tổng hợp Ô 4 và quyết định lô  | A (B bổ sung phần OMS)                                                               | `report/team/group_report.md`                                  |
| Soát fork và hồ sơ nộp         | A soát phần của B, B soát phần của A                                                 | danh sách tệp theo `SUBMISSION.md`                             |
