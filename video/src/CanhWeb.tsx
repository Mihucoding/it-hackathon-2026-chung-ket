import { Coins, FolderOpen, Hand, ListChecks, Play, ShieldCheck } from "lucide-react";
import React from "react";
import { AbsoluteFill, Freeze, interpolate, interpolateColors, OffthreadVideo, staticFile } from "remotion";
import { chay, CHU, KEP, LE, LIA, MAU, so, theoMoc, Tieng, useGiay, VAO } from "./chung";
import mot from "./mot_lan.json";

// Cả phần này là MỘT lượt quay liền. Bảng dưới nối giây của cảnh với khung hình của lượt quay.
const M = mot.moc;
const GIO: readonly (readonly [number, number])[] = [
  [1.3, 0], [2.3, M.mo.bam0], [3.0, 78], [4.6, 94], [5.3, 111], [5.8, M.mo.cuoi],
  [6.5, M.bam.bam0], [7.0, M.chay.dau], [15.6, M.chay.cuoi],
  [18.7, M.chon.dau + 3], [19.7, M.chon.bam], [20.4, M.chon.ra + 18], [22.1, M.chon.cuoi - 16], [22.5, M.chon.cuoi],
  [23.4, M.sua.nhac], [25.1, M.sua.tha - 12], [25.35, M.sua.tha], [26.4, M.sua.tha + 14], [27.2, M.sua.bam2], [28.0, M.sua.khoa + 42], [28.7, M.sua.bam4], [30.0, M.sua.cuoi - 6], [30.8, M.sua.cuoi],
  [31.7, M.gia.bam0], [32.5, M.gia.mo], [33.1, M.gia.mo + 8], [33.7, M.gia.keo], [35.7, M.gia.keo + 92], [36.0, M.gia.keo + 100], [37.4, M.gia.cuoi],
  [38.2, M.kiem.dau + 58], [39.0, M.kiem.bam0], [39.7, M.kiem.mo], [40.5, M.kiem.mo + 10], [41.2, M.kiem.bam2], [41.6, M.kiem.loi], [44, M.kiem.cuoi],
];
// Máy quay: [giây, nhìn vào x, y (phần của khung web), phóng to]
const MAY: readonly (readonly [number, number, number, number])[] = [
  [1.0, 0.5, 0.5, 1], [2.1, 0.22, 0.24, 1.65], [2.4, 0.22, 0.24, 1.65], [3.3, 0.5, 0.42, 1.15], [5.2, 0.5, 0.42, 1.15], [6.3, 0.2, 0.8, 1.65], [6.8, 0.2, 0.8, 1.65],
  [8.2, 0.625, 0.36, 1.33], [14.4, 0.625, 0.36, 1.33], [15.8, 0.5, 0.5, 1], [18.3, 0.5, 0.5, 1], [19.5, 0.45, 0.27, 1.9], [21.6, 0.45, 0.27, 1.9],
  [23.0, 0.625, 0.68, 1.33], [30.6, 0.625, 0.68, 1.33], [31.5, 0.5, 0.3, 1.1], [32.0, 0.5, 0.3, 1.1], [33.4, 0.47, 0.3, 1.75], [37.2, 0.47, 0.3, 1.75],
  [38.6, 0.5, 0.35, 1.1], [39.2, 0.5, 0.35, 1.1], [40.4, 0.625, 0.42, 1.33], [41.9, 0.625, 0.42, 1.33], [43.0, 0.86, 0.5, 2.5],
];
export const WEB_DAI = 45;
const RONG = 1284, CAO = (RONG * 9) / 16, TRAI = 1920 - LE - RONG, TREN = (1080 - CAO) / 2;

const BAM = [M.mo.bam0, 111, M.bam.bam0, M.chon.bam, M.sua.nhac, M.sua.bam2, M.sua.bam4, M.gia.bam0, M.kiem.bam0, M.kiem.bam2]
  .map((f) => interpolate(f, GIO.map((g) => g[1]), GIO.map((g) => g[0]), KEP));

const VUNG = [
  { x: 0.007, y: 0.082, w: 0.236, h: 0.905, ten: "Đơn hàng", tx: 0.04, ty: 0.62 },
  { x: 0.251, y: 0.082, w: 0.742, h: 0.176, ten: "Con số", tx: 0.56, ty: 0.13 },
  { x: 0.251, y: 0.268, w: 0.742, h: 0.112, ten: "Phương án", tx: 0.54, ty: 0.288 },
  { x: 0.251, y: 0.545, w: 0.742, h: 0.442, ten: "Hình cắt", tx: 0.555, ty: 0.82 },
];

const CuaSo: React.FC = () => {
  const s = useGiay();
  const z = Math.exp(theoMoc(s, MAY.map((m) => [m[0], Math.log(m[3])] as const)));
  const kep = (tam: number, dai: number) => Math.min(0, Math.max(dai - dai * z, dai / 2 - tam * dai * z));
  const tx = kep(theoMoc(s, MAY.map((m) => [m[0], m[1]] as const)), RONG);
  const ty = kep(theoMoc(s, MAY.map((m) => [m[0], m[2]] as const)), CAO);
  const f = Math.min(mot.n - 1, theoMoc(s, GIO, true));
  // Con trỏ nằm giữa hai khung hình thì lấy vị trí ở giữa, nên luôn mượt
  const a = mot.c[Math.floor(f)], b = mot.c[Math.min(mot.n - 1, Math.floor(f) + 1)], u = f % 1;
  const px = ((a[0] + (b[0] - a[0]) * u) / 1600) * RONG * z + tx, py = ((a[1] + (b[1] - a[1]) * u) / 900) * CAO * z + ty;
  const nhan = BAM.reduce((m, t) => Math.max(m, interpolate(s, [t - 0.12, t, t + 0.2], [0, 1, 0], KEP)), 0);
  const vao = chay(s, 0, 1.3);
  return (
    <div style={{ position: "absolute", left: TRAI, top: TREN, width: RONG, height: CAO, perspective: 2200 }}>
      <div style={{ width: RONG, height: CAO, borderRadius: 20, overflow: "hidden", position: "relative", background: MAU.nen, opacity: Math.min(1, vao * 1.6),
        transform: `translateY(${(1 - vao) * 260}px) rotateX(${(1 - vao) * 22}deg) scale(${0.9 + 0.1 * vao})`, boxShadow: "0 0 0 1px rgba(15,23,42,.10), 0 40px 90px -24px rgba(11,19,36,.42)" }}>
        <div style={{ position: "absolute", width: RONG, height: CAO, transformOrigin: "0 0", transform: `translate(${tx}px, ${ty}px) scale(${z})` }}>
          <Freeze frame={Math.round(f)}>
            <OffthreadVideo muted src={staticFile("clip/mot_lan.mp4")} style={{ width: "100%", height: "100%" }} />
          </Freeze>
        </div>
        {VUNG.map((v, i) => {
          const k = chay(s, 15.9 + i * 0.35, 0.7) * (1 - chay(s, 18.1, 0.4, LIA));
          return (
            <React.Fragment key={v.ten}>
              <div style={{ position: "absolute", left: v.x * RONG, top: v.y * CAO, width: v.w * RONG, height: v.h * CAO, boxSizing: "border-box", border: `4px solid ${MAU.chinh}`, borderRadius: 12, background: "rgba(15,118,110,.13)", opacity: k, scale: String(1.06 - 0.06 * k) }} />
              <div style={{ position: "absolute", left: v.tx * RONG, top: v.ty * CAO, background: MAU.chinh, color: "#fff", fontWeight: 700, fontSize: 30, padding: "8px 20px", borderRadius: 10, opacity: k, translate: `0px ${(1 - k) * 16}px`, boxShadow: "0 8px 24px rgba(11,19,36,.3)" }}>{v.ten}</div>
            </React.Fragment>
          );
        })}
        {BAM.map((t) => {
          const k = interpolate(s, [t, t + 0.6], [0, 1], { ...KEP, easing: VAO });
          return s >= t && k < 1 ? <div key={t} style={{ position: "absolute", left: px - 50, top: py - 50, width: 100, height: 100, boxSizing: "border-box", borderRadius: 50, border: `5px solid ${MAU.chinh}`, opacity: 1 - k, scale: String(0.3 + k * 0.9) }} /> : null;
        })}
        <svg width={44} height={44} viewBox="0 0 24 24" style={{ position: "absolute", left: px - 9, top: py - 4, transformOrigin: "9px 4px", scale: String(1 - nhan * 0.18), opacity: chay(s, 1.0, 0.4), filter: "drop-shadow(0 3px 5px rgba(0,0,0,.4))" }}>
          <path d="M5 2l14 11.2-6.3.9 3.6 7-2.9 1.4-3.5-7L5 20z" fill="#0f172a" stroke="#fff" strokeWidth={1.5} strokeLinejoin="round" />
        </svg>
      </div>
    </div>
  );
};

const BUOC = [
  { ten: "Mở đơn", hinh: FolderOpen, tu: 0.6 },
  { ten: "Bấm chạy", hinh: Play, tu: 5.8 },
  { ten: "Chọn phương án", hinh: ListChecks, tu: 18.2 },
  { ten: "Chỉnh tay", hinh: Hand, tu: 22.4 },
  { ten: "Báo giá", hinh: Coins, tu: 31.0 },
  { ten: "Kiểm lỗi", hinh: ShieldCheck, tu: 38.0 },
];
const HANG = 74;

/** Số lớn bên trái, đổi theo đúng khung hình đang chiếu. */
const SoLon: React.FC<{ tu: number; den: number; so: React.ReactNode; phu: string; mau?: string }> = ({ tu, den, so: n, phu, mau = MAU.chu }) => {
  const s = useGiay();
  const k = chay(s, tu, 0.8), r = chay(s, den - 0.35, 0.35, LIA);
  if (s < tu || s > den) return null;
  return (
    <div style={{ position: "absolute", left: 0, bottom: 0, opacity: k * (1 - r), translate: `0px ${(1 - k) * 40 - r * 30}px` }}>
      <div style={{ fontSize: 78, fontWeight: 700, letterSpacing: "-0.04em", lineHeight: 1, color: mau, fontVariantNumeric: "tabular-nums", whiteSpace: "nowrap" }}>{n}</div>
      <div style={{ fontSize: 30, fontWeight: 500, color: MAU.chuPhu, marginTop: 16, whiteSpace: "nowrap" }}>{phu}</div>
    </div>
  );
};

export const CanhWeb: React.FC = () => {
  const s = useGiay();
  const f = theoMoc(s, GIO, true);
  const vt = theoMoc(s, BUOC.flatMap((b, i) => (i ? [[b.tu - 0.1, i - 1], [b.tu + 0.6, i]] : [[0, 0]]) as [number, number][]));
  // Số mét đổi nhanh trong 0,35 giây mỗi khi có bản tốt hơn
  const met = mot.met.reduce((v, [kh, m], i) => (i ? v + (m - mot.met[i - 1][1]) * interpolate(f, [kh, kh + 10], [0, 1], { ...KEP, easing: VAO }) : m), 0);
  const gia = mot.gia.reduce((v, [kh, g]) => (kh <= Math.round(f) ? g : v), mot.gia[0][1]); // đúng số đang hiện trên màn hình
  return (
    <AbsoluteFill style={{ fontFamily: CHU, color: MAU.chu }}>
      <div style={{ position: "absolute", left: LE, top: TREN, width: TRAI - LE - 60, height: CAO }}>
        <div style={{ position: "absolute", left: 0, right: 0, top: vt * HANG, height: 64, borderRadius: 16, background: MAU.chinh, opacity: chay(s, 0.6) }} />
        {BUOC.map(({ ten, hinh: Hinh, tu }, i) => {
          const k = chay(s, 0.2 + i * 0.08);
          const bat = Math.max(0, 1 - Math.abs(vt - i) * 1.6);
          const mau = interpolateColors(bat, [0, 1], [s > tu + 1 ? MAU.chinh : "#7b8aa0", "#ffffff"]);
          return (
            <div key={ten} style={{ position: "absolute", left: 20, top: i * HANG, height: 64, display: "flex", alignItems: "center", gap: 18, fontSize: 33, fontWeight: 600, color: mau, opacity: k, translate: `${(1 - k) * -60}px 0px`, whiteSpace: "nowrap" }}>
              <Hinh size={32} strokeWidth={2.2} />{ten}
            </div>
          );
        })}
        <SoLon tu={1.4} den={5.9} so={so(Math.round(530 * chay(s, 1.5, 1.2)))} phu="cái, 4 cỡ" />
        <SoLon tu={6.9} den={15.7} so={`${so(met, met > 700 ? 0 : 1)} m`} phu="vải cho cả đơn" mau={MAU.chinh} />
        <SoLon tu={15.8} den={18.4} so="89,78%" phu="vải thành sản phẩm" mau={MAU.chinh} />
        <SoLon tu={19.9} den={22.5} so="−0,49 tr" phu="đồng, bớt 1 bàn trải" mau={MAU.chinh} />
        <SoLon tu={23.0} den={27.6} so={<TuVe />} phu="Chồng nhau là tự về" />
        <SoLon tu={27.9} den={31.0} so={<Khoa />} phu="Khóa, rồi máy xếp lại" />
        <SoLon tu={32.5} den={37.6} so={`${so(gia)} đ`} phu={`vải ${so(Math.round((60 + ((gia - 78844) / 38007) * 30)) * 1000)} đ/m`} />
        <SoLon tu={41.5} den={46} so="0,05 mm" phu="cũng bị bắt" mau={MAU.loi} />
      </div>
      <CuaSo />
      <div style={{ position: "absolute", right: LE, top: TREN + CAO + 28, fontSize: 25, fontWeight: 500, color: MAU.chuPhu, opacity: chay(s, 7.4) * (1 - chay(s, 15.2, 0.5)) }}>Quay thật 88 giây trên máy 4 nhân, tua nhanh</div>
      <div style={{ position: "absolute", right: LE, top: TREN + CAO + 28, fontSize: 25, fontWeight: 500, color: MAU.chuPhu, opacity: chay(s, 19.9) * (1 - chay(s, 22, 0.5)) }}>Theo giá mẫu: vải 60.000 đ/m, 500.000 đ mỗi bàn</div>
      {BAM.map((t) => <Tieng key={t} ten="bam" luc={t} to={0.8} />)}
      {mot.met.slice(1).map(([kh]) => interpolate(kh, GIO.map((g) => g[1]), GIO.map((g) => g[0]), KEP)).filter((t, i, m) => !i || t - m[i - 1] > 0.35).map((t, i) => <Tieng key={`m${t}`} ten="giam" luc={t} to={i ? 0.4 : 0.8} />)}
      {VUNG.map((v, i) => <Tieng key={v.ten} ten="hien" luc={15.9 + i * 0.35} to={0.6} />)}
      <Tieng ten="dat_yeu_cau" luc={15.4} to={0.7} />
      <Tieng ten="loi" luc={25.2} to={0.8} />
      <Tieng ten="dat_yeu_cau" luc={29.6} to={0.6} />
      <Tieng ten="loi" luc={41.5} />
    </AbsoluteFill>
  );
};

/** Mảnh rập chồng lên mảnh khác rồi tự trượt về. */
const TuVe: React.FC = () => {
  const s = useGiay();
  const k = theoMoc(s, [[23.5, 0], [25.0, 1], [25.3, 1], [25.9, 0]]);
  return (
    <svg width={250} height={110} viewBox="0 0 250 110" style={{ display: "block", overflow: "visible" }}>
      <rect x={4} y={14} width={104} height={82} rx={12} fill="#257de0" />
      <rect x={124 - k * 50} y={14} width={104} height={82} rx={12} fill={interpolateColors(k, [0, 1], ["#00b894", "#dc2626"])} opacity={0.92} />
    </svg>
  );
};
const Khoa: React.FC = () => {
  const s = useGiay();
  const k = chay(s, 28.1, 0.5);
  return (
    <svg width={110} height={110} viewBox="0 0 24 24" fill="none" stroke={MAU.chinh} strokeWidth={2.2} strokeLinecap="round" strokeLinejoin="round" style={{ display: "block", overflow: "visible" }}>
      <rect x={3} y={11} width={18} height={11} rx={2.5} fill={MAU.bacHaNhat} />
      <path d="M7 11V7a5 5 0 0 1 10 0v4" transform={`translate(0 ${(1 - k) * -4})`} />
      <circle cx={12} cy={16.5} r={1.2} fill={MAU.chinh} />
    </svg>
  );
};
