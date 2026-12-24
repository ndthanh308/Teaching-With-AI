"""Hàm dùng chung: đọc file YAML, báo lỗi dễ hiểu, đặt tên thư mục."""
import re
import subprocess
import sys
import unicodedata
from pathlib import Path

import yaml

GOC = Path(__file__).resolve().parent.parent
SAN_PHAM = GOC / "san-pham"


class LoiNoiDung(Exception):
    """Lỗi do nội dung file YAML, in ra cho AI tự sửa."""


def khong_dau(s: str) -> str:
    s = unicodedata.normalize("NFD", str(s).replace("đ", "d").replace("Đ", "D"))
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"[^A-Za-z0-9]+", "-", s).strip("-").lower()[:60] or "khong-ten"


def doc_yaml(duong_dan: str) -> dict:
    p = Path(duong_dan)
    if not p.exists():
        raise LoiNoiDung(f"Không thấy file {p}")
    try:
        d = yaml.safe_load(p.read_text(encoding="utf-8-sig"))
    except yaml.YAMLError as e:
        raise LoiNoiDung(
            f"File YAML sai cú pháp: {e}\n"
            "Gợi ý: đặt mọi chuỗi có công thức trong nháy đơn '...' (dấu ' bên trong viết thành '')."
        )
    if not isinstance(d, dict):
        raise LoiNoiDung("File YAML phải là một bảng khoá: giá trị.")
    _soi_ky_tu_la(d, "")
    return d


def _soi_ky_tu_la(v, cho):
    if isinstance(v, dict):
        for k, x in v.items():
            _soi_ky_tu_la(x, f"{cho}.{k}")
    elif isinstance(v, list):
        for i, x in enumerate(v, 1):
            _soi_ky_tu_la(x, f"{cho}[{i}]")
    elif isinstance(v, str):
        if re.search(r"[\x00-\x08\x0b-\x1f]|\t", v):
            raise LoiNoiDung(
                f"{cho}: có ký tự điều khiển, thường do viết \\frac, \\text trong nháy KÉP. "
                "Đổi sang nháy đơn '...'."
            )
        if len(re.findall(r"(?<!\\)\$", v)) % 2:
            raise LoiNoiDung(f"{cho}: số dấu $ bị lẻ, công thức chưa đóng.")


def pandoc(nguon: str, *tham_so: str) -> str:
    r = subprocess.run(["pandoc", *tham_so], input=nguon.encode("utf-8"), capture_output=True)
    canh_bao = r.stderr.decode("utf-8", "replace")
    if r.returncode or "Could not convert TeX math" in canh_bao:
        raise LoiNoiDung("Công thức LaTeX không dịch được:\n" + canh_bao[:1200])
    return r.stdout.decode("utf-8")


def chay(ham):
    """Chạy hàm main, in lỗi gọn thay vì traceback dài khi lỗi do nội dung."""
    for luong in (sys.stdout, sys.stderr):
        luong.reconfigure(encoding="utf-8", errors="replace")
    try:
        ham()
    except LoiNoiDung as e:
        print(f"\nLỖI NỘI DUNG: {e}")
        sys.exit(2)
