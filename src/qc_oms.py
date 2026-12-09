"""qc_oms.py — quy tắc OMS: mặt nạ dây (Bài 2), pose (Bài 4), OMS nâng cao. Người phụ trách: B.

Mỗi hàm nhận (L, flag): L là lô đã nạp bởi kiem_cabin.nap_lo, flag là kiem_cabin.flag.
Đặc tả từng quy tắc nằm ở docstring của hàm cùng tên trong kiem_cabin.py.
"""
from collections import defaultdict


# ---------------------------------------------------------------------------
# Tiện ích nội bộ
# ---------------------------------------------------------------------------

def _seg_to_polygon(flat_list):
    """Chuyển flat COCO polygon [x1,y1,x2,y2,...] sang list (x, y) tuple cho PIL."""
    coords = flat_list
    return [(coords[i], coords[i + 1]) for i in range(0, len(coords) - 1, 2)]


def _mask_from_polygon(polygon, img_w, img_h):
    """Vẽ polygon lên ảnh nhị phân numpy (uint8). Trả None nếu thiếu PIL/numpy."""
    try:
        from PIL import Image, ImageDraw
        import numpy as np
    except ImportError:
        return None
    img = Image.new("L", (img_w, img_h), 0)
    if len(polygon) >= 3:
        ImageDraw.Draw(img).polygon(polygon, fill=1)
    return np.array(img, dtype=np.uint8)


def _img_size(coco, image_id):
    """Trả (width, height) của image_id từ COCO metadata."""
    for img in coco["images"]:
        if img["id"] == image_id:
            return img["width"], img["height"]
    return 1280, 800   # fallback


def _seat_theo_hong(L, ann_id):
    """Ghế thật của person theo trung điểm hông (pose 12/13) và so_do_ghe.json.

    Trả về mã ghế nếu tính được, None nếu không đủ điểm hông.
    Dùng để tránh cờ nhầm 'thiếu mặt nạ' khi seat của person bị dán sai
    nhưng ghế thật (theo hông) vẫn có dây.
    """
    pose_pts = L["pose"].get(ann_id, {})
    p12, p13 = pose_pts.get(12), pose_pts.get(13)
    if p12 is None or p13 is None:
        return None
    if p12["x"] == "" or p13["x"] == "" or p12["outside"] == "1" or p13["outside"] == "1":
        return None
    mx = (float(p12["x"]) + float(p13["x"])) / 2
    my = (float(p12["y"]) + float(p13["y"])) / 2
    for seat, v in L["vung_ghe"].items():
        x1, y1, x2, y2 = v
        if x1 <= mx <= x2 and y1 <= my <= y2:
            return seat
    return None


# ---------------------------------------------------------------------------
# TODO-6: mặt nạ dây an toàn
# ---------------------------------------------------------------------------

def todo6(L, flag):
    """TODO-6 (Bài 2): kiểm mặt nạ dây an toàn.

    Quy tắc:
    1. thieu_mat_na  — person belt=fastened mà ghế đó không có mặt nạ part=diagonal
    2. mat_na_phu_tay — cổ tay (pose điểm 10, 11) Visible nằm trong vùng mặt nạ dây chéo
    3. mat_na_trung  — hai mặt nạ diagonal trùng > 30% diện tích mặt nạ nhỏ hơn
    """
    ten = L["ten_lop"]
    coco = L["coco"]

    # Duyệt từng ảnh
    for image_id, anns in L["anh"].items():
        persons = [a for a in anns
                   if ten[a["category_id"]] == "person"]
        diags = [a for a in anns
                 if ten[a["category_id"]] == "seatbelt"
                 and a.get("attributes", {}).get("part") == "diagonal"]

        # --- Quy tắc 1: thieu_mat_na ---
        # Index mặt nạ diagonal theo ghế
        diag_by_seat = defaultdict(list)
        for d in diags:
            seat = d.get("attributes", {}).get("seat", "")
            if seat:
                diag_by_seat[seat].append(d)

        for p in persons:
            at = p.get("attributes", {})
            if at.get("belt") != "fastened":
                continue
            # Person bị che: belt=fastened lúc này là nhãn sai (quy tắc belt_doan,
            # điểm cộng), không phải thiếu mặt nạ — bỏ qua để không cờ nhầm.
            if at.get("occluded"):
                continue
            seat = at.get("seat", "")
            if not seat:
                continue
            # Ghế thật theo trung điểm hông (nếu đủ pose): tránh cờ nhầm khi
            # seat của person dán sai nhưng ghế thật (theo hông) vẫn có dây.
            seat_hong = _seat_theo_hong(L, p["id"])
            co_day = diag_by_seat.get(seat) or (seat_hong and diag_by_seat.get(seat_hong))
            if not co_day:
                flag("oms", image_id, f"ann={p['id']}", "thieu_mat_na", "cao", "Bài 2",
                     f"seat={seat} belt=fastened nhưng không có mặt nạ diagonal")

        # --- Quy tắc 2: mat_na_phu_tay ---
        # Với mỗi person có pose, kiểm điểm cổ tay Visible có nằm trong mặt nạ diagonal cùng ghế
        img_w, img_h = _img_size(coco, image_id)

        for p in persons:
            ann_id = p["id"]
            pose_pts = L["pose"].get(ann_id, {})
            seat = p.get("attributes", {}).get("seat", "")
            masks_for_seat = diag_by_seat.get(seat, [])
            if not masks_for_seat or not pose_pts:
                continue

            # Vẽ mặt nạ hợp nhất của tất cả diagonal cùng ghế
            try:
                import numpy as np
                combined = None
                for d in masks_for_seat:
                    if not d.get("segmentation"):
                        continue
                    poly = _seg_to_polygon(d["segmentation"][0])
                    m = _mask_from_polygon(poly, img_w, img_h)
                    if m is None:
                        continue
                    combined = m if combined is None else np.maximum(combined, m)

                if combined is None:
                    continue

                # Điểm 10 (co_tay_R) và 11 (co_tay_L)
                for pt_id in (10, 11):
                    pt = pose_pts.get(pt_id)
                    if pt is None:
                        continue
                    # Visible = có toạ độ, occluded=0, outside=0
                    if pt["x"] == "" or pt["occluded"] == "1" or pt["outside"] == "1":
                        continue
                    px, py = int(float(pt["x"])), int(float(pt["y"]))
                    if 0 <= py < img_h and 0 <= px < img_w and combined[py, px] == 1:
                        flag("oms", image_id, f"ann={ann_id}", "mat_na_phu_tay", "cao", "Bài 2",
                             f"cổ tay điểm {pt_id} nằm trong mặt nạ diagonal seat={seat}")
            except Exception:
                pass

        # --- Quy tắc 3: mat_na_trung ---
        # Mỗi cặp mặt nạ diagonal trong cùng ảnh: trùng > 30% diện tích mặt nạ nhỏ hơn
        if len(diags) < 2:
            continue

        img_w, img_h = _img_size(coco, image_id)

        try:
            import numpy as np
            masks = []
            for d in diags:
                if not d.get("segmentation"):
                    continue
                poly = _seg_to_polygon(d["segmentation"][0])
                m = _mask_from_polygon(poly, img_w, img_h)
                if m is not None:
                    masks.append((d, m))

            for i in range(len(masks)):
                for j in range(i + 1, len(masks)):
                    ann_a, m_a = masks[i]
                    ann_b, m_b = masks[j]
                    area_a = int(m_a.sum())
                    area_b = int(m_b.sum())
                    if area_a == 0 or area_b == 0:
                        continue
                    intersection = int((m_a & m_b).sum())
                    smaller_area = min(area_a, area_b)
                    if intersection / smaller_area > 0.30:
                        flag("oms", image_id,
                             f"ann={ann_a['id']};{ann_b['id']}",
                             "mat_na_trung", "cao", "Bài 2",
                             f"trùng {intersection/smaller_area:.0%} diện tích mặt nạ nhỏ hơn")
        except Exception:
            pass


# ---------------------------------------------------------------------------
# TODO-7: pose 17 điểm
# ---------------------------------------------------------------------------

def todo7(L, flag):
    """TODO-7 (Bài 4): kiểm pose 17 điểm.

    Quy tắc:
    1. thieu_pose      — person không có skeleton nào (không có dòng nào trong pose_points)
    2. pose_occ_out    — điểm vừa occluded=1 vừa outside=1
    3. pose_thieu_scope — < 6 điểm Visible mà scope khác 'UNCERTAIN_SCOPE'
                          (khi mốc đầu 1–5 còn hiện diện)
    4. pose_dao_lr     — x(điểm 7, vai_L) < x(điểm 6, vai_R)
                         hoặc x(điểm 13, hang_L) < x(điểm 12, hang_R)
                         KHÔNG kiểm cổ tay (khoanh tay là hợp lệ)
    """
    ten = L["ten_lop"]

    for image_id, anns in L["anh"].items():
        persons = [a for a in anns if ten[a["category_id"]] == "person"]

        for p in persons:
            ann_id = p["id"]
            pose_pts = L["pose"].get(ann_id, {})

            # --- Quy tắc 1: thieu_pose ---
            if not pose_pts:
                flag("oms", image_id, f"ann={ann_id}", "thieu_pose", "cao", "Bài 4",
                     "person không có skeleton pose")
                continue   # không cần kiểm thêm

            # --- Quy tắc 2: pose_occ_out ---
            for pt_id, pt in pose_pts.items():
                if pt["occluded"] == "1" and pt["outside"] == "1":
                    flag("oms", image_id, f"ann={ann_id}", "pose_occ_out", "cao", "Bài 4",
                         f"điểm {pt_id} vừa occluded vừa outside")
                    break   # một cờ mỗi person

            # --- Quy tắc 3: pose_thieu_scope ---
            # Điểm Visible = có x, occluded=0, outside=0
            visible_pts = {pid for pid, pt in pose_pts.items()
                           if pt["x"] != "" and pt["occluded"] == "0" and pt["outside"] == "0"}
            # Có mốc đầu (1–5) nào hiện diện không?
            moc_dau_ids = {1, 2, 3, 4, 5}
            has_moc_dau = bool(moc_dau_ids & set(pose_pts.keys()))
            if has_moc_dau:
                scope = pose_pts[next(iter(pose_pts))].get("scope", "")
                if len(visible_pts) < 6 and scope != "UNCERTAIN_SCOPE":
                    flag("oms", image_id, f"ann={ann_id}", "pose_thieu_scope", "cao", "Bài 4",
                         f"chỉ {len(visible_pts)} điểm Visible nhưng scope='{scope}'")

            # --- Quy tắc 4: pose_dao_lr ---
            # vai_L=7 (lẻ=trái ảnh) phải có x lớn hơn vai_R=6 (chẵn=phải ảnh)
            # hang_L=13 phải có x lớn hơn hang_R=12
            # (trái ảnh = x nhỏ hơn vì COCO: x tăng từ trái sang phải,
            #  nhưng theo cabin_chuan: L số lẻ = trái ảnh => x(L) < x(R))
            # => cờ khi x(L) >= x(R)  (đảo)
            for pt_l, pt_r in [(7, 6), (13, 12)]:
                r_pt = pose_pts.get(pt_r)
                l_pt = pose_pts.get(pt_l)
                if r_pt is None or l_pt is None:
                    continue
                if r_pt["x"] == "" or l_pt["x"] == "":
                    continue
                if r_pt["outside"] == "1" or l_pt["outside"] == "1":
                    continue
                x_l = float(l_pt["x"])
                x_r = float(r_pt["x"])
                # Trái ảnh (L) phải có x < phải ảnh (R)
                if x_l >= x_r:
                    flag("oms", image_id, f"ann={ann_id}", "pose_dao_lr", "cao", "Bài 4",
                         f"điểm {pt_l}(L) x={x_l:.1f} >= điểm {pt_r}(R) x={x_r:.1f}")
                    break   # một cờ mỗi person


# ---------------------------------------------------------------------------
# Tùy chọn (+)
# ---------------------------------------------------------------------------

def _visible(pt):
    """Điểm pose Visible: có toạ độ, không Occluded, không Outside."""
    return pt is not None and pt["x"] != "" and pt["occluded"] == "0" and pt["outside"] == "0"


def _tam_box(bbox):
    x, y, w, h = bbox
    return x + w / 2, y + h / 2


def _trong_box(diem, bbox):
    x, y, w, h = bbox
    return x <= diem[0] <= x + w and y <= diem[1] <= y + h


def tuychon_oms_nang_cao(L, flag):
    """(+) OMS nâng cao.

    - seat_theo_hong: trung điểm hông (pose 12-13) nằm ở ghế khác với nhãn seat của person.
    - belt_khong_can_cu: belt=fastened mà cả hai vai (pose 6, 7) đều không Visible, tức không có
      căn cứ nhìn thấy dây. Ca bị che chân nhưng vai vẫn thấy dây là hợp lệ nên không bị cờ.
    - ghe_tre_lech: person nằm trong box child_seat nhưng seat khác seat của ghế trẻ em.
    - ghe_tre_khong_tre (mức thấp): child_seat không có person nào ngồi (theo seat hoặc theo vị trí).
      Chưa biết ghế trống thật hay thiếu nhãn trẻ, phải mở ảnh mới quyết.
    """
    ten = L["ten_lop"]
    for image_id, anns in L["anh"].items():
        persons = [a for a in anns if ten[a["category_id"]] == "person"]
        ghe_tre = [a for a in anns if ten[a["category_id"]] == "child_seat"]

        for p in persons:
            at = p.get("attributes", {})
            seat = at.get("seat", "")

            seat_hong = _seat_theo_hong(L, p["id"])
            if seat and seat_hong and seat_hong != seat:
                flag("oms", image_id, f"ann={p['id']}", "seat_theo_hong", "tb", "Bài 1",
                     f"nhãn seat={seat} nhưng trung điểm hông ở {seat_hong}")

            pts = L["pose"].get(p["id"], {})
            if at.get("belt") == "fastened" and pts and not _visible(pts.get(6)) and not _visible(pts.get(7)):
                flag("oms", image_id, f"ann={p['id']}", "belt_khong_can_cu", "tb", "Bài 2",
                     "belt=fastened nhưng cả hai vai (6, 7) không Visible, không có căn cứ nhìn thấy dây")

        for cs in ghe_tre:
            seat_cs = cs.get("attributes", {}).get("seat", "")
            ngoi = [p for p in persons if _trong_box(_tam_box(p["bbox"]), cs["bbox"])]
            for p in ngoi:
                seat_p = p.get("attributes", {}).get("seat", "")
                if seat_p and seat_cs and seat_p != seat_cs:
                    flag("oms", image_id, f"ann={p['id']};{cs['id']}", "ghe_tre_lech", "tb", "Bài 1",
                         f"person seat={seat_p} nằm trong box ghế trẻ em seat={seat_cs}")
            cung_ghe = any(p.get("attributes", {}).get("seat") == seat_cs for p in persons)
            if not ngoi and not cung_ghe:
                flag("oms", image_id, f"ann={cs['id']}", "ghe_tre_khong_tre", "thap", "Bài 1",
                     f"ghế trẻ em {seat_cs} không có person: ghế trống hay thiếu nhãn trẻ, mở ảnh để quyết")
