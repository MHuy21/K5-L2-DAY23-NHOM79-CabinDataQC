"""Tests for the Bài 3 + OMS rules (member B): qc_bai3, qc_oms.

Mỗi quy tắc bắt buộc có 5 dòng sai (đủ 5 cờ) và 5 dòng đúng (0 cờ), gồm các ca bẫy trong đáp án luyện:
khẩu trang Outside, khoanh tay, người bị che, ghế trẻ em có/không có trẻ.
Các quy tắc tùy chọn có ít ca hơn nhưng vẫn có ca sai và ca hợp lệ đối chứng.
"""

import sys
import unittest
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import qc_bai3
import qc_oms
from cabin_chuan import SKELETON


def run(rule, lot):
    flags = []

    def flag(phan, doi_tuong, vi_tri, quy_tac, muc, bai, chi_tiet):
        flags.append((phan, doi_tuong, vi_tri, quy_tac, muc))

    rule(lot, flag)
    return flags


def rules(flags):
    return [f[3] for f in flags]


# ---------------------------------------------------------------------------
# Bài 3 — khuôn mặt 50 điểm
# ---------------------------------------------------------------------------
HOP = (100, 100, 300, 300)                       # hộp mặt 200 x 200
SKEL_CUA = {p: s for s, ps in SKELETON.items() for p in ps}


def xy(pid):
    """Mặt bình thường: mày < mũi < miệng theo chiều dọc; trái ảnh có x nhỏ hơn phải ảnh."""
    if pid < 5:
        return 130 + pid * 10, 130                 # longmaytrai
    if pid < 10:
        return 230 + (pid - 5) * 10, 130           # longmayphai
    if pid < 14:
        return 200, 160 + (pid - 10) * 10          # songmui
    if pid < 22:
        return 140 + (pid - 14) * 3, 150           # mattrai
    if pid < 30:
        return 240 + (pid - 22) * 3, 150           # matphai
    if pid < 42:
        return 170 + (pid - 30) * 5, 240           # moingoai
    return 180 + (pid - 42) * 5, 240               # moitrong


def khung(clip, frame, dx=0, dy=0):
    rows = []
    for pid in range(50):
        x, y = xy(pid)
        rows.append({"clip": clip, "frame": str(frame), "group": "F1", "skeleton": SKEL_CUA[pid],
                     "point_id": str(pid), "x": f"{x + dx:.1f}", "y": f"{y + dy:.1f}",
                     "occluded": "0", "outside": "0"})
    return rows


def sua(rows, pids, **gia_tri):
    for r in rows:
        if int(r["point_id"]) in pids:
            r.update(gia_tri)
    return rows


def dich(rows, skeleton, dx=0.0, dy=0.0):
    for r in rows:
        if r["skeleton"] == skeleton and r["x"] != "":
            r["x"] = f"{float(r['x']) + dx:.1f}"
            r["y"] = f"{float(r['y']) + dy:.1f}"
    return rows


def lo_moi():
    return {"diem": defaultdict(list), "frames": {}}


def them(lot, rows, hop=HOP):
    clip, frame = rows[0]["clip"], int(rows[0]["frame"])
    lot["diem"][(clip, frame)] = rows
    if hop is not None:
        lot["frames"].setdefault(clip, []).append(
            {"clip": clip, "frame": str(frame), "face_x1": str(hop[0]), "face_y1": str(hop[1]),
             "face_x2": str(hop[2]), "face_y2": str(hop[3])})
    return lot


def lo_mot_frame_moi_clip(*cac_khung):
    lot = lo_moi()
    for i, rows in enumerate(cac_khung):
        for r in rows:
            r["clip"] = f"c{i}"
        them(lot, rows)
    return lot


class Todo5StructureTest(unittest.TestCase):
    def test_five_wrong_frames_give_five_flags(self):
        trung = khung("x", 0) + [khung("x", 0)[20]]                                 # point_id 20 lặp
        thieu = [r for r in khung("x", 0) if r["skeleton"] != "songmui"]            # mất cả songmui
        occ_out = sua(khung("x", 0), {33}, occluded="1", outside="1", x="", y="")
        dao_mat = dich(khung("x", 0), "mattrai", dx=150)                            # mắt trái ảnh nằm bên phải
        dao_may = dich(khung("x", 0), "longmaytrai", dx=150)
        flags = run(qc_bai3.todo5, lo_mot_frame_moi_clip(trung, thieu, occ_out, dao_mat, dao_may))
        self.assertEqual([(f[1], f[3]) for f in flags],
                         [("c0", "trung_point_id"), ("c1", "thieu_skeleton"), ("c2", "occ_va_out"),
                          ("c3", "dao_trai_phai"), ("c4", "dao_trai_phai")])
        self.assertTrue(all(f[0] == "dms" and f[2] == "0-0" for f in flags))

    def test_five_right_frames_give_no_flags(self):
        khau_trang = sua(khung("x", 0), set(range(30, 50)), outside="1", x="", y="")   # môi Outside, không Occluded
        mat_che = sua(khung("x", 0), set(range(14, 30)), occluded="1")                 # mắt bị che (lóa kính)
        quay_mat = sua(khung("x", 0), set(range(5, 10)), outside="1", x="", y="")      # một bên lông mày ra ngoài
        mat_phai_ra = sua(khung("x", 0), set(range(22, 30)), outside="1", x="", y="")  # thiếu điểm để so trái/phải
        flags = run(qc_bai3.todo5, lo_mot_frame_moi_clip(khung("x", 0), khau_trang, mat_che, quay_mat, mat_phai_ra))
        self.assertEqual(flags, [])

    def test_consecutive_frames_merge_into_segments(self):
        lot = lo_moi()
        for f in (10, 11, 12, 20):
            them(lot, sua(khung("c", f), {33}, occluded="1", outside="1", x="", y=""))
        them(lot, khung("c", 13))
        flags = run(qc_bai3.todo5, lot)
        self.assertEqual([(f[2], f[3]) for f in flags], [("10-12", "occ_va_out"), ("20-20", "occ_va_out")])


class Bai3PositionTest(unittest.TestCase):
    def test_diem_ngoai_hop_flags_points_beyond_margin(self):
        sai = [sua(khung("x", 0), {12}, x="40", y="200"),      # lệch trái 60
               sua(khung("x", 0), {5}, x="200", y="400"),      # lệch xuống 100
               sua(khung("x", 0), {44}, x="380", y="240")]     # lệch phải 80
        flags = run(qc_bai3.tuychon_bai3_vi_tri, lo_mot_frame_moi_clip(*sai))
        self.assertEqual([f[3] for f in flags if f[3] == "diem_ngoai_hop"], ["diem_ngoai_hop"] * 3)

    def test_diem_ngoai_hop_valid_cases_give_no_flags(self):
        sat_mep = sua(khung("x", 0), {12}, x="95", y="200")                    # trong 5% bề rộng mặt
        outside = sua(khung("x", 0), {12}, x="40", y="200", outside="1")       # đã đánh dấu Outside
        trong = sua(khung("x", 0), {12}, x="", y="", outside="1")
        lot = lo_mot_frame_moi_clip(khung("x", 0), sat_mep, outside, trong)
        flags = run(qc_bai3.tuychon_bai3_vi_tri, lot)
        self.assertNotIn("diem_ngoai_hop", rules(flags))

    def test_nhay_diem_flags_a_skeleton_jump(self):
        lot = lo_moi()
        them(lot, khung("a", 0))
        them(lot, dich(khung("a", 1), "mattrai", dx=30))        # 15% bề rộng mặt
        them(lot, khung("a", 2))
        them(lot, khung("b", 0))
        them(lot, dich(khung("b", 1), "songmui", dy=-30))
        flags = [f for f in run(qc_bai3.tuychon_bai3_vi_tri, lot) if f[3] == "nhay_diem"]
        self.assertEqual([(f[1], f[2]) for f in flags], [("a", "1-2"), ("b", "1-1")])

    def test_nhay_diem_ignores_valid_motion(self):
        lot = lo_moi()
        # cả mặt tịnh tiến cùng hộp mặt (đổi tư thế đầu): vị trí tương đối không đổi
        them(lot, khung("a", 0))
        them(lot, khung("a", 1, dx=40), hop=(140, 100, 340, 300))
        # rung nhẹ 3px
        them(lot, khung("b", 0))
        them(lot, dich(khung("b", 1), "mattrai", dx=3))
        # nhảy xa nhưng các frame không liền nhau
        them(lot, khung("c", 0))
        them(lot, dich(khung("c", 5), "mattrai", dx=30))
        # frame bị đảo trái/phải: đã có cờ dao_trai_phai, không báo thêm nhảy điểm
        them(lot, khung("d", 0))
        them(lot, dich(khung("d", 1), "mattrai", dx=150))
        flags = [f for f in run(qc_bai3.tuychon_bai3_vi_tri, lot) if f[3] == "nhay_diem"]
        self.assertEqual(flags, [])

    def test_thu_tu_doc_is_low_level_and_skips_missing_mouth(self):
        mui_tren_mat = dich(khung("x", 0), "songmui", dy=-60)
        mieng_tren_mui = dich(dich(khung("x", 0), "moingoai", dy=-100), "moitrong", dy=-100)
        flags = run(qc_bai3.tuychon_bai3_vi_tri, lo_mot_frame_moi_clip(mui_tren_mat, mieng_tren_mui))
        self.assertEqual([(f[3], f[4]) for f in flags if f[3] == "thu_tu_doc"], [("thu_tu_doc", "thap")] * 2)
        khau_trang = sua(khung("x", 0), set(range(30, 50)), outside="1", x="", y="")
        flags = run(qc_bai3.tuychon_bai3_vi_tri, lo_mot_frame_moi_clip(khung("x", 0), khau_trang))
        self.assertNotIn("thu_tu_doc", rules(flags))


# ---------------------------------------------------------------------------
# OMS — nhãn COCO + pose
# ---------------------------------------------------------------------------
TEN = {1: "person", 2: "child_seat", 3: "item", 4: "seatbelt"}
VUNG = {"S1": [770, 430, 1190, 800], "S2": [90, 430, 510, 800], "S3": [830, 120, 1100, 400],
        "S4": [530, 120, 750, 400], "S5": [180, 120, 450, 400]}
Y_POSE = {1: 100, 2: 100, 3: 100, 4: 100, 5: 100, 6: 200, 7: 200, 8: 280, 9: 280, 10: 340, 11: 340,
          12: 360, 13: 360, 14: 440, 15: 440, 16: 520, 17: 520}


def chu_nhat(x1, y1, x2, y2):
    return [x1, y1, x2, y1, x2, y2, x1, y2]


def nguoi(aid, img, seat, belt="fastened", age="adult", occluded=False, bbox=(0, 0, 100, 200)):
    return {"id": aid, "image_id": img, "category_id": 1, "bbox": list(bbox), "segmentation": [],
            "attributes": {"seat": seat, "age": age, "belt": belt, "can_review": False, "occluded": occluded}}


def day(aid, img, part, seat, hinh=None):
    return {"id": aid, "image_id": img, "category_id": 4, "bbox": [0, 0, 0, 0],
            "segmentation": [hinh] if hinh else [], "attributes": {"part": part, "seat": seat, "occluded": False}}


def ghe_tre(aid, img, seat, bbox=(596.6, 175.4, 86.8, 155.0)):
    return {"id": aid, "image_id": img, "category_id": 2, "bbox": list(bbox), "segmentation": [],
            "attributes": {"seat": seat, "occluded": False}}


def tu_the(cx=640, sua_diem=None, scope="", bo=()):
    """17 điểm Visible, số lẻ (L) nằm bên trái ảnh. Trung điểm hông ở (cx, 360)."""
    d = {}
    for p, y in Y_POSE.items():
        if p in bo:
            continue
        x = cx if p == 1 else (cx - 60 if p % 2 == 1 else cx + 60)
        d[p] = {"point": str(p), "x": str(x), "y": str(y), "occluded": "0", "outside": "0", "scope": scope}
    for p, kv in (sua_diem or {}).items():
        d[p].update(kv)
    return d


def chi_con_visible(giu, scope="", cx=640):
    """Chỉ các điểm trong `giu` Visible, còn lại Outside (không có toạ độ). Vẫn đủ 17 dòng."""
    kv = {p: {"x": "", "y": "", "outside": "1"} for p in Y_POSE if p not in giu}
    return tu_the(cx, kv, scope)


def lo_oms(anns, pose=None):
    anh = defaultdict(list)
    for a in anns:
        anh[a["image_id"]].append(a)
    return {"ten_lop": TEN, "anh": anh, "pose": pose or {}, "vung_ghe": VUNG,
            "coco": {"images": [{"id": i, "width": 1280, "height": 800} for i in anh]}}


class Todo6BeltMaskTest(unittest.TestCase):
    def test_thieu_mat_na_five_wrong(self):
        anns, mong_doi = [], []
        for i, seat in enumerate(["S1", "S2", "S3", "S4", "S5"], start=1):
            anns += [nguoi(i * 10, i, seat), day(i * 10 + 1, i, "lap", seat)]     # chỉ có dây ngang hông
            mong_doi.append((i, f"ann={i * 10}", "thieu_mat_na"))
        flags = run(qc_oms.todo6, lo_oms(anns))
        self.assertEqual([(f[1], f[2], f[3]) for f in flags], mong_doi)

    def test_thieu_mat_na_five_right(self):
        hinh = chu_nhat(100, 100, 200, 300)
        anns = [nguoi(10, 1, "S1"), day(11, 1, "diagonal", "S1", hinh),                    # đủ dây chéo
                nguoi(20, 2, "S2", belt="not_fastened"),                                   # không cài
                nguoi(30, 3, "S3", belt="unknown"),                                        # không rõ
                nguoi(40, 4, "S4", occluded=True),                                         # bị che: belt đáng ngờ, không phải thiếu mặt nạ
                nguoi(50, 5, "S4"), day(51, 5, "diagonal", "S5", hinh)]                    # seat nhãn S4 nhưng hông ở S5 có dây
        pose = {50: tu_the(cx=315)}
        self.assertEqual(run(qc_oms.todo6, lo_oms(anns, pose)), [])

    def test_mat_na_phu_tay_five_wrong(self):
        hinh = chu_nhat(100, 100, 200, 300)
        anns, pose = [], {}
        cac_ca = [(10, {10: {"x": "150", "y": "200"}}), (11, {11: {"x": "120", "y": "150"}}),
                  (10, {10: {"x": "199", "y": "299"}}), (11, {11: {"x": "101", "y": "101"}}),
                  (10, {10: {"x": "150", "y": "250"}})]
        for i, (_, sua_diem) in enumerate(cac_ca, start=1):
            anns += [nguoi(i * 10, i, "S1"), day(i * 10 + 1, i, "diagonal", "S1", hinh)]
            pose[i * 10] = tu_the(sua_diem=sua_diem)
        flags = run(qc_oms.todo6, lo_oms(anns, pose))
        self.assertEqual([(f[1], f[2], f[3]) for f in flags],
                         [(i, f"ann={i * 10}", "mat_na_phu_tay") for i in range(1, 6)])

    def test_mat_na_phu_tay_five_right(self):
        hinh = chu_nhat(100, 100, 200, 300)
        anns = [nguoi(10, 1, "S1"), day(11, 1, "diagonal", "S1", hinh),
                nguoi(20, 2, "S1"), day(21, 2, "diagonal", "S1", hinh),
                nguoi(30, 3, "S1"), day(31, 3, "diagonal", "S1", hinh),
                nguoi(40, 4, "S1"), day(41, 4, "diagonal", "S1", chu_nhat(600, 100, 700, 300)),
                day(42, 4, "lap", "S1", chu_nhat(100, 100, 200, 300)),
                nguoi(50, 5, "S1"), day(51, 5, "diagonal", "S1", hinh)]
        trong = {"x": "150", "y": "200"}
        pose = {10: tu_the(),                                                      # cổ tay xa mặt nạ
                20: tu_the(sua_diem={10: {**trong, "occluded": "1"}}),             # tay trong mặt nạ nhưng bị che: mặt nạ không tô tay
                30: tu_the(sua_diem={11: {**trong, "outside": "1"}}),
                40: tu_the(sua_diem={10: trong}),                                  # nằm trong dây ngang, không phải dây chéo
                # 50: không có pose
                }
        self.assertEqual(run(qc_oms.todo6, lo_oms(anns, pose)), [])

    def test_mat_na_trung_five_wrong(self):
        a = chu_nhat(100, 100, 200, 300)
        cac_cap = [(a, a, "S1", "S2"), (a, chu_nhat(150, 100, 250, 300), "S1", "S2"),
                   (a, chu_nhat(120, 150, 180, 250), "S1", "S2"),            # nằm hẳn trong
                   (a, chu_nhat(160, 100, 260, 300), "S3", "S4"),            # trùng 40%
                   (a, a, "S1", "S1")]                                       # hai mặt nạ cùng ghế
        anns = []
        for i, (p, q, s1, s2) in enumerate(cac_cap, start=1):
            anns += [day(i * 10, i, "diagonal", s1, p), day(i * 10 + 1, i, "diagonal", s2, q)]
        flags = run(qc_oms.todo6, lo_oms(anns))
        self.assertEqual([(f[1], f[2], f[3]) for f in flags],
                         [(i, f"ann={i * 10};{i * 10 + 1}", "mat_na_trung") for i in range(1, 6)])

    def test_mat_na_trung_five_right(self):
        a = chu_nhat(100, 100, 200, 300)
        anns = [day(10, 1, "diagonal", "S1", a), day(11, 1, "diagonal", "S2", chu_nhat(500, 100, 600, 300)),   # tách rời
                day(20, 2, "diagonal", "S1", a), day(21, 2, "diagonal", "S2", chu_nhat(190, 100, 290, 300)),   # chạm 10%
                day(30, 3, "diagonal", "S1", a),                                                               # chỉ một mặt nạ
                day(40, 4, "diagonal", "S1", a), day(41, 4, "lap", "S1", a),                                   # chỉ so dây chéo
                day(50, 5, "diagonal", "S1", a), day(51, 6, "diagonal", "S1", a),                              # khác ảnh
                ]
        self.assertEqual(run(qc_oms.todo6, lo_oms(anns)), [])


class Todo7PoseTest(unittest.TestCase):
    def test_thieu_pose_five_wrong(self):
        anns = [nguoi(i * 10, i, seat) for i, seat in enumerate(["S1", "S2", "S3", "S4", "S5"], start=1)]
        flags = run(qc_oms.todo7, lo_oms(anns))
        self.assertEqual([(f[1], f[2], f[3]) for f in flags],
                         [(i, f"ann={i * 10}", "thieu_pose") for i in range(1, 6)])

    def test_thieu_pose_five_right(self):
        anns = [nguoi(i * 10, i, seat) for i, seat in enumerate(["S1", "S2", "S3", "S4", "S5"], start=1)]
        pose = {a["id"]: tu_the() for a in anns}
        self.assertEqual(run(qc_oms.todo7, lo_oms(anns, pose)), [])

    def test_pose_occ_out_five_wrong(self):
        anns = [nguoi(i * 10, i, "S1") for i in range(1, 6)]
        pose = {i * 10: tu_the(sua_diem={p: {"occluded": "1", "outside": "1", "x": "", "y": ""}})
                for i, p in zip(range(1, 6), (1, 6, 10, 14, 17))}
        flags = run(qc_oms.todo7, lo_oms(anns, pose))
        self.assertEqual([(f[1], f[3]) for f in flags], [(i, "pose_occ_out") for i in range(1, 6)])

    def test_pose_occ_out_five_right(self):
        anns = [nguoi(i * 10, i, "S1") for i in range(1, 6)]
        che = {"occluded": "1"}
        ngoai = {"outside": "1", "x": "", "y": ""}
        pose = {10: tu_the(sua_diem={14: che}),                                  # chỉ bị che
                20: tu_the(sua_diem={14: ngoai}),                                # chỉ ra ngoài
                30: tu_the(sua_diem={14: che, 15: ngoai}),                       # mỗi điểm một trạng thái
                40: tu_the(sua_diem={p: che for p in (14, 15, 16, 17)}),         # che chân, vẫn đủ 13 điểm Visible
                50: tu_the()}
        self.assertEqual(run(qc_oms.todo7, lo_oms(anns, pose)), [])

    def test_pose_thieu_scope_five_wrong(self):
        anns = [nguoi(i * 10, i, "S1") for i in range(1, 6)]
        pose = {i * 10: chi_con_visible(set(range(1, n + 1))) for i, n in zip(range(1, 6), (5, 4, 3, 2, 1))}
        flags = run(qc_oms.todo7, lo_oms(anns, pose))
        self.assertEqual([(f[1], f[3]) for f in flags], [(i, "pose_thieu_scope") for i in range(1, 6)])

    def test_pose_thieu_scope_five_right(self):
        anns = [nguoi(i * 10, i, "S1") for i in range(1, 6)]
        pose = {10: chi_con_visible({1, 2, 3, 4, 5}, scope="UNCERTAIN_SCOPE"),   # đã ghi UNCERTAIN_SCOPE
                20: chi_con_visible({1, 2, 3, 4, 5, 6}),                         # đúng ngưỡng 6 điểm
                30: tu_the(),                                                    # đủ 17 điểm
                40: chi_con_visible({6, 8, 12, 14}, scope=""),                   # không còn mốc đầu: chưa áp quy tắc
                50: chi_con_visible({1, 2, 3}, scope="UNCERTAIN_SCOPE")}
        pose[40] = {p: r for p, r in pose[40].items() if p > 5}
        self.assertEqual(run(qc_oms.todo7, lo_oms(anns, pose)), [])

    def test_pose_dao_lr_five_wrong(self):
        anns = [nguoi(i * 10, i, "S1") for i in range(1, 6)]
        vai_dao = {6: {"x": "580"}, 7: {"x": "700"}}
        hong_dao = {12: {"x": "580"}, 13: {"x": "700"}}
        pose = {10: tu_the(sua_diem=vai_dao),
                20: tu_the(sua_diem=hong_dao),
                30: tu_the(sua_diem={**vai_dao, **hong_dao}),
                40: tu_the(sua_diem={6: {"x": "640"}, 7: {"x": "640"}}),         # trùng x cũng sai: L phải nhỏ hơn R
                50: tu_the(sua_diem={12: {"x": "650"}, 13: {"x": "660"}})}
        flags = run(qc_oms.todo7, lo_oms(anns, pose))
        self.assertEqual([(f[1], f[3]) for f in flags], [(i, "pose_dao_lr") for i in range(1, 6)])

    def test_pose_dao_lr_five_right(self):
        anns = [nguoi(i * 10, i, "S1") for i in range(1, 6)]
        khoanh_tay = {10: {"x": "700"}, 11: {"x": "580"}}                        # cổ tay bắt chéo, hợp lệ
        pose = {10: tu_the(),
                20: tu_the(sua_diem=khoanh_tay),
                30: tu_the(sua_diem={6: {"x": "580", "outside": "1"}, 7: {"x": "700"}}),   # vai ngoài ảnh: bỏ qua
                40: tu_the(bo=(12, 13)),                                         # không có điểm hông
                50: tu_the(sua_diem={7: {"x": "", "y": "", "outside": "1"}})}
        self.assertEqual(run(qc_oms.todo7, lo_oms(anns, pose)), [])


class OmsAdvancedTest(unittest.TestCase):
    def test_seat_theo_hong(self):
        # tu_the() mặc định có trung điểm hông ở (640, 360), thuộc vùng S4
        anns = [nguoi(10, 1, "S3"), nguoi(20, 2, "S5"), nguoi(30, 3, "S1"),
                nguoi(40, 4, "S4"), nguoi(50, 5, "S3"), nguoi(60, 6, "S3")]
        pose = {10: tu_the(), 20: tu_the(), 30: tu_the(), 40: tu_the(),
                50: tu_the(bo=(12, 13)),
                60: tu_the(sua_diem={12: {"outside": "1", "x": "", "y": ""}})}
        flags = [f for f in run(qc_oms.tuychon_oms_nang_cao, lo_oms(anns, pose)) if f[3] == "seat_theo_hong"]
        self.assertEqual([f[1] for f in flags], [1, 2, 3])

    def test_belt_khong_can_cu(self):
        che_vai = {6: {"occluded": "1"}, 7: {"occluded": "1"}}
        anns = [nguoi(10, 1, "S1"), nguoi(20, 2, "S1"),                           # sai: cả hai vai không Visible
                nguoi(30, 3, "S1"),                                               # đúng: bị che chân nhưng vai vẫn thấy dây
                nguoi(40, 4, "S1"),                                               # đúng: còn một vai
                nguoi(50, 5, "S1", belt="not_fastened"),                          # đúng: không khẳng định đã cài
                nguoi(60, 6, "S1")]                                               # đúng: chưa có pose (đã có thieu_pose)
        pose = {10: tu_the(sua_diem=che_vai),
                20: tu_the(sua_diem={6: {"x": "", "y": "", "outside": "1"}, 7: {"occluded": "1"}}),
                30: tu_the(sua_diem={p: {"occluded": "1"} for p in (12, 13, 14, 15, 16, 17)}),
                40: tu_the(sua_diem={6: {"occluded": "1"}}),
                50: tu_the(sua_diem=che_vai)}
        flags = [f for f in run(qc_oms.tuychon_oms_nang_cao, lo_oms(anns, pose)) if f[3] == "belt_khong_can_cu"]
        self.assertEqual([f[1] for f in flags], [1, 2])

    def test_ghe_tre_lech(self):
        gt = (596.6, 175.4, 86.8, 155.0)                                          # tâm (640, 252)
        trong_box = (590, 200, 100, 120)                                          # tâm (640, 260)
        ngoai_box = (100, 600, 100, 100)
        anns = [ghe_tre(1, 1, "S4"), nguoi(2, 1, "S5", age="child", bbox=trong_box),            # sai: seat lệch
                ghe_tre(3, 2, "S4"), nguoi(4, 2, "S4", age="child", bbox=trong_box),            # đúng: trẻ trong ghế trẻ em
                ghe_tre(5, 3, "S4"), nguoi(6, 3, "S5", age="adult", bbox=ngoai_box),            # đúng: người ở chỗ khác
                ghe_tre(7, 4, "S4"), nguoi(8, 4, "S1", age="adult", bbox=ngoai_box)]
        flags = [f for f in run(qc_oms.tuychon_oms_nang_cao, lo_oms(anns)) if f[3] == "ghe_tre_lech"]
        self.assertEqual([(f[1], f[2]) for f in flags], [(1, "ann=2;1")])

    def test_ghe_tre_khong_tre_is_low_level(self):
        trong_box = (590, 200, 100, 120)
        anns = [ghe_tre(1, 1, "S3"),                                                             # sai: không ai ngồi
                ghe_tre(2, 2, "S4"), nguoi(3, 2, "S4", age="child", bbox=trong_box),             # đúng: có trẻ
                ghe_tre(4, 3, "S4"), nguoi(5, 3, "S5", age="child", bbox=trong_box),             # đã thuộc ghe_tre_lech
                ghe_tre(6, 4, "S5"), nguoi(7, 4, "S5", age="adult", bbox=(0, 0, 10, 10))]        # đã có người cùng ghế
        flags = [f for f in run(qc_oms.tuychon_oms_nang_cao, lo_oms(anns)) if f[3] == "ghe_tre_khong_tre"]
        self.assertEqual([(f[1], f[2], f[4]) for f in flags], [(1, "ann=1", "thap")])


if __name__ == "__main__":
    unittest.main()
