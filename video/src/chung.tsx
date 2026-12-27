import { loadFont } from "@remotion/fonts";
import { Audio } from "@remotion/media";
import React from "react";
import { Easing, interpolate, staticFile, useCurrentFrame, useVideoConfig } from "remotion";

// Màu lấy từ giao diện web demo
export const MAU = {
  dem: "#0b1324", demNhat: "#17233a", nen: "#eef2f6", trang: "#ffffff", vien: "#dbe3ec",
  chu: "#0f172a", chuPhu: "#475569", chuPhuToi: "#a9b8cc", chinh: "#0f766e", bacHa: "#5eead4", bacHaNhat: "#ccfbf1", loi: "#dc2626",
};
export const MAU_CO: Record<string, string> = { S: "#257de0", M: "#f47230", L: "#00b894", XL: "#f2a600" };

// Chữ Việt có dấu nằm ở file riêng; đặt hai họ chữ nối nhau để thiếu ký tự thì lấy ở họ sau
for (const w of ["500", "600", "700"]) {
  loadFont({ family: "BVP", url: staticFile(`chu/be-vietnam-pro-latin-${w}-normal.woff2`), weight: w });
  loadFont({ family: "BVP Viet", url: staticFile(`chu/be-vietnam-pro-vietnamese-${w}-normal.woff2`), weight: w });
}
export const CHU = '"BVP Viet", "BVP", sans-serif';

export const EM = Easing.bezier(0.16, 1, 0.3, 1);
const KEP = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;

/** Hiện dần và trượt lên nhẹ từ giây `luc`. */
export const Hien: React.FC<{ luc?: number; dy?: number; style?: React.CSSProperties; children?: React.ReactNode }> = ({ luc = 0, dy = 24, style, children }) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const k = interpolate(f, [luc * fps, (luc + 0.6) * fps], [0, 1], { ...KEP, easing: EM });
  return <div style={{ opacity: k, translate: `0px ${(1 - k) * dy}px`, ...style }}>{children}</div>;
};

/** Phát một hiệu ứng âm thanh ở giây `luc` của cảnh. */
export const Tieng: React.FC<{ ten: string; luc: number; to?: number }> = ({ ten, luc, to = 1 }) => {
  const { fps } = useVideoConfig();
  return <Audio name={ten} src={staticFile(`am/${ten}.wav`)} from={Math.round(luc * fps)} volume={to} />;
};

/** Nội suy theo mốc [giây, giá trị], chuyển động mềm giữa hai mốc. */
export const theoMoc = (giay: number, moc: readonly (readonly [number, number])[], deu = false) =>
  moc.length === 1
    ? moc[0][1]
    : interpolate(giay, moc.map((m) => m[0]), moc.map((m) => m[1]), { ...KEP, easing: deu ? undefined : Easing.bezier(0.45, 0, 0.15, 1) });
