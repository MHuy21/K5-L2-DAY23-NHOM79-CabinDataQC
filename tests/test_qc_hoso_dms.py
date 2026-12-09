"""Tests for the records and DMS event rules (member A): qc_hoso, qc_dms_su_kien."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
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


if __name__ == "__main__":
    unittest.main()
