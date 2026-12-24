"""Cửa vào duy nhất: chay.bat <lệnh> <tệp>."""
import os
import runpy
import sys
from pathlib import Path

LENH = {
    "de-thi": ("de_thi.py", "tạo bộ đề Word từ file YAML"),
    "video": ("video.py", "tạo video bài giảng từ kịch bản YAML (thêm --nhap để xem nháp)"),
    "slide": ("slide.py", "tạo PowerPoint bằng bộ MinPPTX nhà trường phát"),
    "kiem-tra": ("kiem_tra_may.py", "kiểm tra máy đã cài đủ chưa"),
}
o_day = Path(__file__).resolve().parent
# Giọng đọc đã tải xong thì không gọi lên mạng nữa: nhanh hơn và chạy được khi mất mạng
if (o_day.parent / ".congcu" / "giong" / "DA_TAI_XONG").exists():
    os.environ.setdefault("HF_HUB_OFFLINE", "1")
if len(sys.argv) >= 3 and sys.argv[1] == "python":
    tep, sys.argv = Path(sys.argv[2]), sys.argv[2:]
elif len(sys.argv) >= 2 and sys.argv[1] in LENH:
    tep = o_day / LENH[sys.argv[1]][0]
    sys.argv = [str(tep), *sys.argv[2:]]
else:
    sys.stdout.reconfigure(encoding="utf-8")
    print("Cách dùng: chay.bat <lệnh> <tệp>\n" + "\n".join(f"  {k:10} {v[1]}" for k, v in LENH.items())
          + "\n  python     chạy một file .py riêng bằng môi trường của bộ công cụ")
    sys.exit(1)
sys.path.insert(0, str(o_day))
runpy.run_path(str(tep), run_name="__main__")
