import { linearTiming, TransitionSeries } from "@remotion/transitions";
import { fade } from "@remotion/transitions/fade";
import React from "react";
import { useVideoConfig } from "remotion";
import { BenTrong, GiaiQuyet, Ket, KetQuaDo, MoDau, TenSanPham, VaiTro } from "./CanhNen";
import { BamChay, BaoGia, ChinhTay, ChonPhuongAn, DocKetQua, KiemDinh, MoDon, MoRong } from "./CanhQuay";

export const CANH: readonly (readonly [ten: string, giay: number, canh: React.FC])[] = [
  ["Mở đầu", 7.5, MoDau],
  ["Tên sản phẩm", 4.8, TenSanPham],
  ["Đỡ việc gì", 7.8, GiaiQuyet],
  ["Bước 1 Mở đơn", 6, MoDon],
  ["Bước 2 Bấm chạy", 12.8, BamChay],
  ["Bước 3 Đọc kết quả", 8.6, DocKetQua],
  ["Bước 4 Chọn phương án", 7.2, ChonPhuongAn],
  ["Chỉnh tay", 9, ChinhTay],
  ["Báo giá", 8, BaoGia],
  ["Kiểm định", 8.4, KiemDinh],
  ["Vai trò", 13.4, VaiTro],
  ["Bên trong", 9.6, BenTrong],
  ["Mở rộng", 9.8, MoRong],
  ["Kết quả đo", 8.6, KetQuaDo],
  ["Kết", 6, Ket],
];
export const FPS = 30;
const CHUYEN = 12;
export const TONG = CANH.reduce((a, [, g]) => a + Math.round(g * FPS), 0) - CHUYEN * (CANH.length - 1);

export const Video: React.FC = () => {
  const { fps } = useVideoConfig();
  return (
    <TransitionSeries>
      {CANH.flatMap(([ten, giay, Canh], i) => [
        ...(i ? [<TransitionSeries.Transition key={`c${i}`} presentation={fade()} timing={linearTiming({ durationInFrames: CHUYEN })} />] : []),
        <TransitionSeries.Sequence key={ten} name={ten} durationInFrames={Math.round(giay * fps)}>
          <Canh />
        </TransitionSeries.Sequence>,
      ])}
    </TransitionSeries>
  );
};
