import { AlertTriangle, Banknote, Calculator, ClipboardList, Download, FileInput, FileText, FolderOpen, Hand, Handshake, Layers, ListChecks, Lock, type LucideIcon, Monitor, PencilRuler, Puzzle, Ruler, Scissors, Server, ShieldCheck, Shirt, Tag, WandSparkles, WifiOff, ZoomIn } from "lucide-react";
import React from "react";
import { AbsoluteFill, interpolateColors } from "remotion";
import { chay, CHU, Hien, LE, LIA, MAU, MAU_CO, so, theoMoc, Tieng, useGiay } from "./chung";
import { lucDat, SO_MANH, SoDo, TY_LE } from "./SoDo";

const RONG = 1920 - LE * 2;
const CO = ["S", "M", "L", "XL"];

const TieuDe: React.FC<{ children: React.ReactNode; toi?: boolean; luc?: number }> = ({ children, toi, luc = 0.1 }) => (
  <Hien luc={luc} style={{ position: "absolute", left: LE, top: 88, fontSize: 76, fontWeight: 700, letterSpacing: "-0.03em", lineHeight: 1.15, color: toi ? "#fff" : MAU.chu }}>{children}</Hien>
);

/** Biểu tượng tự vẽ nét. */
const Net: React.FC<{ hinh: LucideIcon; luc: number; co: number; mau: string }> = ({ hinh: Hinh, luc, co, mau }) => (
  <Hinh size={co} color={mau} strokeWidth={1.7} style={{ strokeDasharray: 70, strokeDashoffset: 70 * (1 - chay(useGiay(), luc, 1.1, LIA)), display: "block" }} />
);

// ───────── 1. Mở đầu ─────────
export const MoDau: React.FC = () => {
  const s = useGiay();
  const trai = chay(s, 0.1, 1.6, LIA);
  const doi = chay(s, 5.0, 0.7, LIA), ten = chay(s, 5.35, 0.9);
  const cao = RONG * TY_LE, tren = 1080 - 150 - cao;
  const chu = { position: "absolute", left: LE, top: 170, fontSize: 118, fontWeight: 700, letterSpacing: "-0.035em", lineHeight: 1.12 } as const;
  return (
    <AbsoluteFill style={{ fontFamily: CHU, color: "#fff" }}>
      <Hien luc={0.3} style={{ ...chu, opacity: chay(s, 0.3) * (1 - doi), translate: `0px ${(1 - chay(s, 0.3)) * 40 - doi * 50}px` }}>Một đơn, 530 cái.<br />Xếp sao cho đỡ tốn vải?</Hien>
      <div style={{ ...chu, opacity: ten, translate: `0px ${(1 - ten) * 50}px` }}>Chia đơn và giác<br />sơ đồ tự động</div>
      <div style={{ position: "absolute", left: LE, top: 96, fontSize: 32, fontWeight: 600, color: MAU.bacHa, opacity: ten }}>KenKyuusha, IT Hackathon 2026</div>
      <div style={{ position: "absolute", left: LE, top: tren, width: RONG, height: cao, background: "#f8fafc", borderRadius: 6, clipPath: `inset(0 ${(1 - trai) * 100}% 0 0)` }} />
      {/* cuộn vải lăn ra */}
      <div style={{ position: "absolute", left: LE + RONG * trai - 26, top: tren - 14, width: 52, height: cao + 28, borderRadius: 26, background: `repeating-linear-gradient(90deg,#dfe7f0 0 6px,#c3cfdd 6px 9px)`, backgroundPositionX: trai * 400, opacity: chay(s, 0.1, 0.3) * (1 - chay(s, 1.7, 0.4)), boxShadow: "0 12px 40px rgba(0,0,0,.45)" }} />
      <div style={{ position: "absolute", left: LE, top: tren }}><SoDo rong={RONG} batDau={1.95} trong={2.8} raLuc={7.7} vai={false} /></div>
      <Tieng ten="luot" luc={0.3} />
      {[0, 7, 16, 28, 42, 58, 76, 96, SO_MANH - 1].map((i) => <Tieng key={i} ten="dat" luc={lucDat(i, 1.95, 2.8)} to={0.5} />)}
      <Tieng ten="dat_yeu_cau" luc={5.3} to={0.6} />
    </AbsoluteFill>
  );
};

// ───────── 2. Ba việc khó ─────────
const O = 544;
const The: React.FC<{ i: number; ten: string; children: React.ReactNode }> = ({ i, ten, children }) => {
  const k = chay(useGiay(), 0.1 + i * 0.14, 1.1);
  return (
    <div style={{ position: "absolute", left: LE + i * (O + 48), top: 244, width: O, opacity: k, translate: `0px ${(1 - k) * 90}px` }}>
      <div style={{ height: 580, borderRadius: 28, background: MAU.trang, overflow: "hidden", position: "relative", boxShadow: "0 24px 60px -28px rgba(11,19,36,.35)" }}><div style={{ position: "absolute", left: 0, top: 40 }}>{children}</div></div>
      <div style={{ fontSize: 48, fontWeight: 700, letterSpacing: "-0.02em", marginTop: 34 }}>{ten}</div>
    </div>
  );
};

const AO = "M20.4 3.5 16 2a4 4 0 0 1-8 0L3.6 3.5a2 2 0 0 0-1.3 2.2l.6 3.5a1 1 0 0 0 1 .8H6v10c0 1.1.9 2 2 2h8a2 2 0 0 0 2-2V10h2.1a1 1 0 0 0 1-.8l.6-3.5a2 2 0 0 0-1.3-2.2z";
const ChiaDon: React.FC = () => {
  const s = useGiay();
  return (
    <svg width={O} height={500}>
      {[0, 1, 2].map((n) => {
        const k = chay(s, 1.5 + n * 0.2);
        return <rect key={n} x={46} y={44 + n * 142} width={452} height={126} rx={18} fill="#eef2f6" stroke="#cbd5e1" strokeWidth={3} strokeDasharray="10 10" opacity={k} />;
      })}
      {Array.from({ length: 18 }, (_, i) => {
        const n = i % 3, c = Math.floor(i / 3);
        const k = chay(s, 1.9 + ((i * 7) % 18) * 0.09, 1.1, LIA);
        const x0 = 40 + ((i * 173) % 420), y0 = 40 + ((i * 131) % 380), g0 = ((i * 53) % 70) - 35;
        const x1 = 62 + c * 70, y1 = 74 + n * 142;
        const tha = Math.sin(s * 1.6 + i) * 6 * (1 - k);
        const vao = chay(s, 0.15 + i * 0.03, 0.7);
        return <g key={i} transform={`translate(${x0 + (x1 - x0) * k} ${y0 + (y1 - y0) * k + tha}) rotate(${g0 * (1 - k)} 33 33) scale(${2.75 * vao})`}><path d={AO} fill={MAU_CO[CO[(i * 5 + n) % 4]]} /></g>;
      })}
    </svg>
  );
};

const EpSat: React.FC = () => {
  const s = useGiay();
  const k = theoMoc(s, [[2.0, 0], [3.4, 0.55], [3.8, 0.55], [5.0, 0.82], [5.4, 0.82], [6.4, 1]]);
  const W = 1500, cuoi = 400, gian = 1.075 - 0.075 * k, mep = cuoi + W * (gian - 1);
  return (
    <>
      <div style={{ position: "absolute", left: cuoi - W, top: 82 }}><SoDo rong={W} tinh gian={gian} /></div>
      <svg width={O} height={500} style={{ position: "absolute", inset: 0 }}>
        <rect x={mep} y={82} width={Math.max(0, cuoi + W * 0.075 - mep)} height={W * TY_LE} fill={MAU.bacHaNhat} />
        <path d={`M${mep} 60V${82 + W * TY_LE + 22}`} stroke={MAU.chinh} strokeWidth={7} strokeLinecap="round" />
        <path d={`M${mep + 96} 430H${mep + 22}m18 -16l-18 16l18 16`} stroke={MAU.chinh} strokeWidth={7} fill="none" strokeLinecap="round" strokeLinejoin="round" opacity={chay(s, 1.8, 0.5) * (0.65 + 0.35 * Math.sin(s * 5))} />
        <path d={`M30 430H${mep - 22}`} stroke="#cbd5e1" strokeWidth={7} strokeLinecap="round" />
      </svg>
    </>
  );
};

const SoiLoi: React.FC = () => {
  const s = useGiay();
  const x = theoMoc(s, [[1.6, 90], [2.8, 400], [3.0, 400], [4.2, 272]]), y = theoMoc(s, [[1.6, 380], [2.8, 150], [3.0, 150], [4.2, 246]]);
  const nhap = 1 + 0.05 * Math.sin(Math.max(0, s - 4.3) * 5);
  const a = "M-20 -60 H262 V300 C262 340 240 350 230 560 H-20 Z", b = "M564 -60 H262 V300 C262 340 240 350 230 560 H564 Z";
  return (
    <svg width={O} height={500} style={{ overflow: "visible" }}>
      <defs><clipPath id="kinh"><circle cx={x} cy={y} r={118 * nhap} /></clipPath></defs>
      <path d={a} fill="#257de0" /><path d={b} fill="#00b894" />
      <path d="M262 -60 V300 C262 340 240 350 230 560" stroke="#0b1324" strokeWidth={2} fill="none" />
      <g clipPath="url(#kinh)">
        <g transform={`translate(${x} ${y}) scale(2.4) translate(${-x} ${-y})`}>
          <path d={a} fill="#257de0" /><path d={b} fill="#00b894" />
          <path d="M262 150 V300 C262 330 246 345 240 380 L256 340 Q276 300 268 230 Z" fill={MAU.loi} />
        </g>
      </g>
      <path d={`M${x + 86} ${y + 86}l70 70`} stroke="#0b1324" strokeWidth={26} strokeLinecap="round" />
      <circle cx={x} cy={y} r={118 * nhap} fill="none" stroke="#0b1324" strokeWidth={13} />
    </svg>
  );
};

export const BaViec: React.FC = () => (
  <AbsoluteFill style={{ fontFamily: CHU, color: MAU.chu }}>
    <TieuDe>Ba việc khó, để máy lo</TieuDe>
    <The i={0} ten="Chia đơn"><ChiaDon /></The>
    <The i={1} ten="Xếp cho kín vải"><EpSat /></The>
    <The i={2} ten="Soi mảnh chồng nhau"><SoiLoi /></The>
    {[0, 1, 2].map((i) => <Tieng key={i} ten="hien" luc={0.5 + i * 0.18} to={0.6} />)}
    {[2.4, 2.9, 3.4].map((t) => <Tieng key={t} ten="dat" luc={t} to={0.4} />)}
    <Tieng ten="loi" luc={4.2} to={0.6} />
  </AbsoluteFill>
);

// ───────── 4. Vai trò ─────────
type Viec = readonly [LucideIcon, string];
const VAI: readonly (readonly [string, LucideIcon, Viec, Viec, Viec])[] = [
  ["Lập kế hoạch", ClipboardList, [FolderOpen, "Mở đơn"], [Ruler, "Nhập giới hạn bàn"], [ListChecks, "Chọn phương án"]],
  ["Giác sơ đồ", PencilRuler, [Hand, "Kéo, xoay mảnh"], [Lock, "Khóa mảnh ưng ý"], [WandSparkles, "Máy xếp phần còn lại"]],
  ["Báo giá", Calculator, [Tag, "Nhập giá vải"], [Banknote, "Xem giá vốn"], [Handshake, "Thử giá khách muốn"]],
  ["Kiểm tra", ShieldCheck, [FileInput, "Thả file vào"], [AlertTriangle, "Xem chỗ lỗi"], [ZoomIn, "Phóng to để soi"]],
  ["Tổ cắt", Scissors, [FileText, "Nhận báo cáo"], [Download, "Tải file máy cắt"], [Layers, "Trải vải và cắt"]],
];
const NHIP = 2.35, DAU = 0.9;

export const VaiTro: React.FC = () => {
  const s = useGiay();
  const vt = theoMoc(s, VAI.flatMap((_, i) => (i ? [[DAU + i * NHIP - 0.35, i - 1], [DAU + i * NHIP + 0.45, i]] : [[0, 0]]) as [number, number][]));
  const buoc = RONG / VAI.length, tam = (i: number) => buoc * (i + 0.5);
  return (
    <AbsoluteFill style={{ fontFamily: CHU, color: MAU.chu }}>
      <TieuDe>Ai cũng chỉ cần ba bước</TieuDe>
      <div style={{ position: "absolute", left: LE, top: 250, width: RONG }}>
        <div style={{ position: "absolute", left: tam(0), top: 58, width: tam(4) - tam(0), height: 6, borderRadius: 3, background: "#cfd8e3" }} />
        <div style={{ position: "absolute", left: tam(0), top: 58, width: (tam(4) - tam(0)) * (vt / 4), height: 6, borderRadius: 3, background: MAU.chinh }} />
        {VAI.map(([ten, Hinh], i) => {
          const bat = Math.max(0, 1 - Math.abs(vt - i) * 1.5), qua = vt > i ? 1 : 0, k = chay(s, 0.1 + i * 0.07);
          return (
            <div key={ten} style={{ position: "absolute", left: tam(i) - 160, width: 320, textAlign: "center", opacity: k, scale: String(0.7 + 0.3 * k) }}>
              <div style={{ width: 122, height: 122, margin: "0 auto", borderRadius: 61, display: "grid", placeItems: "center", scale: String(0.84 + 0.2 * bat), background: interpolateColors(Math.max(bat, qua * 0.25), [0, 0.25, 1], ["#ffffff", MAU.bacHaNhat, MAU.chinh]), boxShadow: `0 0 0 ${5 + 7 * bat}px ${MAU.nen}, 0 14px 34px -8px rgba(11,19,36,.35)` }}>
                <Hinh size={56} strokeWidth={1.9} color={bat > 0.5 ? "#fff" : MAU.chinh} />
              </div>
              <div style={{ marginTop: 20, fontSize: 32, fontWeight: 700, color: interpolateColors(bat, [0, 1], ["#7b8aa0", MAU.chu]) }}>{ten}</div>
            </div>
          );
        })}
      </div>
      {/* Dải thẻ trượt ngang */}
      <div style={{ position: "absolute", left: 0, top: 540, width: 1920, height: 440, overflow: "hidden" }}>
        {VAI.map(([ten, , ...viec], i) => {
          const lech = i - vt, luc = DAU + i * NHIP;
          if (Math.abs(lech) >= 1) return null;
          return viec.map(([Hinh, chu], j) => {
            const O3 = (RONG - 2 * 72) / 3;
            const k = i ? 1 : chay(s, 0.3 + j * 0.1);
            // thẻ sau trượt trễ hơn thẻ trước một chút
            const x = LE + j * (O3 + 72) + Math.sign(lech) * Math.pow(Math.abs(lech), 1 + (lech > 0 ? -0.12 * j : -0.12 * (2 - j))) * 1980;
            return (
              <React.Fragment key={ten + chu}>
                <div style={{ position: "absolute", left: x, top: 30 + (1 - k) * 70, opacity: k, width: O3, height: 350, borderRadius: 28, background: MAU.trang, boxShadow: "0 24px 60px -28px rgba(11,19,36,.35)", display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", gap: 34 }}>
                  <Net hinh={Hinh} luc={(i ? luc - 0.1 : 0.45) + j * 0.32} co={138} mau={MAU.chinh} />
                  <div style={{ fontSize: 40, fontWeight: 600 }}>{chu}</div>
                </div>
                {j < 2 ? (
                  <svg width={40} height={40} viewBox="0 0 40 40" style={{ position: "absolute", left: x + O3 + 16, top: 186, opacity: chay(s, (i ? luc : 0.7) + j * 0.32, 0.5) }}><path d="M10 6l15 14l-15 14" fill="none" stroke={MAU.chinh} strokeWidth={6} strokeLinecap="round" strokeLinejoin="round" /></svg>
                ) : null}
              </React.Fragment>
            );
          });
        })}
      </div>
      {VAI.map((_, i) => (i ? <Tieng key={i} ten="luot" luc={DAU + i * NHIP - 0.25} to={0.6} /> : null))}
      {VAI.flatMap((_, i) => [0, 1, 2].map((j) => <Tieng key={`${i}${j}`} ten="hien" luc={DAU + i * NHIP + 0.1 + j * 0.32} to={0.35} />))}
    </AbsoluteFill>
  );
};

// ───────── 5. Bên trong ─────────
const KHOI: readonly (readonly [string, LucideIcon, string])[] = [
  ["Trang web", Monitor, "JavaScript"], ["Máy chủ", Server, "Python"], ["Chia đơn", Shirt, "OR-Tools"], ["Xếp mảnh", Puzzle, "C++"], ["Kiểm lại", ShieldCheck, "Python"],
];
export const BenTrong: React.FC = () => {
  const s = useGiay();
  const W = 232, X = (i: number) => 88 + i * 326, Y = 150, H = 250, G = Y + H / 2;
  const khung = chay(s, 0, 1.4, LIA), DAI = 4700;
  const vong = `M${X(3) + W / 2} ${Y + H + 8} C${X(3) + W / 2} ${Y + H + 110} ${X(2) + W / 2} ${Y + H + 110} ${X(2) + W / 2} ${Y + H + 14}`;
  const kv = chay(s, 3.6, 0.9, LIA);
  return (
    <AbsoluteFill style={{ fontFamily: CHU, color: "#fff" }}>
      <TieuDe toi>Chạy ngay trên máy của xưởng</TieuDe>
      <svg width={RONG} height={700} style={{ position: "absolute", left: LE, top: 250, overflow: "visible" }}>
        <rect x={3} y={3} width={RONG - 6} height={590} rx={36} fill="rgba(255,255,255,.035)" stroke="#33445f" strokeWidth={5} strokeDasharray={DAI} strokeDashoffset={DAI * (1 - khung)} />
        <path d={`M${RONG / 2 - 170} 660H${RONG / 2 + 170}M${RONG / 2} 596V655`} stroke="#33445f" strokeWidth={12} strokeLinecap="round" opacity={chay(s, 1.3)} />
        {[0, 1, 2, 3].map((i) => {
          const a = X(i) + W + 12, b = X(i + 1) - 12, k = chay(s, 1.0 + i * 0.3, 0.6, LIA);
          return (
            <g key={i}>
              <path d={`M${a} ${G}H${a + (b - a) * k}`} stroke="#33445f" strokeWidth={5} strokeLinecap="round" opacity={Math.min(1, k * 20)} />
              {[0, 0.5].map((l) => { const u = (s * 0.9 + l + i * 0.25) % 1; return s > 2.4 + i * 0.3 ? <circle key={l} cx={a + (b - a) * u} cy={G} r={8} fill={MAU.bacHa} opacity={Math.sin(u * Math.PI)} /> : null; })}
            </g>
          );
        })}
        <path d={vong} fill="none" stroke={MAU.bacHa} strokeWidth={5} strokeLinecap="round" strokeDasharray={440} strokeDashoffset={440 * (1 - kv)} />
        <path d={`M${X(2) + W / 2 - 14} ${Y + H + 28}l14 -16l14 16`} fill="none" stroke={MAU.bacHa} strokeWidth={5} strokeLinecap="round" strokeLinejoin="round" opacity={chay(s, 4.3, 0.3)} />
      </svg>
      {KHOI.map(([ten, Hinh, bang], i) => {
        const k = chay(s, 0.4 + i * 0.3, 1), chinh = i === 2 || i === 3;
        const tho = chinh ? 1 + 0.018 * Math.sin(s * 4 + i * Math.PI) * chay(s, 4) : 1;
        return (
          <div key={ten} style={{ position: "absolute", left: LE + X(i), top: 250 + Y, width: W, height: H, borderRadius: 26, background: chinh ? MAU.chinh : MAU.demNhat, opacity: k, translate: `0px ${(1 - k) * 60}px`, scale: String(tho), display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", gap: 14 }}>
            <Net hinh={Hinh} luc={0.6 + i * 0.3} co={92} mau={chinh ? "#fff" : MAU.bacHa} />
            <div style={{ fontSize: 36, fontWeight: 700 }}>{ten}</div>
            <div style={{ fontSize: 26, fontWeight: 500, color: chinh ? MAU.bacHaNhat : MAU.chuPhuToi, marginTop: -8 }}>{bang}</div>
          </div>
        );
      })}
      <Hien luc={4.2} style={{ position: "absolute", left: LE + X(2), width: X(3) + W - X(2), top: 250 + Y + H + 104, textAlign: "center", fontSize: 32, fontWeight: 600, color: MAU.bacHa }}>Thử đi thử lại đến khi tốt hơn</Hien>
      <Hien luc={5.6} style={{ position: "absolute", right: LE, top: 104, display: "flex", alignItems: "center", gap: 18, fontSize: 38, fontWeight: 600, color: MAU.bacHa }}><WifiOff size={44} />Không cần mạng</Hien>
      {KHOI.map((_, i) => <Tieng key={i} ten="hien" luc={0.5 + i * 0.3} to={0.6} />)}
      <Tieng ten="giam" luc={3.7} to={0.6} />
      <Tieng ten="dat_yeu_cau" luc={5.6} to={0.6} />
    </AbsoluteFill>
  );
};

// ───────── 6. Mở rộng ─────────
const OR = 544, OC = 290;
const Soc: React.FC<{ s: number }> = ({ s }) => {
  const d = theoMoc(s, [[1.0, 26], [2.2, 0]]);
  const ke = (x: number, w: number, dy: number, id: string) => (
    <g><defs><clipPath id={id}><path d={`M${x} 40h${w}v170q-${w / 2} 40 -${w} 0z`} /></clipPath></defs>
      <g clipPath={`url(#${id})`}><rect x={x} y={0} width={w} height={290} fill="#dbeafe" />{Array.from({ length: 9 }, (_, i) => <rect key={i} x={x} y={i * 52 - 60 + dy} width={w} height={20} fill="#257de0" />)}</g>
      <path d={`M${x} 40h${w}v170q-${w / 2} 40 -${w} 0z`} fill="none" stroke="#0b1324" strokeWidth={4} /></g>
  );
  return <>{ke(96, 168, 0, "s1")}{ke(280, 168, d, "s2")}</>;
};
const Ne: React.FC<{ s: number }> = ({ s }) => {
  const k = theoMoc(s, [[1.5, 0], [2.6, 1]]);
  return (
    <>
      <rect x={40} y={50} width={464} height={190} rx={8} fill="#eef2f6" />
      <path d="M186 96q34 -22 62 6t18 62q-22 36 -64 22t-44 -44t28 -46z" fill={MAU.loi} opacity={0.85} />
      <path d={`M${120 + k * 168} 74h160l20 62l-24 82h-150l-12 -60z`} fill="#00b894" stroke="#0b1324" strokeWidth={4} opacity={0.93} />
    </>
  );
};
const Noi: React.FC<{ s: number }> = ({ s }) => {
  const k = theoMoc(s, [[0.8, 0], [2.2, 1]]), d = (1 - k) * 90;
  return (
    <>
      <rect x={40 - d} y={80} width={250} height={130} fill="#5fa8a0" /><rect x={256 + d} y={80} width={250} height={130} fill="#f2a600" opacity={0.88} />
      <rect x={22 - d} y={66} width={44} height={158} rx={22} fill="#0f766e" /><rect x={480 + d} y={66} width={44} height={158} rx={22} fill="#b77d00" />
      <path d="M273 44V246" stroke="#0b1324" strokeWidth={5} strokeDasharray="12 10" opacity={chay(s, 2.1, 0.5)} />
    </>
  );
};
const Dao: React.FC<{ s: number }> = ({ s }) => {
  const o = [[60, 40], [330, 40], [60, 170], [330, 170]], c = o.map(([x, y]) => [x + 77, y + 40]);
  const xa = [0, 3, 1, 2, 0].map((i) => c[i].join(",")).join(" "), gan = [0, 1, 3, 2].map((i) => c[i].join(",")).join(" ");
  const k = chay(s, 0.8, 1.1, LIA), t = chay(s, 2.2, 0.4), g = chay(s, 2.4, 1.1, LIA);
  return (
    <>
      {o.map(([x, y], i) => <rect key={i} x={x} y={y} width={154} height={80} rx={12} fill={["#257de0", "#f47230", "#00b894", "#f2a600"][i]} />)}
      <polyline points={xa} fill="none" stroke={MAU.loi} strokeWidth={6} strokeLinejoin="round" strokeDasharray={1300} strokeDashoffset={1300 * (1 - k)} opacity={1 - t} />
      <polyline points={gan} fill="none" stroke="#0b1324" strokeWidth={7} strokeLinejoin="round" strokeLinecap="round" strokeDasharray={700} strokeDashoffset={700 * (1 - g)} />
    </>
  );
};
const Cuon: React.FC<{ s: number }> = ({ s }) => (
  <>
    {["#257de0", "#f47230", "#0f766e"].map((m, i) => {
      const k = chay(s, 0.6 + i * 0.25, 1.2);
      return <g key={m} transform={`translate(${(1 - k) * -420} ${52 + i * 68})`}><rect x={50} y={0} width={60 + 380 * chay(s, 1.3 + i * 0.25, 1.1, LIA)} height={52} fill={m} opacity={0.28} /><rect x={36} y={0} width={74} height={52} rx={12} fill={m} /><circle cx={73} cy={26} r={13} fill="#fff" /><path d="M73 26V13" stroke={m} strokeWidth={4} transform={`rotate(${s * 220} 73 26)`} /></g>;
    })}
  </>
);
const Nhan: React.FC<{ s: number }> = ({ s }) => (
  <>
    {["DXF", "ERP"].map((c, i) => {
      const k = chay(s, 0.6 + i * 0.2), d = chay(s, 1.6 + i * 0.5, 0.9, LIA);
      return <g key={c} opacity={k * (1 - Math.max(0, d - 0.75) * 4)} transform={`translate(${60 + d * 260} ${(i ? 158 : 44) + d * (i ? -56 : 58)}) scale(${1 - d * 0.35})`}><path d="M0 0h94l30 30v62H0z" fill="#fff" stroke="#0b1324" strokeWidth={4} strokeLinejoin="round" /><text x={62} y={64} textAnchor="middle" fontFamily={CHU} fontWeight={700} fontSize={32} fill={MAU.chinh}>{c}</text></g>;
    })}
    <g transform={`translate(${chay(s, 2.6, 0.9, LIA) * -135} 0)`}><rect x={318} y={62} width={178} height={128} rx={16} fill={MAU.chinh} /><path d="M362 222h90M407 192v28" stroke={MAU.chinh} strokeWidth={10} strokeLinecap="round" />
    <path d="M374 128l24 24l44 -48" fill="none" stroke="#fff" strokeWidth={12} strokeLinecap="round" strokeLinejoin="round" strokeDasharray={110} strokeDashoffset={110 * (1 - chay(s, 3.1, 0.7, LIA))} opacity={chay(s, 3.1, 0.1)} /></g>
  </>
);
const THEM: readonly (readonly [string, React.FC<{ s: number }>])[] = [["Canh sọc vải", Soc], ["Né chỗ vải lỗi", Ne], ["Nối cuộn vải", Noi], ["Dao đi đường ngắn", Dao], ["Nhiều loại vải", Cuon], ["Nhận DXF và ERP", Nhan]];

export const MoRong: React.FC = () => {
  const s = useGiay();
  return (
    <AbsoluteFill style={{ fontFamily: CHU, color: MAU.chu }}>
      <TieuDe>Còn làm được nhiều hơn</TieuDe>
      {THEM.map(([ten, Ve], i) => {
        const luc = 0.15 + i * 0.28, k = chay(s, luc, 1);
        return (
          <div key={ten} style={{ position: "absolute", left: LE + (i % 3) * (OR + 48), top: 232 + Math.floor(i / 3) * 394, width: OR, height: 362, borderRadius: 28, background: MAU.trang, overflow: "hidden", opacity: k, translate: `0px ${(1 - k) * 80}px`, boxShadow: "0 24px 60px -28px rgba(11,19,36,.35)" }}>
            <svg width={OR} height={OC} style={{ display: "block" }}><Ve s={s - luc} /></svg>
            <div style={{ position: "absolute", left: 32, bottom: 20, fontSize: 36, fontWeight: 700, letterSpacing: "-0.01em" }}>{ten}</div>
          </div>
        );
      })}
      {THEM.map((_, i) => <Tieng key={i} ten="hien" luc={0.2 + i * 0.28} to={0.5} />)}
      {THEM.map((_, i) => <Tieng key={`d${i}`} ten="dat" luc={2.5 + i * 0.4} to={0.35} />)}
    </AbsoluteFill>
  );
};

// ───────── 7. Kết quả ─────────
// Đội đo: máy 32 luồng, 10 phút mỗi đơn, chế độ mỗi bộ một chiều
const DO = [["dev3-105-pcs", 96.26], ["Z80252", 92.23], ["IN51", 91.73], ["282626", 91.6], ["44720", 91.32], ["54304", 90.35], ["PPJ-QJM-002", 89.4], ["232161", 88.66], ["V3207-BLUE", 87.3], ["228", 86.56], ["9968", 86.2]] as const;

export const KetQua: React.FC = () => {
  const s = useGiay();
  const k0 = chay(s, 0.2, 1.8);
  return (
    <AbsoluteFill style={{ fontFamily: CHU, color: MAU.chu }}>
      <TieuDe>Đơn nào cũng dùng trên 86% vải</TieuDe>
      <div style={{ position: "absolute", left: LE, top: 270, width: 560, height: 700 }}>
        <Hien luc={0.15} style={{ fontSize: 40, fontWeight: 600, color: MAU.chuPhu }}>Đơn 44720</Hien>
        <div style={{ fontSize: 168, fontWeight: 700, letterSpacing: "-0.05em", lineHeight: 1.05, color: MAU.chinh, fontVariantNumeric: "tabular-nums", opacity: chay(s, 0.15), marginLeft: -6 }}>{so(91.32 * k0, 2)}%</div>
        <Hien luc={0.25} style={{ position: "relative", marginTop: 44, width: 560, height: 210, borderRadius: 20, overflow: "hidden", background: "#cfd8e3" }}>
          <div style={{ position: "absolute", inset: 0, clipPath: `inset(0 ${100 - 91.32 * k0}% 0 0)`, background: MAU.chinh }} />
          <div style={{ position: "absolute", left: 32, bottom: 24, color: "#fff", fontSize: 34, fontWeight: 600, opacity: chay(s, 1.3) }}>Thành sản phẩm</div>
        </Hien>
        <Hien luc={2.0} style={{ textAlign: "right", fontSize: 32, fontWeight: 600, color: MAU.chuPhu, marginTop: 14 }}>Bỏ đi</Hien>
        <Hien luc={1.2} style={{ position: "absolute", left: 0, bottom: 0, fontSize: 28, fontWeight: 500, color: MAU.chuPhu }}>32 luồng, 10 phút, mỗi bộ một chiều</Hien>
      </div>
      <div style={{ position: "absolute", left: 780, right: LE, top: 262 }}>
        {DO.map(([ten, hs], i) => {
          const luc = 0.25 + i * 0.07, k = chay(s, luc, 1.4), chinh = ten === "44720";
          return (
            <div key={ten} style={{ display: "grid", gridTemplateColumns: "236px 1fr 132px", alignItems: "center", height: 65, fontSize: 30, fontWeight: chinh ? 700 : 500, opacity: chay(s, luc - 0.2, 0.6) }}>
              <div>{ten}</div>
              <div style={{ height: 34, background: "#cfd8e3", borderRadius: 6, overflow: "hidden" }}><div style={{ width: `${hs * k}%`, height: "100%", borderRadius: 4, background: chinh ? MAU.chinh : "#5fa8a0" }} /></div>
              <div style={{ textAlign: "right", fontVariantNumeric: "tabular-nums" }}>{so(hs * k, 2)}%</div>
            </div>
          );
        })}
      </div>
      <Tieng ten="luot" luc={0.6} to={0.8} />
      <Tieng ten="dat_yeu_cau" luc={2.2} to={0.7} />
    </AbsoluteFill>
  );
};

// ───────── 8. Kết ─────────
export const Ket: React.FC = () => {
  const cao = RONG * TY_LE;
  return (
    <AbsoluteFill style={{ fontFamily: CHU, color: "#fff" }}>
      <Hien luc={0.3} dy={50} style={{ position: "absolute", left: LE, top: 170, fontSize: 132, fontWeight: 700, letterSpacing: "-0.035em", lineHeight: 1.12 }}>Đỡ tốn vải.<br />Cắt đúng đơn.</Hien>
      <Hien luc={0.9} style={{ position: "absolute", left: LE, top: 96, fontSize: 32, fontWeight: 600, color: MAU.bacHa }}>KenKyuusha, IT Hackathon 2026</Hien>
      <Hien luc={0} style={{ position: "absolute", left: LE, top: 1080 - 150 - cao, width: RONG, height: cao, background: "#f8fafc", borderRadius: 6 }} />
      <div style={{ position: "absolute", left: LE, top: 1080 - 150 - cao }}><SoDo rong={RONG} batDau={0.7} trong={1.5} vai={false} /></div>
      {[0, 12, 30, 60, 100].map((i) => <Tieng key={i} ten="dat" luc={lucDat(i, 0.7, 1.5)} to={0.4} />)}
      <Tieng ten="ket" luc={2.1} />
    </AbsoluteFill>
  );
};
