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


# Ngưỡng của các quy tắc vị trí (đo trên lô luyện và lô chấm):
#  - điểm bình thường không bao giờ nằm ngoài hộp mặt; điểm sai lệch tới ~40% bề rộng mặt
#  - tâm skeleton (tính theo tâm hộp mặt) bình thường dịch < 2,5% bề rộng mặt mỗi frame;
#    điểm nhảy thật dịch ~18-22%
MARGIN_NGOAI_HOP = 0.05
NGUONG_NHAY = 0.10


def _hop_mat(L, clip):
    """frame -> (x1, y1, x2, y2) hộp mặt của clip."""
    return {int(r["frame"]): tuple(float(r[c]) for c in ("face_x1", "face_y1", "face_x2", "face_y2"))
            for r in L["frames"].get(clip, [])}


def _diem_ngoai_hop(pts, hop):
    """Danh sách point_id có toạ độ, không Outside, nằm ngoài hộp mặt quá margin."""
    x1, y1, x2, y2 = hop
    m = MARGIN_NGOAI_HOP * (x2 - x1)
    out = []
    for p in pts:
        if p["x"] == "" or p["outside"] == "1":
            continue
        x, y = float(p["x"]), float(p["y"])
        if x < x1 - m or x > x2 + m or y < y1 - m or y > y2 + m:
            out.append(int(p["point_id"]))
    return out


def _tam_skeleton(pts):
    """skeleton -> (x, y) trung bình các điểm có toạ độ, không Outside."""
    gom = defaultdict(list)
    for p in pts:
        if p["x"] != "" and p["outside"] == "0":
            gom[p["skeleton"]].append((float(p["x"]), float(p["y"])))
    return {sk: (sum(a for a, _ in v) / len(v), sum(b for _, b in v) / len(v)) for sk, v in gom.items()}


def _dao_lr(cen):
    return any(l in cen and r in cen and cen[l][0] >= cen[r][0]
               for l, r in (("mattrai", "matphai"), ("longmaytrai", "longmayphai")))


def _y_tb(pts, lo, hi):
    ys = [float(p["y"]) for p in pts
          if p["x"] != "" and p["outside"] == "0" and lo <= int(p["point_id"]) <= hi]
    return sum(ys) / len(ys) if ys else None


def tuychon_bai3_vi_tri(L, flag):
    """(+) Vị trí Bài 3.

    - diem_ngoai_hop: điểm Visible nằm ngoài hộp mặt (quá 5% bề rộng mặt).
    - nhay_diem: tâm một skeleton (tính theo tâm hộp mặt) dịch > 10% bề rộng mặt giữa hai frame liền
      nhau. Bỏ qua cặp frame đã có điểm ngoài hộp hoặc đảo trái/phải, vì hai quy tắc kia đã báo.
    - thu_tu_doc (mức thấp): trung bình y của mắt < mũi < miệng. Mặt ngửa với camera táp-lô làm
      đảo thứ tự một cách hợp lệ, nên đây chỉ là câu hỏi cho người kiểm.
    """
    clips = defaultdict(set)
    for (clip, frame) in L["diem"]:
        clips[clip].add(frame)

    for clip in sorted(clips):
        hop = _hop_mat(L, clip)
        ngoai, nhay, doc = {}, [], []
        truoc = None   # (frame, tâm theo tâm hộp, bề rộng, bỏ qua?)
        for frame in sorted(clips[clip]):
            pts = L["diem"][(clip, frame)]
            h = hop.get(frame)
            if h is None:
                truoc = None
                continue
            rong = h[2] - h[0]
            ra = _diem_ngoai_hop(pts, h)
            if ra:
                ngoai[frame] = ra
            cen = _tam_skeleton(pts)
            bo_qua = bool(ra) or _dao_lr(cen)
            bx, by = (h[0] + h[2]) / 2, (h[1] + h[3]) / 2
            rel = {sk: (x - bx, y - by) for sk, (x, y) in cen.items()}
            if truoc and truoc[0] == frame - 1 and not bo_qua and not truoc[3]:
                for sk, (x, y) in rel.items():
                    if sk in truoc[1]:
                        d = ((x - truoc[1][sk][0]) ** 2 + (y - truoc[1][sk][1]) ** 2) ** 0.5
                        if d > NGUONG_NHAY * rong:
                            nhay.append((frame, sk, d / rong))
            truoc = (frame, rel, rong, bo_qua)

            mat, mui, mieng = _y_tb(pts, 14, 29), _y_tb(pts, 10, 13), _y_tb(pts, 30, 49)
            if None not in (mat, mui, mieng) and not (mat < mui < mieng):
                doc.append(frame)

        for seg in gop_frame(list(ngoai)):
            ids = sorted({p for f in range(seg[0], seg[1] + 1) for p in ngoai.get(f, [])})
            flag("dms", clip, f"{seg[0]}-{seg[1]}", "diem_ngoai_hop", "tb", "Bài 3",
                 f"điểm {ids} nằm ngoài hộp mặt")
        for seg in gop_frame([f for f, _, _ in nhay]):
            ds = [(sk, r) for f, sk, r in nhay if seg[0] <= f <= seg[1]]
            sk, r = max(ds, key=lambda t: t[1])
            flag("dms", clip, f"{seg[0]}-{seg[1]}", "nhay_diem", "tb", "Bài 3",
                 f"skeleton {sk} nhảy {r:.0%} bề rộng mặt giữa hai frame")
        for seg in gop_frame(doc):
            flag("dms", clip, f"{seg[0]}-{seg[1]}", "thu_tu_doc", "thap", "Bài 3",
                 "mắt < mũi < miệng bị đảo theo trục dọc (mặt ngửa là hợp lệ, mở video để xem)")
