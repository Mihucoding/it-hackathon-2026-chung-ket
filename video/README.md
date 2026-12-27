# Video giới thiệu web demo

Dựng bằng Remotion (React). Cảnh màn hình quay từ web thật với đơn 44720, máy 4 nhân, 92 giây.
Số của 11 đơn ở `src/CanhNen.tsx` (hằng `DO`) do đội đo: máy 32 luồng, 10 phút mỗi đơn, chế độ mỗi bộ một chiều.

```bash
npm install
npm run dev      # xem và sửa
npm run render   # ra out/gioi-thieu-web-demo.mp4
```

- Thời lượng từng cảnh: `src/Video.tsx`. Chữ: `src/CanhNen.tsx`, `src/CanhQuay.tsx`.
- Âm thanh do `cong_cu/tao_am_thanh.py` tạo ra. Phông Be Vietnam Pro, giấy phép OFL.
- Remotion miễn phí cho cá nhân và nhóm tới 3 người; tổ chức đông hơn cần mua giấy phép.
