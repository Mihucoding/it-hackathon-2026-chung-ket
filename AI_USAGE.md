# Khai báo sử dụng công cụ AI

Bảng này ghi phần làm trong giờ thi Vòng Chung kết (từ 09:00 ngày 26/12/2026). Phần mã có sẵn khai báo ở
[AI_USAGE_MA_CO_SAN.md](AI_USAGE_MA_CO_SAN.md), chép nguyên văn từ commit nêu trong [MA_CO_SAN.md](MA_CO_SAN.md).

**Mức độ:** Sinh toàn bộ, Sinh một phần, Gợi ý / review, hoặc Tài liệu.

| Ngày | File hoặc phần | Công cụ | Mức độ | Mô tả ngắn | Người kiểm tra |
|---|---|---|---|---|---|
| 26/12/2026 | `giac_so_do/giac/doc_de.py`, `giac_so_do/tests/test_doc_de.py` | Claude Code (Claude Opus 5.6) | Sinh toàn bộ | Đọc file đề chung kết, đề xuất ba giới hạn, gợi ý tỷ lệ, tạo file kết quả theo định dạng của đề | |
| 26/12/2026 | `giac_so_do/web/{app.py,static/*}`, `giac_so_do/tests/test_wave3_web.py` | Claude Code (Claude Opus 5.6) | Sinh một phần | Sửa web có sẵn: nhập đề, ba chế độ hướng, góc riêng từng chi tiết, giác một sơ đồ theo tỷ lệ, bảng chỉ tiêu, xuất file kết quả, bố cục và ghi chú | |
| 26/12/2026 | `giac_so_do/giac/{giac,vong_lap}.py`, `solver_cpp_giac/src/main.cpp` | Claude Code (Claude Opus 5.6) | Sinh một phần | Cho chi tiết chạm nhau, báo riêng trường hợp sơ đồ không vừa bàn cắt | |
| 26/12/2026 | `README.md`, `MA_CO_SAN.md`, `AI_USAGE.md`, `.gitignore` | Claude Code (Claude Opus 5.6) | Sinh toàn bộ | Chọn phần cần cho web demo từ kho cũ, viết tài liệu và khai báo | |
| 26/12/2026 | `giac_so_do/GIAY_PHEP.md`, `giac_so_do/tests/test_{wave5_prod,xuat_va_gd3}.py` | Claude Code (Claude Opus 5.6) | Sinh một phần | Bỏ test và câu chữ của công cụ không mang sang | |
| 26/12/2026 | Cấu trúc repo, mã đọc đề, tài liệu | Antigravity CLI (Gemini Neon XHigh) | Gợi ý / review | Phản biện độc lập hai lượt: phương án dọn mã và bản đã dọn. Không sửa file | |
| 26/12/2026 | `solver_cpp/src/{nfp,output,pairs,hang,nen_xoay,search,so_do}.*`, `solver_cpp/README.md` | Antigravity (Google DeepMind) | Sinh một phần | Chuẩn hóa lõi `nest so-do` theo hợp đồng chung kết `{0°, 180°}`, mặc định `khe=0`, `khoa_goc`, `set_id` toàn cục, native `Pin & Re-nest`, và tối ưu portfolio sơ đồ ngắn / ngưỡng lặp khối | Võ Tuấn Kiệt |
