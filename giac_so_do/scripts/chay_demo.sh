#!/usr/bin/env sh
# Khởi động web demo NestFlow bằng một lệnh, chạy được từ mọi thư mục:
#   sh giac_so_do/scripts/chay_demo.sh          (đổi cổng: PORT=9000 sh ...)
set -e
cd "$(dirname "$0")/.."

PORT="${PORT:-8765}"

if [ ! -x .venv/bin/python ]; then
  echo "LỖI: chưa có môi trường Python tại $(pwd)/.venv" >&2
  echo "Hãy chạy 'uv sync' trong thư mục $(pwd) rồi chạy lại script này." >&2
  exit 1
fi

# Lõi cũ hơn mã nguồn thì phải dựng lại, nếu không web vẫn chạy bằng bản trước khi kéo mã mới về
if [ ! -x ../solver_cpp/bin/nest ] || [ ! -x ../solver_cpp/bin/nest_giac ] ||
   [ -n "$(find ../solver_cpp/src ../solver_cpp/build.sh -type f -newer ../solver_cpp/bin/nest)" ]; then
  echo "Lõi C++ chưa có hoặc cũ hơn mã nguồn, đang biên dịch (khoảng nửa phút)..."
  sh ../solver_cpp/build.sh
fi

cat <<EOF

NestFlow đang chạy tại: http://127.0.0.1:${PORT}   (Ctrl+C để dừng)

Đề chung kết:
  1. Chọn đề hoặc mở file .json, bấm "Xem hình chi tiết" để xem trước
  2. Bấm "Chạy chia đơn & giác", so trong "Các phương án"
  3. Chọn mảnh rồi kéo; "Khóa mảnh", "Giác phần còn lại", "Nén chặt (SS-Opt)", "Hoàn tác"
  4. Bấm "File kết quả nộp" hoặc "Xuất báo cáo SX"

Rập DXF của xưởng:
  5. Chọn tab "Rập DXF của xưởng", bấm "Demo sọc + lỗi" (tự nạp rập và chạy ngay)
  6. Bật "Điểm nối vải", bấm "So 3 mục tiêu (Pareto)" và "Đối chứng với xưởng"

EOF

exec .venv/bin/python -m web --host 127.0.0.1 --port "${PORT}"
