"""Tests for the records and DMS event rules (member A): qc_hoso, qc_dms_su_kien."""

import sys
import unittest
from collections import defaultdict
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import kiem_cabin
import qc_dms_su_kien
import qc_hoso


def run(rule, lot):
    flags = []

    def flag(phan, doi_tuong, vi_tri, quy_tac, muc, bai, chi_tiet):
        flags.append((phan, doi_tuong, vi_tri, quy_tac))

    rule(lot, flag)
    return flags


def phieu(cid, person, **over):
    row = {"consent_id": cid, "person_id": person, "phien_ban": "v2", "muc_dich": "1", "du_lieu": "1",
           "thoi_han": "1", "rut_lai": "1", "lien_he": "1", "don_vi": "1",
           "nguoi_tick": "nguoi_tham_gia", "trang_thai": "hieu_luc", "ngay_rut": ""}
    row.update(over)
    return row


def clip(file, person, consent, source="real"):
    return {"file": file, "person_id": person, "source": source, "consent_id": consent, "ghi_chu": ""}


class Todo1ConsentTest(unittest.TestCase):
    PHIEU = {
        "C001": phieu("C001", "P001"),
        "C002": phieu("C002", "P002", trang_thai="da_rut", ngay_rut="2026-12-01"),
        "C003": phieu("C003", "P003", lien_he="0"),
        "C004": phieu("C004", "P004", nguoi_tick="nhan_vien"),
    }

    def lot(self, *clips):
        return {"manifest": list(clips), "phieu": self.PHIEU}

    def test_five_wrong_rows_give_five_flags(self):
        flags = run(qc_hoso.todo1, self.lot(
            clip("a.mp4", "P001", ""),            # thieu_phieu
            clip("b.mp4", "P001", "C999"),        # phieu_khong_ton_tai
            clip("c.mp4", "P002", "C001"),        # phieu_sai_nguoi (C001 is P001's)
            clip("d.mp4", "P002", "C002"),        # withdrawn
            clip("e.mp4", "P003", "C003"),        # missing tick lien_he
        ))
        self.assertEqual([f[3] for f in flags], ["thieu_phieu", "phieu_khong_ton_tai", "phieu_sai_nguoi",
                                                  "phieu_khong_hop_le", "phieu_khong_hop_le"])
        self.assertTrue(all(f[0] == "hoso" and f[2] == "consent_id" for f in flags))
        self.assertEqual([f[1] for f in flags], ["a.mp4", "b.mp4", "c.mp4", "d.mp4", "e.mp4"])

    def test_ticked_by_someone_else_is_invalid(self):
        flags = run(qc_hoso.todo1, self.lot(clip("f.mp4", "P004", "C004")))
        self.assertEqual([f[3] for f in flags], ["phieu_khong_hop_le"])

    def test_five_right_rows_give_no_flags(self):
        flags = run(qc_hoso.todo1, self.lot(
            clip("a.mp4", "P001", "C001"),
            clip("b.mp4", "P001", "C001"),
            clip("syn_1.png", "", "", source="synth"),     # synthetic needs no consent
            clip("syn_2.png", "", "", source="synth"),
            clip("syn_3.png", "", "", source="synth"),
        ))
        self.assertEqual(flags, [])

    def test_one_flag_per_file_even_with_several_defects(self):
        lot = {"manifest": [clip("g.mp4", "P005", "C005")],
               "phieu": {"C005": phieu("C005", "P005", trang_thai="da_rut", rut_lai="0", nguoi_tick="nhan_vien")}}
        self.assertEqual(len(run(qc_hoso.todo1, lot)), 1)


class Todo2SplitMatrixTest(unittest.TestCase):
    NGUOI = {"P1": {"phu_kien": "kinh"}, "P2": {"phu_kien": "khong"}}
    MUC_TIEU = {"muc_tieu_moi_o": 2, "hang": ["kinh", "khong"], "cot": ["ngay", "ham"]}

    def lot(self, manifest, chia_tap):
        return {"manifest": manifest, "chia_tap": chia_tap, "nguoi": self.NGUOI, "muc_tieu": self.MUC_TIEU}

    @staticmethod
    def real(file, person, light):
        return {"file": file, "person_id": person, "source": "real", "light": light}

    @staticmethod
    def synth(file):
        return {"file": file, "person_id": "S1", "source": "synth", "light": "ngay"}

    def full_matrix(self):
        return [self.real(f"k{i}{light}.mp4", "P1", light) for i in (1, 2) for light in ("ngay", "ham")] + \
               [self.real(f"n{i}{light}.mp4", "P2", light) for i in (1, 2) for light in ("ngay", "ham")]

    def test_five_wrong_cases_give_five_flags(self):
        manifest = [self.real("a.mp4", "P1", "ngay"), self.real("b.mp4", "P1", "ngay"),
                    self.synth("s1.png"), self.synth("s2.png")]
        flags = run(qc_hoso.todo2, self.lot(manifest, {"a.mp4": "train", "b.mp4": "test",   # P1 leaks
                                                       "s1.png": "test", "s2.png": "test"}))  # synth in test
        rules = [f[3] for f in flags]
        self.assertEqual(rules.count("ro_ri_nguoi"), 1)
        self.assertEqual(rules.count("synth_trong_test"), 2)
        # P1 has 2 real clips in ngay and none in ham, P2 has none: 4 cells below the target of 2 -> 3 flagged
        self.assertEqual([f[2] for f in flags if f[3] == "o_thieu"], ["kinh|ham", "khong|ngay", "khong|ham"])
        self.assertEqual(len(flags), 6)

    def test_valid_lot_gives_no_flags(self):
        manifest = self.full_matrix() + [self.synth("s1.png"), self.synth("s2.png")]
        chia_tap = {r["file"]: "train" for r in manifest}
        self.assertEqual(run(qc_hoso.todo2, self.lot(manifest, chia_tap)), [])

    def test_synthetic_person_in_both_splits_is_not_a_leak(self):
        manifest = self.full_matrix() + [self.synth("s1.png"), self.synth("s2.png")]
        chia_tap = {r["file"]: "train" for r in manifest}
        chia_tap["s2.png"] = "val"
        self.assertEqual(run(qc_hoso.todo2, self.lot(manifest, chia_tap)), [])

    def test_matrix_counts_real_clips_only(self):
        manifest = self.full_matrix()[:-1] + [self.synth("s1.png")]        # drops one khong|ham clip (last one)
        chia_tap = {r["file"]: "train" for r in manifest}
        flags = run(qc_hoso.todo2, self.lot(manifest, chia_tap))
        self.assertEqual([(f[1], f[2], f[3]) for f in flags], [("ma_tran", "khong|ham", "o_thieu")])


class Todo3EventVsFrameTest(unittest.TestCase):
    @staticmethod
    def lot(clip, events, **labels):
        """Clip of 400 frames; labels: field -> list of (start, end, value) overriding the defaults."""
        default = {"eye": "open", "mouth": "closed", "head": "front", "gaze": "road"}
        frames = [dict(default, clip=clip, frame=str(f)) for f in range(400)]
        for field, spans in labels.items():
            for a, b, v in spans:
                for f in range(a, b + 1):
                    frames[f][field] = v
        evs = [{"row": str(i + 2), "clip": clip, "event": e, "start": str(s), "end": str(t)}
               for i, (e, s, t) in enumerate(events)]
        return {"frames": {clip: frames}, "events": {clip: evs}}

    def rules(self, lot):
        return [(f[3], f[2]) for f in run(qc_dms_su_kien.todo3, lot)]

    def test_five_wrong_cases_give_five_flags(self):
        lot = self.lot("c1", [("yawn", 200, 260),                       # labels are 50 frames earlier
                              ("eyes_closed", 300, 340),                # eye=open in 320-340
                              ("eyes_closed", 10, 40), ("eyes_closed", 20, 50)],   # overlapping events
                       mouth=[(100, 160, "yawn")], eye=[(300, 319, "closed"), (10, 50, "closed")],
                       gaze=[(350, 399, "phone"), (5, 6, "")])           # phone run with no event; empty label
        got = self.rules(lot)
        self.assertCountEqual(got, [("su_kien_vs_frame", "200-260"), ("frame_thieu_su_kien", "100-160"),
                                    ("su_kien_vs_frame", "320-340"), ("chong_lan", "10-50"),
                                    ("frame_thieu_su_kien", "350-399"), ("gia_tri_khong_hop_le", "5-6")])

    def test_five_right_cases_give_no_flags(self):
        lot = self.lot("c2", [("yawn", 100, 160), ("eyes_closed", 200, 230), ("phone", 300, 340),
                              ("eyes_closed", 10, 13), ("yawn", 350, 399)],
                       mouth=[(100, 160, "yawn"), (350, 399, "yawn")], eye=[(200, 230, "closed")],
                       gaze=[(300, 340, "phone")])
        self.assertEqual(self.rules(lot), [])

    def test_short_open_gap_at_event_edge_is_not_flagged(self):
        lot = self.lot("c3", [("eyes_closed", 50, 80)], eye=[(50, 76, "closed")])   # open only 77-80 (4 frames)
        self.assertEqual(self.rules(lot), [])

    def test_inverted_event_still_covers_its_frames(self):
        lot = self.lot("c4", [("phone", 239, 100)], gaze=[(100, 239, "phone")])
        self.assertEqual(self.rules(lot), [])

    def test_short_closed_run_without_event_is_a_blink(self):
        lot = self.lot("c5", [], eye=[(100, 110, "closed")])                          # 11 frames < 16
        self.assertEqual(self.rules(lot), [])


class Todo4EarTest(unittest.TestCase):
    """EAR = vertical gap h / horizontal width 10, so h=3 gives 0.30 (open) and h=0.5 gives 0.05 (closed)."""
    EYES = {"mattrai": (14, 18, (15, 21), (17, 19)), "matphai": (22, 26, (23, 29), (25, 27))}

    @classmethod
    def eye_rows(cls, clip, frame, eye, h, outside="0"):
        khoe_a, khoe_b, cap1, cap2 = cls.EYES[eye]
        pts = {khoe_a: (100, 100), khoe_b: (110, 100),
               cap1[0]: (103, 100 - h / 2), cap1[1]: (103, 100 + h / 2),
               cap2[0]: (107, 100 - h / 2), cap2[1]: (107, 100 + h / 2)}
        return [{"clip": clip, "frame": str(frame), "point_id": str(p), "x": str(x), "y": str(y),
                 "outside": outside, "occluded": "0"} for p, (x, y) in pts.items()]

    def lot(self, n=400, open_h=3.0, low=(), labels=()):
        """low: (start, end, left_h, right_h) EAR overrides; labels: (start, end, eye_label) overrides."""
        eye = {f: "open" for f in range(n)}
        for a, b, v in labels:
            eye.update({f: v for f in range(a, b + 1)})
        hs = {f: {"mattrai": open_h, "matphai": open_h} for f in range(n)}
        for a, b, hl, hr in low:
            for f in range(a, b + 1):
                hs[f] = {"mattrai": hl, "matphai": hr}
        diem = {}
        for f in range(n):
            diem[("c", f)] = self.eye_rows("c", f, "mattrai", hs[f]["mattrai"]) + \
                             self.eye_rows("c", f, "matphai", hs[f]["matphai"])
        return {"frames": {"c": [{"clip": "c", "frame": str(f), "eye": eye[f]} for f in range(n)]}, "diem": diem}

    def rules(self, lot):
        return [(f[3], f[2]) for f in run(qc_dms_su_kien.todo4, lot)]

    def test_five_wrong_cases_give_five_flags(self):
        lot = self.lot(low=[(20, 30, 0.5, 3.0),      # left eye only
                            (60, 70, 3.0, 0.5),      # right eye only
                            (100, 120, 0.5, 0.5),    # both eyes
                            (150, 154, 0.5, 0.5),    # exactly 5 frames
                            (200, 260, 1.0, 1.0)])   # EAR 0.10, still below 45% of 0.30
        self.assertEqual(self.rules(lot), [("ear_vs_nhan", r) for r in ("20-30", "60-70", "100-120", "150-154", "200-260")])

    def test_five_right_cases_give_no_flags(self):
        glasses = self.lot(open_h=2.1)                                           # 1 steady low EAR, glasses
        self.assertEqual(self.rules(glasses), [])
        cases = {
            "short dip": self.lot(low=[(50, 53, 0.5, 0.5)]),                      # 4 frames < 5
            "label closed": self.lot(low=[(50, 80, 0.5, 0.5)], labels=[(50, 80, "closed")]),
            "label half": self.lot(low=[(50, 80, 1.0, 1.0)], labels=[(50, 80, "half")]),
            "above threshold": self.lot(low=[(50, 80, 1.5, 1.5)]),                # EAR 0.15 = 50% of 0.30
        }
        for name, lot in cases.items():
            with self.subTest(name):
                self.assertEqual(self.rules(lot), [])

    def test_missing_points_do_not_break_or_raise(self):
        lot = self.lot()
        for f in range(50, 60):                        # eye points outside the frame: no EAR available
            lot["diem"][("c", f)] = [dict(r, outside="1") for r in lot["diem"][("c", f)]]
        self.assertEqual(self.rules(lot), [])

    def test_threshold_is_per_clip(self):
        glasses = self.lot(open_h=2.1, low=[(50, 80, 0.5, 0.5)])                  # clip median 0.21, real dip 0.05
        self.assertEqual(self.rules(glasses), [("ear_vs_nhan", "50-80")])


class IdentityTest(unittest.TestCase):
    @staticmethod
    def lot(*rows):
        return {"manifest": [{"file": f, "ghi_chu": g} for f, g in rows]}

    def rules(self, *rows):
        return [(f[1], f[2], f[3]) for f in run(qc_hoso.tuychon_danh_tinh_nang_cao, self.lot(*rows))]

    def test_five_wrong_rows_give_five_flags(self):
        got = self.rules(("tran.thi.binh_dms03.mp4", ""),                    # lowercase dotted name
                         ("nguyen_van_an_ngap.mp4", ""),                       # common surname, lowercase
                         ("cab_2078.mp4", "bãi thử 21.0131, 105.7768"),         # coordinates without "GPS"
                         ("cab_2276.mp4", "xe 30A-512.34, cửa trái"),            # plate with dots
                         ("cab_2277.mp4", "biển 51F 123.45"))                    # plate with a space
        self.assertEqual(got, [("tran.thi.binh_dms03.mp4", "file", "danh_tinh_ten_nang_cao"),
                               ("nguyen_van_an_ngap.mp4", "file", "danh_tinh_ten_nang_cao"),
                               ("cab_2078.mp4", "ghi_chu", "danh_tinh_gps_nang_cao"),
                               ("cab_2276.mp4", "ghi_chu", "danh_tinh_bien_so"),
                               ("cab_2277.mp4", "ghi_chu", "danh_tinh_bien_so")])

    def test_five_right_rows_give_no_flags(self):
        self.assertEqual(self.rules(("cab_2019.mp4", "GPS tắt khi thu"),         # GPS off: no location leaked
                                    ("cab_2033.mp4", "phiếu gửi sau"),
                                    ("cab_2275.mp4", "đã đồng ý miệng"),
                                    ("cab_2006.mp4", "GPS 10.7769,106.7009"),   # labelled GPS: starter rule's job
                                    ("syn_0001.png", "xe 30 phút, cửa trái 2.5 m")), [])

    def test_starter_flags_gps_with_coordinates_but_not_gps_off(self):
        with patch.object(kiem_cabin, "FLAGS", []):
            kiem_cabin.hoso_danh_tinh_co_ban(self.lot(("cab_2019.mp4", "GPS tắt khi thu"),
                                                      ("cab_2006.mp4", "GPS 10.7769,106.7009"),
                                                      ("Le_Thi_Hoa_dms02.mp4", "")))
            self.assertEqual([f["doi_tuong"] for f in kiem_cabin.FLAGS], ["cab_2006.mp4", "Le_Thi_Hoa_dms02.mp4"])


class MarScenarioTest(unittest.TestCase):
    """MAR = vertical gap h / mouth width 10, so h=9.7 gives 0.97 (yawn) and h=0.6 gives 0.06 (closed)."""
    KB = {"DMS-01": {"scenario": "DMS-01", "su_kien_ky_vong": "yawn=2"},
          "DMS-04": {"scenario": "DMS-04", "su_kien_ky_vong": "eyes_closed=1;yawn=1"},
          "DMS-05": {"scenario": "DMS-05", "su_kien_ky_vong": "-"}}

    def lot(self, mouth_h, scenario="DMS-05", events=(), n=300):
        """mouth_h: frame -> mouth opening height (default 0.6); mouth label = yawn where height > 5."""
        frames, diem = [], defaultdict(list)
        for f in range(n):
            h = mouth_h.get(f, 0.6)
            frames.append({"clip": "c", "frame": str(f), "mouth": "yawn" if h > 5 else "closed"})
            for pid, (x, y) in {42: (100, 100), 46: (110, 100), 44: (105, 100 - h / 2), 48: (105, 100 + h / 2)}.items():
                diem[("c", f)].append({"point_id": str(pid), "x": str(x), "y": str(y), "outside": "0", "occluded": "0"})
        evs = [{"row": str(i + 2), "clip": "c", "event": e, "start": "0", "end": "40"} for i, e in enumerate(events)]
        return {"frames": {"c": frames}, "diem": diem, "events": {"c": evs}, "kich_ban": self.KB,
                "manifest": [{"file": "c.mp4", "scenario": scenario}]}

    def mar_flags(self, lot):
        return [f[2] for f in run(qc_dms_su_kien.tuychon_dms_mar_kich_ban, lot) if f[3] == "mar_vs_nhan"]

    def scenario_flags(self, lot):
        return [f for f in run(qc_dms_su_kien.tuychon_dms_mar_kich_ban, lot) if f[3] == "lech_kich_ban"]

    def test_wide_open_mouth_not_labelled_yawn_is_flagged(self):
        lot = self.lot({f: 4.0 for f in range(100, 120)})                   # MAR 0.4: below the threshold
        self.assertEqual(self.mar_flags(lot), [])
        lot = self.lot({f: 4.9 for f in range(100, 120)})                   # MAR 0.49, label closed: below
        self.assertEqual(self.mar_flags(lot), [])
        lot = self.lot({f: 5.0 for f in range(100, 120)})                   # MAR 0.5 exactly, label closed
        self.assertEqual(self.mar_flags(lot), ["100-119"])

    def test_five_wrong_cases_give_five_flags(self):
        spans = [(10, 19), (40, 60), (80, 89), (120, 150), (200, 230)]      # each >= 10 frames, MAR 0.5, label closed
        lot = self.lot({f: 5.0 for a, b in spans for f in range(a, b + 1)})
        self.assertEqual(self.mar_flags(lot), [f"{a}-{b}" for a, b in spans])

    def test_five_right_cases_give_no_mar_flags(self):
        mouth = {}
        mouth.update({f: 5.0 for f in range(10, 18)})                       # only 8 frames
        mouth.update({f: 9.7 for f in range(40, 80)})                       # properly labelled yawn
        mouth.update({f: 2.9 for f in range(100, 160)})                     # talking, MAR 0.29
        mouth.update({f: 4.99 for f in range(200, 260)})                    # just below the threshold
        self.assertEqual(self.mar_flags(self.lot(mouth)), [])
        self.assertEqual(self.mar_flags(self.lot({})), [])                  # closed all along

    def test_scenario_count_mismatch_is_a_clip_level_flag(self):
        wrong = [self.lot({}, "DMS-01", ["yawn"]),                          # expects 2, has 1
                 self.lot({}, "DMS-01", ["yawn", "yawn", "yawn"]),          # expects 2, has 3
                 self.lot({}, "DMS-05", ["eyes_closed"]),                   # expects none
                 self.lot({}, "DMS-04", ["yawn"]),                          # missing eyes_closed
                 self.lot({}, "DMS-04", ["yawn", "eyes_closed", "phone"])]  # unexpected phone
        for lot in wrong:
            flags = self.scenario_flags(lot)
            self.assertEqual(len(flags), 1)
            self.assertEqual(flags[0][2], "")                              # empty vi_tri = clip level

    def test_matching_scenario_gives_no_flag(self):
        right = [self.lot({}, "DMS-01", ["yawn", "yawn"]), self.lot({}, "DMS-05", []),
                 self.lot({}, "DMS-04", ["yawn", "eyes_closed"]), self.lot({}, "NOPE", ["phone"]),
                 self.lot({}, "DMS-04", ["eyes_closed", "yawn"])]
        for lot in right:
            self.assertEqual(self.scenario_flags(lot), [])


if __name__ == "__main__":
    unittest.main()
