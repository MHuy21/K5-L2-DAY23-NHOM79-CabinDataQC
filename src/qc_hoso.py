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
    """TODO-2: chia tập và ma trận phủ."""
    return


def tuychon_danh_tinh_nang_cao(L, flag):
    """(+) Danh tính nâng cao: tên, tọa độ, biển số."""
    return
