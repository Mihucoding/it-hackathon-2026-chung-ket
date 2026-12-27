import React from "react";
import { AbsoluteFill, Freeze, interpolate, OffthreadVideo, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { CHU, EM, Hien, MAU, theoMoc } from "./chung";

export type GocMay = readonly [giay: number, x: number, y: number, phongTo: number];
export type Vung = { x: number; y: number; w: number; h: number; tu: number; den: number; nhan?: string; duoi?: boolean };

/** Cảnh quay web thật trong khung. `thoiGian`: mốc [giây của cảnh, khung hình của clip]; `may`: nơi máy quay nhìn vào. */
export const KhungWeb: React.FC<{
  clip: string; thoiGian: readonly (readonly [number, number])[]; may?: readonly GocMay[]; vung?: readonly Vung[]; rong?: number; style?: React.CSSProperties;
}> = ({ clip, thoiGian, may = [[0, 0.5, 0.5, 1]], vung = [], rong = 1480, style }) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const s = f / fps;
  const cao = (rong * 9) / 16;
  const z = theoMoc(s, may.map((m) => [m[0], m[3]] as const));
  const kep = (tam: number, dai: number) => Math.min(0, Math.max(dai - dai * z, dai / 2 - tam * dai * z));
  const tx = kep(theoMoc(s, may.map((m) => [m[0], m[1]] as const)), rong);
  const ty = kep(theoMoc(s, may.map((m) => [m[0], m[2]] as const)), cao);
  const khung = Math.round(theoMoc(s, thoiGian, true));
  return (
    <div style={{ width: rong, height: cao, borderRadius: 18, overflow: "hidden", position: "relative", background: MAU.nen,
      boxShadow: "0 0 0 1px rgba(15,23,42,.10), 0 30px 70px -20px rgba(11,19,36,.38)", ...style }}>
      <div style={{ position: "absolute", width: rong, height: cao, transformOrigin: "0 0", translate: `${tx}px ${ty}px`, scale: String(z) }}>
        <Freeze frame={khung}>
          <OffthreadVideo muted src={staticFile(`clip/${clip}.mp4`)} style={{ width: "100%", height: "100%" }} />
        </Freeze>
        {vung.map((v, i) => {
          const k = interpolate(s, [v.tu, v.tu + 0.4, v.den - 0.25, v.den], [0, 1, 1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: EM });
          return (
            <div key={i} style={{ position: "absolute", left: v.x * rong, top: v.y * cao, width: v.w * rong, height: v.h * cao, opacity: k,
              border: `${4 / z}px solid ${MAU.chinh}`, borderRadius: 10 / z, boxShadow: "0 0 0 3000px rgba(11,19,36,.34)", overflow: "visible" }}>
              {v.nhan ? (
                <div style={{ position: "absolute", left: -4 / z, ...(v.duoi ? { top: `calc(100% + ${14 / z}px)` } : { bottom: `calc(100% + ${14 / z}px)` }),
                  background: MAU.chinh, color: "#fff", fontFamily: CHU, fontWeight: 600, fontSize: 32 / z, padding: `${8 / z}px ${20 / z}px`, borderRadius: 8 / z, whiteSpace: "nowrap" }}>
                  {v.nhan}
                </div>
              ) : null}
            </div>
          );
        })}
      </div>
    </div>
  );
};

/** Cảnh sáng: tiêu đề và một câu giải thích ở trên, khung web ở dưới. */
export const CanhWeb: React.FC<{ tieuDe: string; cau: string; ghiChu?: string; children: React.ReactNode }> = ({ tieuDe, cau, ghiChu, children }) => (
  <AbsoluteFill style={{ background: MAU.nen, fontFamily: CHU }}>
    <div style={{ position: "absolute", left: 220, right: 220, top: 46 }}>
      <Hien style={{ fontSize: 62, fontWeight: 700, color: MAU.chu, letterSpacing: "-0.02em", lineHeight: 1.2 }}>{tieuDe}</Hien>
      <Hien luc={0.2} style={{ fontSize: 33, fontWeight: 500, color: MAU.chuPhu, marginTop: 6, lineHeight: 1.35 }}>{cau}</Hien>
    </div>
    <Hien luc={0.1} dy={50} style={{ position: "absolute", left: 220, top: 200 }}>{children}</Hien>
    {ghiChu ? (
      <Hien luc={0.6} style={{ position: "absolute", right: 244, bottom: 72, background: "rgba(11,19,36,.9)", color: "#fff", fontSize: 26, fontWeight: 500, padding: "10px 22px", borderRadius: 10 }}>{ghiChu}</Hien>
    ) : null}
  </AbsoluteFill>
);
