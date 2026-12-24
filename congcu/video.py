"""Tạo video bài giảng từ kịch bản YAML: giọng đọc trước, hình chạy khớp theo giọng.

Dùng:  chay.bat video du-an/bai.yaml --nhap     (bản nháp nhanh + ảnh soi lỗi)
       chay.bat video du-an/bai.yaml            (bản Full HD)
"""
import argparse
import asyncio
import hashlib
import importlib.util
import math
import re
import shutil
import subprocess
import sys
import warnings
from pathlib import Path

warnings.filterwarnings("ignore")

from chung import GOC, SAN_PHAM, LoiNoiDung, chay, doc_yaml, khong_dau
from cong_thuc import DAU_TRANG, van_ban

# giới tính - miền: (giọng chạy trên máy, giọng dự phòng qua mạng)
_NU, _NAM = "vi-VN-HoaiMyNeural", "vi-VN-NamMinhNeural"
GIONG = {"nu-nam": ("Thùy Dung", _NU), "nam-nam": ("Thái Sơn", _NAM),
         "nu-bac": ("Trúc Ly", _NU), "nam-bac": ("Hải Đăng", _NAM),
         "nu-trung": ("Ngọc Trân", _NU), "nam-trung": ("Quang Sơn", _NAM)}
MAU = {
    "sang": dict(nen="#F7FAFF", chu="#1B2A44", nhan="#D9480F", phu="#0B7285", mo="#8A97AB",
                 the="#FFFFFF", dung="#087F5B", sai="#C92A2A"),
    "toi": dict(nen="#0B132B", chu="#F8FAFC", nhan="#FFD166", phu="#4CC9F0", mo="#7C8AA5",
                the="#16213E", dung="#2DD4BF", sai="#FB7185"),
    "bang": dict(nen="#1A3B2A", chu="#F5F0E8", nhan="#FFD166", phu="#8FD3FE", mo="#8FAA9B",
                 the="#234B37", dung="#06D6A0", sai="#FF8FA3"),
}
LOAI_CANH = ("mo_dau", "noi_dung", "do_thi", "hinh", "trac_nghiem", "ket", "tu_viet")
NGHI = 0.35  # khoảng lặng sau mỗi câu đọc


# ---------------------------------------------------------------- kịch bản
def cac_loi_doc(canh):
    """Mọi đoạn cần đọc trong một cảnh, theo thứ tự."""
    if canh["loai"] == "trac_nghiem":
        return [canh.get("doc"), canh.get("doc_giai")]
    ra = [canh.get("doc")] if canh.get("doc") else []
    return ra + [b.get("doc") for b in canh.get("buoc", [])]


def kiem_tra(kb):
    loi = []
    if kb.get("mau", "sang") not in MAU:
        loi.append(f"mau phải là một trong {list(MAU)}.")
    if kb.get("giong", "nu-nam") not in GIONG:
        loi.append(f"giong phải là một trong {list(GIONG)} (giới tính - miền).")
    if not kb.get("canh"):
        raise LoiNoiDung("Kịch bản chưa có 'canh'.")
    for i, c in enumerate(kb["canh"], 1):
        cho = f"Cảnh {i} ({c.get('loai')})"
        if c.get("loai") not in LOAI_CANH:
            loi.append(f"{cho}: loai phải là một trong {list(LOAI_CANH)}.")
            continue
        if c["loai"] in ("noi_dung", "do_thi", "hinh", "ket", "tu_viet") and not c.get("buoc"):
            loi.append(f"{cho}: thiếu 'buoc'.")
        if c["loai"] == "do_thi" and not c.get("ham"):
            loi.append(f"{cho}: thiếu 'ham'.")
        if c["loai"] == "hinh" and not c.get("diem"):
            loi.append(f"{cho}: thiếu 'diem' (toạ độ các điểm).")
        if c["loai"] == "trac_nghiem":
            loi += [f"{cho}: thiếu '{k}'." for k in ("cau_hoi", "A", "B", "C", "D", "doc", "doc_giai") if not c.get(k)]
            if c.get("dap_an") not in list("ABCD"):
                loi.append(f"{cho}: dap_an phải là A, B, C hoặc D.")
        for d in cac_loi_doc(c):
            if not d:
                loi.append(f"{cho}: có bước thiếu lời đọc 'doc'.")
            elif re.search(r"[$\\^_{}=<>√∫±≤≥²³→⇒]", d):
                loi.append(f"{cho}: lời đọc còn ký hiệu toán, hãy viết thành chữ để máy đọc đúng "
                           f"(x² → 'x bình phương', = → 'bằng'): \"{d[:70]}\"")
    if loi:
        raise LoiNoiDung("Kịch bản còn lỗi:\n- " + "\n- ".join(dict.fromkeys(loi)))


# ---------------------------------------------------------------- giọng đọc
def do_dai(f):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(f)],
                       capture_output=True, text=True)
    try:
        return float(r.stdout.strip())
    except ValueError:
        return 0.0


async def doc_het(viec, giong, toc_do):
    """Dịch vụ giọng đọc miễn phí hay ngắt giữa chừng: đọc nhiều vòng, vòng sau chỉ làm đoạn còn thiếu."""
    import edge_tts
    cong = asyncio.Semaphore(4)

    async def mot(chu, f):
        tam = f.with_suffix(".tam")
        async with cong:
            try:
                await asyncio.wait_for(edge_tts.Communicate(chu, giong, rate=toc_do).save(str(tam)), 5)
                if do_dai(tam) > 0.2:
                    tam.replace(f)
                    return None
                return "tệp âm thanh rỗng"
            except Exception as e:
                return type(e).__name__
            finally:
                tam.unlink(missing_ok=True)

    loi = []
    for vong in range(25):
        con = [(c, f) for c, f in viec if not f.exists()]
        if not con:
            return
        if vong:
            await asyncio.sleep(1)
        loi = [k for k in await asyncio.gather(*(mot(c, f) for c, f in con)) if k]
    con = [c for c, f in viec if not f.exists()]
    if con:
        raise LoiNoiDung(f"Còn {len(con)}/{len(viec)} đoạn chưa lấy được giọng đọc ({', '.join(sorted(set(loi)))}). "
                         "Dịch vụ giọng đọc đang bận hoặc mạng yếu. Đợi 1-2 phút rồi chạy lại đúng lệnh này; "
                         "các đoạn đã xong được giữ nguyên.")


def doc_offline(viec, ten):
    """VieNeu-TTS: giọng tiếng Việt chạy ngay trên máy, không cần mạng sau lần tải đầu."""
    import contextlib
    import io
    import logging
    logging.disable(logging.WARNING)
    with contextlib.redirect_stderr(io.StringIO()):
        from vieneu import Vieneu
        tts = Vieneu(mode="v3turbo")
    for i, (c, f) in enumerate(viec, 1):
        tam = f.with_name("tam-" + f.name)
        tts.save(tts.infer(text=c, voice=ten), str(tam))
        if do_dai(tam) < 0.3:
            raise RuntimeError(f"giọng đọc rỗng ở câu: {c[:50]}")
        tam.replace(f)
        print(f"  giọng đọc {i}/{len(viec)}", flush=True)
    logging.disable(logging.NOTSET)


def tao_giong(kb, thu_muc, im_lang):
    thu_muc.mkdir(parents=True, exist_ok=True)
    ten, du_phong = GIONG[kb.get("giong", "nu-nam")]
    toc_do = float(kb.get("toc_do_doc", 1.0))
    cau = list(dict.fromkeys(d for c in kb["canh"] for d in cac_loi_doc(c)))
    if im_lang:
        return {d: (None, max(1.5, len(d.split()) / 3.2)) for d in cau}

    def tep(d, kieu):
        return thu_muc / (hashlib.sha1(f"{d}|{kieu}".encode()).hexdigest()[:16] + ".wav")

    bang = {d: tep(d, ten) for d in cau}
    viec = [(d, f) for d, f in bang.items() if not f.exists()]
    if viec:
        print(f"Đang tạo {len(viec)} đoạn giọng đọc ({ten})...", flush=True)
        try:
            doc_offline(viec, ten)
        except Exception as e:
            print(f"Giọng đọc trên máy bị lỗi ({type(e).__name__}: {e}). Chuyển sang giọng đọc qua mạng...", flush=True)
            bang = {d: tep(d, du_phong) for d in cau}  # đọc lại hết để cả video cùng một giọng
            viec = [(d, f) for d, f in bang.items() if not f.exists()]
            if viec:
                asyncio.run(doc_het(viec, du_phong, "-5%"))
    if toc_do != 1.0:
        for d, f in list(bang.items()):
            g = f.with_name(f"{f.stem}-{toc_do:g}.wav")
            if not g.exists():
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(f), "-af", f"atempo={toc_do:g}", str(g)], check=True)
            bang[d] = g
    return {d: (f, do_dai(f)) for d, f in bang.items()}


# ---------------------------------------------------------------- cảnh phim
def tao_scene(kb, giong, moc):
    import manim as m
    import numpy as np
    from hinh import ham_so

    mau = MAU[kb.get("mau", "sang")]
    doc_dung = kb.get("ty_le") == "doc"
    RONG, CAO = m.config.frame_width, m.config.frame_height
    LE = 0.45 if doc_dung else 0.7
    BE_RONG = RONG - 2 * LE

    def mau_cua(ten, mac_dinh="chu"):
        return mau.get(ten or mac_dinh, ten or mau[mac_dinh])

    def chu(s, co=34, mau_chu="chu", dam=False, rong=None, giua=False):
        """Chữ tiếng Việt lẫn công thức LaTeX $...$, tự xuống dòng theo bề rộng."""
        ma = van_ban(s)
        rong = rong or BE_RONG
        pt = rong * 960 / co  # 1 đơn vị màn hình = 960/co điểm chữ
        nen = (f'#set text(font: "Be Vietnam Pro", weight: {600 if dam else 400}, lang: "vi")\n'
               f'#set par(leading: 0.75em)\n#show math.equation: set text(size: 1.12em)\n' + DAU_TRANG)
        than = f"#align({'center' if giua else 'left'})[{ma}]" if giua else ma
        o = m.Typst(f"#block(width: {pt:.1f}pt)[{than}]", font_size=co, typst_preamble=nen,
                    color=mau_cua(mau_chu), font_paths=[str(GOC / "congcu" / "font")])
        if o.width > rong:
            o.scale_to_fit_width(rong)
        return o

    class BaiGiang(m.MovingCameraScene):
        def noi(self, loi, *hoat_canh, run_time=None):
            """Đọc một câu và chạy hoạt cảnh trong lúc đọc."""
            f, dai = giong[loi]
            bat_dau = self.renderer.time
            if f:
                self.add_sound(str(f))
            self.add_subcaption(loi, duration=dai)
            if hoat_canh:
                self.play(*hoat_canh, run_time=run_time or min(1.6, max(0.6, dai * 0.6)))
            con = bat_dau + dai + NGHI - self.renderer.time
            if con > 0.04:
                self.wait(con)
            moc.append(self.renderer.time - 0.08)

        def don(self):
            """Xoá màn hình, giữ lại tên kênh."""
            bo = [o for o in self.mobjects if o is not self.kenh]
            if bo:
                self.play(*[m.FadeOut(o) for o in bo], run_time=0.45)

        def tieu_de(self, s):
            t = chu(s, 42, "phu", dam=True)
            t.to_edge(m.UP, buff=1.2 if doc_dung else 0.45).align_to([-RONG / 2 + LE, 0, 0], m.LEFT)
            g = m.Line([-RONG / 2 + LE, 0, 0], [-RONG / 2 + LE + 1.4, 0, 0], color=mau["nhan"], stroke_width=5)
            g.next_to(t, m.DOWN, buff=0.16).align_to(t, m.LEFT)
            self.play(m.FadeIn(t, shift=m.DOWN * 0.15), m.Create(g), run_time=0.6)
            return m.VGroup(t, g)

        def construct(self):
            self.camera.background_color = mau["nen"]
            self.kenh = None
            if kb.get("ten_kenh"):
                self.kenh = chu(kb["ten_kenh"], 18, "mo").to_corner(m.DR, buff=0.25)
                self.add(self.kenh)
            for i, c in enumerate(kb["canh"], 1):
                print(f"  Dựng cảnh {i}/{len(kb['canh'])}: {c['loai']}", flush=True)
                try:
                    getattr(self, "canh_" + c["loai"])(c)
                except (KeyError, IndexError, TypeError, ValueError) as e:
                    raise LoiNoiDung(f"Cảnh {i} ({c['loai']}) lỗi dữ liệu: {type(e).__name__}: {e}") from e
                self.don()
            self.wait(0.6)

        # ---- từng loại cảnh
        def canh_mo_dau(self, c):
            t = chu(c.get("tieu_de", kb.get("tieu_de", "")), 60, "chu", dam=True, giua=True, rong=BE_RONG * 0.92)
            g = m.Line(m.LEFT * 1.1, m.RIGHT * 1.1, color=mau["nhan"], stroke_width=7)
            nhom = m.VGroup(t, g)
            if c.get("phu_de"):
                nhom.add(chu(c["phu_de"], 32, "phu", giua=True, rong=BE_RONG * 0.85))
            nhom.arrange(m.DOWN, buff=0.42)
            self.noi(c["doc"], m.LaggedStart(*[m.FadeIn(o, shift=m.UP * 0.2) for o in nhom], lag_ratio=0.35))
            for b in c.get("buoc", []):
                self.noi(b["doc"])

        def viet_dong(self, b, khung, truoc, co=34):
            """Thêm một dòng vào khung chữ; đầy khung thì dòng cũ trôi đi."""
            (trai, phai), (tren, day) = khung
            o = chu(b["hien"], b.get("co", co), b.get("mau", "nhan" if b.get("nhan") else "chu"),
                    dam=bool(b.get("nhan")), rong=phai - trai - (0.5 if b.get("nhan") else 0))
            if o.height > tren - day:
                o.scale_to_fit_height(tren - day)
            vat = o
            if b.get("nhan"):
                the = m.RoundedRectangle(corner_radius=0.14, width=o.width + 0.5, height=o.height + 0.36,
                                         color=mau["nhan"], fill_color=mau["the"], fill_opacity=1, stroke_width=2.5)
                vat = m.VGroup(the, o.move_to(the))
            y = truoc[-1].get_bottom()[1] - 0.34 if truoc else tren
            hc = []
            if y - vat.height < day and truoc:
                bo, ds = [], list(truoc)
                can = vat.height - (y - day)
                while ds and ds[0].get_top()[1] - (ds[1].get_top()[1] if len(ds) > 1 else y) >= 0:
                    d = ds.pop(0)
                    bo.append(d)
                    len_ = tren - (ds[0].get_top()[1] if ds else y)
                    if len_ >= can:
                        break
                len_ = tren - (ds[0].get_top()[1] if ds else y)
                self.play(*[m.FadeOut(d, shift=m.UP * 0.3) for d in bo],
                          *[d.animate.shift(m.UP * len_) for d in ds], run_time=0.5)
                truoc[:] = ds
                y = truoc[-1].get_bottom()[1] - 0.34 if truoc else tren
            vat.move_to([0, y - vat.height / 2, 0]).align_to([trai, 0, 0], m.LEFT)
            truoc.append(vat)
            hc.append(m.FadeIn(vat, shift=m.UP * 0.15) if b.get("nhan") else m.Write(vat))
            return hc

        def khung_chu(self, td, hinh=None):
            tren = td.get_bottom()[1] - 0.45
            day = -CAO / 2 + (1.6 if doc_dung else 0.65)
            trai, phai = -RONG / 2 + LE, RONG / 2 - LE
            if hinh is not None:
                if doc_dung:
                    tren = hinh.get_bottom()[1] - 0.35
                else:
                    trai = hinh.get_right()[0] + 0.5
            return (trai, phai), (tren, day)

        def canh_noi_dung(self, c):
            td = self.tieu_de(c["tieu_de"])
            if c.get("doc"):
                self.noi(c["doc"])
            khung, dong = self.khung_chu(td), []
            for b in c["buoc"]:
                self.noi(b["doc"], *(self.viet_dong(b, khung, dong, 40) if b.get("hien") else []))

        canh_ket = canh_noi_dung

        def o_hinh(self, td):
            """Vùng dành cho hình: bên trái (ngang) hoặc phía trên (dọc)."""
            tren = td.get_bottom()[1] - 0.35
            if doc_dung:
                return BE_RONG, 5.4, np.array([0, tren - 2.7, 0])
            cao = tren + CAO / 2 - 0.65
            return 6.0, cao, np.array([-RONG / 2 + LE + 3.0, tren - cao / 2, 0])

        def canh_do_thi(self, c):
            td = self.tieu_de(c["tieu_de"])
            w, h, tam = self.o_hinh(td)
            x, y = c.get("x", [-4, 4]), c.get("y", [-4, 4])
            truc = m.Axes(x_range=[x[0], x[1], 1], y_range=[y[0], y[1], 1], x_length=w - 0.4, y_length=h - 0.3,
                          tips=True, axis_config=dict(color=mau["mo"], stroke_width=2.5, tip_width=0.16, tip_height=0.2,
                                                      include_ticks=(x[1] - x[0]) <= 24 and (y[1] - y[0]) <= 24)).move_to(tam)
            nhan = m.VGroup(chu("$x$", 28, "mo").next_to(truc.c2p(x[1], 0), m.DOWN, buff=0.15),
                            chu("$y$", 28, "mo").next_to(truc.c2p(0, y[1]), m.LEFT, buff=0.15))
            self.play(m.Create(truc), m.FadeIn(nhan), run_time=0.9)
            hinh = m.VGroup(truc, nhan)
            hams = {}
            for i, f in enumerate(c["ham"] if isinstance(c["ham"], list) else [c["ham"]]):
                f = f if isinstance(f, dict) else {"bieu_thuc": f}
                hams[f.get("ten", f"f{i + 1}")] = (ham_so(f["bieu_thuc"]), mau_cua(f.get("mau"), ["nhan", "phu", "dung"][i % 3]))
            if c.get("doc"):
                self.noi(c["doc"])
            khung, dong = self.khung_chu(td, hinh), []

            def duong(ten):
                g, mm = hams[ten]
                t = np.linspace(x[0], x[1], 900)
                with np.errstate(all="ignore"):
                    v = g(t)
                ok = np.isfinite(v) & (v >= y[0]) & (v <= y[1])
                nhom, doan = m.VGroup(), []
                for a, b, tot in zip(t, v, ok):
                    if tot and (not doan or abs(b - doan[-1][1]) < (y[1] - y[0]) / 3):
                        doan.append((a, b))
                    else:
                        if len(doan) > 2:
                            nhom.add(m.VMobject(color=mm, stroke_width=5).set_points_as_corners([truc.c2p(*p) for p in doan]))
                        doan = [(a, b)] if tot else []
                if len(doan) > 2:
                    nhom.add(m.VMobject(color=mm, stroke_width=5).set_points_as_corners([truc.c2p(*p) for p in doan]))
                return nhom

            def ve(v):
                (kieu, gt), = v.items()
                if kieu == "ham":
                    return [m.Create(o, rate_func=m.linear) for o in duong(gt)]
                if kieu == "diem":
                    p = truc.c2p(gt[0], gt[1])
                    o = m.VGroup(m.Dot(p, color=mau["chu"], radius=0.08))
                    if gt[0] and gt[1]:
                        o.add(m.DashedLine(truc.c2p(gt[0], 0), p, color=mau["mo"], stroke_width=2),
                              m.DashedLine(truc.c2p(0, gt[1]), p, color=mau["mo"], stroke_width=2))
                    if len(gt) > 2:
                        huong = m.UP if gt[1] >= 0 else m.DOWN
                        o.add(chu(gt[2], 26, "chu").next_to(p, huong + (m.RIGHT if gt[0] >= 0 else m.LEFT) * 0.6, buff=0.1))
                    return [m.FadeIn(o)]
                if kieu == "tiep_tuyen":
                    g = hams[gt.get("ham", next(iter(hams)))][0]
                    a = float(gt["x0"])
                    ya, k = float(g(np.array([a]))[0]), float((g(np.array([a + 1e-5]))[0] - g(np.array([a - 1e-5]))[0]) / 2e-5)
                    ts = [t for t in np.linspace(x[0], x[1], 400) if y[0] <= ya + k * (t - a) <= y[1]]
                    return [m.Create(m.Line(truc.c2p(ts[0], ya + k * (ts[0] - a)), truc.c2p(ts[-1], ya + k * (ts[-1] - a)),
                                            color=mau["dung"], stroke_width=4)), m.FadeIn(m.Dot(truc.c2p(a, ya), color=mau["dung"]))]
                if kieu == "vung":
                    g, mm = hams[gt.get("ham", next(iter(hams)))]
                    duoi = hams[gt["den"]][0] if gt.get("den") else lambda t: np.zeros_like(t)
                    t = np.linspace(gt["tu"], gt["toi"], 160)
                    kep = lambda v: np.clip(v, y[0], y[1])
                    ps = [truc.c2p(a, b) for a, b in zip(t, kep(g(t)))] + [truc.c2p(a, b) for a, b in zip(t[::-1], kep(duoi(t[::-1])))]
                    return [m.FadeIn(m.Polygon(*ps, color=mm, fill_color=mm, fill_opacity=0.3, stroke_width=0))]
                if kieu in ("tiem_can_dung", "tiem_can_ngang"):
                    a, b = ((gt, y[0]), (gt, y[1])) if kieu == "tiem_can_dung" else ((x[0], gt), (x[1], gt))
                    return [m.Create(m.DashedLine(truc.c2p(*a), truc.c2p(*b), color=mau["sai"], stroke_width=3))]
                raise ValueError(f"ve '{kieu}' không có. Dùng: ham, diem, tiep_tuyen, vung, tiem_can_dung, tiem_can_ngang")

            self.chay_buoc(c, ve, khung, dong)

        def chay_buoc(self, c, ve, khung, dong):
            for b in c["buoc"]:
                hc = [h for v in b.get("ve", []) for h in ve(v)]
                if b.get("hien"):
                    hc += self.viet_dong(b, khung, dong)
                self.noi(b["doc"], *hc)

        def canh_hinh(self, c):
            """Hình học phẳng hoặc không gian. Điểm 3 toạ độ được chiếu kiểu hình vẽ SGK."""
            td = self.tieu_de(c["tieu_de"])
            w, h, tam = self.o_hinh(td)

            def chieu(p):
                p = [float(v) for v in p]
                return np.array([p[0], p[1], 0]) if len(p) == 2 else \
                    np.array([p[1] - 0.45 * p[0], p[2] - 0.38 * p[0], 0])  # trục x hướng ra trước, y sang phải, z lên

            goc = {k: chieu(v) for k, v in c["diem"].items()}
            tron_max = [(chieu(c["diem"][v["tron"][0]]), float(v["tron"][1])) for b in c["buoc"] for v in b.get("ve", []) if "tron" in v]
            moi = list(goc.values()) + [q + r * d for q, r in tron_max for d in (m.UP, m.DOWN, m.LEFT, m.RIGHT)]
            nho, lon = np.min(moi, axis=0), np.max(moi, axis=0)
            tl = min((w - 1.1) / max(lon[0] - nho[0], 0.1), (h - 1.1) / max(lon[1] - nho[1], 0.1))
            vt = {k: (p - (nho + lon) / 2) * tl + tam for k, p in goc.items()}
            trong = np.mean(list(vt.values()), axis=0)
            canh = [re.findall(r"[A-Z][0-9]*'*", s) for b in c["buoc"] for v in b.get("ve", [])
                    for k in ("doan", "net_dut", "vecto") for s in str(v.get(k, "")).split()]

            def huong_nhan(k):
                """Hướng đặt tên điểm thoáng nhất: xa các cạnh đi qua điểm, ưu tiên phía ngoài hình."""
                tia = [vt[b if a == k else a] - vt[k] for a, b in canh if k in (a, b) and a in vt and b in vt]
                tia = [t / np.linalg.norm(t) for t in tia if np.linalg.norm(t) > 1e-6]
                ngoai = vt[k] - trong
                ngoai = ngoai / max(np.linalg.norm(ngoai), 1e-6)
                ds = [np.array([math.cos(g), math.sin(g), 0]) for g in np.linspace(0, 2 * math.pi, 24, endpoint=False)]
                return max(ds, key=lambda d: -max([float(np.dot(d, t)) for t in tia] or [0]) + 0.25 * float(np.dot(d, ngoai)))

            khung = self.khung_chu(td, m.Rectangle(width=w, height=h).move_to(tam))
            if c.get("doc"):
                self.noi(c["doc"])

            def tach(s):
                ra = re.findall(r"[A-Z][0-9]*'*", str(s))
                for k in ra:
                    if k not in vt:
                        raise ValueError(f"điểm {k} chưa có toạ độ trong 'diem'")
                return ra

            def ve(v):
                v = dict(v)
                mm = mau_cua(v.pop("mau", None))
                (kieu, gt), = v.items()
                if kieu == "diem":
                    ra = []
                    for k in tach(gt):
                        huong = huong_nhan(k)
                        ra += [m.FadeIn(m.Dot(vt[k], color=mm, radius=0.06)),
                               m.FadeIn(chu(f"${k}$", 32).move_to(vt[k] + 0.34 * huong))]
                    return ra
                if kieu in ("doan", "net_dut"):
                    ra = []
                    for s in str(gt).split():
                        a, b = tach(s)
                        ra.append(m.Create(m.DashedLine(vt[a], vt[b], color=mm, stroke_width=3.2, dash_length=0.12)
                                           if kieu == "net_dut" else m.Line(vt[a], vt[b], color=mm, stroke_width=4)))
                    return ra
                if kieu == "to_mau":
                    o = m.Polygon(*[vt[k] for k in tach(gt)], fill_color=mm, fill_opacity=0.28, stroke_width=0)
                    return [m.FadeIn(o.set_z_index(-1))]
                if kieu == "tron":
                    return [m.Create(m.Circle(radius=float(gt[1]) * tl, color=mm, stroke_width=4).move_to(vt[gt[0]]))]
                if kieu == "vecto":
                    return [m.GrowArrow(m.Arrow(vt[a], vt[b], buff=0, color=mm, stroke_width=5, max_tip_length_to_length_ratio=0.14))
                            for a, b in (tach(s) for s in str(gt).split())]
                if kieu in ("goc", "goc_vuong"):
                    a, o, b = tach(gt)
                    u, z = [(vt[k] - vt[o]) / np.linalg.norm(vt[k] - vt[o]) for k in (a, b)]
                    r = 0.24 if kieu == "goc_vuong" else 0.5
                    if kieu == "goc_vuong":
                        # dựng ký hiệu vuông trên toạ độ thật rồi mới chiếu, để đúng phối cảnh
                        P = {k: np.array([float(t) for t in c["diem"][k]]) for k in (a, o, b)}
                        u, z = [(P[k] - P[o]) / np.linalg.norm(P[k] - P[o]) * r / tl for k in (a, b)]
                        q = m.VMobject(color=mm, stroke_width=3).set_points_as_corners(
                            [(chieu(P[o] + d) - (nho + lon) / 2) * tl + tam for d in (u, u + z, z)])
                    else:
                        g1, g2 = math.atan2(u[1], u[0]), math.atan2(z[1], z[0])
                        q = m.Arc(radius=r, start_angle=g1, angle=(g2 - g1 + math.pi) % (2 * math.pi) - math.pi,
                                  arc_center=vt[o], color=mm, stroke_width=4)
                    return [m.Create(q)]
                if kieu == "ghi":
                    (a, b), s = tach(gt[0]), gt[1]
                    d = vt[b] - vt[a]
                    n = np.array([-d[1], d[0], 0]) / np.linalg.norm(d)
                    giua = (vt[a] + vt[b]) / 2
                    if np.dot(n, giua - trong) < 0:
                        n = -n
                    return [m.FadeIn(chu(s, 28, "nhan").move_to(giua + 0.34 * n))]
                raise ValueError(f"ve '{kieu}' không có. Dùng: diem, doan, net_dut, to_mau, tron, vecto, goc, goc_vuong, ghi")

            self.chay_buoc(c, ve, khung, [])

        def canh_trac_nghiem(self, c):
            td = self.tieu_de(c.get("tieu_de", "Câu hỏi nhanh"))
            hoi = chu(c["cau_hoi"], 36)
            hoi.next_to(td, m.DOWN, buff=0.4).align_to(td, m.LEFT)
            cot = 1 if doc_dung else 2
            wo = (BE_RONG - 0.4 * (cot - 1)) / cot
            the = m.VGroup()
            for k in "ABCD":
                ruot = chu(f"**{k}.** {c[k]}", 32, rong=wo - 0.6)
                the.add(m.VGroup(m.RoundedRectangle(corner_radius=0.15, width=wo, height=max(0.95, ruot.height + 0.4),
                                                    color=mau["mo"], fill_color=mau["the"], fill_opacity=1, stroke_width=2), ruot))
            cao = max(t[0].height for t in the)
            for t in the:
                t[0].stretch_to_fit_height(cao)
                t[1].move_to(t[0]).align_to(t[0].get_left() + m.RIGHT * 0.3, m.LEFT)
            the.arrange_in_grid(cols=cot, buff=(0.4, 0.28)).next_to(hoi, m.DOWN, buff=0.45).set_x(0)
            day = -CAO / 2 + (1.5 if doc_dung else 0.6)
            if the.get_bottom()[1] < day + 0.9:  # câu dài: thu nhỏ cả khối cho vừa
                ca = m.VGroup(hoi, the)
                tren = ca.get_top()[1]
                ca.scale((tren - day - 0.9) / ca.height).move_to([0, 0, 0]).align_to([0, tren, 0], m.UP)
            self.noi(c["doc"], m.Write(hoi), m.LaggedStart(*[m.FadeIn(t, shift=m.UP * 0.15) for t in the], lag_ratio=0.2), run_time=1.8)
            for s in range(int(c.get("dem_nguoc", 3)), 0, -1):
                so = chu(str(s), 60, "nhan", dam=True).to_edge(m.UP, buff=0.4).set_x(RONG / 2 - LE - 0.3)
                self.play(m.FadeIn(so, scale=1.4), run_time=0.3)
                self.wait(0.6)
                self.remove(so)
            i = "ABCD".index(c["dap_an"])
            hc = [the[j].animate.set_opacity(0.3) for j in range(4) if j != i]
            hc.append(the[i][0].animate.set_stroke(mau["dung"], 6))
            hc.append(the[i][1].animate.set_color(mau["dung"]))
            if c.get("giai"):
                g = chu(c["giai"], 32, "dung")
                con = the.get_bottom()[1] - 0.25 - day
                if g.height > con:
                    g.scale_to_fit_height(con)
                g.next_to(the, m.DOWN, buff=0.25).align_to(td, m.LEFT)
                hc.append(m.Write(g))
            self.noi(c["doc_giai"], *hc)

        def canh_tu_viet(self, c):
            """Cảnh Manim do AI tự viết: file .py có hàm canh(scene, buoc, m)."""
            f = Path(c["file"])
            if not f.exists():
                raise LoiNoiDung(f"Không thấy file cảnh {f}")
            dac_ta = importlib.util.spec_from_file_location("canh_rieng", f)
            mo = importlib.util.module_from_spec(dac_ta)
            dac_ta.loader.exec_module(mo)
            mo.canh(self, [b["doc"] for b in c["buoc"]], m)

    BaiGiang.chu = staticmethod(chu)  # cho cảnh tự viết dùng lại
    BaiGiang.mau = mau
    return BaiGiang


# ---------------------------------------------------------------- ảnh soi lỗi
def anh_soi(video, moc, ra, tam):
    from PIL import Image
    shutil.rmtree(tam, ignore_errors=True)
    tam.mkdir(parents=True)
    anh = []
    for i, t in enumerate(moc):
        f = tam / f"{i:03}.png"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{max(0, t):.2f}", "-i", str(video),
                        "-frames:v", "1", "-vf", "scale=640:-1", str(f)], check=False)
        if f.exists():
            anh.append(Image.open(f).convert("RGB"))
    for cu in ra.glob("soi-loi-*.png"):
        cu.unlink()
    ds = []
    for k in range(0, len(anh), 9):
        nhom = anh[k:k + 9]
        w, h = nhom[0].size
        to = Image.new("RGB", (w * 3 + 8, (h + 4) * math.ceil(len(nhom) / 3)), "#888888")
        for j, a in enumerate(nhom):
            to.paste(a, (j % 3 * (w + 4), j // 3 * (h + 4)))
        f = ra / f"soi-loi-{k // 9 + 1}.png"
        to.save(f)
        ds.append(f)
    return ds


# ---------------------------------------------------------------- chính
def main():
    p = argparse.ArgumentParser()
    p.add_argument("tep")
    p.add_argument("--nhap", action="store_true", help="bản nháp 480p, dựng nhanh")
    p.add_argument("--im-lang", action="store_true", help="không tạo giọng đọc (thử hình khi mất mạng)")
    a = p.parse_args()
    kb = doc_yaml(a.tep)
    kiem_tra(kb)
    ten = khong_dau(kb.get("ten") or kb.get("tieu_de") or Path(a.tep).stem)
    ra = SAN_PHAM / "video" / ten
    tam = ra / "tam"
    tam.mkdir(parents=True, exist_ok=True)
    giong = tao_giong(kb, tam / "giong", a.im_lang)

    import manim as m
    h = 480 if a.nhap else 1080
    w = round(h * 16 / 9 / 2) * 2
    doc_dung = kb.get("ty_le") == "doc"
    m.config.update(dict(pixel_width=h if doc_dung else w, pixel_height=w if doc_dung else h,
                         frame_height=14.2222 if doc_dung else 8.0, frame_width=8.0 if doc_dung else 14.2222,
                         frame_rate=15 if a.nhap else 30, media_dir=str(tam / "manim"), verbosity="WARNING",
                         progress_bar="none", output_file="nhap" if a.nhap else "video"))
    moc = []
    s = tao_scene(kb, giong, moc)()
    s.render()
    goc = Path(s.renderer.file_writer.movie_file_path)
    dich = ra / (("nhap-" if a.nhap else "") + ten + ".mp4")
    if a.im_lang:
        shutil.copy(goc, dich)
    else:  # chuẩn hoá âm lượng để nghe đều trên mọi máy
        r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(goc), "-c:v", "copy", "-af",
                            "loudnorm=I=-16:TP=-1.5:LRA=11", "-c:a", "aac", "-ar", "48000", "-b:a", "192k",
                            "-movflags", "+faststart", str(dich)], capture_output=True, text=True)
        if r.returncode:
            raise LoiNoiDung("Ghép âm thanh lỗi: " + r.stderr[-500:])
    srt = goc.with_suffix(".srt")
    if srt.exists():
        shutil.copy(srt, dich.with_suffix(".srt"))
    ds = anh_soi(dich, moc, ra, tam / "soi")
    dai = do_dai(dich)
    print(f"\nXONG. Video {int(dai // 60)} phút {int(dai % 60)} giây: {dich}")
    print("Ảnh để soi lỗi chồng chữ, tràn khung (AI phải mở xem): " + ", ".join(map(str, ds)))


if __name__ == "__main__":
    chay(main)
