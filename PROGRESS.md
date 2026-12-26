# Tiến độ nhóm: Chung kết IT Hackathon 2026

**Mốc quan trọng**
- 26/12, 09:00 → 27/12, 11:00: thi 24 giờ, commit ít nhất mỗi 2 giờ
- 27/12, trước 11:15: nộp repo + README, slide ≤ 12 trang, video ≤ 3 phút
- 27/12, 13:00: thuyết trình
- Đề bắt nộp đường dẫn web app chạy được, ghi họ tên và MSSV từng thành viên

Trạng thái: ⬜ chưa làm · 🟡 đang làm · ✅ xong · 🔴 bị chặn

**Mục lục:** [Đọc nhanh](#đọc-nhanh) · [Dùng ngay](#dùng-ngay-sản-phẩm-eda) · [Trong dữ liệu có gì](#trong-dữ-liệu-có-gì) · [Biểu đồ phân tích](#biểu-đồ-phân-tích) · [Số đo ban đầu](#số-đo-ban-đầu) · [Cần nhớ khi viết code](#cần-nhớ-khi-viết-code) · [Hỏi BTC](#câu-hỏi-cho-btc) · [Bảng công việc](#bảng-công-việc) · [Quyết định](#quyết-định-của-team) · [Nhật ký](#nhật-ký-hằng-ngày)

## Đọc nhanh

Dữ liệu là 11 đơn hàng, tổng 9.120 sản phẩm, 178.875 mảnh phải cắt. Những điều ảnh hưởng tới cách làm:

| Dữ liệu cho thấy | Nên làm | Hình |
|---|---|---|
| Mười đơn đều cần khoảng 900 m² chi tiết, dù số sản phẩm từ 530 đến 1.330 | BGK cộng dồn vải nên mười đơn nặng như nhau: đo trên cả 10 mã, đừng bỏ mã khó | 2 |
| Mỗi bộ chỉ có 4–10 mảnh lớn (riêng `dev3-105` có 1), chiếm 70–87% diện tích; mảnh nhỏ dưới 8% | Xếp khít mảnh lớn trước, mảnh nhỏ nhét vào hốc | 1, 3 |
| Thân quần chiếm 16–32% khổ vải, mỗi cột chồng được 3–6 mảnh; thân sau của áo chiếm 42–44%, chỉ được 2 | Chọn tổ hợp mảnh có tổng bề ngang sát khổ vải | 4 |
| Cỡ to ra theo bề ngang (XL hơn M 5–24%), chiều dài chỉ hơn 2–9% | Trộn cỡ trong cùng một cột: dài gần bằng nhau nên cột phẳng, ngang khác nhau nên dễ lấp vừa khổ | 5, 9 |
| Trái và phải là cặp đối gương (30–91% diện tích). Đề cấm lật nên mỗi bên là một hình riêng | Ba chế độ xoay là ba bài khác nhau, đo riêng từng chế độ | 6 |
| Khóa một chiều mất trung bình 2 điểm hiệu suất, riêng hai mã ống thon `228` và `9968` mất 5–7 điểm | Báo cho người dùng biết cái giá của từng chế độ trên web | 13 |
| Chế độ "Tự do" của lõi cũ lại kém "Mỗi bộ 1 chiều" 0,6 điểm, dù luật rộng hơn | Nghiệm của chế độ hẹp luôn hợp lệ ở chế độ rộng: khi chọn Tự do thì chạy cả ba rồi lấy bản tốt nhất | 13 |
| Từ 4 bộ trở lên, sơ đồ gần như không khít thêm (lõi cũ, 3 giây mỗi bộ) | Chưa cần sơ đồ thật dài; dồn giờ tính cho sơ đồ trải nhiều lớp nhất | 13 |
| Khe 1 mm của lõi cũ tốn 0,65–1,12% diện tích | Đề cho chạm nhau: đặt khe về 0, được tối đa 0,6–1 điểm | 7 |
| Bàn 10 m chứa từ 7 bộ (`44720`) đến 19 bộ (`232161`), riêng `dev3-105` được 24 | Giá trị phần mềm tự đề xuất phải tính theo từng mã | 8 |
| Khác vòng loại: mỗi bộ to gấp đôi, 18 loại chi tiết thay vì 12, có cả áo và túi | Tham số và mô hình chỉnh trên vòng loại phải đo lại rồi mới tin | 10 |
| Rập càng lấp kín khung chữ nhật thì xếp càng khít (r = 0,80 trên 10 mã) | `228`, `V3207-BLUE`, `9968` xếp kém nhất: thử cải tiến trên ba mã này trước | 11, 12 |
| Hai sơ đồ khác nhau là đủ cắt đúng mọi đơn, nếu mỗi sơ đồ được từ 10 bộ | Cắt đúng số lượng không khó. Khó là làm khít sơ đồ chính: riêng nó ăn 41–83% số vải | bảng mốc |

## Dùng ngay sản phẩm EDA

| Tệp | Có gì | Dùng khi |
|---|---|---|
| [`eda/bang_ma.csv`](eda/bang_ma.csv) | Mỗi mã một dòng: khổ, đơn, m² mỗi bộ theo cỡ, mét vải tối thiểu | Tính giá trị đề xuất, đối chiếu số liệu trên web |
| [`eda/bang_manh.csv`](eda/bang_manh.csv) | 704 dòng, mỗi chi tiết của mỗi cỡ một dòng: dài, ngang, diện tích, hạng, số đỉnh, mảnh đối gương | Xếp thứ tự mảnh, ghép cặp, làm đặc trưng cho mô hình |
| [`eda/moc.csv`](eda/moc.csv) | Kết quả bản cũ trên 10 mã | So lõi mới với mốc |
| [`eda/do_thu.csv`](eda/do_thu.csv) | 160 lượt đo theo chế độ xoay và số bộ | So từng chế độ |
| [`eda/vong_loai.csv`](eda/vong_loai.csv) | 6 đặc trưng của 1.000 đề vòng loại | So phân bố dữ liệu |
| [`eda/fig/`](eda/fig) | 25 hình PNG | Slide, báo cáo |
| [`eda/eda_chung_ket.py`](eda/eda_chung_ket.py) | Vẽ lại mọi hình và bảng, kiểm lỗi dữ liệu | Khi có file mới |

Đọc bảng trong code:

```python
import csv
manh = list(csv.DictReader(open("eda/bang_manh.csv", encoding="utf-8")))
lon = [m for m in manh if m["ma"] == "228" and m["co"] == "M" and m["hang"] == "lớn"]
```

Chạy lại toàn bộ (chỉ cần Python và matplotlib):

```bash
git clone https://github.com/miqua2308/dataset-FinalHackathon.git ../de_ck
```

```bash
uv run --with matplotlib python eda/eda_chung_ket.py ../de_ck
```

Có file đề khác thì bỏ vào một thư mục riêng, ví dụ `../de_moi`, và ghi kết quả ra chỗ khác để không đè số của 11 mã:

```bash
uv run --with matplotlib python eda/eda_chung_ket.py ../de_moi --out ../eda_de_moi
```

Dữ liệu gốc của BTC: [miqua2308/dataset-FinalHackathon](https://github.com/miqua2308/dataset-FinalHackathon), bản `988dae4`, 11 file (đề ghi 10).

## Trong dữ liệu có gì

### Một file đề

Mỗi file là một đơn hàng, chỉ gồm ba phần: khổ vải `W`, số lượng từng cỡ `order`, và hình từng chi tiết `pieces`.

![Mổ xẻ file 228.json: khổ vải, đơn hàng và một chi tiết với các đỉnh](eda/fig/ds_00_file_de.png)

### Cả 11 mã

**Hình 1. Một bộ cỡ M của từng mã, cùng tỷ lệ.** Loại hàng là đoán từ tên chi tiết, file không ghi.

![Bộ rập một cỡ của 11 mã](eda/fig/ck_01_rap.png)

| Mã | Khổ | Đơn S/M/L/XL | Tổng | Mảnh/bộ (loại) | m²/bộ S→XL | Mảnh lớn: số, % diện tích | Lấp khung | Cặp gương | Trần khe | Mét vải ở 100% |
|---|---|---|---|---|---|---|---|---|---|---|
| 228 | 1500 | 245/245/190/130 | 810 | 22 (16) | 1,00→1,06→1,17→1,31 | 4, 82% | 69% | 91% | 0,84 | 599,6 |
| 232161 | 1500 | 485/385/265/195 | 1.330 | 18 (12) | 0,61→0,66→0,72→0,80 | 7, 83% | 78% | 72% | 1,01 | 599,0 |
| 282626 | 1500 | 190/190/150/105 | 635 | 22 (17) | 1,31→1,39→1,48→1,60 | 4, 82% | 82% | 85% | 0,70 | 601,3 |
| 44720 | 1500 | 160/160/125/85 | 530 | 19 (18) | 1,57→1,67→1,77→1,93 | 4, 86% | 83% | 89% | 0,65 | 602,7 |
| 54304 | 1500 | 340/300/215/150 | 1.005 | 21 (18) | 0,84→0,88→0,93→0,99 | 7, 70% | 83% | 38% | 1,12 | 597,8 |
| 9968 | 1390 | 190/240/240/190 | 860 | 20 (19) | 0,94→1,01→1,09→1,19 | 4, 82% | 65% | 88% | 0,88 | 653,5 |
| IN51 | 1500 | 170/170/135/95 | 570 | 23 (23) | 1,42→1,54→1,69→1,83 | 5, 77% | 78% | 72% | 0,74 | 604,2 |
| PPJ-QJM-002 | 1500 | 240/290/240/195 | 965 | 14 (13) | 0,87→0,91→0,95→1,00 | 4, 79% | 77% | 50% | 0,88 | 598,5 |
| V3207-BLUE | 1500 | 200/280/320/280 | 1.080 | 18 (18) | 0,75→0,81→0,85→0,90 | 10, 87% | 74% | 30% | 1,10 | 600,5 |
| Z80252 | 1500 | 370/370/290/200 | 1.230 | 23 (21) | 0,65→0,73→0,79→0,83 | 4, 74% | 83% | 49% | 1,03 | 601,8 |
| dev3-105 | 1500 | 105 (chỉ M) | 105 | 4 (4) | 0,54 | 1, 76% | 97% | 0% | 0,75 | 37,5 |

- Số mảnh, mảnh lớn, lấp khung và cặp gương tính trên một bộ cỡ M.
- Mảnh lớn: từ 25% diện tích mảnh to nhất. Mảnh nhỏ: dưới 5%.
- Lấp khung: diện tích mảnh chia cho khung chữ nhật bao quanh, cạnh dọc theo vải.
- Trần khe: % diện tích mất thêm nếu giữ khe 1 mm (0,5 mm × chu vi ÷ diện tích).
- Năm mã `228`, `282626`, `44720`, `IN51`, `Z80252` có cùng cơ cấu cỡ, khoảng 30/30/23,5/16%.

### Từng mã, đủ mọi chi tiết

Mỗi hình là toàn bộ mảnh của một sản phẩm cỡ M. "Mốc" là kết quả chạy bản cũ, xem [Số đo ban đầu](#số-đo-ban-đầu).

#### 228: quần dài ống thon

- Thân sau 980 × 392 mm, thân trước 947 × 293 mm. Ống thon nên thân chỉ lấp 64–68% khung chữ nhật.
- Cạp `WB` 43 × 909 mm nằm ngang khổ, không được xoay 90°.
- Bị thiệt nhiều nhất khi khóa một chiều: từ 84,5% xuống 77,9%.

![Đủ chi tiết của một bộ 228](eda/fig/ds_228.png)

#### 232161: quần hoặc váy ngắn

- Đơn đông nhất (1.330 sản phẩm), nhưng mỗi bộ chỉ 0,66 m², nhỏ nhất trong 10 mã quần áo.
- Cạp `WB` 90 × 841 mm nằm ngang, chiếm 56% khổ.
- Cỡ XL dài hơn cỡ M 9%, nhiều nhất trong các mã.

![Đủ chi tiết của một bộ 232161](eda/fig/ds_232161.png)

#### 282626: quần dài ống suông

- Thân lấp 79–84% khung nên dễ xếp khít: mốc đạt 89,24%.
- 14 trong 22 mảnh là mảnh nhỏ, cộng lại chỉ 7% diện tích.

![Đủ chi tiết của một bộ 282626](eda/fig/ds_282626.png)

#### 44720: quần dài ống rộng

- Bộ to nhất đề: 1,67 m². Bàn 10 m chỉ được 7 bộ.
- Ba dải cạp cong `WBIN`, `WBR`, `WBL` nằm ngang khổ.
- Phối cỡ lợi nhất trong lần chạy mốc: bớt 6,9% vải so với cắt riêng từng cỡ.

![Đủ chi tiết của một bộ 44720](eda/fig/ds_44720.png)

#### 54304: áo

- Ba mảnh nằm ngang quyết định cách chia khổ: `BKYK1` chiếm 50% khổ, `BK` 42%, `HEMBK` 41%.
- Bốn dải xiên `BAGDAP`, `BAGNEP` chỉ lấp 28–34% khung, nên lồng vào nhau.

![Đủ chi tiết của một bộ 54304](eda/fig/ds_54304.png)

#### 9968: quần dài ống thon

- Khổ 1.390 mm, mã duy nhất khác 1.500 mm.
- Thân lấp 58–66% khung, thấp nhất đề. Khóa một chiều mất 5 điểm: từ 82,8% xuống 77,7%.

![Đủ chi tiết của một bộ 9968](eda/fig/ds_9968.png)

#### IN51: áo

- Nhiều loại chi tiết nhất (23), có mảnh nhiều đỉnh nhất (119 đỉnh).
- Hai thân sau `BK` đặt cạnh nhau đã chiếm 88% khổ; tay `SLV` mỗi cái 34%.

![Đủ chi tiết của một bộ IN51](eda/fig/ds_IN51.png)

#### PPJ-QJM-002: quần dài

- Ít mảnh nhất trong 10 mã quần áo: 14 mảnh.
- File chỉ có một thân sau `BK1`, trong khi thân trước có hai (`FT`, `FP`). Cứ cắt đúng theo file, đừng tự thêm mảnh.
- Cạp `WB` 896 × 86 mm và dây `PASS` 1.110 × 51 mm nằm dọc vải.

![Đủ chi tiết của một bộ PPJ-QJM-002](eda/fig/ds_PPJ-QJM-002.png)

#### V3207-BLUE: quần hoặc váy ngắn

- Dải `LN` 38 × 1.144 mm chiếm 76% khổ, mảnh dài khổ nhất đề.
- Thân trước `FRL`, `FRR` hình chữ L (lấp 49% khung), thân sau `BKR` khoét sâu (56%): phải nhét mảnh nhỏ vào chỗ khoét.
- Mốc thấp nhất trong 10 mã: 82,81%.

![Đủ chi tiết của một bộ V3207-BLUE](eda/fig/ds_V3207-BLUE.png)

#### Z80252: quần hoặc váy ngắn

- Nhiều mảnh phải cắt nhất đề: 28.290 mảnh.
- Thân lấp 81–90% khung nên dễ xếp khít.
- Hai thân sau không bằng nhau (`TST` ngang 380 mm, `TSP` ngang 346 mm), nên không phải cặp đối gương.

![Đủ chi tiết của một bộ Z80252](eda/fig/ds_Z80252.png)

#### dev3-105: túi

- Chỉ có cỡ M, 105 cái, mỗi bộ 4 mảnh. Phần mềm phải chạy được với đơn một cỡ.
- Dây `DAY` 1.435 × 40 mm, mảnh dài nhất đề theo chiều dài vải.
- Chỉ chiếm 0,6% khi BGK cộng dồn các đơn.

![Đủ chi tiết của một bộ dev3-105](eda/fig/ds_dev3-105.png)

## Biểu đồ phân tích

**Hình 2. Đơn hàng.** Số sản phẩm chênh 2,5 lần nhưng lượng chi tiết phải cắt gần bằng nhau.

![Số sản phẩm theo cỡ và diện tích chi tiết](eda/fig/ck_02_don_hang.png)

**Hình 3. Cơ cấu mảnh.** Mảnh lớn quyết định diện tích, mảnh nhỏ quyết định số lượng.

![Mảnh lớn, vừa, nhỏ](eda/fig/ck_03_co_cau_manh.png)

**Hình 4. Kích thước mảnh so với khổ vải.** Vạch ngang cho biết chồng được mấy mảnh trên một khổ.

![Kích thước chi tiết so với khổ vải](eda/fig/ck_04_kich_thuoc.png)

**Hình 5. Các cỡ lệch cỡ M bao nhiêu.** Riêng `232161` và `IN51` dài ra đáng kể (XL dài hơn M 9% và 6%).

![Chênh lệch giữa các cỡ](eda/fig/ck_05_chenh_co.png)

**Hình 6. Đối gương và quay 180°.** Phần cam là mảnh mà xoay 0° hay 180° đều như nhau.

![Cặp đối gương và mảnh tự trùng khi quay 180°](eda/fig/ck_06_doi_guong.png)

**Hình 7. Khe 1 mm đáng giá bao nhiêu.** Mức trần tính từ hình học, chưa phải số đo.

![Phần vải mất cho khe 1 mm](eda/fig/ck_07_khe.png)

**Hình 8. Số bộ theo chiều dài bàn.** Tính với hiệu suất 86%.

![Số bộ vừa một sơ đồ theo chiều dài bàn](eda/fig/ck_08_ban_cat.png)

**Hình 9. Chồng bốn cỡ của mảnh to nhất.** Các cỡ nở theo bề ngang.

![Viền bốn cỡ chồng lên nhau](eda/fig/ck_09_nhay_co.png)

**Hình 10. So với 1.000 đề vòng loại.** Vạch xanh là đề mới; nhiều vạch nằm ngoài vùng xám.

![So đề mới với vòng loại](eda/fig/ck_10_so_vong_loai.png)

## Số đo ban đầu

Mọi số ở đây đo bằng mã cũ của nhóm: kho `iu_hackathon`, nhánh `claude/kho-cuon`, bản `d39d7cd`, bỏ khe 1 mm và giá một lần cắt. Dùng làm mốc để biết lõi mới có hơn không.

### Cả đơn hàng

Chế độ "Mỗi bộ 1 chiều", bàn 10 m, tối đa 12 lần cắt, 45 giây mỗi đơn, 4 luồng, chạy một lần.

| Mã | Hiệu suất | Vải (m) | Số sơ đồ | Mỗi cỡ cắt riêng (m) | Phối cỡ so với cắt riêng |
|---|---|---|---|---|---|
| 228 | 82,92% | 723,1 | 6 | 737,8 | −2,0% |
| 232161 | 84,86% | 705,9 | 9 | 718,4 | −1,7% |
| 282626 | 89,24% | 673,8 | 6 | 680,1 | −0,9% |
| 44720 | 89,78% | 671,3 | 7 | 720,8 | −6,9% |
| 54304 | 86,68% | 689,7 | 3 | 703,6 | −2,0% |
| 9968 | 83,97% | 778,2 | 4 | 813,1 | −4,3% |
| IN51 | 88,39% | 683,6 | 5 | 689,0 | −0,8% |
| PPJ-QJM-002 | 86,71% | 690,2 | 5 | 728,2 | −5,2% |
| V3207-BLUE | 82,81% | 725,2 | 4 | 738,8 | −1,8% |
| Z80252 | 88,81% | 677,6 | 7 | 684,2 | −1,0% |
| **Cả 10 mã** | **86,35%** | **7.018,6** | | **7.214,0** | **−2,7%** |

- Kiểm bằng bộ kiểm viết riêng theo mục 6 của đề, sai số 0,01 mm: 10/10 đơn đạt, sau khi đánh lại `set_id`.
- Thêm 1 điểm hiệu suất là bớt khoảng 80 m vải trên 10 đơn.
- Chưa chạy `dev3-105`.

**Hình 11. Rập lấp khung nhiều thì xếp khít.**

![Độ lấp khung và hiệu suất](eda/fig/ck_11_do_kho.png)

**Hình 12. Sơ đồ xếp thật.** Hai mã khít nhất và hai mã kém nhất. Dải cạp dựng thành vách cắt ngang sơ đồ ở `V3207-BLUE` và `228`.

![Sơ đồ nhiều vải nhất của bốn mã](eda/fig/ck_12_xep_that.png)

### Chế độ xoay và số bộ mỗi sơ đồ

Một sơ đồ, 1 luồng, 3 giây mỗi bộ, trung bình 2 lần chạy, đơn vị là % hiệu suất. Ba cột đầu là sơ đồ 8 bộ (2 bộ mỗi cỡ). Bốn cột sau là "Mỗi bộ 1 chiều" với số bộ khác nhau.

| Mã | Tất cả 1 chiều | Mỗi bộ 1 chiều | Tự do | 2 bộ | 4 bộ | 12 bộ | 16 bộ |
|---|---|---|---|---|---|---|---|
| 228 | 77,9 | 84,5 | 84,2 | 79,9 | 84,5 | 84,7 | 84,4 |
| 232161 | 85,1 | 84,5 | 84,2 | 83,9 | 84,8 | 85,4 | 85,6 |
| 282626 | 88,2 | 89,8 | 88,0 | 89,4 | 89,6 | 89,9 | 89,6 |
| 44720 | 88,1 | 88,6 | 88,1 | 80,2 | 88,4 | 88,9 | 89,0 |
| 54304 | 86,8 | 87,3 | 87,5 | 85,5 | 87,6 | 88,2 | 87,7 |
| 9968 | 77,7 | 82,8 | 83,1 | 81,3 | 83,1 | 83,5 | 83,5 |
| IN51 | 85,8 | 88,1 | 85,5 | 88,0 | 87,3 | 87,8 | 87,8 |
| PPJ-QJM-002 | 84,9 | 87,5 | 87,1 | 83,8 | 86,3 | 87,2 | 86,7 |
| V3207-BLUE | 82,2 | 83,2 | 83,0 | 81,7 | 82,8 | 82,7 | 82,9 |
| Z80252 | 88,7 | 89,4 | 89,4 | 88,5 | 88,7 | 89,4 | 89,5 |
| **Trung bình** | **84,5** | **86,6** | **86,0** | **84,2** | **86,3** | **86,8** | **86,7** |

- "Tất cả 1 chiều" kém "Mỗi bộ 1 chiều" 2,0 điểm (sai số 0,7).
- "Tự do" kém "Mỗi bộ 1 chiều" 0,6 điểm (sai số 0,3). Theo luật thì nó không thể kém, nên đây là chỗ lõi cũ chưa khai thác được.
- Hai lần chạy cùng một mã lệch nhau tới 1,5 điểm ở sơ đồ 8 bộ, 2,9 điểm ở sơ đồ 2 bộ, nên đừng kết luận từ một lần chạy.

**Hình 13. Ba chế độ xoay và số bộ.**

![Hiệu suất theo chế độ xoay và số bộ](eda/fig/ck_13_che_do.png)

## Cần nhớ khi viết code

**Luật của đề (mục 3–7)**
- Chỉ xoay 0° hoặc 180° theo chế độ đã chọn. Không lật. Giữ đủ số đỉnh và đúng thứ tự đỉnh trong file.
- Được chạm nhau và chạm mép vải, không được chồng. Sai số cho phép 0,01 mm.
- Trong một sơ đồ, mỗi bộ một `set_id` riêng, kể cả hai bộ khác cỡ. `quantity` = 2 thì xuất hai mục.
- Số sản phẩm từng cỡ phải đúng bằng đơn. Một lỗi là cả đơn bị tính không đạt.
- Người dùng nhập được số lớp tối đa, số bộ tối đa, chiều dài bàn. Ô nào để trống thì phần mềm tự đề xuất và phải hiện giá trị đó.
- Xếp hạng: ít đơn không đạt hơn đứng trên, rồi tới hiệu suất gộp của mọi đơn. Chênh nhau không quá 1 cm vải thì ai chạy nhanh hơn đứng trên.

**Dữ liệu**
- Khổ vải đọc từ file: `9968` là 1.390 mm, các mã khác 1.500 mm.
- Có đơn chỉ một cỡ (`dev3-105`). Đừng mặc định đủ S, M, L, XL.
- Bốn mã có dải dài hơn 800 mm nằm ngang khổ: `V3207-BLUE` LN, `44720` WBIN, `228` WB, `232161` WB. Nên gom dải của nhiều bộ vào một cột.
- Đuôi `-DX` là bản đối xứng của chi tiết cùng tên, theo README của BTC.
- 11 file này sạch: gốc tọa độ ở 0, đỉnh ngược chiều kim đồng hồ, không đỉnh trùng, không tự cắt, mọi cỡ cùng bộ chi tiết. File của BGK có thể không sạch như vậy; chạy script EDA sẽ báo lỗi dữ liệu.

**Nếu mang mã cũ sang** (kho `iu_hackathon`, nhánh `claude/kho-cuon`), phải sửa:

| Chỗ | Đang làm | Sửa thành |
|---|---|---|
| `ke_hoach/chay.py:524` | Đếm `set_id` lại từ 1 cho mỗi cỡ, nên cả 10 đơn đều không đạt | Đếm liên tục trong một sơ đồ |
| `ke_hoach/chay.py:554` và `:707` | Không truyền khe nên lõi dùng 1 mm | Thêm `"khe": 0` |
| `ke_hoach/chon.py:16` | `KHE = 1.001` khi nối hai khối | `0.001` |
| `ke_hoach/don.py:17` | Mặc định thừa đầu bàn 40 mm, giá mỗi lần cắt 8 m vải | Cả hai về 0 |
| `ke_hoach/don.py:136` và `:142` | Bỏ đỉnh trùng, đảo thứ tự đỉnh nếu mảnh vẽ thuận chiều kim đồng hồ | Khi xuất phải dùng đỉnh gốc |

## Câu hỏi cho BTC

1. Mỗi đơn được chạy tối đa bao lâu? Đề không ghi.
2. Có bộ kiểm chính thức để thử file kết quả trước không?
3. Không nhập chiều dài bàn thì phần mềm được chọn sơ đồ dài tùy ý phải không?
4. Mã nhóm viết trước giờ thi được dùng lại tới đâu, khai ở đâu?

## Bảng công việc

Việc 2–8 là gợi ý rút ra từ đề, chưa chia người.

| # | Việc | Người làm | Hạn | Trạng thái | Ghi chú |
|---|---|---|---|---|---|
| 1 | EDA dữ liệu đề: 25 hình, bảng số, mốc ban đầu | Kiệt | 26/12 | ✅ | Thư mục `eda/` |
| 2 | Đọc file đề, xuất JSON đúng định dạng | | | ⬜ | Xem "Cần nhớ khi viết code" |
| 3 | Bộ kiểm hợp lệ theo mục 6 của đề | | | 🟡 | Kiệt có bản đã dùng để chấm mốc, chưa đưa vào kho |
| 4 | Lõi giác cho ba chế độ xoay, khe 0 | | | ⬜ | Mốc để so: 86,35% |
| 5 | Kế hoạch cắt: phối cỡ, số lớp, ít nhất 3 phương án, giá trị tự đề xuất | | | ⬜ | |
| 6 | Web app: 8 chỉ tiêu, hình sơ đồ, chỉnh tay, khóa, giác lại, báo bộ thiếu chi tiết, xuất JSON và báo cáo | | | ⬜ | |
| 7 | Đưa web lên máy chủ công khai | | | ⬜ | Đề bắt nộp đường dẫn |
| 8 | `AI_USAGE.md` và khai phần mã cũ dùng lại | | | ⬜ | Khai cả phần EDA này |

## Quyết định của team

| Ngày | Quyết định | Lý do | Người chốt |
|---|---|---|---|
| | | | |

## Nhật ký hằng ngày

### 26/12
- Đã làm: Kiệt cùng Claude Code tải và kiểm 11 file đề; viết `eda/eda_chung_ket.py`; vẽ 25 hình; chạy mốc trên 10 mã; đo ba chế độ xoay và số bộ mỗi sơ đồ (160 lượt).
- Vướng: đề không ghi giới hạn thời gian chạy, chưa thấy bộ kiểm chính thức.
- Tiếp theo: chọn hướng cho lõi giác và kế hoạch cắt.
