---
name: tao-video
description: Tạo video bài giảng Toán có hình động, công thức, giọng đọc tiếng Việt và phụ đề. Dùng khi giáo viên nói tới video giảng bài, video chữa bài tập, clip ôn tập, video đăng YouTube, Zalo, TikTok.
---

# Tạo video giảng bài Toán

## 1. Hỏi thầy cô (chỉ hỏi cái chưa biết)
Dạy nội dung gì, cho lớp mấy (có giáo án, ảnh SGK thì xin luôn) · dài khoảng bao lâu (gợi ý 3-5 phút) · để chiếu trên lớp hay đăng điện thoại (ngang hay dọc).

## 2. Viết dàn ý, cho thầy cô duyệt
Gửi dàn ý 5-8 dòng bằng lời thường. Thầy cô gật mới làm tiếp. Mạch nên theo:
1. **Mở** bằng câu hỏi gây tò mò hoặc tình huống thật, không mở bằng định nghĩa.
2. **Cho thấy hình trước**, công thức sau.
3. **Giải từng bước**, mỗi bước một ý; nêu lỗi học sinh hay mắc.
4. **Câu hỏi nhanh** để học sinh tự nghĩ rồi mới mở đáp án.
5. **Chốt** 2-3 ý cần nhớ.

## 3. Soạn `du-an\<ten>.yaml`
Đọc `mau/video-mau.yaml` rồi viết theo. Đầu file: `ten`, `tieu_de`, `giong` (nu-nam, nam-nam, nu-bac, nam-bac, nu-trung, nam-trung: giới tính - miền), `mau` (sang, toi, bang), `ty_le` (ngang, doc), `ten_kenh`, `toc_do_doc` (0.9 chậm hơn, 1.1 nhanh hơn).

Các loại cảnh:
- `mo_dau`: `tieu_de`, `phu_de`, `doc`.
- `noi_dung`, `ket`: `tieu_de`, `buoc` gồm các `{hien, doc, nhan}`. `nhan: true` đóng khung kết quả. Dòng cũ tự trôi khi đầy.
- `do_thi`: `ham` (danh sách `{ten, bieu_thuc}`, viết kiểu `x**2 - 4*x + 3`, `sqrt(x)`, `ln(x)`), `x`, `y` là khoảng nhìn. Trong `ve` của mỗi bước: `ham: ten` · `diem: [x, y, 'nhãn']` · `tiep_tuyen: {x0: 1, ham: ten}` · `vung: {ham: f, tu: 0, toi: 2, den: g}` (tô diện tích tới trục hoành hoặc tới g) · `tiem_can_dung: 1` · `tiem_can_ngang: 2`.
- `hinh`: `diem: {A: [0,0], ...}` cho hình phẳng, hoặc 3 toạ độ `[x,y,z]` cho hình không gian (x hướng ra trước, y sang phải, z lên trên). Trong `ve`: `diem: 'A B C'` · `doan: 'AB BC'` · `net_dut: 'AD'` · `to_mau: 'ABC'` · `tron: [O, bán kính]` (chỉ hình phẳng) · `vecto: 'AB'` · `goc: 'ABC'` · `goc_vuong: 'ABC'` (đỉnh ở giữa) · `ghi: ['AB', '$a$']`. Thêm `mau: nhan|phu|dung|sai` để đổi màu. Tự xác định cạnh khuất để vẽ nét đứt.
- `trac_nghiem`: như file mẫu, có đếm ngược.
- `tu_viet`: khi cần hoạt cảnh đặc biệt (biến hình, quỹ đạo, khối 3D quay). `file: 'du-an/canh.py'` có hàm `canh(scene, loi, m)`; `m` là thư viện Manim, `loi[i]` là lời đọc bước i. Mỗi bước gọi `scene.noi(loi[i], <hoạt cảnh Manim>)`. Chữ và công thức dùng `scene.chu('... $...$', co, mau)`; **không dùng** Tex, MathTex, Text. Màu lấy từ `scene.mau['nhan']`. Vùng an toàn: |x| < 6.4, |y| < 3.5.

Quy tắc viết:
- `hien` ngắn, một dòng một ý. `doc` là lời giảng tự nhiên, **viết hoàn toàn bằng chữ**: "x bình phương trừ ba x cộng hai bằng không", "đoạn thẳng A B". Mỗi `doc` 1-2 câu, dưới 35 từ. Câu dài thì tách bước.
- Hình và lời phải nói về cùng một thứ trong cùng một bước.
- Mỗi cảnh tối đa khoảng 5 bước.

## 4. Chạy
1. Tự giải lại toàn bộ bài toán trong kịch bản trước.
2. Nháp: `chay.bat video du-an\<ten>.yaml --nhap`.
3. **Mở xem từng ảnh `soi-loi-*.png`** (mỗi ô là cuối một bước). Tìm: chữ đè hình, chữ quá nhỏ, tràn khung, sai công thức, hình sai. Sửa và chạy nháp lại đến khi sạch.
4. Mời thầy cô xem bản nháp, chỉnh theo ý thầy cô.
5. Bản đẹp Full HD: `chay.bat video du-an\<ten>.yaml` (lâu hơn nhiều, đặt thời gian chờ ít nhất 30 phút).

## 5. Giao cho thầy cô
File `.mp4` và `.srt` (phụ đề, tải lên YouTube được) trong `san-pham\video\<ten>`. Nhắc thầy cô nghe lại một lượt vì máy đọc có thể sai vài từ; sửa cách viết trong `doc` rồi chạy lại, chỉ câu đổi mới phải đọc lại.
