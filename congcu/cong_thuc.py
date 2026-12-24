"""Dịch LaTeX sang Typst cho video.

pandoc dịch tốt công thức thường nhưng hỏng hệ phương trình một cột và định thức,
nên các khối \\begin...\\end được tách ra tự dựng, từng ô bên trong mới giao cho pandoc.
"""
import re
from functools import lru_cache

from chung import LoiNoiDung, pandoc

KHOI = re.compile(r"\\begin\{(cases|dcases|aligned|align\*?|gathered|split|array|[pbvBV]?matrix)\}"
                  r"((?:(?!\\begin\{).)*?)\\end\{\1\}", re.S)
NGOAC = {"pmatrix": '"("', "bmatrix": '"["', "vmatrix": '"|"', "Vmatrix": '"||"', "Bmatrix": '"{"'}
HE = {"\\{": '"{"', "[": '"["'}


def _tach(s, dau):
    """Tách theo \\\\ hoặc & nhưng bỏ qua phần nằm trong ngoặc { }."""
    ra, sau, cap, i = [], "", 0, 0
    while i < len(s):
        if s.startswith(dau, i) and cap == 0:
            ra.append(sau)
            sau, i = "", i + len(dau)
            continue
        if s[i] == "\\" and i + 1 < len(s):
            sau, i = sau + s[i:i + 2], i + 2
            continue
        cap += (s[i] == "{") - (s[i] == "}")
        sau, i = sau + s[i], i + 1
    return ra + [sau]


@lru_cache(maxsize=None)
def toan(latex):
    """LaTeX (không có dấu $) -> phần ruột công thức Typst."""
    kho = {}

    def cat(ma):
        ten = f"QZ{len(kho)}QZ"
        kho[ten] = ma
        return r"\text{" + ten + "}"

    def dong(ruot):
        ruot = re.sub(r"^\s*\{[lcr|\s]*\}", "", ruot) if ruot is not None else ""
        hang = [re.sub(r"^\s*\[[^\]]*\]", "", h) for h in _tach(ruot, "\\\\")]
        return [[toan(o.strip()) if o.strip() else "" for o in _tach(h.replace(r"\hline", ""), "&")]
                for h in hang if h.strip()]

    s = latex
    while (k := KHOI.search(s)):
        moi, ruot = k[1], k[2]
        if moi != "array":  # chỉ array mới có khai báo cột
            ruot = "{}" + ruot
        truoc, sau = s[:k.start()], s[k.end():]
        he = re.search(r"\\left\s*(\\\{|\[)\s*$", truoc)
        dong_he = re.match(r"\s*\\right\s*\.", sau)
        # dấu cách trước ";" là bắt buộc, nếu không Typst nuốt mất dấu ngắt hàng
        o = [["#math.display($" + c + "$.body)" if c else "" for c in h] for h in dong(ruot)]
        if moi in ("cases", "dcases") or (he and dong_he):
            ngoac = '"{"'
            if he and dong_he:
                ngoac = HE[he[1]]
                truoc, sau = truoc[:he.start()], sau[dong_he.end():]
            # ở aligned dấu & chỉ để căn thẳng hàng, ở cases nó tách biểu thức với điều kiện
            noi = " &quad " if moi in ("cases", "dcases") else " & "
            ma = f"cases(delim: {ngoac}, gap: #0.5em, " + ", ".join(noi.join(h) for h in o) + ")"
        elif moi in NGOAC or moi in ("matrix", "array"):
            ma = f"mat(delim: {NGOAC.get(moi, '#none')}, " + " ; ".join(", ".join(h) for h in o) + ")"
        else:
            ma = f"mat(delim: #none, align: #left, column-gap: #0.2em, " + " ; ".join(", ".join(h) for h in o) + ")"
        s = truoc + cat(ma) + sau
    # vạch thế cận của tích phân phải cao bằng biểu thức
    while (k := re.search(r"\\left\s*\.((?:(?!\\left).)*?)\\right\s*\|", s, re.S)):
        s = s[:k.start()] + cat(f"lr(#(${toan(k[1])}$.body) |)") + s[k.end():]
    if r"\begin{" in s:
        raise LoiNoiDung(f"Chưa hỗ trợ khối này trong video: {latex[:120]}")
    ra = pandoc(f"${s.strip()}$", "-f", "markdown", "-t", "typst", "--wrap=none").strip()
    if not (ra.startswith("$") and ra.endswith("$")):
        raise LoiNoiDung(f"Không dịch được công thức: ${latex[:120]}$")
    ra = ra[1:-1]
    for ten, ma in kho.items():
        ra = re.sub(rf'(upright\("{ten}"\)|"{ten}")', lambda _: ma, ra)
        if ten in ra:
            raise LoiNoiDung(f"Không dịch được công thức: ${latex[:120]}$")
    return ra


def van_ban(s):
    """Chữ tiếng Việt lẫn $công thức$ -> Typst. Mỗi công thức là một khối không bị gãy dòng."""
    kho = []

    def giu(k):
        kho.append(k[1].strip())
        return f"QX{len(kho) - 1}QX"

    s = re.sub(r"(?<!\\)\$(.+?)(?<!\\)\$", giu, str(s).strip(), flags=re.S)
    ra = pandoc(s, "-f", "markdown", "-t", "typst", "--wrap=none").strip()
    return re.sub(r"QX(\d+)QX", lambda k: f"#ct($ {toan(kho[int(k[1])])} $);", ra)


# ct: công thức cỡ lớn, đo đúng bề rộng nên không tự ngắt giữa chừng
DAU_TRANG = ("#let ct(e) = { let k = math.equation(math.display(e.body)); "
             "context box(width: measure(k).width + 0.05pt, k) }\n")
