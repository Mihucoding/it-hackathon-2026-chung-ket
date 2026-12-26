# Khai báo mã có sẵn và thư viện

Theo Điều 9.2 Thể lệ. Khai báo công cụ AI ở [AI_USAGE.md](AI_USAGE.md).

## 1. Mã đội viết trước cuộc thi

| | |
|---|---|
| Kho công khai | https://github.com/jawy2k7/iu_hackathon, nhánh `claude/kho-cuon` |
| Commit | `d39d7cd61c305ce974a7907602c0c42271d5624d` |
| Lên GitHub lúc | 18:07 ngày 25/12/2026 (giờ Việt Nam, UTC+7), trước ngày khai mạc |

| Phần | Dùng vào đâu | Sửa gì trong giờ thi |
|---|---|---|
| `solver_cpp/` | Lõi giác chính `nest`, viết từ Vòng loại | `src/{nfp,output,pairs,hang,nen_xoay,search,so_do}.*`: chuẩn hóa 3 chế độ `{0°, 180°}` (`mot_chieu`, `moi_bo`, `tu_do`), mặc định `khe=0` (`kGap=0.002 mm`), sửa `make_slices`, gộp NFP 180° cho `moi_bo`, hỗ trợ `khoa_goc`/`goc`, `set_id` duy nhất toàn sơ đồ, hỗ trợ native `Pin & Re-nest` (`locked`, drift `0 mm`), portfolio sơ đồ ngắn & chặn lặp khối khi ít mảnh lớn (`n_big < 34`). Không mang sang `ml/` và `tools/`, nên `build.sh --ml` không dùng được ở đây |
| `solver_cpp_giac/` | Lõi `nest_giac`: góc riêng từng chi tiết, khóa mảnh, nén chặt | `src/main.cpp`: cờ `--allow-touch` cho chi tiết chạm nhau |
| `giac_so_do/giac/` | Chia đơn thành các sơ đồ, gọi lõi giác, kiểm kết quả, xuất file | `doc_de.py` viết mới (đọc đề, đề xuất giới hạn, file kết quả); `giac.py`, `vong_lap.py` sửa vài dòng |
| `giac_so_do/web/` | Máy chủ và giao diện web | Sửa `app.py`, `app.js`, `index.html`, `style.css`: nhập đề chung kết, giác một sơ đồ theo tỷ lệ, bảng chỉ tiêu, xuất file kết quả, bố cục mới |
| `giac_so_do/tests/` | Bộ test | `test_doc_de.py` viết mới; `test_wave3_web.py` thêm test; `test_wave5_prod.py`, `test_xuat_va_gd3.py` bỏ test của công cụ đo không mang sang |
| `giac_so_do/scripts/`, `pyproject.toml`, `uv.lock`, `.python-version` | Chạy web, kiểm giấy phép, danh sách thư viện | Không sửa |
| `giac_so_do/GIAY_PHEP.md` | Giấy phép từng thư viện | Sửa vài câu cho khớp phần mã mang sang |
| `tests/stress/` | Đề khó đội tự sinh để thử lõi giác | Không sửa |
| `src/verifier.py`, `src/__init__.py` | Bộ kiểm hình học, viết riêng với lõi giác | Không sửa |

Đường dẫn giữ nguyên như kho cũ, nên xem được chính xác từng dòng thêm hoặc sửa trong giờ thi (file cũ không mang sang thì lệnh không liệt kê):

```bash
git fetch https://github.com/jawy2k7/iu_hackathon claude/kho-cuon
git diff --diff-filter=AM d39d7cd61c305ce974a7907602c0c42271d5624d HEAD -- giac_so_do solver_cpp solver_cpp_giac src tests
```

`ml_trees.inc` trong hai lõi C++ là mô hình LightGBM đội huấn luyện cho Vòng loại. Mã huấn luyện ở kho cũ, `solver_cpp/ml/`.

## 2. Thư viện bên thứ ba

| Tên | Phiên bản | Giấy phép | Dùng để làm gì |
|---|---|---|---|
| OR-Tools | 9.15.6755 | Apache-2.0 | Chọn kế hoạch cắt (CP-SAT, GLOP) |
| ezdxf | 1.4.5 | MIT | Đọc và ghi rập DXF |
| numpy | 2.5.5 | BSD-3-Clause | Ước lượng hiệu suất sơ đồ chưa giác (`giac/uoc_tinh.py`); đi kèm hai gói trên |

Các gói kéo theo và giấy phép từng gói: [giac_so_do/GIAY_PHEP.md](giac_so_do/GIAY_PHEP.md). Lõi C++ chỉ dùng thư viện chuẩn và `pthread`. Hai cách tìm kiếm trong lõi C++
viết lại theo ý tưởng của Sparrow (MIT), không chép mã.
