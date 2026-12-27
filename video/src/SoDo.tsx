import React from "react";
import { interpolate } from "remotion";
import { KEP, MAU_CO, RA, useGiay, VAO } from "./chung";
import soDo from "./so_do.json";

const { dai: DAI, kho: KHO } = soDo;
export const SO_MANH = soDo.manh.length;
export const TY_LE = KHO / DAI;

// Trục y của file đi lên, của màn hình đi xuống
const MANH = soDo.manh.map((m) => {
  const d = m.d.map(([x, y]) => [x, KHO - y]);
  const xs = d.map((p) => p[0]), ys = d.map((p) => p[1]);
  return { co: m.co, diem: d.map((p) => p.join(",")).join(" "), cx: (Math.min(...xs) + Math.max(...xs)) / 2, cy: (Math.min(...ys) + Math.max(...ys)) / 2 };
});

/** Giây mảnh thứ i chạm vải. */
export const lucDat = (i: number, batDau: number, trong: number) => batDau + trong * Math.pow(i / (SO_MANH - 1), 0.75);

/**
 * Sơ đồ thật do phần mềm xếp. Từng mảnh bay vào chỗ của nó; nếu có `raLuc` thì bay ra lần lượt từ trái sang.
 * `gian` > 1: các mảnh cách xa nhau, dùng để vẽ cảnh ép cho sát.
 */
export const SoDo: React.FC<{ rong: number; batDau?: number; trong?: number; raLuc?: number; tinh?: boolean; gian?: number; vai?: boolean }> = ({
  rong, batDau = 0.5, trong = 3.2, raLuc, tinh = false, gian = 1, vai = true,
}) => {
  const s = useGiay();
  return (
    <svg width={rong} height={rong * TY_LE} viewBox={`0 0 ${DAI} ${KHO}`} style={{ overflow: "visible", display: "block" }}>
      {vai ? <rect width={DAI * gian} height={KHO} rx={14} fill="#f8fafc" /> : null}
      {MANH.map((m, i) => {
        const cham = lucDat(i, batDau, trong);
        const k = tinh ? 1 : interpolate(s, [cham - 0.75, cham + 0.15], [0, 1], { ...KEP, easing: VAO });
        const di = raLuc === undefined ? 0 : interpolate(s, [raLuc + (m.cx / DAI) * 0.45, raLuc + (m.cx / DAI) * 0.45 + 0.6], [0, 1], { ...KEP, easing: RA });
        const goc = ((i * 47) % 40) - 20;
        const x = (1 - k) * 300 + m.cx * (gian - 1) - di * 900;
        const y = (1 - k) * -520 + di * (((i * 31) % 500) - 250);
        return (
          <polygon key={i} points={m.diem} fill={MAU_CO[m.co]} stroke="#0b1324" strokeWidth={4} strokeLinejoin="round" opacity={Math.min(1, k * 2) * (1 - di)}
            transform={`translate(${x} ${y}) rotate(${(1 - k) * goc + di * goc} ${m.cx} ${m.cy})`} />
        );
      })}
    </svg>
  );
};
