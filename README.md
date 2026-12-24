# Trợ lý AI cho giáo viên Toán

Thầy cô chỉ cần **nói với AI** mình muốn gì. AI tự làm ra:

- 📝 **Đề thi Word**: nhiều mã đề, đáp án, lời giải, biểu điểm, ma trận và bản đặc tả. Công thức sửa được ngay trong Word.
- 🎬 **Video giảng bài**: đồ thị và hình vẽ chuyển động, giọng đọc tiếng Việt Bắc/Trung/Nam, phụ đề.
- 📊 **Slide PowerPoint** có trò chơi (dùng kèm bộ MinPPTX nhà trường phát).

## Bắt đầu (chỉ làm một lần)

**1.** Mở ứng dụng AI **trên máy tính** (loại được phép chạy lệnh và tạo file trên máy, ví dụ Claude Code, Codex, Antigravity, Cursor). Trang chat trên web như chatgpt.com thì không cài được.

**2.** Chép nguyên đoạn dưới đây, dán vào ô chat và gửi:

```text
Tôi là giáo viên Toán, không rành công nghệ. Hãy làm giúp tôi từ đầu đến cuối:
1. Tải https://github.com/ndthanh308/Teaching-With-AI/archive/refs/heads/main.zip
   rồi giải nén để các file nằm ngay trong thư mục C:\TroLyToan
2. Đọc file C:\TroLyToan\AGENTS.md và làm đúng theo đó, kể cả phần cài đặt.
3. Cài xong thì báo cho tôi biết bằng tiếng Việt dễ hiểu.
```

**3.** AI hỏi xin phép thì bấm **Cho phép** (Allow). Lần đầu mất khoảng 10 đến 30 phút tuỳ mạng. Máy cần Windows 64-bit và còn trống ít nhất 6 GB.

## Những lần sau

Mở ứng dụng AI, chọn thư mục `C:\TroLyToan`, rồi nói bình thường. Nếu ứng dụng không cho chọn thư mục, thêm câu: *"Đọc C:\TroLyToan\AGENTS.md rồi làm giúp tôi:"*

**Ra đề**
> Tạo đề kiểm tra giữa kỳ 1 Toán 12, chương đạo hàm và vectơ, 90 phút, 4 mã đề, có ma trận và đáp án.

> Đây là đề năm ngoái của trường (đính kèm). Làm một đề mới cùng cấu trúc, đổi hết số liệu.

**Làm video**
> Làm video 4 phút dạy cách tìm cực trị hàm bậc ba cho lớp 12, giọng nữ miền Nam.

> Làm video dọc chữa bài này (gửi ảnh chụp đề).

**Sửa lại**
> Câu 5 khó quá, đổi câu dễ hơn. · Giọng đọc chậm lại một chút. · Bỏ cảnh thứ ba.

Kết quả nằm trong thư mục **De thi va video** trên màn hình.

## Thầy cô nhớ giúp

- **Luôn đọc duyệt đề trước khi in.** Máy có tự tính lại đáp án, nhưng AI vẫn có thể sai.
- Cấu trúc đề theo Công văn 7991 (đề kiểm tra) và đề tốt nghiệp THPT hiện hành. Trường hay sở có mẫu riêng thì đưa mẫu cho AI.
- Nghe lại video một lượt, máy đọc có thể sai vài từ.
- Gặp trục trặc, cứ nói với AI: *"Bị lỗi rồi, em kiểm tra và sửa giúp"*.

---

<details>
<summary>Dành cho người rành kỹ thuật</summary>

- Môi trường khoá phiên bản bằng [pixi](https://pixi.sh), cài gọn trong thư mục, không cần quyền quản trị. Gỡ bỏ: xoá thư mục và `%LOCALAPPDATA%\rattler`.
- Đề thi: YAML → pandoc → Word (công thức OMML), đáp án kiểm bằng sympy.
- Video: YAML → VieNeu-TTS (chạy trên máy, dự phòng edge-tts) → Manim + Typst (không cần LaTeX) → MP4 + SRT.
- Mỗi lần sửa repo, GitHub Actions cài lại từ đầu trên Windows sạch và chạy thử toàn bộ.
- Bên thứ ba: Manim (MIT), VieNeu-TTS (Apache-2.0), font Be Vietnam Pro (OFL).
</details>
