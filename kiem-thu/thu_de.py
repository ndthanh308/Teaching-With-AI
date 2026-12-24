"""Cố tình làm hỏng đề mẫu, bộ công cụ phải bắt được từng lỗi. Chạy: chay.bat python kiem-thu/thu_de.py"""
import contextlib
import copy
import io
import re
import sys
from pathlib import Path

GOC = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(GOC / "congcu"))
sys.stdout.reconfigure(encoding="utf-8")
from chung import LoiNoiDung, doc_yaml
from de_thi import kiem_tra, tron
import video

MAU = doc_yaml(GOC / "mau" / "de-thi-mau.yaml")


def phai_loi(ten, sua, mau_loi):
    d = copy.deepcopy(MAU)
    sua(d["phan"])
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            kiem_tra(d)
    except LoiNoiDung as e:
        assert re.search(mau_loi, str(e)), f"{ten}: báo sai lỗi: {e}"
        print("bắt được:", ten)
        return
    raise AssertionError(f"KHÔNG bắt được: {ten}")


def dat(o, k, v):
    o[k] = v


phai_loi("trả lời ngắn sai đáp số", lambda p: dat(p[2]["cau"][0], "dap_an", "144"), "KHÁC ĐÁP ÁN")
phai_loi("đúng sai bị ngược", lambda p: dat(p[1]["cau"][0]["y"][2], "dung", True), "KHÁC ĐÁP ÁN")
phai_loi("trắc nghiệm biểu thức sai", lambda p: dat(p[0]["cau"][1], "kiem", "(x**3-3*x+1).subs(x,-1)==1"), "KHÁC ĐÁP ÁN")
phai_loi("hai phương án trùng", lambda p: dat(p[0]["cau"][1], "A", "$1$"), "giống nhau")
phai_loi("tổng điểm khác 10", lambda p: p[0]["cau"].pop(), "Tổng điểm")
phai_loi("biểu điểm lệch", lambda p: p[3]["cau"][0]["bieu_diem"].pop(), "biểu điểm")
phai_loi("thiếu mức độ", lambda p: p[0]["cau"][0].pop("muc_do"), "muc_do")

with contextlib.redirect_stdout(io.StringIO()):
    goc = copy.deepcopy(MAU)
    kiem_tra(goc)
dung = {c["de"]: c[c["dap_an"]] for c in goc["phan"][0]["cau"]}
khac = 0
for ma in range(102, 142):
    d = tron(goc, ma, True)
    assert {c["de"]: c[c["dap_an"]] for c in d["phan"][0]["cau"]} == dung, f"mã {ma} lệch đáp án"
    assert all(sorted(c[k] for k in "ABCD") == sorted(next(g for g in goc["phan"][0]["cau"] if g["de"] == c["de"])[k] for k in "ABCD")
               for c in d["phan"][0]["cau"])
    khac += d["phan"][0]["cau"] != goc["phan"][0]["cau"]
assert khac >= 38
print("trộn 40 mã đề: đáp án luôn đi theo đúng nội dung")

for ten, doan in (("lời đọc còn ký hiệu", "x^2 = 4"), ("thiếu lời đọc", "")):
    try:
        video.kiem_tra({"canh": [{"loai": "noi_dung", "tieu_de": "a", "buoc": [{"hien": "a", "doc": doan}]}]})
    except LoiNoiDung:
        print("bắt được:", ten)
    else:
        raise AssertionError(ten)
print("ĐẠT")
