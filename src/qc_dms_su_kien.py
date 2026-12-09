"""qc_dms_su_kien.py — quy tắc DMS: sự kiện, EAR, MAR. Người phụ trách: A.

Mỗi hàm nhận (L, flag): L là lô đã nạp bởi kiem_cabin.nap_lo, flag là kiem_cabin.flag.
Đặc tả từng quy tắc nằm ở docstring của hàm cùng tên trong kiem_cabin.py.
"""


from cabin_chuan import GIA_TRI, SO_FRAME_TOI_THIEU
from qc_chung import gop_frame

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


def todo4(L, flag):
    """TODO-4: EAR theo từng clip."""
    return


def tuychon_dms_mar_kich_ban(L, flag):
    """(+) MAR và số sự kiện theo kịch bản."""
    return
