# Video giới thiệu web demo

Dựng bằng Remotion (React). 60 khung/giây. Phần web là một lượt quay thật liền mạch với đơn 44720, máy 4 nhân, 88 giây (`public/clip/mot_lan.mp4`); con trỏ được vẽ lại từ toạ độ chuột ghi lúc quay (`src/mot_lan.json`).
Số của 11 đơn ở `src/CanhVe.tsx` (hằng `DO`) do đội đo: máy 32 luồng, 10 phút mỗi đơn, chế độ mỗi bộ một chiều.

```bash
npm install
npm run dev      # xem và sửa
npm run render   # ra out/gioi-thieu-web-demo-v2.mp4
```

- Thứ tự, thời lượng cảnh: `src/Video.tsx`. Cảnh vẽ: `src/CanhVe.tsx`. Cảnh web, đường lia máy: `src/CanhWeb.tsx`. Kiểu chuyển động dùng chung: `src/chung.tsx`.
- Âm thanh do `cong_cu/tao_am_thanh.py` tạo ra. Phông Be Vietnam Pro, giấy phép OFL. Biểu tượng Lucide, giấy phép ISC.
- Remotion miễn phí cho cá nhân và nhóm tới 3 người; tổ chức đông hơn cần mua giấy phép.
