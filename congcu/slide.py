"""Tạo PowerPoint bằng bộ MinPPTX nhà trường phát (không kèm trong repo vì của tác giả khác).

Dùng:  chay.bat slide --tim            (tìm và mở gói zip trong máy)
       chay.bat slide du-an/bai.xml    (tạo file .pptx)
"""
import io
import sys
import zipfile
from pathlib import Path

from chung import GOC, SAN_PHAM, LoiNoiDung, chay

KHO = GOC / ".congcu" / "slide"
MAY = KHO / "scripts" / "minpptx_web_engine.py"


def giai_nen(z, dich):
    for ten in z.namelist():
        ra = (dich / ten).resolve()
        if not ra.is_relative_to(dich.resolve()):
            raise LoiNoiDung("Gói zip có đường dẫn lạ, không mở.")
    z.extractall(dich)


def tim():
    for d in (GOC, GOC / "du-an", *(Path.home() / k for k in ("Downloads", "Desktop", "Documents")),
              *(Path.home() / "OneDrive" / k for k in ("Desktop", "Documents"))):
        for f in sorted(d.glob("*.zip")) if d.is_dir() else []:
            if "pptx" not in f.name.lower() or not zipfile.is_zipfile(f):  # bỏ qua file tải dở
                continue
            with zipfile.ZipFile(f) as z:
                trong = [n for n in z.namelist() if n.endswith("MinPPTX.zip")]
                if trong:
                    with zipfile.ZipFile(io.BytesIO(z.read(trong[0]))) as z2:
                        giai_nen(z2, KHO)
                elif "scripts/minpptx_web_engine.py" in z.namelist():
                    giai_nen(z, KHO)
                else:
                    continue
            return f
    return None


def main():
    KHO.mkdir(parents=True, exist_ok=True)
    if not MAY.exists():
        f = tim()
        if not f:
            raise LoiNoiDung("Chưa thấy gói slide của trường (file zip tên có chữ PPTX). "
                             "Nhờ thầy cô chép file đó vào thư mục Downloads rồi chạy lại.")
        print(f"Đã mở gói slide từ {f}")
    print(f"Hướng dẫn viết nội dung slide: {KHO / 'SKILL.md'} và {KHO / 'references'}")
    if len(sys.argv) < 2 or sys.argv[1] == "--tim":
        return
    xml = Path(sys.argv[1])
    sys.path.insert(0, str(MAY.parent))
    import minpptx_web_engine as mp
    ra = SAN_PHAM / "slide" / f"{xml.stem}.pptx"
    ra.parent.mkdir(parents=True, exist_ok=True)
    mp.compile_xml_string(xml.read_text(encoding="utf-8-sig"), out_path=str(ra), motion="morph",
                          trigger="hybrid", target="powerpoint", math_engine="pure")
    print(f"\nXONG: {ra}")


if __name__ == "__main__":
    chay(main)
