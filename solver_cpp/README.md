# Lõi giác sơ đồ `solver_cpp` (`nest so-do`)

Lõi C++17 (thuần thư viện chuẩn + `pthread`, chạy offline 100%) giải bài toán giác sơ đồ 2D theo đúng ràng buộc Vòng Chung kết `{0°, 180°}`, `khe = 0`.

## 1. Môi trường & Biên dịch

- **Yêu cầu:** `g++ >= 11` (Linux / macOS / Windows MSYS2 MinGW64) hoặc `clang++` hỗ trợ C++17. Không cần thư viện bên ngoài.
- **Biên dịch chuẩn (từ thư mục gốc của repo):**

```bash
sh solver_cpp/build.sh              # tạo solver_cpp/bin/nest(.exe) và bin/nest_giac(.exe)
NATIVE=1 sh solver_cpp/build.sh     # bật AVX2/FMA (~10% nhanh hơn trên CPU x86-64 hiện đại)
NATIVE=1 PGO=1 sh solver_cpp/build.sh  # thêm Profile-Guided Optimization (g++, ~2 phút)
```

## 2. Cách chạy CLI (`nest so-do`)

```bash
solver_cpp/bin/nest so-do <don.json> <ra.json> --time 10 --threads 4 --seed 1 --quiet
```

### Định dạng JSON đầu vào (`don.json`)
- `W` *(bắt buộc)*: khổ vải (mm).
- `huong`: `"mot_chieu"` (`0°`), `"moi_bo"` (`0°/180°` theo từng bộ), hoặc `"tu_do"` (`0°/180°` theo từng chi tiết; alias `"manh_180"`).
- `khe` *(tùy chọn, mặc định `0`)*: khe cắt tối thiểu giữa hai chi tiết (mm, `0..20`).
- `max_L` *(tùy chọn)*: chiều dài bàn cắt tối đa (mm), xuất cờ `fits_max_L`.
- `khoa_goc` *(tùy chọn, ở chế độ `tu_do`)*: `{"<piece_id>": 0 | 180}`, hoặc đặt trực tiếp `"goc": 0 | 180` trong từng phần tử của `sizes[].pieces[]`.
- `locked` *(tùy chọn — Pin & Re-nest)*: mảng các chi tiết đã khóa vị trí `[{"size", "set_id", "piece_id", "vertices"}]`; lõi giữ nguyên tọa độ chính xác (`drift = 0 mm`) và tự giác phần còn lại.
- `sizes`: mảng `[{"size": "S", "sets": 2, "pieces": [{"id", "quantity", "vertices"}]}]`.

### Định dạng JSON đầu ra (`ra.json`)
- Gồm `length`, `W`, `density`, `fits_max_L`, `time`, và `placements` (`size`, `set_id` duy nhất toàn sơ đồ kể cả khác cỡ, `piece_id`, `vertices` giữ nguyên chiều đỉnh gốc).

## 3. Kết quả kiểm chứng trên 11 bộ dữ liệu chính thức của BTC

- **Cấu hình đo:** `4` luồng, `10 s`/lượt, `khe = 0`, trung bình `2` hạt giống (`seed = 1, 2`), biên dịch `-Wall -Wextra` (`0` cảnh báo).
- **Kiểm định hợp lệ:** `66/66` lượt đạt đồng thời 2 bộ kiểm độc lập (pyclipper sai số `0.01 mm` + Shapely), cùng `21/21` ca kiểm hợp đồng & biên (`--thu-nfp 100000` `0` lệch, `Pin & Re-nest` sai lệch `0.000000000 mm` trên cả 3 chế độ, tọa độ âm, cao bằng khổ vải, đa giác lõm móc nhau).

| Bộ dữ liệu BTC | Khổ W | Số bộ | Số mảnh | `mot_chieu` (`0°`) | `moi_bo` (`0°/180°`/bộ) | `tu_do` (`0°/180°`/mảnh) |
|---|---:|---:|---:|---:|---:|---:|
| `228` | 1500 | 11 | 242 | 78.59% | 84.11% | 85.32% |
| `232161` | 1500 | 11 | 198 | 85.79% | 85.61% | 86.34% |
| `282626` | 1500 | 9 | 198 | 88.41% | 89.02% | 89.87% |
| `44720` | 1500 | 7 | 133 | 89.18% | 90.04% | 89.92% |
| `54304` | 1500 | 13 | 273 | 87.51% | 87.36% | 87.44% |
| `9968` | 1390 | 10 | 200 | 77.20% | 83.90% | 85.49% |
| `IN51` | 1500 | 7 | 161 | 86.06% | 88.45% | 88.16% |
| `PPJ-QJM-002-100CT` | 1500 | 12 | 168 | 83.68% | 88.07% | 88.09% |
| `V3207-BLUE` | 1500 | 12 | 216 | 82.25% | 82.45% | 84.47% |
| `Z80252` | 1500 | 13 | 299 | 88.67% | 89.42% | 89.67% |
| `dev3-105-pcs` | 1500 | 6 | 24 | 83.05% | 83.05% | 83.05% |
| **TB 10 đơn đa cỡ BTC** | — | — | — | **84.73 ± 1.34%** | **86.84 ± 0.84%** | **87.48 ± 0.64%** |
| **TB cả 11 test BTC** | — | — | — | **84.58 ± 1.22%** | **86.50 ± 0.83%** | **87.07 ± 0.70%** |
