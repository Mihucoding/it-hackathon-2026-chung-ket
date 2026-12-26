# Khai báo sử dụng công cụ AI

Bảng này ghi phần làm trong giờ thi Vòng Chung kết (từ 09:00 ngày 26/12/2026). Phần mã có sẵn khai báo ở
[AI_USAGE_MA_CO_SAN.md](AI_USAGE_MA_CO_SAN.md), chép nguyên văn từ commit nêu trong [MA_CO_SAN.md](MA_CO_SAN.md).

**Mức độ:** Sinh toàn bộ, Sinh một phần, Gợi ý / review, hoặc Tài liệu.

| Ngày | File hoặc phần | Công cụ | Mức độ | Mô tả ngắn | Người kiểm tra |
|---|---|---|---|---|---|
| 26/12/2026 | `giac_so_do/giac/doc_de.py`, `giac_so_do/tests/test_doc_de.py` | Claude Code (Claude Opus 5.6) | Sinh toàn bộ | Đọc file đề chung kết, cảnh báo điểm đáng ngờ trong file, đề xuất ba giới hạn, gợi ý tỷ lệ, tạo file kết quả theo định dạng của đề | |
| 26/12/2026 | `giac_so_do/web/{app.py,static/*}`, `giac_so_do/tests/test_{wave3_web,web_erp,wave5_prod}.py` | Claude Code (Claude Opus 5.6) | Sinh một phần | Sửa web có sẵn: nhập đề, sửa số bộ từng cỡ, ba chế độ hướng, khe giữa các chi tiết, góc riêng từng chi tiết, xem hình chi tiết đầu vào, so nhiều phương án, giác một sơ đồ theo tỷ lệ, bảng chỉ tiêu, xuất file kết quả, lịch sử sửa tay và hoàn tác, tổ chức lại giao diện và ghi chú | |
| 26/12/2026 | `giac_so_do/giac/{giac,vong_lap,erp,ke_hoach}.py`, `giac_so_do/scripts/chay_demo.sh`, `solver_cpp_giac/src/main.cpp` | Claude Code (Claude Opus 5.6) | Sinh một phần | Cho chi tiết chạm nhau, báo riêng trường hợp sơ đồ không vừa bàn cắt, so 3 mục tiêu cho file đề, ghép nhiều phương án khác nhau từ các sơ đồ đã giác | |
| 26/12/2026 | `README.md`, `MA_CO_SAN.md`, `AI_USAGE.md`, `.gitignore` | Claude Code (Claude Opus 5.6) | Sinh toàn bộ | Chọn phần cần cho web demo từ kho cũ, viết tài liệu và khai báo | |
| 26/12/2026 | `giac_so_do/GIAY_PHEP.md`, `giac_so_do/tests/test_{wave5_prod,xuat_va_gd3}.py` | Claude Code (Claude Opus 5.6) | Sinh một phần | Bỏ test và câu chữ của công cụ không mang sang | |
| 26/12/2026 | Cấu trúc repo, mã đọc đề, web demo, tài liệu | Antigravity CLI (Gemini Neon XHigh) | Gợi ý / review | Phản biện độc lập sáu lượt: phương án dọn mã, bản đã dọn, lịch sử sửa tay, giao diện cũ, ô khe và giao diện mới, kiểm tổng quát. Không sửa file | |
| 26/12/2026 | `giac_so_do/web/static/{app.js,index.html,style.css}` | Codex CLI (gpt-6.3-astra, high) | Sinh một phần | Hai lượt làm bố cục khu kết quả của file đề: đưa 8 chỉ tiêu lên đầu, thu gọn dãy phương án, sơ đồ hiện trọn trong một màn hình. Claude Code kiểm lại và chỉnh thêm | |
| 26/12/2026 | `solver_cpp/src/`, `solver_cpp/README_SO_DO.md` | Claude Code (Claude Opus 5.6), Antigravity (Google DeepMind) | Sinh một phần | Ba chế độ hướng 0°/180°, khóa góc và vị trí, bốn bản xếp hàng đầu, ép tiếp dùng hết giờ dư, sắp lại bảng va chạm | |
| 26/12/2026 | `chung_ket/`, `ke_hoach/`, `giac_so_do/giac/cache.py`, `README.md`, `MA_CO_SAN.md` | Claude Code (Claude Opus 5.6) | Sinh một phần | Bộ lập kế hoạch cả đơn, lõi nester, bộ kiểm, test, kế hoạch tập trung, tài liệu và khai báo nguồn | |
