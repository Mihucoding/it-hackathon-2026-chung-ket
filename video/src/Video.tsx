import React from "react";
import { AbsoluteFill, interpolateColors, Sequence, useVideoConfig } from "remotion";
import { BaViec, BenTrong, Ket, KetQua, MoDau, MoRong, VaiTro } from "./CanhVe";
import { CanhWeb, WEB_DAI } from "./CanhWeb";
import { chay, LIA, MAU, Tieng, useGiay } from "./chung";

/** [tên, số giây, nền tối, cảnh] */
const CANH: readonly (readonly [string, number, boolean, React.FC])[] = [
  ["Mở đầu", 8.2, true, MoDau],
  ["Ba việc khó", 7.6, false, BaViec],
  ["Một lượt chạy", WEB_DAI, false, CanhWeb],
  ["Vai trò", 12.8, false, VaiTro],
  ["Bên trong", 8.8, true, BenTrong],
  ["Mở rộng", 8.4, false, MoRong],
  ["Kết quả", 7.6, false, KetQua],
  ["Kết", 5.6, true, Ket],
];
export const FPS = 60;
const GOI = 0.55; // hai cảnh gối lên nhau
const DAU = CANH.map((_, i) => CANH.slice(0, i).reduce((a, c) => a + c[1], 0));
export const TONG = Math.round(CANH.reduce((a, c) => a + c[1], 0) * FPS);

/** Một nền dùng suốt video; màu đổi từ từ nên không chớp khi sang cảnh. */
const Nen: React.FC = () => {
  const s = useGiay();
  const toi = CANH.reduce((v, c, i) => (i ? v + (Number(c[2]) - Number(CANH[i - 1][2])) * chay(s, DAU[i] - 0.3, 1.0, LIA) : Number(c[2])), 0);
  return (
    <AbsoluteFill style={{ background: interpolateColors(toi, [0, 1], [MAU.nen, MAU.dem]) }}>
      {/* lưới bàn cắt trôi rất chậm */}
      <AbsoluteFill style={{ backgroundImage: `radial-gradient(${interpolateColors(toi, [0, 1], ["#d3dce7", "#1c2a44"])} 2.2px, transparent 2.6px)`, backgroundSize: "48px 48px", backgroundPosition: `${-s * 7}px ${-s * 3}px` }} />
    </AbsoluteFill>
  );
};

/** Cảnh ra: trôi lên và mờ đi; phần vào do từng cảnh tự lo. */
const Man: React.FC<{ dai: number; cuoi: boolean; children: React.ReactNode }> = ({ dai, cuoi, children }) => {
  const s = useGiay();
  const r = cuoi ? 0 : chay(s, dai - 0.3, 0.3 + GOI, LIA);
  return <AbsoluteFill style={{ opacity: 1 - Math.min(1, r * 1.8), transform: `translateY(${r * -170}px) scale(${1 - r * 0.035})` }}>{children}</AbsoluteFill>;
};

export const Video: React.FC = () => {
  const { fps } = useVideoConfig();
  return (
    <AbsoluteFill>
      <Nen />
      {CANH.map(([ten, dai, , Canh], i) => (
        <Sequence key={ten} name={ten} from={Math.round(DAU[i] * fps)} durationInFrames={Math.round((dai + (i < CANH.length - 1 ? GOI : 0)) * fps)}>
          <Man dai={dai} cuoi={i === CANH.length - 1}><Canh /></Man>
        </Sequence>
      ))}
      {DAU.slice(1).map((d) => <Tieng key={d} ten="luot" luc={d - 0.25} to={0.7} />)}
    </AbsoluteFill>
  );
};
