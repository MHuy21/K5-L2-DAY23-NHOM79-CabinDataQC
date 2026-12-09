"""qc_bai3.py — quy tắc Bài 3 (Facial Landmark 50). Người phụ trách: B.

Mỗi hàm nhận (L, flag): L là lô đã nạp bởi kiem_cabin.nap_lo, flag là kiem_cabin.flag.
Đặc tả từng quy tắc nằm ở docstring của hàm cùng tên trong kiem_cabin.py.
"""
from collections import defaultdict

from cabin_chuan import SKELETON
from qc_chung import gop_frame


def todo5(L, flag):
    """TODO-5: cấu trúc Bài 3 (Facial Landmark 50).

    - point_id trùng trong cùng (clip, frame)
    - skeleton thiếu hẳn (không có dòng nào thuộc skeleton đó)
    - điểm vừa occluded=1 vừa outside=1
    - đảo trái/phải theo ảnh:
        avg_x(mattrai 14-21) phải < avg_x(matphai 22-29)
        avg_x(longmaytrai 0-4) phải < avg_x(longmayphai 5-9)
    Báo theo đoạn frame liền nhau.
    """
    # Gom tất cả frame của từng clip
    clip_frames = defaultdict(set)
    for (clip, frame) in L["diem"]:
        clip_frames[clip].add(frame)

    for clip in sorted(clip_frames):
        qframes = defaultdict(list)   # quy_tac -> danh sách frame (int)

        for frame in sorted(clip_frames[clip]):
            pts = L["diem"][(clip, frame)]

            # 1. Trùng point_id trong cùng (clip, frame)
            pids = [int(p["point_id"]) for p in pts]
            if len(pids) != len(set(pids)):
                qframes["trung_point_id"].append(frame)

            # 2. Skeleton thiếu hẳn — tên skeleton không xuất hiện trong bất kỳ dòng nào
            present_skels = {p["skeleton"] for p in pts}
            if any(sk not in present_skels for sk in SKELETON):
                qframes["thieu_skeleton"].append(frame)

            # 3. Vừa occluded=1 vừa outside=1
            if any(p["occluded"] == "1" and p["outside"] == "1" for p in pts):
                qframes["occ_va_out"].append(frame)

            # 4. Đảo trái/phải theo ảnh
            for sk_l, sk_r in [("mattrai", "matphai"), ("longmaytrai", "longmayphai")]:
                xs_l = [float(p["x"]) for p in pts
                        if p["skeleton"] == sk_l and p["x"] != "" and p["outside"] == "0"]
                xs_r = [float(p["x"]) for p in pts
                        if p["skeleton"] == sk_r and p["x"] != "" and p["outside"] == "0"]
                if xs_l and xs_r and (sum(xs_l) / len(xs_l)) >= (sum(xs_r) / len(xs_r)):
                    qframes["dao_trai_phai"].append(frame)
                    break   # một cờ dao_trai_phai mỗi frame là đủ

        # Gộp frame liền nhau và phát cờ
        for quy_tac, frs in qframes.items():
            for seg in gop_frame(frs):
                flag("dms", clip, f"{seg[0]}-{seg[1]}", quy_tac, "cao", "Bài 3",
                     f"{quy_tac}: frames {seg[0]}-{seg[1]}")


def tuychon_bai3_vi_tri(L, flag):
    """(+) Vị trí Bài 3: điểm ngoài hộp, nhảy điểm, thứ tự dọc."""
    return
