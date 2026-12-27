# Giác sơ đồ và lập kế hoạch cắt theo đơn hàng

Bài dự thi Vòng Chung kết IT Hackathon 2026. Web app đọc file đề JSON (khổ vải, đơn hàng, rập từng cỡ), tự phối cỡ thành các sơ đồ,
tính số lớp và số bàn trải, rồi xếp chi tiết lên vải sao cho tốn ít vải nhất. Phần tính toán chạy ngay trên máy, không cần mạng.

## Link demo

| | |
|---|---|
| **Web chạy thử** | **<https://rating-wilderness-exhibit-likely.trycloudflare.com>** |
| **Video demo** (1 phút 44 giây) | <https://drive.google.com/file/d/14nFhieD3RSZFWb6t-C1YqHawJAOKzeLn/view> |
| **Slide** (12 trang) | [tai_lieu/slide.pdf](tai_lieu/slide.pdf) |

Web không cần mật khẩu. Chọn "Người làm rập, làm sơ đồ" để xếp sơ đồ từ file đề và hỏi trợ lý AI. Máy chủ này thuê tạm cho ngày thi, nên đừng nhập số điện thoại
hay thông tin khách thật. Link không mở được thì chạy trên máy theo mục [Cài đặt và chạy](#cài-đặt-và-chạy).

![Kết quả đơn 44720: 8 chỉ tiêu, bốn phương án và hình sơ đồ](tai_lieu/web_so_do.png)

**Mục lục:** [Link demo](#link-demo) · [Thành viên](#thành-viên) · [Cài đặt và chạy](#cài-đặt-và-chạy) · [Dùng web](#dùng-web) · [Đối chiếu với đề](#đối-chiếu-với-đề) · [Kết quả đo](#kết-quả-đo) ·
[Cách làm](#cách-làm) · [Báo giá và kiểm định](#báo-giá-và-kiểm-định) · [Trợ lý AI](#trợ-lý-ai-và-trang-cho-khách-cho-xưởng) · [Quyền của người dùng](#phần-tự-động-và-quyền-quyết-định-của-người-dùng) ·
[Cấu trúc](#cấu-trúc) · [Kiểm thử](#kiểm-thử) · [Nguồn mã](#phần-kế-thừa-và-phần-mới)

## Thành viên

Nhóm **KenKyuusha**.

| TT | Họ và tên | MSSV | Trường | Vai trò |
|---|---|---|---|---|
| 1 | Hoàng Gia Huy | 2512033622 | Trường Đại học Khoa học Tự nhiên, ĐHQG-HCM | Nhóm trưởng |
| 2 | Phan Đình Minh Huấn | 25520616 | Trường Đại học Công nghệ Thông tin, ĐHQG-HCM | Thành viên |
| 3 | Võ Tuấn Kiệt | 2528002255 | Trường Đại học Khoa học Tự nhiên, ĐHQG-HCM | Thành viên |
| 4 | Phạm Quốc Thịnh | 26521938 | Trường Đại học Công nghệ Thông tin, ĐHQG-HCM | Thành viên |

## Cài đặt và chạy

Cần Linux hoặc macOS (trên Windows dùng WSL), `git`, `g++` hoặc `clang++`, và [`uv`](https://docs.astral.sh/uv/) (tự tải Python 3.13).
Lần đầu cần mạng để tải thư viện, sau đó chạy không cần mạng.

```bash
git clone https://github.com/Mihucoding/it-hackathon-2026-chung-ket.git
cd it-hackathon-2026-chung-ket/giac_so_do
uv sync                      # cài thư viện
git clone https://github.com/miqua2308/dataset-FinalHackathon.git du_lieu_de   # nên có: 11 file đề của Ban Tổ chức
sh scripts/chay_demo.sh      # biên dịch lõi C++ nếu chưa có hoặc cũ hơn mã nguồn, rồi mở web
```

Mở http://127.0.0.1:8765. Đổi cổng: `PORT=9000 sh scripts/chay_demo.sh`. Dừng: `Ctrl+C`.

Có thư mục `du_lieu_de/` thì web mở sẵn file đầu tiên, điền sẵn các giới hạn và hiện danh sách để đổi đề. Thư mục này không đưa lên repo.

**Nên làm thêm trên CPU x86 có AVX2** (cần `g++`, khoảng 2 phút, chạy từ thư mục gốc của repo):

```bash
sh chung_ket/build.sh
```

Lệnh này tạo bản lõi nhanh hơn và lõi thứ hai `nester`; web tự dùng cả hai khi thấy có. Kéo mã mới về thì phải chạy lại lệnh này, vì
`chay_demo.sh` chỉ tự biên dịch lại bản lõi thường. Máy không có AVX2 (ví dụ Mac chip M) bỏ qua bước này, web vẫn chạy đủ chức năng.

### Lỗi hay gặp

| Hiện tượng | Cách xử lý |
|---|---|
| `chưa có môi trường Python` | Chạy `uv sync` trong `giac_so_do/` |
| `lõi giác cũ hơn mã nguồn` | Chạy lại `sh chung_ket/build.sh` từ thư mục gốc |
| Cổng 8765 đang bận | `PORT=9000 sh scripts/chay_demo.sh` |
| Danh sách **Đề có sẵn** trống | Chưa tải đề vào `giac_so_do/du_lieu_de/`; vẫn mở được file `.json` bất kỳ từ máy |

## Dùng web

1. Chọn đề trong **Đề có sẵn** hoặc mở file `.json`. Bấm **Xem hình chi tiết** nếu muốn xem rập trước.
2. Chọn **Chiều hướng**: Tất cả 1 chiều, Mỗi bộ 1 chiều (mặc định) hoặc Tự do (xoay 180°). Ở Tự do, đặt được góc riêng cho từng chi tiết.
3. Sửa số lớp tối đa, số bộ tối đa, chiều dài bàn cắt nếu cần; ô để trống thì phần mềm tự đề xuất.
4. Bấm **Chạy chia đơn & giác**. Mét vải giảm dần trên màn hình; **Đủ rồi, lấy bản này** dừng sớm và giữ bản tốt nhất đang có.
5. So **Các phương án**, bấm vào một bản để xem hình từng sơ đồ và 8 chỉ tiêu.
6. Kéo, xoay, khóa mảnh hoặc **Giác phần còn lại** nếu muốn chỉnh tay.
7. **File kết quả nộp** xuất file JSON theo mẫu của đề, **Xuất báo cáo SX** xuất báo cáo Cutting Plan.

**Thời gian tính** = giây tính mỗi sơ đồ × số lượt tính. Mặc định 6 × 18 = 108 giây, trong đó bộ lập kế hoạch được 55% (khoảng 1 phút), phần còn lại
dành cho các phương án khác. Tăng **Giây tính mỗi sơ đồ** lên 30 thì bộ lập kế hoạch được khoảng 5 phút, cả lượt khoảng 9 phút và thường tốn ít vải hơn.

Chế độ **Một sơ đồ theo tỷ lệ** giác riêng một sơ đồ theo số bộ từng cỡ do người dùng nhập hoặc do phần mềm gợi ý.

Tab **Rập DXF của xưởng** là phần mở rộng ngoài đề: đọc rập DXF, thêm quy tắc của xưởng (canh sọc, tránh vùng lỗi vải, nhiều cuộn khác khổ, nhiều mã vải).
Từng sơ đồ tải được dạng DXF, SVG, PLT hoặc ISO `.cut`.

### Chạy từ dòng lệnh

Bộ lập kế hoạch chạy được không cần web. Cách cài và mọi tùy chọn ở [chung_ket/README.md](chung_ket/README.md):

```bash
cd chung_ket
python tools/solve.py data/228.json --time 60 --mode free --out ket_qua   # ghi ket_qua/228.json và báo cáo ket_qua/228.html
```

## Đối chiếu với đề

| Yêu cầu của đề | Ở đâu trên web |
|---|---|
| Phối cỡ, tính số sơ đồ, số lớp, số bàn trải | **Kế hoạch cả đơn**, bảng **Kế hoạch cắt** |
| Giác tự động, cắt đúng số lượng từng cỡ | Mọi phương án đều được kiểm trước khi hiện và trước khi xuất |
| Tối thiểu 3 phương án, chọn bản hiệu suất cao nhất | **Các phương án**: tối đa 4 bản, bản hiệu suất cao nhất được chọn sẵn |
| Hình từng sơ đồ và 8 chỉ tiêu | **Sơ đồ cắt** và bảng **8 chỉ tiêu** |
| Xuất file kết quả JSON và báo cáo Cutting Plan | **File kết quả nộp**, **Xuất báo cáo SX** |
| Tự nhập số lớp, số bộ, chiều dài bàn cắt | **Giới hạn của xưởng** |
| Ba chế độ chiều hướng, góc riêng từng chi tiết | **Chiều hướng** |
| Giác một sơ đồ khi đã biết số bộ, hoặc để phần mềm gợi ý tỷ lệ | **Một sơ đồ theo tỷ lệ**, **Phần mềm gợi ý** |
| Chỉnh tay, khóa chi tiết, giác lại phần còn lại | Thanh công cụ trên hình sơ đồ |

## Kết quả đo

Hiệu suất gộp trên 11 đơn của Ban Tổ chức, tính bằng tổng diện tích chi tiết chia tổng diện tích vải của cả 11 đơn. Khe 0 mm, khổ 1500 mm.
Mọi kế hoạch trong bảng đều qua bộ kiểm.

| Cấu hình | Tự do | Mỗi bộ 1 chiều | Tất cả 1 chiều |
|---|---|---|---|
| 4 luồng, 1 phút mỗi đơn | 88,30% | 87,72% | 85,63% |
| 4 luồng, 5 phút mỗi đơn | 89,18% | 88,63% | 86,48% |
| 4 luồng, 10 phút mỗi đơn | 89,53% | 88,90% | 86,77% |
| 32 luồng, 10 phút mỗi đơn | 90,00% | 89,50% | 87,48% |

- Đo bằng **công cụ dòng lệnh** với lõi ở commit `fc3baf8` của kho phát triển, mỗi cấu hình một lượt chạy. Bản trên repo này dùng cùng mã C++, phần Python
  có sửa thêm để nối vào web. Bảng này không phải số đo trên web.
- Số chi tiết từng đơn: [4 luồng](https://github.com/jawy2k7/iu_hackathon/tree/tuki/ket-qua-10-phut-4-luong/chung_ket/bench/ket_qua_10_phut_4_luong),
  [32 luồng](https://github.com/jawy2k7/iu_hackathon/tree/tuki/ket-qua-10-phut-32-luong/chung_ket/bench/ket_qua_10_phut_32_luong).
- Hình đầu trang là một lượt chạy trên web với thời gian mặc định, máy 4 luồng: đơn 44720, Mỗi bộ 1 chiều, 89,99%, xong sau 103 giây.
- Kết quả thay đổi theo số luồng, tốc độ CPU và thời gian tính. Hai lượt chạy cùng cấu hình có thể lệch nhau vài phần mười điểm.

## Cách làm

1. **Đọc đề** (`giac_so_do/giac/doc_de.py`): kiểm file, báo cỡ thiếu chi tiết, số lượng lệch giữa các cỡ và đường biên tự cắt; đề xuất số lớp, số bộ
   và chiều dài bàn cắt cho ô để trống. Giới hạn đã nhập thì mọi sơ đồ phải theo, và được kiểm lại trước khi xuất file. Tên cỡ là chữ (XXS…5XL)
   hay số (26, 28, 7.5) đều được, viết trong file bằng chuỗi hay bằng số cũng được. Cỡ xếp từ nhỏ tới lớn theo giá trị; có tên lạ thì giữ thứ tự
   trong file. File kết quả ghi lại tên cỡ đúng kiểu của file đề.
2. **Lập kế hoạch và giác cả đơn** (`chung_ket/app/`, `ke_hoach/`, nối vào web qua `giac_so_do/giac/loi_chung_ket.py`):
   - Giác nhanh mọi sơ đồ ít bộ, học xem đơn này hợp dựng theo hàng hay theo khối.
   - Thử các sơ đồ dài mà mô hình đoán là khít, rồi dồn giờ cho sơ đồ của kế hoạch tốt nhất.
   - Chọn số lớp của từng sơ đồ bằng CP-SAT và GLOP của OR-Tools để cắt đúng số lượng từng cỡ.
   - Chạy trong tiến trình riêng và gửi từng sơ đồ về web, nên trang vẽ được mét vải giảm dần và dừng lúc nào cũng có bản tốt nhất.
   - Khi giờ tính quá ngắn hoặc tiến trình riêng gặp lỗi thì `giac_so_do/giac/danh_doi.py` làm từ đầu tới cuối.
3. **Ghép phương án** (`giac_so_do/giac/danh_doi.py`): dùng phần giờ còn lại giác thêm cho bản ít bàn và bản rẻ nhất, rồi ghép ra tối đa 4 phương án,
   mỗi bản có một lý do riêng để chọn: ít vải nhất, ít bàn nhất, rẻ nhất theo giá vải và chi phí bàn đang đặt; còn chỗ thì thêm bản cân bằng, bàn cắt ngắn,
   xấp vải mỏng hoặc bản dự phòng. Giới hạn quá chặt, ví dụ mỗi sơ đồ một bộ, thì vẫn đủ 3 bản bằng cách chia xấp vải mỏng hơn.
   Một bản đứng đầu nhiều mặt thì mang nhiều nhãn. Mọi bản đều cắt đúng đơn và qua bộ kiểm.
4. **Giác từng sơ đồ** (`solver_cpp/`, C++): tính va chạm bằng hình học vector (NFP), không dùng ảnh.
   - Dựng bố cục ban đầu theo hàng hoặc theo khối, rồi thu ngắn sơ đồ và gỡ các chỗ chồng nhau.
   - Ép tiếp bằng luyện kim: đổi chỗ hoặc dời mảnh, dồn vừa đủ để hết chồng, thỉnh thoảng nhận bản dài hơn một chút để thoát chỗ kẹt.
   - Ở hướng Tự do, từng chi tiết được xoay riêng 0° hoặc 180° ngay từ lúc dựng; khi kẹt thì xếp lại quanh hốc trống lớn.
   - Lõi `nester` (`chung_ket/engine/`) thay phiên với lõi này trên máy có AVX2. Lõi `nest_giac` (`solver_cpp_giac/`) lo khóa mảnh, nén chặt, các góc khác 0° và 180°,
     và giác thay khi `nest` không xếp vừa.
5. **Kiểm lại**: `giac_so_do/giac/kiem_tra.py` kiểm số lượng, giới hạn và góc xoay. `src/verifier.py` kiểm số mảnh, hình dạng và chồng lấn
   bằng hình học vector, viết riêng, không dùng mã của lõi C++.
6. **Hiển thị và xuất** (`giac_so_do/web/`): vẽ sơ đồ, cho kéo và xoay tay (xoay mà chạm mảnh khác thì tự tìm chỗ vừa gần nhất, `giac_so_do/giac/tim_cho.py`),
   khóa mảnh, giác lại phần còn lại, xuất báo cáo và file kết quả JSON của đề (`markers`, `placements`). Trang kiểm lại toàn bộ trước khi xuất, còn lỗi thì không xuất.

## Báo giá và kiểm định

- **Chi phí & báo giá** (`giac_so_do/giac/bao_gia.py`): giá vốn cắt một sản phẩm tính từ các sơ đồ đã giác. Kéo giá vải hay chi phí bàn thì giá đổi ngay.
  Phần mềm thử thêm hoặc bớt vài cái cho tròn lớp và chỉ gợi ý khi rẻ hơn thật; không có cách nào thì nói thẳng là đơn đã khít.
  Nhập giá khách muốn trả, trang chỉ ra phải chỉnh đơn, mua vải giá nào hoặc đặt bao nhiêu cái thì đạt. Mọi mức giá là "rẻ nhất trong các
  sơ đồ đã giác", giác lâu hơn thì có thể còn rẻ hơn.
- **Đánh đổi**: ba thanh kéo số bàn, số lớp và chiều dài bàn cho thấy ngay phải trả thêm bao nhiêu mét vải; mở được thành phương án để xem hình.
- Đơn đã chỉnh khác `order` của đề thì trang khóa nút xuất file nộp, về đơn gốc thì mở lại.
- **Kiểm định file** (`giac_so_do/giac/kiem_dinh.py`): chấm file kết quả của bất kỳ phần mềm nào theo tám điều kiện của đề, tô đúng chỗ sai và phóng to
  phần chồng lấn. Viết riêng, không dùng mã của bộ giác hay của hai bộ kiểm ở bước 5 của mục Cách làm. Các nút **Thử phá** làm hỏng file trên bản sao để thấy
  bộ kiểm bắt được lỗi.

![Kiểm định file kết quả theo các điều kiện của đề](tai_lieu/web_kiem_dinh.png)

## Trợ lý AI và trang cho khách, cho xưởng

Gói `giac_so_do/tro_ly/` chạy cùng web, không sửa tệp nào của web. Dùng lệnh này thay cho `chay_demo.sh`, sau khi đã dựng lõi:

```bash
cd giac_so_do && uv run python -m tro_ly.may_chu --port 8765
```

- Khung chat giải thích kết quả đang mở. Mỗi con số trong câu trả lời được máy dò lại với số liệu gốc; không khớp thì phải viết lại.
- Trang đặt may cho khách lẻ: AI điền hộ từ lời kể của khách, khách bấm Đồng ý thì mới có hiệu lực.
- Mô hình là Muse Glimmer 1.5 30B (Apache 2.0), chạy trên máy của đội, cần card NVIDIA từ 16 GB. Không có thì phần AI tự tắt, web vẫn chạy đủ.

Yêu cầu máy, cách cài mô hình và biến môi trường: [giac_so_do/tro_ly/README.md](giac_so_do/tro_ly/README.md).

## Phần tự động và quyền quyết định của người dùng

- Sản phẩm không gọi dịch vụ AI bên ngoài nào. Trợ lý AI chỉ giải thích và điền hộ biểu mẫu, không tham gia xếp mảnh. Kế hoạch và sơ đồ do thuật toán tối ưu tính; phần mềm không chứng minh đó là cách tốt nhất.
- Để chọn sơ đồ đáng giác thử, phần mềm đoán chiều dài bằng mô hình cây LightGBM (`ke_hoach/doan_dai.json`, đội tự huấn luyện trước cuộc thi) và
  hồi quy Ridge học từ các sơ đồ vừa giác trong chính lượt chạy. Hai mô hình chỉ chọn thứ để thử, không quyết định kết quả. Chiều dài và hiệu suất trong kết quả là số đo từ sơ đồ đã giác, không phải số ước lượng.
- Ô giới hạn để trống được điền bằng giá trị phần mềm đề xuất. Người dùng nhập đè được cả ba ô.
- Số bộ cần cắt của từng cỡ lấy từ file và sửa được ngay trong bảng. Khi đã sửa, trang ghi rõ chỗ khác và tên file kết quả có thêm
  "đã sửa số bộ", vì kết quả không còn khớp `order` của đề gốc.
- Khe giữa các chi tiết mặc định là 0 mm, tức được chạm nhau như đề. Người dùng đặt được từ 0 đến 20 mm; sơ đồ, sửa tay và file kết quả
  đều được kiểm theo khe này. Không tính khoảng cách tới mép vải.
- Người dùng đổi sang phương án khác bằng một lần bấm. Mỗi phương án giữ riêng phần chỉnh tay và lịch sử; báo cáo và file kết quả theo phương án
  đang xem.
- Người dùng chọn chiều hướng và thời gian tính, kéo hoặc xoay từng mảnh, khóa mảnh rồi giác lại phần còn lại.
- Mỗi lần dời mảnh, máy chủ kiểm lại cả sơ đồ. Hợp lệ thì lưu thành một bản trong lịch sử (tối đa 50 bản mỗi sơ đồ), không hợp lệ thì
  mảnh tự về bản hợp lệ gần nhất. Có nút **Hoàn tác** (Ctrl+Z), **Làm lại** (Ctrl+Shift+Z) và **Đặt lại gốc** để về bố cục phần mềm đã giác.
- Hai lõi C++ còn kèm một mô hình LightGBM khác từ Vòng loại để gợi ý góc đặt mảnh. Khi chạy file đề trên web, cả ba chế độ hướng
  đều không dùng mô hình này.

## Cấu trúc

```
giac_so_do/
  giac/              đọc đề, ghép phương án, báo giá, gọi lõi giác, kiểm, xuất file
  web/               web demo: app.py, chung_ket.py (máy chủ, API), static/ (giao diện)
  tro_ly/            trợ lý AI, trang đặt may cho khách, trang xưởng, trang kết quả thử
  scripts/           chay_demo.sh, kiem_giay_phep.py
  tests/             test của giac/ và web/
chung_ket/           bộ lập kế hoạch cả đơn mà web dùng, cũng chạy được từ dòng lệnh
  app/, tools/       lập kế hoạch, bộ kiểm riêng, báo cáo; tools/solve.py chạy một file đề
  engine/            lõi `nester` (chỉ CPU x86 có AVX2)
ke_hoach/            phần sơ đồ dài và mô hình đoán chiều dài mà chung_ket/ dùng
solver_cpp/          lõi giác chính (C++), build.sh biên dịch lõi chính và lõi góc riêng vào solver_cpp/bin/
solver_cpp_giac/     lõi `nest_giac`: góc riêng, khóa mảnh, nén chặt
src/verifier.py      bộ kiểm hình học độc lập
tests/stress/        đề khó để thử lõi giác
tai_lieu/            hình dùng trong README
```

## Kiểm thử

Test của web, chạy từ thư mục gốc sau khi đã `uv sync`:

```bash
sh solver_cpp/build.sh
cd giac_so_do
.venv/bin/python -m unittest discover -s tests      # 519 ca, khoảng 10 phút
```

Test của bộ lập kế hoạch, cần môi trường và thư mục `data/` như trong [chung_ket/README.md](chung_ket/README.md):

```bash
cd chung_ket
python -m pytest -q -n 4 tests                      # 116 ca, khoảng 1,5 phút
```

- Vài ca đặt mốc thời gian (ví dụ dưới 2 giây), nên chạy khi máy không bận việc khác.
- Ca kiểm giao diện cần JavaScriptCore của macOS, máy khác tự bỏ qua.
- `test_dung_giua_chung` có thể báo hỏng trong một số máy ảo hoặc container: tiến trình đã dừng nhưng hệ thống dọn chậm khoảng một giây.

## Phần kế thừa và phần mới

Sản phẩm phát triển tiếp từ mã đội đã công khai ngày 25/12/2026: hai lõi giác C++, phần chia đơn hàng, web nhập rập DXF.
Làm mới trong giờ thi: đọc đề chung kết, đề xuất giới hạn, nối ba chế độ hướng và góc riêng của đề vào bộ giác có sẵn,
cho chi tiết chạm nhau hoặc cách nhau một khe do người dùng đặt, tự bớt số bộ khi sơ đồ không vừa bàn cắt, tự thêm sơ đồ một bộ khi chưa ghép đủ đơn,
bộ lập kế hoạch cả đơn, bước ép sơ đồ bằng luyện kim, tối ưu xem được trực tiếp, các phương án có đặc trưng riêng, báo giá và đánh đổi, kiểm định file kết quả, tự tìm chỗ khi xoay mảnh, xem hình chi tiết đầu vào,
giác một sơ đồ theo tỷ lệ, bảng chỉ tiêu, xuất file kết quả, lịch sử sửa tay, trợ lý AI cùng trang đặt may và giao diện tương ứng.

Nguồn, commit và lệnh xem từng dòng khác nhau: [MA_CO_SAN.md](MA_CO_SAN.md). Công cụ AI: [AI_USAGE.md](AI_USAGE.md).
