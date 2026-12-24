"""Vẽ hình cho đề thi: đồ thị hàm số và bảng biến thiên."""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import sympy as sp

from chung import LoiNoiDung

plt.rcParams.update({"font.family": "STIXGeneral", "mathtext.fontset": "stix", "font.size": 12})


def ham_so(bieu_thuc):
    x = sp.Symbol("x")
    try:
        f = sp.sympify(str(bieu_thuc).replace("^", "**"), locals={"x": x, "e": sp.E, "ln": sp.log})
    except (sp.SympifyError, SyntaxError, TypeError) as e:
        raise LoiNoiDung(f"Không hiểu hàm số '{bieu_thuc}'. Viết kiểu: x**3 - 3*x + 1. ({e})")
    if f.free_symbols - {x}:
        raise LoiNoiDung(f"Hàm số '{bieu_thuc}' chỉ được chứa biến x.")
    g = sp.lambdify(x, f, "numpy")
    return lambda t: np.broadcast_to(np.asarray(g(np.asarray(t, float)), float), np.shape(t)).copy()


def do_thi(ra, ham, x=(-4, 4), y=(-4, 4), diem=(), tiem_can_dung=(), tiem_can_ngang=(), gach=()):
    fig, ax = plt.subplots(figsize=(3.6, 3.6 * min(1.4, max(0.6, (y[1] - y[0]) / (x[1] - x[0])))))
    for h in ham if isinstance(ham, list) else [ham]:
        t = np.linspace(x[0], x[1], 2400)
        with np.errstate(all="ignore"):
            v = ham_so(h)(t)
        v[(v > y[1] + 1) | (v < y[0] - 1)] = np.nan
        ax.plot(t, v, "k", lw=1.5)
    for a in tiem_can_dung:
        ax.axvline(a, color="k", ls="--", lw=0.8)
    for a in tiem_can_ngang:
        ax.axhline(a, color="k", ls="--", lw=0.8)
    for d in diem:
        ax.plot(d[0], d[1], "ko", ms=3.5)
        ax.plot([d[0], d[0], 0], [0, d[1], d[1]], "k--", lw=0.7)
        if len(d) > 2:
            ax.annotate(str(d[2]), (d[0], d[1]), xytext=(4, 4), textcoords="offset points")
    ax.set(xlim=x, ylim=y)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_position("zero")
    ax.plot(1, 0, ">k", ms=5, transform=ax.get_yaxis_transform(), clip_on=False)
    ax.plot(0, 1, "^k", ms=5, transform=ax.get_xaxis_transform(), clip_on=False)
    gx = sorted({d[0] for d in diem} | set(tiem_can_dung) | set(gach)) or [1]
    gy = sorted({d[1] for d in diem} | set(tiem_can_ngang)) or [1]
    so = lambda v: "$" + f"{v:g}".replace(".", "{,}") + "$"
    ax.set_xticks([v for v in gx if v], [""] * len([v for v in gx if v]))
    ax.set_yticks([v for v in gy if v], [""] * len([v for v in gy if v]))
    # Ghi số ở phía không có nét gióng để số không bị đè
    for v in gx:
        tren = any(d[0] == v and d[1] < 0 for d in diem) and not any(d[0] == v and d[1] > 0 for d in diem)
        if v:
            ax.annotate(so(v), (v, 0), xytext=(0, 5 if tren else -5), textcoords="offset points",
                        ha="center", va="bottom" if tren else "top")
    for v in gy:
        phai = any(d[1] == v and d[0] < 0 for d in diem) and not any(d[1] == v and d[0] > 0 for d in diem)
        if v:
            ax.annotate(so(v), (0, v), xytext=(5 if phai else -5, 0), textcoords="offset points",
                        ha="left" if phai else "right", va="center")
    ax.text(x[1], 0, "$x$", ha="center", va="bottom")
    ax.text(0, y[1], " $y$", ha="left", va="top")
    ax.text(0, 0, "$O$ ", ha="right", va="top")
    fig.savefig(ra, dpi=220, bbox_inches="tight")
    plt.close(fig)


def bang_bien_thien(ra, x, dau, gia_tri, ten="f(x)", ten_dao_ham="f'(x)"):
    r"""x: n mốc; dau: 2n-1 ô xen kẽ (mốc, khoảng, mốc...), mốc đầu/cuối để ''.
    gia_tri: n ô, mỗi ô [chuoi, 'tren'|'duoi'|'giua'] hoặc
    [[chuoi_trai, vi_tri], [chuoi_phai, vi_tri]] tại mốc hàm số không xác định."""
    n = len(x)
    if len(dau) != 2 * n - 1 or len(gia_tri) != n:
        raise LoiNoiDung(f"Bảng biến thiên: có {n} mốc x thì cần {2*n-1} ô 'dau' và {n} ô 'gia_tri'.")
    toan = lambda s: f"${s}$" if str(s) else ""
    buoc, le = 1.5, 1.3
    rong = le + buoc * (n - 1) + 1.1
    vx = [le + 0.5 + buoc * i for i in range(n)]
    cao = {"tren": 1.55, "giua": 0.9, "duoi": 0.25}
    fig, ax = plt.subplots(figsize=(min(6.6, rong * 0.95), 2.2))
    ax.axis("off")
    ax.set(xlim=(0, rong), ylim=(0, 3.0))
    ax.plot([0, rong, rong, 0, 0], [0, 0, 3, 3, 0], "k", lw=1)
    for h in (1.85, 2.42):
        ax.plot([0, rong], [h, h], "k", lw=0.8)
    ax.plot([le - 0.15] * 2, [0, 3], "k", lw=0.8)
    kieu = dict(ha="center", va="center")
    for s, h in (("x", 2.71), (ten_dao_ham, 2.13), (ten, 0.9)):
        ax.text((le - 0.15) / 2, h, toan(s), **kieu)
    for i, s in enumerate(x):
        ax.text(vx[i], 2.71, toan(s), **kieu)
    for i, s in enumerate(dau):
        cx = vx[0] + buoc * i / 2
        if str(s) == "||":
            for d in (-0.035, 0.035):
                ax.plot([cx + d] * 2, [0, 2.42], "k", lw=0.8)
        else:
            ax.text(cx, 2.13, toan(s), **kieu)
    ra_vao = []
    for i, g in enumerate(gia_tri):
        if isinstance(g[0], (list, tuple)):
            for (s, vt), d in zip(g, (-0.33, 0.33)):
                ax.text(vx[i] + d, cao[vt], toan(s), **kieu)
            ra_vao.append(((vx[i] - 0.33, cao[g[0][1]]), (vx[i] + 0.33, cao[g[1][1]])))
        else:
            ax.text(vx[i], cao[g[1]], toan(g[0]), **kieu)
            ra_vao.append(((vx[i], cao[g[1]]),) * 2)
    for i in range(n - 1):
        (x0, y0), (x1, y1) = ra_vao[i][1], ra_vao[i + 1][0]
        dx, dy = (x1 - x0), (y1 - y0)
        ax.annotate("", (x1 - 0.27 * dx, y1 - 0.2 * dy), (x0 + 0.27 * dx, y0 + 0.2 * dy),
                    arrowprops=dict(arrowstyle="-|>", color="k", lw=0.9))
    fig.savefig(ra, dpi=220, bbox_inches="tight", pad_inches=0.03)
    plt.close(fig)


def ve(ra, mo_ta: dict):
    mo_ta = dict(mo_ta)
    loai = mo_ta.pop("loai", None)
    ham = {"do_thi": do_thi, "bang_bien_thien": bang_bien_thien}.get(loai)
    if not ham:
        raise LoiNoiDung(f"ve.loai phải là do_thi hoặc bang_bien_thien, đang là '{loai}'.")
    try:
        ham(ra, **mo_ta)
    except TypeError as e:
        raise LoiNoiDung(f"Hình '{loai}' sai tham số: {e}")
