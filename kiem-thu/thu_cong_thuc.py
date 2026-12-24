"""Dịch và vẽ mọi kiểu công thức THCS, THPT hay gặp ra một ảnh để soi. Chạy: chay.bat python kiem-thu/thu_cong_thuc.py"""
import io
import sys
from pathlib import Path

GOC = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(GOC / "congcu"))
sys.stdout.reconfigure(encoding="utf-8")
import typst
from PIL import Image
from chung import SAN_PHAM
from cong_thuc import DAU_TRANG, van_ban

CAU = [
    r"Hệ: $\begin{cases}x+y=5\\x-y=1\end{cases}\Leftrightarrow\begin{cases}x=3\\y=2\end{cases}$ là nghiệm.",
    r"$\left\{\begin{array}{l}x+y=5, z=1\\x-y=1\end{array}\right.$ và $\left[\begin{array}{l}x=1\\x=\dfrac{1}{2}\end{array}\right.$ và $\left\{\begin{aligned}x&=1+2t\\y&=2-t\\z&=3\end{aligned}\right.$",
    r"$f(x)=\begin{cases}x^2+1 & \text{khi } x>0\\ 1 & \text{khi } x\le 0\end{cases}$",
    r"$\begin{pmatrix}1&2\\3&4\end{pmatrix}$, $\begin{vmatrix}a&b\\c&d\end{vmatrix}=ad-bc$, $\begin{bmatrix}1\\2\end{bmatrix}$, $\left[\vec a,\vec b\right]=\left(\begin{vmatrix}1&2\\3&4\end{vmatrix};\begin{vmatrix}5&6\\7&8\end{vmatrix};0\right)$",
    r"$\begin{aligned}(a+b)^2&=a^2+2ab+b^2\\&\ge 4ab\end{aligned}$",
    r"$\displaystyle\int_0^1\frac{x^2}{\sqrt{x+1}}\,dx$, $\left.\dfrac{x^3}{3}\right|_0^1$, $\lim\limits_{x\to+\infty}\dfrac{2x+1}{x-1}=2$, $\sum_{k=0}^{n}C_n^k=2^n$, $\prod_{i=1}^n i$",
    r"$\overrightarrow{AB}\cdot\vec n=0$, $\widehat{ABC}=60^\circ$, $\triangle ABC\backsim\triangle DEF$, $AB\parallel CD$, $SA\perp(ABCD)$, $\overline{abc}$, $\overset{\frown}{AB}$",
    r"$x\in\mathbb{R}\setminus\{1\}$, $A\cap B=\varnothing$, $A\cup B$, $[0;+\infty)$, $(-\infty;2]$, $x\notin\mathbb{N}^*$, $\forall x$, $\exists x$, $a\ne b$, $\overline{A}$",
    r"$\log_2 8=3$, $\ln e$, $\sqrt[3]{x+1}$, $\sin^2x+\cos^2x=1$, $\tan\alpha$, $\cot\dfrac{\pi}{4}$, $\left|x-1\right|<2$, $|z|=\sqrt{a^2+b^2}$, $\overline{z}$",
    r"$1{,}5$ và $12,5$; $100\ \mathrm{cm}^3$; $50\%$; $P(A\mid B)=\dfrac{P(AB)}{P(B)}$; $y'=3x^2$, $y''$, $f'(x)$; $a \vdots b$; $\Delta'=b'^2-ac$",
    r"Giảm 50% giá, 100\$ và a & b, số #1, *nghiêng*, **đậm**, dấu gạch - và @ < > ~.",
]
than = DAU_TRANG + '#set page(width: 720pt, height: auto, margin: 16pt)\n#set text(font: "Be Vietnam Pro", size: 13pt)\n#set par(leading: 0.9em)\n'
than += "\n\n".join(van_ban(c) for c in CAU)
ra = SAN_PHAM / "thu-cong-thuc.png"
ra.parent.mkdir(exist_ok=True)
nguon = ra.with_suffix(".typ")
nguon.write_text(than, encoding="utf-8")
typst.compile(str(nguon), output=str(ra), format="png", ppi=110, font_paths=[str(GOC / "congcu" / "font")])


def cao(cau):
    """Chiều cao ảnh của một công thức, để phát hiện ma trận hay hệ bị sập thành một hàng."""
    f = SAN_PHAM / "thu-cao.typ"
    f.write_text(DAU_TRANG + "#set page(width: auto, height: auto, margin: 0pt)\n" + van_ban(cau), encoding="utf-8")
    anh = typst.compile(str(f), format="png", ppi=144, font_paths=[str(GOC / "congcu" / "font")])
    f.unlink()
    return Image.open(io.BytesIO(anh)).height


hong = []
for ten in ("pmatrix", "vmatrix", "bmatrix", "cases", "aligned"):
    h = [cao("$\\begin{%s}%s\\end{%s}$" % (ten, r"\\\\".join(["x"] * n), ten)) for n in (1, 2, 3)]
    if not h[0] * 1.4 < h[1] < h[2] / 1.2:
        hong.append(f"{ten}: chiều cao 1, 2, 3 hàng là {h}")
if hong:
    sys.exit("HỎNG, các hàng bị dồn làm một:\n" + "\n".join(hong))
print("ĐẠT, xem ảnh:", ra)
