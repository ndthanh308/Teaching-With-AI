"""Tạo bộ đề Word từ file YAML: các mã đề, đáp án + lời giải, ma trận + đặc tả.

Dùng:  chay.bat de-thi du-an/ten-de.yaml
"""
import argparse
import copy
import random
import re
import shutil
import tempfile
from collections import OrderedDict
from pathlib import Path

import sympy
from docx import Document
from docx.enum.section import WD_ORIENT
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt

from chung import SAN_PHAM, LoiNoiDung, chay, doc_yaml, khong_dau, pandoc
from hinh import ve

CHU = "ABCD"
LOAI = {
    "trac_nghiem": ("Câu trắc nghiệm nhiều phương án lựa chọn",
                    "Mỗi câu hỏi thí sinh chỉ chọn một phương án."),
    "dung_sai": ("Câu trắc nghiệm đúng sai",
                 "Trong mỗi ý a), b), c), d) ở mỗi câu, thí sinh chọn đúng hoặc sai."),
    "tra_loi_ngan": ("Câu trắc nghiệm trả lời ngắn", "Thí sinh ghi kết quả của mỗi câu."),
    "tu_luan": ("Tự luận", "Thí sinh trình bày lời giải chi tiết."),
}
TEN_COT = {"trac_nghiem": "Nhiều lựa chọn", "dung_sai": "Đúng - Sai",
           "tra_loi_ngan": "Trả lời ngắn", "tu_luan": "Tự luận"}
MUC = ["NB", "TH", "VD"]
TEN_MUC = {"NB": "Biết", "TH": "Hiểu", "VD": "Vận dụng"}
LA_MA = ["I", "II", "III", "IV", "V", "VI"]
TAB = "`<w:r><w:tab/></w:r>`{=openxml}"


def so(v):
    return f"{round(float(v), 3):g}".replace(".", ",")


def thanh_so(s):
    s = str(s).strip().strip("$").replace("{,}", ".").replace(",", ".").replace(" ", "")
    return sympy.Rational(s)


# ---------------------------------------------------------------- kiểm tra
def kiem_tra(de):
    loi, canh_bao, chua_kiem = [], [], []
    if not de.get("phan"):
        raise LoiNoiDung("Thiếu mục 'phan'.")
    moi_truong = {k: getattr(sympy, k) for k in sympy.__all__}
    moi_truong.update({k: sympy.Symbol(k, real=True) for k in "x y z t u v a b c d m n k h r".split()})
    tong, theo_muc, da_kiem, tong_cau, chu_thay = 0.0, dict.fromkeys(MUC, 0.0), 0, 0, {}
    for ip, p in enumerate(de["phan"], 1):
        loai = p.get("loai")
        if loai not in LOAI:
            raise LoiNoiDung(f"Phần {ip}: loai phải là một trong {list(LOAI)}.")
        if not p.get("cau"):
            raise LoiNoiDung(f"Phần {ip}: chưa có câu nào.")
        for ic, c in enumerate(p["cau"], 1):
            cho = f"Phần {ip} câu {ic}"
            tong_cau += 1
            if not c.get("de"):
                loi.append(f"{cho}: thiếu 'de'.")
                continue
            khoa = re.sub(r"\s+", " ", str(c["de"])).strip() + str(c.get("ve", "")) + str(c.get("hinh", ""))
            if khoa in chu_thay and loai != "dung_sai":
                canh_bao.append(f"{cho}: trùng nội dung với {chu_thay[khoa]}.")
            chu_thay[khoa] = cho
            c["diem"] = float(c.get("diem", p.get("diem_moi_cau", 0)) or 0)
            if c["diem"] <= 0:
                loi.append(f"{cho}: chưa có điểm (diem hoặc diem_moi_cau của phần).")
            muc = {"VDC": "VD"}.get(c.get("muc_do"), c.get("muc_do"))
            c["muc_do"] = muc
            if loai == "dung_sai":
                y = c.get("y") or []
                if len(y) != 4:
                    loi.append(f"{cho}: câu đúng sai phải có đúng 4 ý, đang có {len(y)}.")
                for iy, m in enumerate(y):
                    if not isinstance(m.get("dung"), bool):
                        loi.append(f"{cho} ý {'abcd'[iy % 4]}: 'dung' phải là true hoặc false.")
                    m["muc_do"] = {"VDC": "VD"}.get(m.get("muc_do"), m.get("muc_do")) or muc
                    if m["muc_do"] not in MUC:
                        loi.append(f"{cho} ý {'abcd'[iy % 4]}: thiếu muc_do (NB, TH hoặc VD).")
                    else:
                        theo_muc[m["muc_do"]] += c["diem"] / 4
            else:
                if muc not in MUC:
                    loi.append(f"{cho}: muc_do phải là NB, TH hoặc VD.")
                else:
                    theo_muc[muc] += c["diem"]
            tong += c["diem"]
            if loai == "trac_nghiem":
                pa = [str(c.get(k, "")).strip() for k in CHU]
                if "" in pa:
                    loi.append(f"{cho}: thiếu phương án (cần đủ A, B, C, D).")
                elif len({re.sub(r'\s', '', v) for v in pa}) < 4:
                    loi.append(f"{cho}: có hai phương án giống nhau.")
                if c.get("dap_an") not in list(CHU):
                    loi.append(f"{cho}: dap_an phải là A, B, C hoặc D.")
            if loai == "tra_loi_ngan":
                try:
                    thanh_so(c.get("dap_an", ""))
                except (TypeError, ValueError):
                    loi.append(f"{cho}: dap_an phải là một số, ví dụ '12,5'.")
                else:
                    if len(str(c["dap_an"]).strip()) > 4:
                        canh_bao.append(f"{cho}: đáp án '{c['dap_an']}' dài quá 4 ký tự, không tô được "
                                        "trên phiếu thi tốt nghiệp. Nên thêm yêu cầu làm tròn.")
            if loai == "tu_luan" and not c.get("bieu_diem"):
                loi.append(f"{cho}: câu tự luận cần 'bieu_diem'.")
            if loai == "tu_luan" and c.get("bieu_diem"):
                t = sum(float(b.get("diem", 0)) for b in c["bieu_diem"])
                if abs(t - c["diem"]) > 1e-6:
                    loi.append(f"{cho}: biểu điểm cộng lại {so(t)} khác điểm của câu {so(c['diem'])}.")
            if loai != "tu_luan" and not c.get("giai"):
                canh_bao.append(f"{cho}: chưa có lời giải ('giai').")

            can_kiem = [(cho, c)] if loai != "dung_sai" else [
                (f"{cho} ý {'abcd'[i % 4]}", m) for i, m in enumerate(c.get("y") or [])]
            for ten, m in can_kiem:
                bt = m.get("kiem")
                if not bt:
                    chua_kiem.append(ten)
                    continue
                mt = dict(moi_truong)
                if loai == "tra_loi_ngan":
                    try:
                        mt["dap_an"] = thanh_so(c["dap_an"])
                    except (TypeError, ValueError, KeyError):
                        continue
                try:
                    kq = bool(eval(str(bt), mt))  # biểu thức do AI viết trong file đề của chính mình
                except Exception as e:
                    loi.append(f"{ten}: biểu thức 'kiem' chạy lỗi: {type(e).__name__}: {e}")
                    continue
                mong_doi = m["dung"] if loai == "dung_sai" and isinstance(m.get("dung"), bool) else True
                if kq != mong_doi:
                    loi.append(f"{ten}: MÁY TÍNH RA KHÁC ĐÁP ÁN (kiem = {kq}, đáp án cần {mong_doi}). "
                               f"Biểu thức: {bt}")
                da_kiem += 1
    can = float(de.get("tong_diem", 10))
    if abs(tong - can) > 1e-6:
        loi.append(f"Tổng điểm đang là {so(tong)}, cần {so(can)}.")
    print(f"Tổng: {tong_cau} câu, {so(tong)} điểm. "
          + ", ".join(f"{TEN_MUC[m]} {so(100 * theo_muc[m] / tong if tong else 0)}%" for m in MUC))
    print(f"Máy đã tự tính lại và khớp: {da_kiem} mục.")
    if chua_kiem:
        print("CHƯA được máy kiểm (không có 'kiem'), cần giải tay lại lần hai: " + "; ".join(chua_kiem))
    for c in canh_bao:
        print("Lưu ý: " + c)
    if loi:
        raise LoiNoiDung("Đề còn lỗi, CHƯA xuất file:\n- " + "\n- ".join(loi))


# ---------------------------------------------------------------- trộn đề
def tron(de, ma, xao):
    d = copy.deepcopy(de)
    if not xao:
        return d
    r = random.Random(f"{ma}-{de.get('ten', '')}")
    for p in d["phan"]:
        if p["loai"] == "tu_luan":
            continue
        r.shuffle(p["cau"])
        if p["loai"] == "trac_nghiem":
            for c in p["cau"]:
                if c.get("co_dinh"):
                    continue
                thu_tu = list(CHU)
                r.shuffle(thu_tu)
                pa = {moi: c[cu] for moi, cu in zip(CHU, thu_tu)}
                c["dap_an"] = CHU[thu_tu.index(c["dap_an"])]
                c.update(pa)
    return d


# ---------------------------------------------------------------- soạn nội dung
def do_dai(s):
    """Ước lượng bề rộng của phương án khi in ra."""
    s = str(s)
    s = re.sub(r"\\d?frac\s*\{([^{}]*)\}\s*\{([^{}]*)\}", lambda m: max(m.groups(), key=len), s)
    s = re.sub(r"\\(left|right|displaystyle|text|mathrm|mathbb|overrightarrow|vec)", "", s)
    s = re.sub(r"\\[a-zA-Z]+", "x", s)
    return len(re.sub(r"[${}^_\\]", "", s))


def khoi(kieu, noi_dung):
    return f'\n::: {{custom-style="{kieu}"}}\n{str(noi_dung).strip()}\n:::\n'


def md_hinh(c, tam):
    h = c.get("hinh")
    if c.get("ve"):
        h = tam / f"hinh_{abs(hash(str(c['ve'])))}.png"
        if not h.exists():
            ve(h, c["ve"])
    if not h:
        return ""
    if not Path(h).exists():
        raise LoiNoiDung(f"Không thấy file hình {h}")
    rong = float(c.get("rong_hinh", 11 if (c.get("ve") or {}).get("loai") == "bang_bien_thien" else 6.5))
    return khoi("HinhVe", f"![]({Path(h).resolve().as_posix().replace(' ', '%20')}){{width={rong}cm}}")


def md_cau(so_cau, loai, c, tam, dong_tra_loi):
    diem = f" *({so(c['diem'])} điểm)*" if loai == "tu_luan" else ""
    ra = khoi("CauHoi", f"**Câu {so_cau}.**{diem} {str(c['de']).strip()}") + md_hinh(c, tam)
    if loai == "trac_nghiem":
        m = max(do_dai(c[k]) for k in CHU)
        cot = 4 if m <= 14 else 2 if m <= 36 else 1
        o = [f"**{k}.** {str(c[k]).strip()}" for k in CHU]
        for i in range(0, 4, cot):
            ra += khoi(f"PhuongAn{cot}", TAB.join(o[i:i + cot]))
    elif loai == "dung_sai":
        for k, m in zip("abcd", c["y"]):
            ra += khoi("PhuongAn1", f"**{k})** {str(m['noi_dung']).strip()}")
    elif loai == "tra_loi_ngan" and dong_tra_loi:
        ra += khoi("PhuongAn1", "*Đáp số:* " + "." * 40)
    return ra


def md_de(d, tam):
    ra, dong = "", d.get("dong_tra_loi", True)
    for i, p in enumerate(d["phan"]):
        ten, dan = LOAI[p["loai"]]
        n, diem = len(p["cau"]), sum(c["diem"] for c in p["cau"])
        ra += khoi("TenPhan", f"**PHẦN {LA_MA[i]}. {p.get('ten', ten)}** *({so(diem)} điểm)*. "
                              f"{p.get('huong_dan', dan)} Thí sinh trả lời từ câu 1 đến câu {n}.")
        for k, c in enumerate(p["cau"], 1):
            ra += md_cau(k, p["loai"], c, tam, dong)
    return ra + khoi("CanGiua", "**------ HẾT ------**")


def md_loi_giai(d, tam):
    ra = ""
    for i, p in enumerate(d["phan"]):
        ra += khoi("TenPhan", f"**PHẦN {LA_MA[i]}. {p.get('ten', LOAI[p['loai']][0])}**")
        for k, c in enumerate(p["cau"], 1):
            ra += md_cau(k, p["loai"], c, tam, False)
            if p["loai"] == "tu_luan":
                for b in c["bieu_diem"]:
                    ra += khoi("BieuDiem", f"{str(b['buoc']).strip()}{TAB}**{so(b['diem'])}**")
                continue
            if p["loai"] == "dung_sai":
                da = ", ".join(f"{t}) {'Đúng' if m['dung'] else 'Sai'}" for t, m in zip("abcd", c["y"]))
            else:
                da = str(c["dap_an"])
            ra += khoi("LoiGiai", f"**Đáp án: {da}.**")
            if c.get("giai"):
                ra += khoi("LoiGiai", c["giai"])
    return ra


# ---------------------------------------------------------------- định dạng Word
def font(style, co=None):
    rpr = style.element.get_or_add_rPr()
    for cu in rpr.findall(qn("w:rFonts")):
        rpr.remove(cu)
    f = OxmlElement("w:rFonts")
    for k in ("ascii", "hAnsi", "cs", "eastAsia"):
        f.set(qn(f"w:{k}"), "Times New Roman")
    rpr.insert(0, f)
    if co:
        style.font.size = Pt(co)


def truong(par, lenh):
    for kieu, chu in (("begin", None), (None, lenh), ("end", None)):
        r = par.add_run()
        if kieu:
            e = OxmlElement("w:fldChar")
            e.set(qn("w:fldCharType"), kieu)
        else:
            e = OxmlElement("w:instrText")
            e.set(qn("xml:space"), "preserve")
            e.text = chu
        r._r.append(e)


def dong(o, chu, dam=False, nghieng=False, co=12, giua=True, moi=True):
    par = o.add_paragraph() if moi else o.paragraphs[0]
    par.paragraph_format.space_after = par.paragraph_format.space_before = Pt(0)
    if giua:
        par.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = par.add_run(str(chu))
    r.bold, r.italic, r.font.size = dam, nghieng, Pt(co)
    return par


def dau_trang(doc, de, tieu_de, ma=None, ho_ten=False):
    t = de.get("thong_tin", {})
    b = doc.add_table(rows=1, cols=2)
    b.alignment = WD_TABLE_ALIGNMENT.CENTER
    trai, phai = b.rows[0].cells
    trai.width, phai.width = Cm(7.5), Cm(10)
    dong(trai, str(t.get("so", "SỞ GD&ĐT ............")).upper(), moi=False)
    dong(trai, str(t.get("truong", "TRƯỜNG ............")).upper(), dam=True)
    if ma:
        dong(trai, f"Mã đề: {ma}", dam=True)
    dong(phai, tieu_de, dam=True, moi=False)
    dong(phai, f"Môn: {t.get('mon', 'TOÁN')}", dam=True)
    if t.get("nam_hoc"):
        dong(phai, f"Năm học: {t['nam_hoc']}")
    if ho_ten:
        dong(phai, f"Thời gian làm bài: {t.get('thoi_gian', '90 phút')}", nghieng=True)
        dong(phai, "(không kể thời gian phát đề)", nghieng=True, co=11)
    than = doc.element.body
    than.remove(b._tbl)
    than.insert(0, b._tbl)
    par = doc.add_paragraph()
    par.paragraph_format.space_before = Pt(6)
    par.paragraph_format.space_after = Pt(6)
    if ho_ten:
        par.add_run("Họ, tên học sinh: " + "." * 58 + " Lớp: " + "." * 20)
    than.remove(par._p)
    than.insert(1, par._p)


def dinh_dang(doc, chan):
    s = doc.sections[0]
    s.page_width, s.page_height = Cm(21), Cm(29.7)
    s.left_margin, s.right_margin, s.top_margin, s.bottom_margin = Cm(2), Cm(1.5), Cm(1.5), Cm(1.5)
    for st in doc.styles:
        if st.type == 1:
            font(st, 12)
            st.paragraph_format.space_before = Pt(0)
            st.paragraph_format.space_after = Pt(3)
            st.paragraph_format.line_spacing = 1.1
    ten = {st.name: st for st in doc.styles}
    if "CauHoi" in ten:
        ten["CauHoi"].paragraph_format.space_before = Pt(4)
        ten["CauHoi"].paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    if "TenPhan" in ten:
        ten["TenPhan"].paragraph_format.space_before = Pt(8)
        ten["TenPhan"].paragraph_format.keep_with_next = True
    for k, moc in (("PhuongAn4", (4.9, 9.3, 13.7)), ("PhuongAn2", (9.3,)), ("PhuongAn1", ())):
        if k in ten:
            ten[k].paragraph_format.left_indent = Cm(0.5)
            for v in moc:
                ten[k].paragraph_format.tab_stops.add_tab_stop(Cm(v))
    for k in ("HinhVe", "CanGiua"):
        if k in ten:
            ten[k].paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    if "LoiGiai" in ten:
        ten["LoiGiai"].paragraph_format.left_indent = Cm(0.5)
    if "BieuDiem" in ten:
        from docx.enum.text import WD_TAB_ALIGNMENT, WD_TAB_LEADER
        ten["BieuDiem"].paragraph_format.left_indent = Cm(0.5)
        ten["BieuDiem"].paragraph_format.tab_stops.add_tab_stop(
            Cm(17.4), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)
    # Giữ câu hỏi liền với phương án, tránh rớt trang
    ds = doc.paragraphs
    for a, b in zip(ds, ds[1:]):
        if a.style.name in ("CauHoi", "HinhVe", "PhuongAn4", "PhuongAn2", "PhuongAn1") and \
                b.style.name in ("HinhVe", "PhuongAn4", "PhuongAn2", "PhuongAn1"):
            a.paragraph_format.keep_with_next = True
    p = s.footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run(f"{chan}Trang ")
    truong(p, "PAGE")
    p.add_run("/")
    truong(p, "NUMPAGES")


def word(md, ra, tam):
    pandoc(md, "-f", "markdown-implicit_figures", "-t", "docx", "-o", str(tam / "tam.docx"))
    shutil.copy(tam / "tam.docx", ra)
    doc = Document(str(ra))
    val = "{http://schemas.openxmlformats.org/officeDocument/2006/math}val"
    for e in doc.element.body.iter():  # vạch định thức: dùng dấu | thường để Word kéo cao đều
        if isinstance(e.tag, str) and e.tag.endswith(("}begChr", "}endChr")) and e.get(val) == "\u2223":
            e.set(val, "|")
    return doc


def ke_bang(b):
    b.style = None
    pr = b._tbl.tblPr
    vien = OxmlElement("w:tblBorders")
    for canh in ("top", "left", "bottom", "right", "insideH", "insideV"):
        e = OxmlElement(f"w:{canh}")
        for k, v in (("val", "single"), ("sz", "4"), ("color", "000000")):
            e.set(qn(f"w:{k}"), v)
        vien.append(e)
    pr.append(vien)
    b.alignment = WD_TABLE_ALIGNMENT.CENTER


def bang_dap_an(doc, cac_ma, truoc):
    """Bảng đáp án của tất cả mã đề, chèn trước phần lời giải."""
    khoi_moi = []
    mau = next(iter(cac_ma.values()))
    for i, p in enumerate(mau["phan"]):
        if p["loai"] == "tu_luan":
            continue
        par = doc.add_paragraph()
        par.add_run(f"PHẦN {LA_MA[i]}. {p.get('ten', LOAI[p['loai']][0])}").bold = True
        khoi_moi.append(par._p)
        n = len(p["cau"])
        for dau in range(0, n, 12):
            cot = range(dau, min(n, dau + 12))
            b = doc.add_table(rows=1 + len(cac_ma), cols=1 + len(cot))
            ke_bang(b)
            dong(b.cell(0, 0), "Mã đề \\ Câu", dam=True, co=11, moi=False)
            for j, k in enumerate(cot, 1):
                dong(b.cell(0, j), k + 1, dam=True, co=11, moi=False)
            for h, (ma, d) in enumerate(cac_ma.items(), 1):
                dong(b.cell(h, 0), ma, dam=True, co=11, moi=False)
                for j, k in enumerate(cot, 1):
                    c = d["phan"][i]["cau"][k]
                    v = "".join("Đ" if m["dung"] else "S" for m in c["y"]) if p["loai"] == "dung_sai" else c["dap_an"]
                    dong(b.cell(h, j), v, co=11, moi=False)
            khoi_moi += [b._tbl, doc.add_paragraph()._p]
    for e in khoi_moi:
        e.getparent().remove(e)
        truoc.addprevious(e)


# ---------------------------------------------------------------- ma trận, đặc tả
def ma_tran(de, ra):
    doc = Document()
    s = doc.sections[0]
    s.orientation, s.page_width, s.page_height = WD_ORIENT.LANDSCAPE, Cm(29.7), Cm(21)
    s.left_margin = s.right_margin = s.top_margin = s.bottom_margin = Cm(1.3)
    for st in doc.styles:
        if st.type == 1:
            font(st)
    nhom, yc = OrderedDict(), OrderedDict()
    for p in de["phan"]:
        for c in p["cau"]:
            khoa = (c.get("chu_de", "Chủ đề chung"), c.get("noi_dung", c.get("chu_de", "")))
            o = nhom.setdefault(khoa, {})
            muc_y = [(m["muc_do"], c["diem"] / 4, m.get("yccd")) for m in c["y"]] if p["loai"] == "dung_sai" \
                else [(c["muc_do"], c["diem"], c.get("yccd"))]
            for muc, diem, y in muc_y:
                n, d = o.get((p["loai"], muc), (0, 0.0))
                o[(p["loai"], muc)] = (n + 1, d + diem)
                y = y or c.get("yccd")
                if y:  # cùng một yêu cầu chỉ ghi một lần, ở mức cao nhất
                    bang = yc.setdefault(khoa, {})
                    cu = next((m for m in MUC if y in bang.get(m, [])), None)
                    if cu is None or MUC.index(cu) < MUC.index(muc):
                        if cu:
                            bang[cu].remove(y)
                        bang.setdefault(muc, []).append(y)
    ds_loai = list(LOAI)
    tong_diem = sum(d for o in nhom.values() for _, d in o.values())
    t = de.get("thong_tin", {})

    def lap(tieu_de, co_yccd):
        dong(doc, tieu_de, dam=True, co=14)
        dong(doc, f"{t.get('ky_thi', 'ĐỀ KIỂM TRA')} - MÔN {t.get('mon', 'TOÁN')}", dam=True, co=12)
        dong(doc, "", co=6)
        dau = 4 if co_yccd else 3
        cot = dau + 12 + (0 if co_yccd else 4)
        b = doc.add_table(rows=3, cols=cot)
        ke_bang(b)
        b.autofit = False
        rong = [1.0, 2.7, 3.2] + ([8.0] if co_yccd else []) + [1.0 if co_yccd else 1.12] * 12 + ([] if co_yccd else [1.45] * 3 + [1.7])

        def ghi(h, c, chu, dam=False, giua=True, co=9):
            dong(b.cell(h, c), chu, dam=dam, giua=giua, co=co, moi=False)

        def gop(h1, c1, h2, c2, chu):
            o = b.cell(h1, c1).merge(b.cell(h2, c2))
            for thua in o.paragraphs[1:]:
                thua._p.getparent().remove(thua._p)
            dong(o, chu, dam=True, co=9, moi=False)

        for j, chu in enumerate(["TT", "Chủ đề/Chương", "Nội dung/đơn vị kiến thức"] + (["Yêu cầu cần đạt"] if co_yccd else [])):
            gop(0, j, 2, j, chu)
        gop(0, dau, 0, dau + 11, "Số câu hỏi ở các mức độ đánh giá" if co_yccd else "Mức độ đánh giá")
        for j, l in enumerate(ds_loai):
            gop(1, dau + 3 * j, 1, dau + 3 * j + 2, TEN_COT[l])
        if not co_yccd:
            gop(0, dau + 12, 1, dau + 14, "Tổng")
            gop(0, dau + 15, 2, dau + 15, "Tỉ lệ % điểm")
        for j in range(4 if co_yccd else 5):
            for k, m in enumerate(MUC):
                ghi(2, dau + 3 * j + k, {"NB": "Biết", "TH": "Hiểu", "VD": "VD"}[m], dam=True, co=8)

        def o_so(l, n):
            return "" if not n else f"{n} ý" if l == "dung_sai" else str(n)

        chu_de_truoc, stt, dau_nhom = None, 0, None
        for (cd, nd), o in nhom.items():
            h = len(b.add_row().cells) and len(b.rows) - 1
            if cd != chu_de_truoc:
                stt, chu_de_truoc, dau_nhom = stt + 1, cd, h
                ghi(h, 0, stt)
                ghi(h, 1, cd, giua=False)
            else:
                b.cell(dau_nhom, 0).merge(b.cell(h, 0))
                b.cell(dau_nhom, 1).merge(b.cell(h, 1))
            ghi(h, 2, nd, giua=False)
            if co_yccd:
                dong_dau = True
                for m in MUC:
                    for y in yc.get((cd, nd), {}).get(m, []):
                        dong(b.cell(h, 3), f"- {TEN_MUC[m]}: {y}", giua=False, co=9, moi=not dong_dau)
                        dong_dau = False
            for j, l in enumerate(ds_loai):
                for k, m in enumerate(MUC):
                    ghi(h, dau + 3 * j + k, o_so(l, o.get((l, m), (0, 0))[0]))
            if not co_yccd:
                for k, m in enumerate(MUC):
                    d = sum(v[1] for (l, mm), v in o.items() if mm == m)
                    ghi(h, dau + 12 + k, so(d) + "đ" if d else "")
                ghi(h, dau + 15, so(100 * sum(v[1] for v in o.values()) / tong_diem) + "%")

        def cong(l=None, m=None, i=1):
            return sum(v[i] for o in nhom.values() for (ll, mm), v in o.items()
                       if l in (None, ll) and m in (None, mm))

        for ten in ("Tổng số câu", "Tổng số điểm", "Tỉ lệ %"):
            b.add_row()
            h = len(b.rows) - 1
            gop(h, 0, h, dau - 1, ten)
            for j, l in enumerate(ds_loai):
                if ten == "Tổng số câu":
                    for k, m in enumerate(MUC):
                        ghi(h, dau + 3 * j + k, o_so(l, cong(l, m, 0)))
                else:
                    d = cong(l)
                    gop(h, dau + 3 * j, h, dau + 3 * j + 2,
                        "" if not d else so(d) if ten == "Tổng số điểm" else so(100 * d / tong_diem) + "%")
            if not co_yccd and ten != "Tổng số câu":
                for k, m in enumerate(MUC):
                    d = cong(None, m)
                    ghi(h, dau + 12 + k, so(d) if ten == "Tổng số điểm" else so(100 * d / tong_diem) + "%", dam=True)
                ghi(h, dau + 15, so(tong_diem) if ten == "Tổng số điểm" else "100%", dam=True)
        for j, v in enumerate(rong):
            b.columns[j].width = Cm(v)
        for h in b._tbl.tr_lst:
            j = 0
            for o in h.tc_lst:
                n = o.grid_span
                o.width = Cm(sum(rong[j:j + n]))
                j += n

    lap("MA TRẬN ĐỀ KIỂM TRA", False)
    doc.add_page_break()
    lap("BẢN ĐẶC TẢ ĐỀ KIỂM TRA", True)
    doc.save(str(ra))


# ---------------------------------------------------------------- chính
def main():
    p = argparse.ArgumentParser()
    p.add_argument("tep")
    p.add_argument("--chi-kiem-tra", action="store_true", help="chỉ kiểm tra, không xuất Word")
    a = p.parse_args()
    de = doc_yaml(a.tep)
    kiem_tra(de)
    if a.chi_kiem_tra:
        print("Đề không có lỗi.")
        return
    ten = khong_dau(de.get("ten") or Path(a.tep).stem)
    ra = SAN_PHAM / "de-thi" / ten
    ra.mkdir(parents=True, exist_ok=True)
    dau, sl = int(de.get("ma_de_dau", 101)), int(de.get("so_ma_de", 1))
    ky_thi = str(de.get("thong_tin", {}).get("ky_thi", "ĐỀ KIỂM TRA")).upper()
    cac_ma = OrderedDict((str(dau + i), tron(de, dau + i, i > 0)) for i in range(sl))
    with tempfile.TemporaryDirectory() as t:
        tam = Path(t)
        for ma, d in cac_ma.items():
            f = ra / f"De-{ma}.docx"
            doc = word(md_de(d, tam), f, tam)
            dinh_dang(doc, f"Mã đề {ma} - ")
            dau_trang(doc, de, ky_thi, ma, ho_ten=True)
            doc.save(str(f))
        f = ra / "Dap-an-va-loi-giai.docx"
        goc = next(iter(cac_ma))
        doc = word(khoi("TenPhan", f"**LỜI GIẢI CHI TIẾT (theo mã đề {goc})**")
                   + md_loi_giai(cac_ma[goc], tam), f, tam)
        dinh_dang(doc, "Đáp án - ")
        dau_trang(doc, de, "ĐÁP ÁN " + ky_thi)
        bang_dap_an(doc, cac_ma, doc.element.body[2])
        doc.save(str(f))
    ma_tran(de, ra / "Ma-tran-va-dac-ta.docx")
    print(f"\nXONG. {sl} mã đề, đáp án và ma trận nằm trong: {ra}")


if __name__ == "__main__":
    chay(main)
