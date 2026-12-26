# Giác sơ đồ và lập kế hoạch cắt theo đơn hàng

Bài dự thi Vòng Chung kết IT Hackathon 2026. Web app đọc file đề JSON (khổ vải, đơn hàng, rập từng cỡ), tự phối cỡ thành các sơ đồ,
tính số lớp và số bàn trải, rồi xếp chi tiết lên vải sao cho tốn ít vải nhất. Phần tính toán chạy ngay trên máy, không cần mạng.

## Chạy thử

Cần `g++` hoặc `clang++`, và [`uv`](https://docs.astral.sh/uv/) (tự tải Python 3.13). Lần đầu cần mạng để tải thư viện.

```bash
cd giac_so_do
uv sync                      # cài thư viện
sh scripts/chay_demo.sh      # biên dịch lõi C++ nếu chưa có, rồi mở web
```

Mở http://127.0.0.1:8765, chọn file đề `.json` và bấm **Chạy chia đơn & giác**. Đổi cổng: `PORT=9000 sh scripts/chay_demo.sh`.
Để sẵn các file đề trong `giac_so_do/du_lieu_de/` thì web hiện danh sách để chọn. Thư mục này không đưa lên repo.

Sửa mã C++ xong phải biên dịch lại. Đứng ở thư mục gốc của repo và chạy `sh solver_cpp/build.sh`.

## Cách làm

Đường dẫn trong mục này tính từ `giac_so_do/`.

1. **Đọc đề** (`giac/doc_de.py`): kiểm file, báo cỡ thiếu chi tiết, đề xuất số lớp, số bộ và chiều dài bàn cắt cho ô để trống.
2. **Lập kế hoạch** (`giac/vong_lap.py`, `giac/ke_hoach.py`): chọn các sơ đồ và số lớp để cắt đúng số lượng từng cỡ, bằng CP-SAT và GLOP của OR-Tools.
   Giác thử, lấy chiều dài thật, chọn lại, đến khi kế hoạch không tốt hơn hoặc hết lượt thử.
3. **Giác từng sơ đồ** (`giac/giac.py`, `giac/quy_tac.py`): gọi lõi C++ `nest`. Lõi thứ hai `nest_giac` lo góc riêng từng chi tiết, khóa mảnh, nén chặt,
   và giác thay khi `nest` không xếp vừa.
4. **Kiểm lại**: `giac/kiem_tra.py` kiểm số lượng, giới hạn và góc xoay. `../src/verifier.py` kiểm số mảnh, hình dạng và chồng lấn
   bằng hình học vector, viết riêng, không dùng mã của lõi C++.
5. **Hiển thị và xuất** (`web/`): vẽ sơ đồ, cho kéo tay, khóa mảnh, giác lại phần còn lại, xuất báo cáo và file kết quả JSON của đề
   (`markers`, `placements`). Trang kiểm lại toàn bộ trước khi xuất, còn lỗi thì không xuất.

Ngoài kế hoạch cả đơn, web giác được riêng một sơ đồ theo số bộ từng cỡ do người dùng nhập.

## Phần tự động và quyền quyết định của người dùng

- Sản phẩm không gọi dịch vụ AI nào. Kế hoạch và sơ đồ do thuật toán tối ưu tính; phần mềm không chứng minh đó là cách tốt nhất.
- Để chọn sơ đồ đáng giác thử, phần mềm ước lượng hiệu suất bằng hồi quy Ridge, học từ các sơ đồ vừa giác trong chính lượt chạy.
  Chiều dài và hiệu suất trong kết quả là số đo từ sơ đồ đã giác, không phải số ước lượng.
- Ô giới hạn để trống được điền bằng giá trị phần mềm đề xuất. Người dùng nhập đè được cả ba ô.
- Người dùng chọn chiều hướng và thời gian tính, kéo hoặc xoay từng mảnh, khóa mảnh rồi giác lại phần còn lại.
- Hai lõi C++ có kèm mô hình học máy LightGBM từ Vòng loại để gợi ý góc đặt mảnh. Khi chạy file đề trên web, cả ba chế độ hướng
  đều không dùng mô hình này.

## Cấu trúc

```
giac_so_do/
  giac/              thuật toán: đọc đề, lập kế hoạch, gọi lõi giác, kiểm, xuất file
  web/               web demo: app.py (máy chủ, API), static/ (giao diện)
  scripts/           chay_demo.sh, kiem_giay_phep.py
  tests/             test của giac/ và web/
solver_cpp/          lõi giác chính (C++), build.sh biên dịch cả hai lõi vào solver_cpp/bin/
solver_cpp_giac/     lõi thứ hai: góc riêng, khóa mảnh, nén chặt
src/verifier.py      bộ kiểm hình học độc lập
tests/stress/        đề khó để thử lõi giác
```

## Phần kế thừa và phần mới

Sản phẩm phát triển tiếp từ mã đội đã công khai ngày 25/12/2026: hai lõi giác C++, phần chia đơn hàng, web nhập rập DXF.
Làm mới trong giờ thi: đọc đề chung kết, đề xuất giới hạn, nối ba chế độ hướng và góc riêng của đề vào bộ giác có sẵn,
cho chi tiết chạm nhau, tự bớt số bộ khi sơ đồ không vừa bàn cắt, giác một sơ đồ theo tỷ lệ, bảng chỉ tiêu, xuất file kết quả và giao diện tương ứng.

Nguồn, commit và lệnh xem từng dòng khác nhau: [MA_CO_SAN.md](MA_CO_SAN.md). Công cụ AI: [AI_USAGE.md](AI_USAGE.md).

## Kiểm thử

Chạy từ thư mục gốc của repo, sau khi đã `uv sync` ở phần Chạy thử:

```bash
sh solver_cpp/build.sh
cd giac_so_do
.venv/bin/python -m unittest discover -s tests      # khoảng 6 phút
```
