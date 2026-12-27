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
export const LE = 96; // lề trái, phải của mọi cảnh

/** Ba kiểu chuyển động dùng cho cả video: vào (chậm dần), ra (nhanh dần), lia máy (mềm hai đầu). */
export const VAO = Easing.bezier(0.22, 1, 0.36, 1);
export const RA = Easing.bezier(0.6, 0, 0.85, 0.35);
export const LIA = Easing.bezier(0.6, 0, 0.2, 1);
export const KEP = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;

/** Giây hiện tại của cảnh. */
export const useGiay = () => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  return f / fps;
};
/** Chạy từ 0 đến 1 trong `trong` giây, bắt đầu ở giây `luc`. */
export const chay = (s: number, luc: number, trong = 0.9, easing = VAO) => interpolate(s, [luc, luc + trong], [0, 1], { ...KEP, easing });

export const Hien: React.FC<{ luc?: number; dx?: number; dy?: number; style?: React.CSSProperties; children?: React.ReactNode }> = ({ luc = 0, dx = 0, dy = 36, style, children }) => {
  const k = chay(useGiay(), luc);
  return <div style={{ opacity: k, translate: `${(1 - k) * dx}px ${(1 - k) * dy}px`, ...style }}>{children}</div>;
};

/** Phát một hiệu ứng âm thanh ở giây `luc` của cảnh. */
export const Tieng: React.FC<{ ten: string; luc: number; to?: number }> = ({ ten, luc, to = 1 }) => {
  const { fps } = useVideoConfig();
  return <Audio name={ten} src={staticFile(`am/${ten}.wav`)} from={Math.max(0, Math.round(luc * fps))} volume={to} />;
};

/** Nội suy theo mốc [giây, giá trị]; mềm hai đầu mỗi đoạn, hoặc chạy đều nếu `deu`. */
export const theoMoc = (giay: number, moc: readonly (readonly [number, number])[], deu = false) =>
  moc.length === 1 ? moc[0][1] : interpolate(giay, moc.map((m) => m[0]), moc.map((m) => m[1]), { ...KEP, easing: deu ? undefined : LIA });

export const so = (x: number, le = 0) => x.toFixed(le).replace(".", ",").replace(/\B(?=(\d{3})+(?!\d))(?<!,\d*)/g, ".");
