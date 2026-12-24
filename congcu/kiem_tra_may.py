"""Chạy thử toàn bộ: giọng đọc, đề thi mẫu, video ngắn."""
import os
import sys
import time

from chung import GOC, SAN_PHAM, LoiNoiDung, chay

NGAN = """ten: 'Chay thu'
canh:
  - loai: noi_dung
    tieu_de: 'Chạy thử'
    buoc:
      - {hien: 'Phương trình $ax^2+bx+c=0$ có $\\Delta=b^2-4ac$.', doc: 'Xin chào, đây là đoạn chạy thử.'}
"""


def main():
    import de_thi
    import video

    t = time.time()
    print("- Đề thi mẫu...", flush=True)
    sys.argv = ["de_thi", str(GOC / "mau" / "de-thi-mau.yaml")]
    de_thi.main()

    print("- Giọng đọc (lần đầu tải khoảng 600 MB)...", flush=True)
    thu = SAN_PHAM / "tam-giong"
    thu.mkdir(parents=True, exist_ok=True)
    f = thu / "thu.wav"
    f.unlink(missing_ok=True)
    offline = True
    try:
        video.doc_offline([("Xin chào thầy cô.", f)], "Thùy Dung")
        (GOC / ".congcu" / "giong" / "DA_TAI_XONG").touch()
    except Exception as e:
        offline = False
        print(f"  Giọng trên máy chưa dùng được ({type(e).__name__}: {e}). Sẽ dùng giọng qua mạng.")

    print("- Video ngắn...", flush=True)
    kb = GOC / "du-an" / "chay-thu.yaml"
    kb.parent.mkdir(exist_ok=True)
    kb.write_text(NGAN, encoding="utf-8")
    sys.argv = ["video", str(kb), "--nhap"]
    video.main()
    ra = SAN_PHAM / "video" / "chay-thu" / "nhap-chay-thu.mp4"
    if video.do_dai(ra) < 1:
        raise LoiNoiDung("Video chạy thử bị rỗng.")
    if os.environ.get("CI") and not offline:
        raise LoiNoiDung("Giọng đọc trên máy phải chạy được trong bản kiểm tra tự động.")
    print(f"\nMÁY SẴN SÀNG ({time.time() - t:.0f} giây). Giọng đọc: {'trên máy' if offline else 'qua mạng'}.")


if __name__ == "__main__":
    chay(main)
