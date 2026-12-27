import React from "react";
import { Easing, interpolate, useCurrentFrame, useVideoConfig } from "remotion";
import { MAU_CO } from "./chung";
import soDo from "./so_do.json";

export const SO_MANH = soDo.manh.length;
/** Giây mảnh thứ i chạm vải. */
export const lucDat = (i: number, batDau: number, trong: number) => batDau + trong * Math.pow(i / (SO_MANH - 1), 0.8);

/** Sơ đồ thật do phần mềm xếp; từng mảnh bay vào đúng chỗ của nó. */
export const SoDo: React.FC<{ rong: number; batDau?: number; trong?: number; tinh?: boolean }> = ({ rong, batDau = 0.5, trong = 3.2, tinh = false }) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const s = f / fps;
  return (
    <svg width={rong} height={(rong * soDo.kho) / soDo.dai} viewBox={`0 0 ${soDo.dai} ${soDo.kho}`} style={{ overflow: "visible", display: "block" }}>
      <rect width={soDo.dai} height={soDo.kho} fill="#f8fafc" />
      {soDo.manh.map((m, i) => {
        const cham = lucDat(i, batDau, trong);
        const k = tinh ? 1 : interpolate(s, [cham - 0.45, cham], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: Easing.bezier(0.2, 0.8, 0.3, 1) });
        const goc = ((i * 47) % 50) - 25;
        const cx = m.d.reduce((a, p) => a + p[0], 0) / m.d.length;
        const cy = m.d.reduce((a, p) => a + p[1], 0) / m.d.length;
        // Trục y của file đi lên, của màn hình đi xuống
        return (
          <g key={i} opacity={Math.min(1, k * 2.5)} transform={`translate(${(1 - k) * 420} ${(1 - k) * -260}) rotate(${(1 - k) * goc} ${cx} ${soDo.kho - cy})`}>
            <polygon points={m.d.map(([x, y]) => `${x},${soDo.kho - y}`).join(" ")} fill={MAU_CO[m.co]} stroke="#0b1324" strokeWidth={4} strokeLinejoin="round" />
          </g>
        );
      })}
    </svg>
  );
};
