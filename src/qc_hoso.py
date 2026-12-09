"""qc_hoso.py — quy tắc phần hồ sơ (Ô 1, 2, 3). Người phụ trách: A.

Mỗi hàm nhận (L, flag): L là lô đã nạp bởi kiem_cabin.nap_lo, flag là kiem_cabin.flag.
Đặc tả từng quy tắc nằm ở docstring của hàm cùng tên trong kiem_cabin.py.
"""


O_TICK = ("muc_dich", "du_lieu", "thoi_han", "rut_lai", "lien_he", "don_vi")


def todo1(L, flag):
    """TODO-1 (Ô 2): kiểm phiếu đồng ý theo từng file của manifest (doi_tuong = tên file, vi_tri = consent_id).

    Chỉ clip source=real cần phiếu (synthetic không có người thật nên consent_id trống là hợp lệ).
    Mỗi file chỉ báo một cờ, theo thứ tự:
      thieu_phieu         consent_id trống
      phieu_khong_ton_tai consent_id không có trong phieu_dong_y.csv
      phieu_sai_nguoi     phiếu thuộc person_id khác với person_id của clip
      phieu_khong_hop_le  phiếu đã rút, thiếu ô tick (6 ô phải =1), hoặc người tick không phải người tham gia
    """
    for r in L["manifest"]:
        if r["source"] != "real":
            continue
        cid = r["consent_id"].strip()
        if not cid:
            flag("hoso", r["file"], "consent_id", "thieu_phieu", "cao", "Ô 2", "clip thật không có consent_id")
            continue
        p = L["phieu"].get(cid)
        if p is None:
            flag("hoso", r["file"], "consent_id", "phieu_khong_ton_tai", "cao", "Ô 2",
                 f"{cid} không có trong phieu_dong_y.csv")
            continue
        if p["person_id"] != r["person_id"]:
            flag("hoso", r["file"], "consent_id", "phieu_sai_nguoi", "cao", "Ô 2",
                 f"{cid} thuộc {p['person_id']}, clip của {r['person_id']}")
            continue
        loi = []
        if p["trang_thai"] == "da_rut":
            loi.append(f"đã rút ({p['ngay_rut'] or 'không rõ ngày'})")
        elif p["trang_thai"] != "hieu_luc":
            loi.append(f"trạng thái '{p['trang_thai']}'")
        loi += [f"thiếu tick {o}" for o in O_TICK if p[o] != "1"]
        if p["nguoi_tick"] != "nguoi_tham_gia":
            loi.append(f"người tick là '{p['nguoi_tick']}'")
        if loi:
            flag("hoso", r["file"], "consent_id", "phieu_khong_hop_le", "cao", "Ô 2", f"{cid}: " + "; ".join(loi))


def todo2(L, flag):
    """TODO-2 (Ô 1, Ô 3): chia tập và ma trận phủ.

    a) synth_trong_test : file synthetic nằm ở tập test (doi_tuong = tên file, vi_tri = split).
    b) ro_ri_nguoi      : người THẬT có clip ở cả train và test (doi_tuong = person_id, vi_tri = split).
       Người synthetic không xét: ảnh synthetic ở test đã bị cờ ở (a).
    c) o_thieu          : đếm clip THẬT theo (phụ kiện của người, light); ô nào dưới muc_tieu_moi_o
       thì báo doi_tuong = ma_tran, vi_tri = "<phu_kien>|<light>" (kể cả ô 0 clip).
    """
    real = {r["file"]: r for r in L["manifest"] if r["source"] == "real"}
    synth = {r["file"] for r in L["manifest"] if r["source"] != "real"}
    tap_cua = {}                                    # person_id thật -> {split}
    for file, split in L["chia_tap"].items():
        if split == "test" and file in synth:
            flag("hoso", file, "split", "synth_trong_test", "cao", "Ô 3", "ảnh synthetic nằm trong tập test")
        if file in real:
            tap_cua.setdefault(real[file]["person_id"], set()).add(split)
    for person, taps in sorted(tap_cua.items()):
        if {"train", "test"} <= taps:
            flag("hoso", person, "split", "ro_ri_nguoi", "cao", "Ô 3", "người có clip ở cả train và test")

    mt = L["muc_tieu"]
    dem = {(h, c): 0 for h in mt["hang"] for c in mt["cot"]}
    for r in real.values():
        nguoi = L["nguoi"].get(r["person_id"])
        if nguoi and (nguoi["phu_kien"], r["light"]) in dem:
            dem[nguoi["phu_kien"], r["light"]] += 1
    for (h, c), n in dem.items():
        if n < mt["muc_tieu_moi_o"]:
            flag("hoso", "ma_tran", f"{h}|{c}", "o_thieu", "tb", "Ô 1",
                 f"ô {h} × {c}: {n} clip thật < mục tiêu {mt['muc_tieu_moi_o']}")


def tuychon_danh_tinh_nang_cao(L, flag):
    """(+) Danh tính nâng cao: tên, tọa độ, biển số."""
    return
