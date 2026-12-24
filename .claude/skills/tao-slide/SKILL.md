---
name: tao-slide
description: Tạo bài giảng PowerPoint môn Toán có hiệu ứng, trắc nghiệm bấm được và trò chơi trên lớp, bằng bộ MinPPTX nhà trường phát. Dùng khi giáo viên nói tới slide, PowerPoint, trình chiếu, trò chơi ô chữ, Ai là triệu phú.
---

# Tạo slide PowerPoint

Bộ MinPPTX là của tác giả khác nên không kèm trong đây; thầy cô đã được trường gửi file zip (tên có chữ `PPTX`).

1. `chay.bat slide --tim` để tìm và mở gói. Không thấy thì nhờ thầy cô chép file zip vào thư mục Downloads.
2. Đọc `.congcu\slide\SKILL.md` và `.congcu\slide\references\xml-dsl-schema.md`; làm trò chơi thì đọc thêm `game-catalog.md`.
3. Hỏi thầy cô: bài gì, khoảng mấy slide, có muốn trò chơi không. Gửi dàn ý cho thầy cô duyệt.
4. Soạn `du-an\<ten>.xml`. Dùng `mode="classroom"` và `style="luxe"`. Trong XML phải viết `&` thành `&amp;`, `<` thành `&lt;`.
5. `chay.bat slide du-an\<ten>.xml`, kết quả ở `san-pham\slide`.
6. Tự giải lại mọi câu hỏi và kiểm tra ô `answer`. Nhờ thầy cô mở bằng PowerPoint, bấm F5 thử trước giờ dạy.
