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
| `solver_cpp/` | Lõi giác chính `nest`, viết từ Vòng loại | Sửa 13 file trong `src/`: chế độ tự do theo từng chi tiết, khóa góc và khóa vị trí, bốn bản xếp hàng đầu, ép tiếp bằng luyện kim, phá quanh hốc trống lớn, dùng hết giờ dư để ép, sắp lại bảng va chạm cho nhanh hơn, dùng chung bảng giữa các lần giác của một đơn. Thêm `README_SO_DO.md`. Không mang sang `ml/` và `tools/`, nên `build.sh --ml` không dùng được ở đây |
| `solver_cpp_giac/` | Lõi `nest_giac`: góc riêng từng chi tiết, khóa mảnh, nén chặt | `src/main.cpp`: cờ `--allow-touch` cho chi tiết chạm nhau |
| `giac_so_do/giac/` | Chia đơn thành các sơ đồ, gọi lõi giác, kiểm kết quả, xuất file | Viết mới: `doc_de.py` (đọc đề, đề xuất giới hạn, file kết quả), `loi_chung_ket.py` (chạy `chung_ket/` trong tiến trình riêng cho web), `danh_doi.py` (tối ưu dần, phương án có đặc trưng, đánh đổi), `bao_gia.py` (báo giá, chỉnh đơn), `kiem_dinh.py` (chấm file kết quả), `tim_cho.py` (tìm chỗ khi xoay mảnh). `giac.py`, `quy_tac.py`, `kiem_tra.py`, `vong_lap.py`, `erp.py`, `phan_tich.py`, `xuat.py`, `__main__.py` sửa vài dòng; `ke_hoach.py` thêm phần ghép nhiều phương án |
| `giac_so_do/web/` | Máy chủ và giao diện web | Viết mới `chung_ket.py`, `viec_nen.py`, `static/chung_ket.js`, `static/chung_ket.css`: xem máy tối ưu trực tiếp, báo giá, đánh đổi, kiểm định file. Sửa `app.py`, `app.js`, `index.html`, `style.css`: nhập đề chung kết, sửa số bộ từng cỡ, khe giữa các chi tiết, xem hình chi tiết đầu vào, so nhiều phương án, giác một sơ đồ theo tỷ lệ, bảng chỉ tiêu, xuất file kết quả, lịch sử sửa tay (hoàn tác, trả về khi không hợp lệ), bố cục mới |
| `giac_so_do/tests/` | Bộ test | `test_doc_de.py`, `test_loi_chung_ket.py`, `test_danh_doi.py`, `test_bao_gia.py`, `test_kiem_dinh.py`, `test_chung_ket_web.py`, `test_tim_cho.py` viết mới; `test_wave3_web.py`, `test_wave3_core.py`, `test_web_erp.py`, `test_giac.py`, `test_hop_nhat.py` thêm test; `test_wave5_prod.py`, `test_xuat_va_gd3.py` bỏ test của công cụ đo không mang sang, `test_wave5_prod.py` sửa test CSS theo bố cục mới, thêm test tự dựng lại lõi |
| `giac_so_do/scripts/` | Chạy web, kiểm giấy phép | `chay_demo.sh` sửa phần hướng dẫn in ra màn hình, tự biên dịch lại khi mã C++ mới hơn lõi |
| `giac_so_do/{pyproject.toml,uv.lock,.python-version}` | Danh sách thư viện, bản Python | Không sửa |
| `giac_so_do/GIAY_PHEP.md` | Giấy phép từng thư viện | Sửa vài câu cho khớp phần mã mang sang |
| `tests/stress/` | Đề khó đội tự sinh để thử lõi giác | Không sửa |
| `ke_hoach/` (8 file) | Sơ đồ dài cho `chung_ket/app/team.py` | `chay.py`, `doan_dai.py`, `tron_co.py` sửa cho luật chung kết và để dừng đúng giờ, `chon.py` sửa để đơn trên 11 cỡ không bị kẹt; các file còn lại không sửa. Riêng `doan_dai.py`, `doan_dai.json` (mô hình LightGBM đoán chiều dài sơ đồ, học từ sơ đồ do lõi của đội xếp trên rập tự sinh và rập của đề Vòng loại) và phần gọi nó trong `chay.py` lấy từ nhánh `ml-ke-hoach`, commit `aa78911`, lên GitHub lúc 13:36 ngày 25/12/2026 |
| `src/{ghep_cpp,so_do,song_song,timer}.py` | `ke_hoach/` gọi lõi và kiểm sơ đồ | Không sửa |
| `src/verifier.py`, `src/__init__.py` | Bộ kiểm hình học, viết riêng với lõi giác | Không sửa |

Đường dẫn giữ nguyên như kho cũ, nên xem được chính xác từng dòng thêm hoặc sửa trong giờ thi (file cũ không mang sang thì lệnh không liệt kê):

```bash
git fetch https://github.com/jawy2k7/iu_hackathon claude/kho-cuon
git diff --diff-filter=AM d39d7cd61c305ce974a7907602c0c42271d5624d HEAD -- giac_so_do solver_cpp solver_cpp_giac ke_hoach src tests
```

`chung_ket/` viết mới hoàn toàn trong giờ thi (commit đầu 10:54 ngày 26/12), phát triển ở kho cũ, nhánh `ck/loi-tuki-hop-nhat` rồi `tuki/loi-ep-moi` (commit `fc3baf8`, cùng phần sửa trong giờ thi của `solver_cpp/`).

`ml_trees.inc` trong hai lõi C++ là mô hình LightGBM đội huấn luyện cho Vòng loại. Mã huấn luyện ở kho cũ, `solver_cpp/ml/`.

## 2. Thư viện bên thứ ba

| Tên | Phiên bản | Giấy phép | Dùng để làm gì |
|---|---|---|---|
| OR-Tools | 9.15.6755 | Apache-2.0 | Chọn kế hoạch cắt (CP-SAT, GLOP) |
| ezdxf | 1.4.5 | MIT | Đọc và ghi rập DXF |
| shapely | từ 2.0 | BSD-3-Clause | Bộ kiểm độc lập của `chung_ket/` (`app/check.py`) |
| pytest, pytest-xdist | từ 8, từ 3 | MIT | Chạy test của `chung_ket/` |
| numpy | 2.5.5 | BSD-3-Clause | Ước lượng hiệu suất sơ đồ chưa giác (`giac/uoc_tinh.py`); đi kèm hai gói trên |
| Muse Glimmer (mô hình ngôn ngữ, GGUF Q4_K_XL, bản nén của Unsloth) | 1.5 30B | Apache-2.0 | Trợ lý AI ở `giac_so_do/tro_ly/`, chạy trên máy của đội; không kèm trong repo, không có thì web vẫn chạy đủ |
| llama.cpp | 13636 | MIT | Chạy mô hình trên |
| cloudflared | bản mới nhất lúc cài | Apache-2.0 | Tạo link demo; chạy trên máy thì không cần |

Các gói kéo theo và giấy phép từng gói: [giac_so_do/GIAY_PHEP.md](giac_so_do/GIAY_PHEP.md). Lõi C++ chỉ dùng thư viện chuẩn và `pthread`. Hai cách tìm kiếm trong lõi C++
viết lại theo ý tưởng của Sparrow (MIT), không chép mã.
