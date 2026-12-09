"""qc_dms_su_kien.py — quy tắc DMS: sự kiện, EAR, MAR. Người phụ trách: A.

Mỗi hàm nhận (L, flag): L là lô đã nạp bởi kiem_cabin.nap_lo, flag là kiem_cabin.flag.
Đặc tả từng quy tắc nằm ở docstring của hàm cùng tên trong kiem_cabin.py.
"""


import statistics

from cabin_chuan import GIA_TRI, SO_FRAME_TOI_THIEU, ear_mat, mar
from qc_chung import gop_frame, diem_dung_duoc

# loại sự kiện -> (cột nhãn frame, giá trị nhãn tương ứng)
DOAN_OPEN_TOI_THIEU = 5     # đoạn eye=open trong sự kiện eyes_closed phải >= 5 frame mới báo (như TODO-4)
NHAN_CUA_SU_KIEN = {"eyes_closed": ("eye", "closed"), "yawn": ("mouth", "yawn"), "phone": ("gaze", "phone")}


def _su_kien_hop_le(L, clip):
    """Sự kiện của clip dạng (event, start, end, row); bỏ dòng end < start (đã có cờ end_nho_hon_start)."""
    return [(e["event"], int(e["start"]), int(e["end"]), e["row"]) for e in L["events"].get(clip, [])
            if int(e["end"]) >= int(e["start"])]


def _chong_nhau(a, b):
    return a[1] <= b[2] and b[1] <= a[2]


def todo3(L, flag):
    """TODO-3 (DMS): đối chiếu hai chiều giữa events.csv và nhãn từng frame (frames.csv).

    a) su_kien_vs_frame   : trong sự kiện eyes_closed có đoạn eye=open >= 5 frame -> báo từng đoạn open;
                            sự kiện yawn/phone có dưới một nửa frame mouth=yawn / gaze=phone -> báo cả sự kiện.
                            Sự kiện chồng nhau cùng loại chỉ báo chong_lan, không so nhãn (so sánh mơ hồ).
    b) frame_thieu_su_kien: đoạn eye=closed >= 16, mouth=yawn >= 30, gaze=phone >= 30 frame liên tục mà
                            sự kiện cùng loại phủ ít hơn một nửa đoạn. Sự kiện end < start vẫn được tính phủ
                            theo khoảng đã đảo (cờ cho dòng đó là end_nho_hon_start).
    c) gia_tri_khong_hop_le: nhãn frame ngoài GIA_TRI (kể cả rỗng), gộp thành đoạn theo từng cột.
    d) chong_lan          : hai sự kiện cùng loại trong một clip chồng nhau -> báo đoạn hợp của hai sự kiện.
    """
    for clip, frames in L["frames"].items():
        nhan = {int(r["frame"]): r for r in frames}
        sk = _su_kien_hop_le(L, clip)

        # d) chồng lấn: ghi lại sự kiện bị chồng để bỏ qua ở bước (a)
        bi_chong = set()
        for i, a in enumerate(sk):
            for b in sk[i + 1:]:
                if a[0] == b[0] and _chong_nhau(a, b):
                    bi_chong |= {a, b}
                    flag("dms", clip, f"{min(a[1], b[1])}-{max(a[2], b[2])}", "chong_lan", "tb", "DMS",
                         f"dòng {a[3]} và {b[3]}: hai sự kiện {a[0]} chồng nhau")

        # a) sự kiện -> nhãn frame
        for ten, s, t, row in sk:
            if (ten, s, t, row) in bi_chong or ten not in NHAN_CUA_SU_KIEN:
                continue
            cot, gt = NHAN_CUA_SU_KIEN[ten]
            trong = [f for f in range(s, t + 1) if f in nhan]
            if ten == "eyes_closed":
                for a, b in gop_frame([f for f in trong if nhan[f]["eye"] == "open"]):
                    if b - a + 1 < DOAN_OPEN_TOI_THIEU:      # 1-4 frame ở mép là nhiễu chuyển nhãn
                        continue
                    flag("dms", clip, f"{a}-{b}", "su_kien_vs_frame", "cao", "DMS",
                         f"dòng {row}: eyes_closed {s}-{t} nhưng eye=open ở {a}-{b}")
            elif trong and sum(nhan[f][cot] == gt for f in trong) * 2 < len(trong):
                co = sum(nhan[f][cot] == gt for f in trong)
                flag("dms", clip, f"{s}-{t}", "su_kien_vs_frame", "cao", "DMS",
                     f"dòng {row}: {ten} {s}-{t} chỉ có {co}/{len(trong)} frame {cot}={gt}")

        # b) nhãn frame -> sự kiện
        for ten, (cot, gt) in NHAN_CUA_SU_KIEN.items():
            phu = set()
            for e in L["events"].get(clip, []):
                if e["event"] == ten:
                    a, b = sorted((int(e["start"]), int(e["end"])))
                    phu.update(range(a, b + 1))
            for a, b in gop_frame([f for f, r in nhan.items() if r[cot] == gt]):
                dai = b - a + 1
                if dai >= SO_FRAME_TOI_THIEU[ten] and sum(f in phu for f in range(a, b + 1)) * 2 < dai:
                    flag("dms", clip, f"{a}-{b}", "frame_thieu_su_kien", "cao", "DMS",
                         f"{cot}={gt} liên tục {dai} frame nhưng thiếu sự kiện {ten}")

        # c) nhãn ngoài tập giá trị
        for cot, hop_le in GIA_TRI.items():
            for a, b in gop_frame([f for f, r in nhan.items() if r[cot] not in hop_le]):
                flag("dms", clip, f"{a}-{b}", "gia_tri_khong_hop_le", "tb", "DMS",
                     f"nhãn {cot} ngoài {hop_le} ở {a}-{b}")


TY_LE_EAR_NHAM = 0.45        # EAR dưới 45% mức mở của chính clip là mắt nhắm/gần nhắm
DOAN_EAR_TOI_THIEU = 5       # đoạn tối thiểu (frame)
MAU_EAR_TOI_THIEU = 10       # cần ít nhất ngần này frame eye=open có EAR để ước lượng mức mở


def todo4(L, flag):
    """TODO-4 (DMS × Bài 3): EAR đối chiếu nhãn eye, ngưỡng RIÊNG theo từng clip và từng mắt.

    - EAR mỗi mắt tính bằng ear_mat() trên các điểm không Outside (mattrai 14–21, matphai 22–29).
    - Mức "mắt mở" của clip = trung vị EAR ở các frame eye=open của chính clip, mỗi mắt một mức riêng.
    - Cờ ear_vs_nhan: đoạn >= 5 frame eye=open mà EAR của một mắt < 45% mức mở. Hai mắt cùng lệch ở
      cùng đoạn thì gộp thành một cờ. Người đeo kính có EAR lúc mở thấp hơn nhưng ổn định, nên mức mở
      theo clip không cờ nhầm cả clip như ngưỡng chung 0,2.
    Mỗi cờ là một câu hỏi: nhãn sai (mắt nhắm thật) hay điểm Bài 3 sai (lóa kính)? -> mở video/ear.
    """
    for clip, frames in L["frames"].items():
        mo = [int(r["frame"]) for r in frames if r["eye"] == "open"]
        ear = {m: {} for m in ("mattrai", "matphai")}         # mắt -> {frame: EAR}
        for f in mo:
            diem = diem_dung_duoc(L, clip, f)
            for m in ear:
                v = ear_mat(diem, m)
                if v is not None:
                    ear[m][f] = v
        lech = {}                                               # frame -> tên các mắt lệch
        for m, theo_frame in ear.items():
            if len(theo_frame) < MAU_EAR_TOI_THIEU:
                continue
            nguong = TY_LE_EAR_NHAM * statistics.median(theo_frame.values())
            for a, b in gop_frame([f for f, v in theo_frame.items() if v < nguong]):
                if b - a + 1 >= DOAN_EAR_TOI_THIEU:
                    for f in range(a, b + 1):
                        lech.setdefault(f, set()).add(m)
        for a, b in gop_frame(lech):
            mat = sorted({m for f in range(a, b + 1) for m in lech.get(f, ())})
            flag("dms", clip, f"{a}-{b}", "ear_vs_nhan", "tb", "DMS × Bài 3",
                 f"eye=open nhưng EAR < {TY_LE_EAR_NHAM:.0%} mức mở của clip ({', '.join(mat)}): "
                 "nhãn sai hay điểm sai?")


MAR_CAO = 0.5                # ngáp ~0,97; nói chuyện <= ~0,3; môi đóng ~0,06 (đo trên lô luyện và lô chấm)
DOAN_MAR_TOI_THIEU = 10      # đoạn MAR cao tối thiểu (frame) mà mouth không phải yawn


def _ky_vong(chuoi):
    """'eyes_closed=1;yawn=1' -> {'eyes_closed': 1, 'yawn': 1}; '-' hoặc rỗng -> {}."""
    out = {}
    for phan in chuoi.split(";"):
        ten, _, so = phan.partition("=")
        if so.strip().isdigit():
            out[ten.strip()] = int(so)
    return out


def tuychon_dms_mar_kich_ban(L, flag):
    """(+) MAR và số sự kiện theo kịch bản (mã điểm cộng mar_vs_nhan, lech_kich_ban).

    - mar_vs_nhan  : MAR môi trong (42/46, 44/48) >= 0,5 liên tục >= 10 frame mà mouth khác yawn
                     -> có thể bỏ sót nhãn ngáp (hoặc nói to, hợp lệ): báo đoạn a-b, người kiểm mở video.
    - lech_kich_ban: số sự kiện từng loại trong events.csv khác su_kien_ky_vong của kịch bản (manifest ->
                     kich_ban.csv) -> cờ cấp clip (vi_tri để trống).
    """
    kich_ban_cua = {r["file"].rsplit(".", 1)[0]: r["scenario"] for r in L["manifest"]}
    for clip, frames in L["frames"].items():
        cao = []
        for r in frames:
            v = mar(diem_dung_duoc(L, clip, int(r["frame"])))
            if v is not None and v >= MAR_CAO and r["mouth"] != "yawn":
                cao.append(int(r["frame"]))
        for a, b in gop_frame(cao):
            if b - a + 1 >= DOAN_MAR_TOI_THIEU:
                flag("dms", clip, f"{a}-{b}", "mar_vs_nhan", "tb", "DMS",
                     f"MAR >= {MAR_CAO} trong {b - a + 1} frame nhưng mouth không phải yawn")

        kb = L["kich_ban"].get(kich_ban_cua.get(clip, ""))
        if kb is None:
            continue
        mong, co = _ky_vong(kb["su_kien_ky_vong"]), {}
        for e in L["events"].get(clip, []):
            co[e["event"]] = co.get(e["event"], 0) + 1
        khac = [f"{t}: kỳ vọng {mong.get(t, 0)}, có {co.get(t, 0)}"
                for t in sorted(set(mong) | set(co)) if mong.get(t, 0) != co.get(t, 0)]
        if khac:
            flag("dms", clip, "", "lech_kich_ban", "tb", "DMS",
                 f"kịch bản {kb['scenario']} ({kb['su_kien_ky_vong']}): " + "; ".join(khac))
