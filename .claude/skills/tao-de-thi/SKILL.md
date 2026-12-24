---
name: tao-de-thi
description: Tạo đề thi, đề kiểm tra môn Toán ra file Word (công thức sửa được), trộn nhiều mã đề, đáp án, lời giải, ma trận và bản đặc tả. Dùng khi giáo viên nói tới ra đề, đề kiểm tra 15 phút, giữa kỳ, cuối kỳ, đề ôn, trộn đề, ma trận, đặc tả.
---

# Tạo đề thi Toán

## 1. Hỏi thầy cô (chỉ hỏi cái chưa biết)
Lớp và bài/chương nào · loại đề và thời gian · mấy mã đề. Có đề cũ, ma trận của trường, hay ảnh SGK thì xin luôn và **theo đúng mẫu đó**.

## 2. Chọn cấu trúc
| Loại đề | Cấu trúc mặc định |
|---|---|
| Kiểm tra giữa kỳ, cuối kỳ | Theo Công văn 7991/BGDĐT-GDTrH: nhiều lựa chọn 3đ, đúng sai 2đ, trả lời ngắn 2đ, tự luận 3đ. Mức độ khoảng 40% biết, 30% hiểu, 30% vận dụng. Ví dụ 12 câu x 0,25 + 2 câu x 1 + 4 câu x 0,5 + 3 câu tự luận. |
| Thi thử tốt nghiệp THPT | 90 phút: 12 câu nhiều lựa chọn x 0,25; 4 câu đúng sai x 1 (đúng 1/2/3/4 ý được 0,1/0,25/0,5/1); 6 câu trả lời ngắn x 0,5. |
| Tuyển sinh vào 10 | Mỗi tỉnh một kiểu: xin đề năm trước của tỉnh. |
| 15 phút | Tự chọn gọn, ví dụ 10 câu nhiều lựa chọn x 1. |

Quy định có thể đổi theo năm và theo sở. Nói rõ với thầy cô mình đang dùng cấu trúc nào và nhờ xác nhận với tổ chuyên môn.

## 3. Soạn file `du-an\<ten-de>.yaml`
Đọc `mau/de-thi-mau.yaml` rồi viết theo. Các điểm cần nhớ:
- Mỗi câu có `muc_do` (NB, TH, VD), `chu_de`, `noi_dung`, `yccd` (yêu cầu cần đạt). Ma trận và đặc tả tự sinh từ đây, nên ghi tên chủ đề thống nhất.
- `trac_nghiem`: `A` `B` `C` `D`, `dap_an`. Phương án nhiễu phải đến từ lỗi sai thật của học sinh. Rải đều đáp án đúng. Phương án kiểu "cả A và B" thì thêm `co_dinh: true`.
- `dung_sai`: 4 ý trong `y`, mỗi ý có `noi_dung`, `dung`, `muc_do`; đi từ dễ đến khó.
- `tra_loi_ngan`: `dap_an` là số dạng `'12,5'`, tối đa 4 ký tự kể cả dấu; cần thì ghi rõ làm tròn đến đâu trong đề.
- `tu_luan`: `diem` và `bieu_diem` (từng bước, cộng lại đúng bằng `diem`).
- Hình vẽ: `ve` với `loai: do_thi` hoặc `bang_bien_thien` (xem file mẫu). Tiệm cận dùng `tiem_can_dung: [1]`, `tiem_can_ngang: [2]`; chỗ hàm không xác định trong bảng biến thiên ghi `'||'` ở `dau` và hai ô trái, phải ở `gia_tri`. Hình khác: tự vẽ bằng matplotlib ra PNG (`chay.bat python du-an\ve.py`), rồi ghi `hinh: 'du-an/hinh1.png'`, `rong_hinh: 6`.
- Viết thập phân trong công thức: `$1{,}5$`.
- `kiem`: biểu thức Python/sympy cho kết quả đúng/sai để **máy tự tính lại đáp án**. Có sẵn mọi hàm sympy và các biến x y z t a b c m n k; ở trả lời ngắn có thêm `dap_an`. Phải tính lại từ dữ kiện của đề, không được chép đáp án vào hai vế. Với đúng sai, `kiem` là chính mệnh đề đó (ý sai thì ra False).

## 4. Chạy và soát
1. `chay.bat de-thi du-an\<ten-de>.yaml`. Báo lỗi thì sửa đến khi sạch.
2. Câu nào máy ghi "CHƯA được máy kiểm": che đáp án, tự giải lại lần hai.
3. Đọc lại cả đề như học sinh: đủ dữ kiện, một đáp án duy nhất, đúng chương trình lớp đó, câu chữ không mơ hồ, số liệu thực tế hợp lý.

## 5. Giao cho thầy cô
Thư mục có: `De-101.docx`... (mỗi mã một file), `Dap-an-va-loi-giai.docx`, `Ma-tran-va-dac-ta.docx`. Mời thầy cô đọc duyệt trước khi in và chỉ ra 2-3 câu nên xem kỹ nhất. Thầy cô muốn đổi câu nào thì sửa trong file YAML rồi chạy lại, để mọi mã đề, đáp án, ma trận khớp nhau.
