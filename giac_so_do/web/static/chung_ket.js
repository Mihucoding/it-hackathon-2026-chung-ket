/* Phần vòng chung kết: xem máy tối ưu trực tiếp, báo giá biết thương lượng, đánh đổi vải với số bàn, kiểm định file.
   Dùng chung trạng thái và cách ghi số với app.js qua window.GiacSoDo. Không thư viện, không mạng ngoài. */
(() => {
  "use strict";
  const G = window.GiacSoDo;
  const { state, $, fmtNum, fmtMoney, escapeHtml, theoCo, chuTyLe, sizeColor, PALETTE } = G;
  const khung = $("khung-ket-qua");

  // --- Phép tính báo giá: hàm thuần, chỉ cộng nhân từ mét vải và số bàn nên kéo giá là đổi ngay ---
  // g = {vai_m, ban, may, lai}: đồng/m vải, đồng/bàn, công may đồng/cái, lãi %
  const NGUONG_GIAM = 0.003; // rẻ hơn dưới 0,3% thì coi như không đáng đề nghị khách chỉnh đơn
  const tongCai = (don) => Object.values(don).reduce((a, n) => a + n, 0);
  const tienCat = (c, g) => c.vai_m * g.vai_m + c.so_ban * g.ban;
  const giaCai = (c, g) => (tienCat(c, g) / tongCai(c.don) + g.may) * (1 + g.lai / 100);

  // Tiền cắt trên một mét vải chuẩn của đúng các cỡ trong đơn: so bằng số này thì không "rẻ hơn" nhờ thêm cỡ nhỏ
  function giaQuyDoi(c, g, bg) {
    return tienCat(c, g) / Object.entries(c.don).reduce((a, [co, n]) => a + n * bg.vai_chuan_m[co], 0);
  }

  // Mỗi mức chỉnh (thêm t, bớt b) có vài cách cắt; giữ cách rẻ nhất với giá đang đặt
  function reNhatMoiMuc(bang, g) {
    const tot = new Map();
    for (const c of bang) {
      const ma = `${c.them}/${c.bot}`;
      if (!tot.has(ma) || tienCat(c, g) < tienCat(tot.get(ma), g)) tot.set(ma, c);
    }
    return tot;
  }

  // Các cách chỉnh thật sự rẻ hơn đơn gốc, chỉnh ít đứng trước
  function cachReHon(bg, g, choBot) {
    const muc = reNhatMoiMuc(bg.bang, g), goc = muc.get("0/0");
    if (!goc) return { goc: null, ds: [] };
    const giaGoc = giaCai(goc, g), chuan = giaQuyDoi(goc, g, bg);
    const ds = [...muc.values()].filter((c) => (c.them || c.bot) && (choBot || !c.bot))
      .map((c) => ({ ...c, gia: giaCai(c, g), giam: 1 - giaQuyDoi(c, g, bg) / chuan }))
      .filter((c) => c.giam > 0 && c.gia < giaGoc)
      .sort((a, b) => a.them + a.bot - b.them - b.bot || a.gia - b.gia);
    return { goc, giaGoc, ds };
  }

  // Tối đa 3 gợi ý: chỉnh nhiều hơn thì phải rẻ hơn hẳn, và ưu tiên những bước giảm mạnh nhất
  function goiYChinhDon(bg, g, choBot) {
    const { goc, giaGoc, ds } = cachReHon(bg, g, choBot);
    const bien = [];
    for (const c of ds) if (c.giam > Math.max(NGUONG_GIAM, (bien.at(-1) || c).giam * (bien.length ? 1.05 : 0))) bien.push(c);
    const buoc = bien.map((c, i) => [c.giam - (i ? bien[i - 1].giam : 0), i]).sort((a, b) => b[0] - a[0]);
    const chon = new Set(buoc.slice(0, 3).map(([, i]) => i));
    return { goc, giaGoc, ds: bien.filter((_, i) => chon.has(i)), giamNhat: Math.max(0, ...ds.map((c) => c.giam)) };
  }

  // Báo giá ngược: khách muốn `muon` đồng một cái thì phải làm gì
  function baoGiaNguoc(bg, g, muon, choBot) {
    const { goc, giaGoc, ds } = cachReHon(bg, g, choBot);
    if (!goc) return null;
    // Giữ nguyên đơn: phần tiền còn lại sau công may và lãi trả được vải giá bao nhiêu, xét mọi cách cắt của đơn gốc
    const conLai = (muon / (1 + g.lai / 100) - g.may) * bg.tong;
    const giaVai = Math.max(...bg.bang.filter((c) => !c.them && !c.bot).map((c) => (conLai - c.so_ban * g.ban) / c.vai_m));
    const nhieuHon = bg.so_luong.map(({ tong, cach }) => ({ tong, gia: Math.min(...cach.map((c) => giaCai(c, g))) }))
      .filter((x) => x.tong > bg.tong && x.gia <= muon).sort((a, b) => a.tong - b.tong)[0] || null;
    return {
      dat: giaGoc <= muon, giaGoc, chinh: ds.find((c) => c.gia <= muon) || null,
      giaVai: giaVai > 0 ? Math.floor(giaVai / 100) * 100 : null, nhieuHon,
      thapNhat: Math.min(giaGoc, ...ds.map((c) => c.gia)),
    };
  }

  // "thêm 1 cái cỡ M, 2 cái cỡ L" từ đơn đã chỉnh và đơn gốc
  function chuChinhDon(don, goc) {
    const doi = theoCo(don).map(([co, n]) => [co, n - goc[co]]);
    const noi = (ds) => ds.map(([co, n]) => `${Math.abs(n)} cái cỡ ${co}`).join(", ");
    const them = doi.filter(([, n]) => n > 0), bot = doi.filter(([, n]) => n < 0);
    return [them.length && `thêm ${noi(them)}`, bot.length && `bớt ${noi(bot)}`].filter(Boolean).join(", ");
  }
  // --- Hết phép tính báo giá ---

  const dong = (v) => fmtMoney(v);
  const hoaDau = (s) => s.charAt(0).toUpperCase() + s.slice(1);
  const nguyen = (v) => Math.round(v).toLocaleString("vi-VN");
  const ngu = (ms) => new Promise((xong) => setTimeout(xong, ms));

  async function goi(duong, duLieu, them = {}) {
    const res = await fetch(duong, duLieu === undefined ? them : {
      method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(duLieu), ...them,
    });
    const kq = await res.json();
    if (!res.ok) throw Object.assign(new Error(kq.loi || `Lỗi máy chủ (${res.status})`), { ma: res.status });
    return kq;
  }

  // --- Biểu đồ đường gấp khúc và chấm, vẽ theo đúng số điểm ảnh của khung để chữ không bị co ---
  function mocTron(a, b, n) { // các mốc tròn (1, 2, 5 × 10^k) nằm trong [a, b], ít nhất hai mốc để đọc được thang
    const tho = (b - a) / n, mu = 10 ** Math.floor(Math.log10(tho));
    const buoc = [1, 2, 5, 10].map((k) => k * mu).find((k) => k >= tho * 0.999);
    const ds = [];
    for (let v = Math.ceil(a / buoc - 1e-9) * buoc; v <= b + buoc * 1e-6; v += buoc) ds.push(Number(v.toFixed(8)));
    return ds.length < 2 && n < 12 ? mocTron(a, b, n * 2) : ds;
  }

  /* diem: [{x, y, chu}] tăng dần theo x. o: {bac: vẽ bậc thang, xMax, chuX(x), chuY(y), mocX, vach: [x...] vạch nhỏ ở đáy,
     dai: [{x, chu}] các mốc dọc có tên, chon: chỉ số điểm đang chọn, vong: chỉ số điểm khoanh thêm, chonDiem(i)} */
  function veBieuDo(hop, diem, o) {
    const w = Math.max(260, hop.clientWidth), h = Math.max(120, hop.clientHeight);
    const le = { t: 26, p: 26, d: 26, tr: 54 };
    const ys = diem.map((p) => p.y);
    let [yMin, yMax] = [Math.min(...ys), Math.max(...ys)];
    const noi = Math.max((yMax - yMin) * 0.18, yMax * 0.002);
    [yMin, yMax] = [yMin - noi * 1.6, yMax + noi]; // dưới rộng hơn để chừa chỗ cho nhãn
    const [xMin, xMax] = [o.xMin ?? 0, o.xMax];
    const X = (x) => le.tr + ((x - xMin) / (xMax - xMin || 1)) * (w - le.tr - le.p);
    const Y = (y) => le.t + ((yMax - y) / (yMax - yMin)) * (h - le.t - le.d);
    const day = h - le.d;
    const r = (v) => v.toFixed(1);
    let d = "";
    diem.forEach((p, i) => { d += i ? (o.bac ? `H${r(X(p.x))}V${r(Y(p.y))}` : `L${r(X(p.x))} ${r(Y(p.y))}`) : `M${r(X(p.x))} ${r(Y(p.y))}`; });
    if (o.bac) d += `H${r(X(xMax))}`;
    const cuoi = diem[diem.length - 1];
    const nhanCuoi = o.nhan ?? diem.length - 1;
    const pNhan = diem[nhanCuoi];
    const xNhan = o.bac ? X(xMax) : X(pNhan.x);
    const phai = xNhan > w - 90; // đường luôn đi xuống nên phía dưới bên trái và phía trên bên phải của điểm luôn trống
    let hetChu = 0; // mép phải của tên mốc vừa viết
    const moc = (o.dai || []).map((m) => { // tên mốc nằm bên phải vạch; sát mép thì sang trái, không đủ chỗ thì chỉ còn vạch
      const x = X(m.x), dai = m.chu.length * 6.9;
      const cho = [x + 5, x - 5 - dai].find((c) => c >= hetChu && c + dai <= w);
      if (cho !== undefined) hetChu = cho + dai + 8;
      return `<line class="moc" x1="${r(x)}" x2="${r(x)}" y1="${le.t - 6}" y2="${day}"/>` +
        (cho === undefined ? "" : `<text class="moc-chu" x="${r(cho)}" y="${le.t - 10}">${escapeHtml(m.chu)}</text>`);
    }).join("");
    hop.innerHTML = `<svg viewBox="0 0 ${w} ${h}" width="${w}" height="${h}" role="img" aria-label="${escapeHtml(o.moTa)}">` +
      mocTron(yMin, yMax, 3).map((y) => `<line class="luoi" x1="${le.tr}" x2="${w - le.p}" y1="${r(Y(y))}" y2="${r(Y(y))}"/>` +
        `<text class="truc" x="${le.tr - 8}" y="${r(Y(y) + 4)}" text-anchor="end">${o.chuY(y)}</text>`).join("") +
      `${moc}<line class="day" x1="${le.tr}" x2="${w - le.p}" y1="${day}" y2="${day}"/>` +
      (o.mocX || mocTron(xMin, xMax, Math.max(2, Math.floor(w / 130)))).map((x) =>
        `<text class="truc" x="${r(X(x))}" y="${h - 7}" text-anchor="middle">${o.chuX(x)}</text>`).join("") +
      (o.vach ? `<path class="vach" d="${o.vach.map((x) => `M${r(X(x))} ${day}v-6`).join("")}"/>` : "") +
      `<path class="duong" d="${d}"/>` +
      (o.vong >= 0 ? `<circle class="vong" cx="${r(X(diem[o.vong].x))}" cy="${r(Y(diem[o.vong].y))}" r="10"/>` : "") +
      diem.map((p, i) => `<circle class="cham${i === (o.chon ?? -1) ? " chon" : ""}" cx="${r(X(p.x))}" cy="${r(Y(p.y))}" r="${i === (o.chon ?? -1) ? 6 : 4}"/>`).join("") +
      (o.bac ? `<circle class="cham chon" cx="${r(X(xMax))}" cy="${r(Y(cuoi.y))}" r="5"/>` : "") +
      `<text class="nhan" x="${r(phai ? xNhan - 4 : xNhan + 10)}" y="${r(Y(pNhan.y) + (phai ? 19 : -11))}" text-anchor="${phai ? "end" : "start"}">${escapeHtml(pNhan.chu)}</text>` +
      `<line class="soi hidden" y1="${le.t}" y2="${day}"/></svg><div class="bd-chu hidden"></div>`;
    const svg = hop.firstElementChild, soi = svg.querySelector(".soi"), hopChu = hop.lastElementChild;
    const tim = (ev) => { // điểm đang có hiệu lực tại chỗ con trỏ: bậc thang thì lấy bậc bên trái, chấm thì lấy chấm gần nhất
      const x = xMin + ((ev.clientX - svg.getBoundingClientRect().left - le.tr) / (w - le.tr - le.p)) * (xMax - xMin);
      return o.bac ? Math.max(0, diem.findLastIndex((p) => p.x <= x))
        : diem.reduce((t, p, i) => (Math.abs(p.x - x) < Math.abs(diem[t].x - x) ? i : t), 0);
    };
    svg.addEventListener("pointermove", (ev) => {
      const p = diem[tim(ev)];
      const x = o.bac ? ev.clientX - svg.getBoundingClientRect().left : X(p.x);
      for (const k of ["x1", "x2"]) soi.setAttribute(k, Math.min(Math.max(x, le.tr), w - le.p));
      soi.classList.remove("hidden");
      hopChu.classList.remove("hidden");
      hopChu.textContent = p.chuDai || p.chu;
      hopChu.style.left = `${Math.min(Math.max(0, x + 12), w - hopChu.offsetWidth - 4)}px`;
    });
    svg.addEventListener("pointerleave", () => { soi.classList.add("hidden"); hopChu.classList.add("hidden"); });
    if (o.chonDiem) {
      svg.classList.add("bam-duoc");
      svg.addEventListener("click", (ev) => o.chonDiem(tim(ev)));
    }
  }

  // --- Chuyển khu làm việc ---
  let luot = null; // lượt chạy đang xem hoặc vừa xong

  const dangChay = () => Boolean(luot && !luot.xong);

  function chuyenKhu(khu) {
    const that = khu === "so_do" && dangChay() ? "dang_chay" : khu;
    if (khung.dataset.khu !== that) window.scrollTo({ top: 0 });
    khung.dataset.khu = that;
    for (const nut of document.querySelectorAll("[data-khu-chon]")) nut.setAttribute("aria-pressed", String(nut.dataset.khuChon === khu));
    if (khu === "bao_gia") moBaoGia();
    if (khu === "kiem_dinh") moKiemDinh();
    if (that === "dang_chay") veLuot(true);
  }

  // ======================================================================================
  // 1. Xem máy tối ưu trực tiếp
  // ======================================================================================
  const TEN_PHA = { mo: "Khởi động", tim: "Tìm cách phối cỡ", ky: "Giác kỹ", phu: "So bản khác" };
  const THU_TU_PHA = Object.keys(TEN_PHA);

  // Các bậc của đường mét vải: chỉ những lúc bản tốt nhất thật sự bớt vải
  function bacVai(tin) {
    const ds = [];
    for (const t of tin) {
      if (t.tot && (!ds.length || t.tot.vai_m < ds[ds.length - 1].y - 0.005)) {
        ds.push({ x: t.giay, y: t.tot.vai_m, chu: `${fmtNum(t.tot.vai_m, 2)} m`,
          chuDai: `Giây ${fmtNum(t.giay, 1)}: ${fmtNum(t.tot.vai_m, 2)} m, ${t.tot.so_ban} bàn, ${t.tot.so_so_do} sơ đồ` });
      }
    }
    return ds;
  }

  function veBieuDoLuot(hop, l, xMax) {
    const diem = bacVai(l.tin);
    if (!diem.length || !hop.clientWidth) return;
    const pha = [];
    for (const t of l.tin) if (TEN_PHA[t.pha] && !pha.some((p) => p.pha === t.pha)) pha.push({ pha: t.pha, x: t.giay, chu: TEN_PHA[t.pha] });
    veBieuDo(hop, diem, {
      bac: true, xMax: Math.max(xMax, diem[diem.length - 1].x), chuX: (x) => `${x} giây`, chuY: (y) => fmtNum(y, yLe(diem)),
      vach: l.tin.filter((t) => t.ty_le).map((t) => t.giay), dai: pha.filter((p) => p.pha !== "mo"),
      moTa: `Mét vải giảm từ ${diem[0].chu} xuống ${diem[diem.length - 1].chu}`,
    });
  }
  const yLe = (diem) => (Math.max(...diem.map((p) => p.y)) - Math.min(...diem.map((p) => p.y)) < 4 ? 1 : 0);

  // Mỗi cỡ một đường gộp: vài trăm mảnh mà chỉ có vài phần tử nên vẽ lại không giật
  function veHinhNhanh(svg, h) {
    const theoCo = new Map();
    for (const [co, ...q] of h.manh) {
      let d = "";
      for (let i = 0; i < q.length; i += 2) d += `${i ? "L" : "M"}${q[i]} ${(h.kho_vai - q[i + 1]).toFixed(1)}`;
      theoCo.set(co, `${theoCo.get(co) || ""}${d}Z`);
    }
    svg.setAttribute("viewBox", `0 0 ${h.dai_mm} ${h.kho_vai}`);
    svg.style.aspectRatio = `${h.dai_mm} / ${h.kho_vai}`;
    svg.innerHTML = `<rect class="vai" width="${h.dai_mm}" height="${h.kho_vai}"/>` +
      [...theoCo].map(([co, d]) => `<path d="${d}" fill="${PALETTE[co % PALETTE.length]}"/>`).join("");
  }

  function veLuot(tatCa = false) {
    const l = luot;
    const giay = (performance.now() - l.dau) / 1000;
    $("chay-giay").textContent = `${Math.floor(giay)} giây`;
    const moi = l.daVe !== l.tin.length || tatCa;
    if ((moi || Math.floor(giay) !== l.giayVe) && !l.chot) veBieuDoLuot($("chay-bieu-do"), l, Math.max(8, giay));
    l.giayVe = Math.floor(giay);
    if (tatCa && l.hinh) veHinhNhanh($("chay-hinh"), l.hinh);
    if (!moi) return;
    l.daVe = l.tin.length;

    const coBan = l.tin.filter((t) => t.tot), tot = (coBan[coBan.length - 1] || {}).tot;
    const cuoi = l.tin.filter((t) => t.ty_le).pop();
    const bac = bacVai(l.tin);
    $("chay-ten").textContent = l.chot ? "Đang chốt: kiểm lại và ghép các phương án" : l.dung ? "Đang dừng" : `Đang tối ưu ${l.ten.replace(/\.json$/i, "")}`;
    $("chay-vai").textContent = tot ? fmtNum(tot.vai_m, 2) : "—";
    const phu = tot
      ? `${tot.so_ban} bàn trải, ${tot.so_so_do} sơ đồ, hiệu suất ${fmtNum(tot.hieu_suat_pct, 2)}%. Cắt đủ ${nguyen(l.tong)} sản phẩm.`
      : cuoi ? "Chưa đủ sơ đồ để cắt hết đơn, đang giác thêm." : "Đang giác sơ đồ đầu tiên.";
    if ($("chay-phu").textContent !== phu) $("chay-phu").textContent = phu;
    const bot = bac.length ? bac[0].y - bac[bac.length - 1].y : 0;
    const pha = l.chot ? THU_TU_PHA.length : Math.max(0, THU_TU_PHA.indexOf((cuoi || {}).pha));
    const khongBot = bac.length ? l.tin.filter((t) => t.pha === "ky" && t.giay > bac[bac.length - 1].x).length : 0;
    $("chay-bot").textContent = [
      bot > 0.005 && `Đã bớt ${fmtNum(bot, 2)} m so với bản đủ đơn đầu tiên.`,
      THU_TU_PHA[pha] === "phu" ? "Bản này đã giác kỹ xong, máy đang giác thêm cho bản ít bàn và bản rẻ nhất."
        : khongBot >= 4 && `${khongBot} lần giác kỹ gần nhất không bớt thêm, dừng lúc này cũng được.`,
    ].filter(Boolean).join(" ");
    const nut = $("btn-chay-dung");
    nut.disabled = !tot || l.dung || l.chot;
    nut.textContent = l.dung || l.chot ? "Đang chốt" : tot ? `Đủ rồi, lấy bản ${fmtNum(tot.vai_m, 2)} m` : "Đủ rồi, lấy bản này";
    for (const li of $("chay-pha").children) {
      const k = THU_TU_PHA.indexOf(li.dataset.pha);
      li.className = k < pha ? "xong" : k === pha ? "dang" : "";
      if (k === pha) li.setAttribute("aria-current", "step"); else li.removeAttribute("aria-current");
    }
    $("chay-vua-lam").textContent = !cuoi ? "Đang chuẩn bị."
      : cuoi.hop_le ? `Vừa giác ${chuTyLe(cuoi.ty_le, state.thuTuCo)}: dài ${fmtNum(cuoi.dai_m, 2)} m, hiệu suất ${fmtNum(cuoi.hieu_suat_pct, 1)}%` +
        (cuoi.ngan_them_mm > 0 ? `, ngắn thêm ${fmtNum(cuoi.ngan_them_mm, 0)} mm so với lần trước.` : ".")
      : `Vừa thử ${chuTyLe(cuoi.ty_le, state.thuTuCo)}: không xếp vừa bàn cắt, bỏ qua.`;
  }

  // Chạy một kế hoạch cả đơn: hỏi tin mỗi 0,3 giây, trả về kết quả giống /api/plan
  window.GiacTrucTiep = async function chayTrucTiep(payload) {
    const veKhu = khuCho;
    const gia = state.phuongAn && state.phuongAn.gia; // giữ giá người dùng đã kéo ở lần trước
    const yeuCau = gia ? { ...payload, gia_vai: Math.round(gia.vai_m), chi_phi_ban: Math.round(gia.ban) } : payload;
    const { ma } = await goi("/api/chay", { ...yeuCau, thay: luot && !luot.xong ? luot.ma : null });
    const l = { ma, ten: payload.ten_file, tong: tongCai(payload.de.order), tin: [], hinh: null, soHinh: 0, dung: false, chot: false, xong: false, veKhu, dau: performance.now() };
    const truoc = luot;
    let ok = false;
    luot = l;
    $("chay-bieu-do").innerHTML = "";
    $("chay-hinh").innerHTML = "";
    $("chay-hinh").removeAttribute("viewBox");
    $("chay-hinh-chu").textContent = "Sơ đồ sẽ hiện ở đây sau vài giây.";
    chuyenKhu("so_do");
    if (window.innerWidth <= 1200) khung.scrollIntoView({ block: "start" }); // màn hẹp: khung kết quả nằm dưới form
    let hong = 0;
    try {
      for (;;) {
        await ngu(300);
        let r;
        try {
          r = await goi(`/api/chay/${ma}?tu=${l.tin.length}&hinh=${l.soHinh}`);
          hong = 0;
        } catch (err) {
          if (err.ma || ++hong > 20) throw err; // máy chủ báo lỗi thì dừng ngay; mạng chập chờn thì hỏi lại
          await ngu(300 * hong);
          continue;
        }
        l.tin.push(...r.tin);
        l.dung = l.dung || r.dang_dung;
        l.chot = l.tin.some((t) => t.pha === "chot");
        if (r.hinh) {
          l.soHinh = r.so_hinh;
          l.hinh = r.hinh;
          veHinhNhanh($("chay-hinh"), r.hinh);
          $("chay-hinh-chu").textContent = `Sơ đồ dùng nhiều vải nhất của bản này: ${chuTyLe(r.hinh.ty_le, state.thuTuCo)}, dài ${fmtNum(r.hinh.dai_mm / 1000, 2)} m, hiệu suất ${fmtNum(r.hinh.hieu_suat_pct, 1)}%.`;
        }
        veLuot();
        if (!r.xong) continue;
        if (r.loi) throw new Error(r.loi);
        ok = true;
        return r.ket_qua;
      }
    } finally {
      l.xong = true;
      l.giayXong = (performance.now() - l.dau) / 1000;
      if (!ok) luot = truoc; // kết quả đang hiện vẫn là của lượt trước, xem lại thì phải ra quá trình của lượt đó
      $("btn-xem-qua-trinh").classList.toggle("hidden", !luot || bacVai(luot.tin).length === 0);
      if (khung.dataset.khu === "dang_chay") chuyenKhu("so_do");
      else if (!ok) chuyenKhu(khung.dataset.khu); // đang đứng ở khu khác mà lượt này lỗi: trả lại nút chạy
    }
  };

  function initTrucTiep() {
    $("btn-chay-dung").addEventListener("click", async () => {
      const l = luot;
      l.dung = true;
      veLuot(true);
      try {
        await goi(`/api/chay/${l.ma}/dung`, {});
      } catch (_) {
        l.dung = false; // chưa gửi được thì cho bấm lại
        veLuot(true);
      }
    });
    // Đóng trang giữa chừng thì báo máy chủ dừng ngay, khỏi giác tiếp cho không ai xem
    window.addEventListener("pagehide", () => { if (luot && !luot.xong) navigator.sendBeacon(`/api/chay/${luot.ma}/dung`, '{"bo":true}'); });
    const hop = G.taoKhungNoi($("qua-trinh-modal"));
    $("btn-xem-qua-trinh").addEventListener("click", (ev) => {
      const bac = bacVai(luot.tin), lan = luot.tin.filter((t) => t.ty_le).length;
      const [dau, cuoi] = [bac[0], bac[bac.length - 1]];
      hop.mo(ev.currentTarget, $("btn-dong-qua-trinh"));
      $("qua-trinh-chu").textContent = `${luot.ten.replace(/\.json$/i, "")}: ${lan} lần giác trong ${fmtNum(luot.giayXong, 0)} giây. `
        + (bac.length > 1 ? `Bản đủ đơn đầu tiên cần ${dau.chu}, bản cuối còn ${cuoi.chu}, bớt ${fmtNum(dau.y - cuoi.y, 2)} m.` : `Bản đầu tiên ${dau.chu} cũng là bản tốt nhất.`);
      veBieuDoLuot($("qua-trinh-bieu-do"), luot, luot.tin.filter((t) => t.giay).pop().giay);
    });
    setInterval(() => { if (luot && !luot.xong && khung.dataset.khu === "dang_chay") veLuot(); }, 1000);
  }

  // ======================================================================================
  // 2. Chi phí, báo giá biết thương lượng, đánh đổi
  // ======================================================================================
  let bg = null; // {goc: mã phiên, bang, so_luong, vai_chuan_m, tong, don, ...} của kết quả đang có
  let dd = null; // {duong, khoang, goc, chon, lop, dai}: đường đánh đổi đang vẽ

  const so = (id) => Number($(id).value.replace(/\D/g, "")); // ô tiền là số nguyên có dấu chấm hàng nghìn
  const giaDangDat = () => ({ vai_m: so("bg-vai"), ban: so("bg-ban"), may: so("bg-may"), lai: Math.max(0, Number($("bg-lai").value) || 0) });

  function chamHangNghin(o) { // gõ tới đâu chấm tới đó, con trỏ vẫn đứng trước đúng chữ số cũ
    let sau = o.value.slice(o.selectionEnd).replace(/\D/g, "").length;
    const chu = o.value.replace(/\D/g, "").slice(0, 9);
    o.value = chu && nguyen(Number(chu));
    let viTri = o.value.length;
    while (sau > 0) if (/\d/.test(o.value[--viTri])) sau -= 1;
    if (document.activeElement === o) o.setSelectionRange(viTri, viTri);
  }

  // Nút ở khu còn trống: đang chạy dở thì dẫn tới chỗ xem tiến trình, chứ bấm chạy nữa cũng không được
  function veNutTrong(id, chu) {
    $(id).textContent = dangChay() ? "Xem máy đang chạy" : chu;
  }

  const dangXemSoDoLe = () => Boolean(state.kqDe && state.soDoList.length && !state.phuongAn);

  async function moBaoGia() {
    const pa = state.phuongAn;
    $("bg-trong").classList.toggle("hidden", Boolean(pa));
    $("bg-noi-dung").classList.toggle("hidden", !pa);
    if (!pa) {
      veNutTrong("btn-bg-chay", "Chạy kế hoạch cả đơn");
      if (dangChay()) {
        $("bg-trong-dau").textContent = "Máy đang tối ưu";
        $("bg-trong-chu").textContent = "Giác xong là giá hiện ngay ở đây, không cần bấm gì thêm.";
        return;
      }
      $("bg-trong-dau").textContent = dangXemSoDoLe() ? "Báo giá cần kế hoạch cả đơn" : "Chạy xong mới có giá";
      $("bg-trong-chu").textContent = dangXemSoDoLe() ? "Kết quả đang xem chỉ là một sơ đồ theo tỷ lệ, chưa biết cả đơn tốn bao nhiêu vải và mấy bàn."
        : "Giá ở đây tính từ các sơ đồ đã giác thật, không ước lượng bằng hiệu suất trung bình.";
      return;
    }
    if (bg && bg.goc === pa.goc) {
      veBaoGia();
      veDanhDoi();
      return;
    }
    datGiaVaoO(pa.gia);
    bg = { goc: pa.goc, bang: null };
    dd = null;
    $("bg-muon").value = "";
    delete $("bg-muon").dataset.tuNhap;
    veBaoGia();
    const cua = bg;
    const nhan = async (viec, lam) => {
      try {
        const kq = await viec;
        if (bg === cua) lam(kq);
      } catch (err) {
        if (bg === cua) baoLoi(err);
      }
    };
    const kem = { session_id: pa.goc, gia: pa.gia };
    await Promise.all([
      nhan(goi("/api/danh-doi", { ...kem, kem_duong: true }), (kq) => { nhanDuong(kq, true); }),
      nhan(goi("/api/bao-gia", kem), (kq) => { Object.assign(bg, kq, { loi: null }); veBaoGia(); }),
    ]);
  }

  function baoLoi(err) {
    if (!bg) return; // đã có kết quả mới, lỗi của số liệu cũ không còn ý nghĩa
    bg.loi = err.message || String(err);
    veBaoGia();
  }

  function datGiaVaoO(gia) {
    for (const [id, v] of [["bg-vai", gia.vai_m], ["bg-ban", gia.ban]]) {
      $(id).value = nguyen(v);
      $(`${id}-keo`).value = String(v);
    }
  }

  function dongGoiY(c, i, giaGoc) {
    const n = tongCai(c.don), them = tienCat(c, giaDangDat()) - tienCat(bg.gocRe, giaDangDat());
    const soThem = c.them - c.bot;
    const giai = soThem <= 0 ? ""
      : them <= 0 ? ` Thêm ${soThem} cái mà tổng tiền cắt còn bớt ${dong(-them)}.`
      : ` Thêm ${soThem} cái chỉ tốn thêm ${dong(them)}, tức ${dong(them / soThem)} mỗi cái.`;
    const cham = theoCo(c.don).filter(([co, k]) => k !== bg.don[co])
      .map(([co]) => `<i class="cham-co" style="background:${sizeColor(co)}" aria-hidden="true"></i>`).join("");
    return `<li class="gy"><div class="gy-dau"><span class="gy-cach">${cham}${escapeHtml(hoaDau(chuChinhDon(c.don, bg.don)))}</span>` +
      `<span class="gy-gia"><strong>${dong(c.gia)}</strong><small class="tot">−${dong(giaGoc - c.gia)} (${fmtNum(100 * (giaGoc - c.gia) / giaGoc, 1)}%)</small></span></div>` +
      `<p>${nguyen(n)} cái, ${c.so_ban} bàn, ${c.ke_hoach.length} sơ đồ.${giai}</p>` +
      `<button type="button" class="btn btn-xs btn-secondary" data-goi-y="${i}" data-chu-thich="Mở hình các sơ đồ của đơn đã chỉnh này.">Xem sơ đồ</button></li>`;
  }

  function veBaoGia() {
    const pa = state.phuongAn, g = giaDangDat();
    const san = Boolean(bg.bang);
    const re = san ? null : pa.ds.filter((p) => !p.donChinh).sort((a, b) => tienCat({ vai_m: a.tong_vai_m, so_ban: a.so_ban }, g) - tienCat({ vai_m: b.tong_vai_m, so_ban: b.so_ban }, g))[0];
    const don = san ? bg.don : (state.deDaChay || {}).de.order;
    const { goc, giaGoc, ds, giamNhat } = san ? goiYChinhDon(bg, g, $("bg-cho-bot").checked)
      : { goc: { vai_m: re.tong_vai_m, so_ban: re.so_ban, don }, giaGoc: giaCai({ vai_m: re.tong_vai_m, so_ban: re.so_ban, don }, g), ds: [], giamNhat: 0 };
    if (!goc) return;
    const n = tongCai(goc.don);
    bg.gocRe = goc;
    bg.goiY = ds;
    $("bg-gia-cai").textContent = nguyen(giaGoc);
    $("bg-gia-dau").textContent = g.may || g.lai ? "Giá bán một cái" : "Giá vốn cắt một cái";
    const phan = [["vai", "Vải", goc.vai_m * g.vai_m / n], ["cat", "Trải và cắt", goc.so_ban * g.ban / n], ["may", "May, phụ liệu", g.may],
      ["lai", "Lãi", giaGoc - giaGoc / (1 + g.lai / 100)]].filter(([, , v]) => v > 0);
    $("bg-co-cau").innerHTML = phan.map(([ma, , v]) => `<i class="${ma}" style="flex-grow:${v / giaGoc}"></i>`).join("");
    $("bg-phan").innerHTML = phan.map(([ma, ten, v]) => `<div><dt><i class="${ma}" aria-hidden="true"></i>${ten}</dt><dd>${dong(v)}<small>${fmtNum(100 * v / giaGoc, 1)}%</small></dd></div>`).join("");
    $("bg-gia-phu").textContent = `Đơn ${nguyen(n)} cái, cắt ${goc.so_ban} bàn.` + (g.may || g.lai ? "" : " Chưa gồm công may và lãi.")
      + (G.laGiaMau(g) ? " Đang tính theo giá mẫu, hãy sửa thành giá của xưởng." : "");

    // Thương lượng
    const dau = $("bg-goi-y-dau");
    if (bg.loi) dau.textContent = bg.loi;
    else if (!san) dau.textContent = "Đang thử các cách chỉnh đơn vài cái, chờ một chút.";
    else if (ds.length) dau.textContent = $("bg-cho-bot").checked ? "Chỉnh vài cái cho tròn lớp thì giá mỗi cái xuống:" : "Khách lấy thêm vài cái cho tròn lớp thì giá mỗi cái xuống:";
    else {
      dau.textContent = giamNhat > 0
        ? `Đơn ${nguyen(n)} cái đã khít: thêm bớt vài cái chỉ rẻ hơn nhiều nhất ${fmtNum(100 * giamNhat, 2)}%, không đáng đề nghị khách.`
        : `Không có cách chỉnh nào rẻ hơn. Đơn ${nguyen(n)} cái này đã là mức tốt nhất trong các cách đã thử.`;
    }
    $("bg-goi-y").innerHTML = ds.map((c, i) => dongGoiY(c, i, giaGoc)).join("");
    const muon = $("bg-muon");
    if (!muon.dataset.tuNhap) muon.value = nguyen(Math.floor(giaGoc * 0.97 / 100) * 100);
    veNguoc();
    // Đơn lớn gần như luôn khít; muốn thấy phần thương lượng thì phải thử đơn nhỏ, trên đúng đề đang mở ở cột trái
    const nho = san && !ds.length && n >= 100 && (state.deDaChay || {}).ten === state.deTen ? Object.values(donNho(bg.don)).reduce((a, x) => a + x, 0) : 0;
    $("btn-bg-don-nho").classList.toggle("hidden", !nho);
    $("btn-bg-don-nho").textContent = `Thử với đơn ${nguyen(nho)} cái`;
    $("bg-dan-nguon").textContent = ds.length
      ? `Rẻ nhất trong ${bg.so_so_do} sơ đồ đã giác, thêm tối đa ${Math.max(...bg.bang.map((c) => c.them))} cái. Giác lâu hơn cho đơn gốc thì mức giảm có thể nhỏ lại.` : "";
    $("btn-bg-chep").disabled = !san;

    // Giá theo số lượng
    $("bg-so-luong").innerHTML = san ? bg.so_luong.map(({ tong, cach }) => {
      const c = cach.reduce((a, b) => (tienCat(b, g) < tienCat(a, g) ? b : a)), gia = giaCai(c, g), lech = gia / giaGoc - 1;
      const nay = tong === bg.tong;
      return `<tr${nay ? ' class="nay"' : ""}><td>${nguyen(tong)} cái${nay ? " (đơn này)" : ""}</td><td class="num">${dong(gia)}</td>` +
        `<td class="num ${Math.abs(lech) < 0.0005 ? "" : lech < 0 ? "tot" : "kem"}">${nay ? "" : Math.abs(lech) < 0.0005 ? "bằng" : `${lech > 0 ? "+" : "−"}${fmtNum(100 * Math.abs(lech), 1)}%`}</td><td class="num">${c.so_ban}</td></tr>`;
    }).join("") : `<tr><td colspan="4" class="muted center">${bg.loi ? "Chưa có số liệu" : "Đang tính"}</td></tr>`;
  }

  const donNho = (don) => Object.fromEntries(Object.entries(don).map(([co, n]) => [co, Math.max(1, Math.round(n / 10))]));

  // Điền số bộ mới vào bảng ở cột trái như người dùng tự gõ, rồi chạy lại
  function chayDonNho() {
    const don = donNho(bg.don), cacO = [...$("de-tom-tat").querySelectorAll("input[data-co]")];
    for (const o of cacO) o.value = String(don[o.dataset.co] ?? 0);
    for (const loai of ["input", "change"]) cacO[0].dispatchEvent(new Event(loai, { bubbles: true }));
    chayRoiVe();
  }

  // Chạy cả đơn từ khu báo giá hoặc kiểm định, xong thì quay lại đúng khu đó
  let khuCho = null;
  function chayRoiVe() {
    if (dangChay()) { // nút lúc này là "Xem máy đang chạy"
      chuyenKhu("so_do");
      return;
    }
    if (state.viec !== "ca_don") document.querySelector('[data-viec-chon="ca_don"]').click();
    khuCho = khung.dataset.khu;
    $("btn-run").click(); // gọi thẳng tới GiacTrucTiep, nên đặt lại ngay dưới đây là an toàn
    khuCho = null;
  }

  function veNguoc() {
    const hop = $("bg-nguoc-kq"), g = giaDangDat(), muon = so("bg-muon");
    if (!bg.bang || !muon) {
      hop.innerHTML = "";
      return;
    }
    const kq = baoGiaNguoc(bg, g, muon, $("bg-cho-bot").checked);
    bg.nguoc = kq.chinh;
    const dong1 = [];
    if (kq.dat) {
      hop.innerHTML = `<p class="nguoc-dat"><strong>Nhận được.</strong> Giá đang là ${dong(kq.giaGoc)}, còn dư ${dong(muon - kq.giaGoc)} mỗi cái.</p>`;
      return;
    }
    if (kq.chinh) {
      dong1.push(`<li><strong>Chỉnh đơn:</strong> ${escapeHtml(chuChinhDon(kq.chinh.don, bg.don))} thì còn ${dong(kq.chinh.gia)}. ` +
        `<button type="button" class="nut-chu" data-goi-y="nguoc" data-chu-thich="Mở hình các sơ đồ của đơn đã chỉnh này.">Xem sơ đồ</button></li>`);
    }
    if (kq.giaVai) dong1.push(`<li><strong>Giữ nguyên đơn:</strong> mua vải không quá ${nguyen(kq.giaVai)} đ/m (đang ${nguyen(g.vai_m)} đ/m).</li>`);
    if (kq.nhieuHon) dong1.push(`<li><strong>Đặt nhiều hơn:</strong> từ ${nguyen(kq.nhieuHon.tong)} cái thì còn ${dong(kq.nhieuHon.gia)}.</li>`);
    hop.innerHTML = `<p class="nguoc-chua">Còn thiếu ${dong(kq.giaGoc - muon)} mỗi cái. ${dong1.length ? "Muốn đạt giá này thì:" : `Chưa có cách nào đạt; thấp nhất tìm được là ${dong(kq.thapNhat)}.`}</p>`
      + (dong1.length ? `<ul>${dong1.join("")}</ul>` : "");
  }

  // Kéo thì chỉ tính lại số; thả tay ra mới hỏi máy chủ chọn lại bản rẻ nhất
  async function chotGia() {
    const pa = state.phuongAn, g = giaDangDat();
    if (!pa || (pa.gia.vai_m === g.vai_m && pa.gia.ban === g.ban)) return;
    const gia = { vai_m: g.vai_m, ban: g.ban };
    try {
      const kq = await goi("/api/phuong-an-gia", { session_id: pa.goc, gia });
      const nay = giaDangDat();
      if (pa !== state.phuongAn || nay.vai_m !== gia.vai_m || nay.ban !== gia.ban) return;
      G.doiGia(gia, kq.phuong_an);
      xoaLoi();
    } catch (err) {
      if (pa === state.phuongAn) baoLoi(err);
    }
  }

  function xoaLoi() {
    if (!bg || !bg.loi) return;
    bg.loi = null;
    veBaoGia();
  }

  async function moSoDo(keHoach, ten, ghiChu, nut) {
    const pa = state.phuongAn;
    nut.setAttribute("aria-busy", "true");
    nut.disabled = true;
    try {
      const kq = await goi("/api/mo-ke-hoach", { session_id: pa.goc, ke_hoach: keHoach });
      if (pa !== state.phuongAn) return;
      chuyenKhu("so_do");
      await G.moKeHoach(kq, ten, ghiChu);
      xoaLoi();
    } catch (err) {
      if (pa === state.phuongAn) baoLoi(err);
    } finally {
      nut.removeAttribute("aria-busy");
      nut.disabled = false;
    }
  }

  // --- Đánh đổi ---
  function nhanDuong(kq, lanDau = false) {
    const ds = kq.duong || [];
    dd = { ...(dd || {}), duong: ds, chon: ds.length - 1, itBan: kq.it_ban_nhat };
    if (lanDau) {
      dd.goc = ds[ds.length - 1]; // ít vải nhất khi chưa kéo thanh nào: mốc để nói tốn thêm bao nhiêu
      dd.khoang = kq.khoang;
      const [lop, dai] = [$("dd-lop"), $("dd-dai")];
      Object.assign(lop, { min: "1", max: String(kq.khoang.lop[1]) });
      lop.value = lop.max;
      Object.assign(dai, { min: String(Math.ceil(kq.khoang.dai_mm[0] / 10) * 10), max: String(Math.ceil(kq.khoang.dai_mm[1] / 10) * 10), step: "10" });
      dai.value = dai.max;
    }
    if (ds.length) {
      const ban = $("dd-ban");
      Object.assign(ban, { min: String(ds[0].so_ban), max: String(Math.max(ds[ds.length - 1].so_ban, ds[0].so_ban + 1)) });
      ban.value = String(ds[ds.length - 1].so_ban);
    }
    veDanhDoi();
  }

  function veDanhDoi() {
    if (!dd || !dd.khoang) return;
    const g = giaDangDat(), ds = dd.duong;
    $("dd-lop-so").textContent = `${$("dd-lop").value} lớp`;
    $("dd-dai-so").textContent = `${fmtNum(Number($("dd-dai").value) / 1000, 2)} m`;
    const kq = $("dd-kq"), nut = $("btn-dd-mo");
    nut.disabled = !ds.length;
    $("dd-ban").disabled = ds.length < 2;
    if (!ds.length) {
      $("dd-ban-so").textContent = "—";
      $("dd-bieu-do").innerHTML = "";
      kq.innerHTML = "<p><strong>Không cắt đủ đơn</strong> với bàn ngắn và xấp mỏng như vậy. Kéo hai thanh trên sang phải.</p>";
      return;
    }
    const p = ds[dd.chon], goc = dd.goc;
    const tien = ds.map((x) => tienCat({ vai_m: x.tong_vai_m, so_ban: x.so_ban }, g));
    const re = tien.indexOf(Math.min(...tien));
    $("dd-ban-so").textContent = `${$("dd-ban").value} bàn`;
    const day = (id) => Number($(id).value) >= Number($(id).max);
    if (ds.length === 1) { // một mốc thì không thành đường: nói thẳng thay cho biểu đồ một chấm
      $("dd-bieu-do").innerHTML = `<p class="bd-mot">${p.so_ban} bàn đã đủ: với các sơ đồ đã giác, thêm bàn cũng không bớt được vải.${
        day("dd-lop") && day("dd-dai") ? "<br>Kéo số lớp hoặc chiều dài bàn xuống để xem phải trả thêm bao nhiêu." : ""}</p>`;
    } else veBieuDo($("dd-bieu-do"), ds.map((x) => ({
      x: x.so_ban, y: x.tong_vai_m, chu: `${fmtNum(x.tong_vai_m, 2)} m`, chuDai: `${x.so_ban} bàn: ${fmtNum(x.tong_vai_m, 2)} m vải, sơ đồ dài nhất ${fmtNum(x.dai_nhat_m, 2)} m`,
    })), {
      xMin: ds[0].so_ban - 0.4, xMax: Math.max(ds[ds.length - 1].so_ban, ds[0].so_ban + 1) + 0.4, mocX: [...new Set(ds.map((x) => x.so_ban))],
      chuX: (x) => `${x} bàn`, chuY: (y) => fmtNum(y, yLe(ds.map((x) => ({ y: x.tong_vai_m })))), chon: dd.chon, nhan: dd.chon, vong: ds.length > 1 ? re : -1,
      moTa: `Mét vải ít nhất: ${ds.map((x) => `${x.so_ban} bàn ${fmtNum(x.tong_vai_m, 2)} m`).join(", ")}`,
      chonDiem: (i) => { dd.chon = i; $("dd-ban").value = String(ds[i].so_ban); veDanhDoi(); },
    });
    const vai = p.tong_vai_m - goc.tong_vai_m, ban = p.so_ban - goc.so_ban;
    const tong = vai * g.vai_m + ban * g.ban;
    const so1 = (x, le, donVi, gia) => `${x > 0 ? "thêm" : "bớt"} ${fmtNum(Math.abs(x), le)} ${donVi}` + (gia ? ` (${x > 0 ? "+" : "−"}${dong(Math.abs(x * gia))})` : "");
    const khac = [Math.abs(vai) >= 0.005 && so1(vai, 2, "m vải", g.vai_m), ban && so1(ban, 0, "bàn", g.ban)].filter(Boolean);
    kq.innerHTML = `<p class="dd-chinh"><strong>${fmtNum(p.tong_vai_m, 2)} m</strong> <span>${p.so_ban} bàn, ${p.so_so_do} sơ đồ, xấp cao nhất ${p.lop_nhat} lớp, sơ đồ dài nhất ${fmtNum(p.dai_nhat_m, 2)} m</span></p>`
      + `<p>${khac.length ? `So với bản ít vải nhất: ${khac.join(", ")}. ` + (Math.abs(tong) < 500 ? "Tổng tiền như nhau." : `Tổng cộng <strong class="${tong < 0 ? "tot" : "kem"}">${tong < 0 ? "rẻ hơn" : "tốn thêm"} ${dong(Math.abs(tong))}</strong>.`)
        : "Đây là bản ít vải nhất."}${ds.length > 1 ? " Vòng tròn đánh dấu mức rẻ nhất với giá đang đặt." : ""}</p>`;
  }

  // Kéo số lớp hoặc chiều dài bàn: hỏi lại máy chủ (vài chục mili giây), chỉ nhận câu trả lời của lần kéo cuối
  let hoiDuong = null;
  async function keoGioiHan() {
    if (!dd) return; // chưa có đường đánh đổi đầu tiên thì chưa có gì để kéo
    veDanhDoi();
    if (hoiDuong) hoiDuong.abort();
    const huy = hoiDuong = new AbortController(), cua = dd;
    const day = (id) => Number($(id).value) >= Number($(id).max);
    try {
      const kq = await goi("/api/danh-doi", {
        session_id: bg.goc, gia: { vai_m: so("bg-vai"), ban: so("bg-ban") }, kem_duong: true,
        lop: day("dd-lop") ? null : Number($("dd-lop").value), dai_mm: day("dd-dai") ? null : Number($("dd-dai").value),
      }, { signal: huy.signal });
      if (!dd || dd.goc !== cua.goc) return;
      nhanDuong(kq);
      xoaLoi();
    } catch (err) {
      if (err.name !== "AbortError" && dd && dd.goc === cua.goc) baoLoi(err);
    }
  }

  // Chép ra chữ để dán vào tin nhắn
  function chuBaoGia() {
    const g = giaDangDat(), goc = bg.gocRe, ten = ((state.deDaChay || {}).ten || "").replace(/\.json$/i, "");
    return [
      `Báo giá ${ten}: ${nguyen(bg.tong)} cái (${theoCo(bg.don).map(([co, n]) => `${co}: ${n}`).join(", ")})`,
      `${$("bg-gia-dau").textContent}: ${dong(giaCai(goc, g))} (vải ${nguyen(g.vai_m)} đ/m, ${nguyen(g.ban)} đ/bàn${g.may ? `, công may ${nguyen(g.may)} đ/cái` : ""}${g.lai ? `, lãi ${fmtNum(g.lai, 1)}%` : ""})`,
      ...bg.goiY.map((c) => `Nếu ${chuChinhDon(c.don, bg.don)} (${nguyen(tongCai(c.don))} cái): ${dong(c.gia)}`),
      "Theo số lượng: " + bg.so_luong.map(({ tong, cach }) => `${nguyen(tong)} cái ${dong(Math.min(...cach.map((c) => giaCai(c, g))))}`).join("; "),
    ].join("\n");
  }

  async function chepBaoGia(nut) {
    const chu = chuBaoGia();
    try {
      await navigator.clipboard.writeText(chu);
    } catch (_) { // trang mở qua http ở máy khác thì trình duyệt không cho dùng clipboard
      const o = document.createElement("textarea");
      o.value = chu;
      document.body.append(o);
      o.select();
      document.execCommand("copy");
      o.remove();
    }
    nut.textContent = "Đã chép";
    setTimeout(() => { nut.textContent = "Chép báo giá"; }, 1500);
  }

  function initBaoGia() {
    for (const id of ["bg-vai", "bg-ban"]) {
      const [o, keo] = [$(id), $(`${id}-keo`)];
      const doi = () => { if (bg) { veBaoGia(); veDanhDoi(); } };
      keo.addEventListener("input", () => { o.value = nguyen(Number(keo.value)); doi(); });
      o.addEventListener("input", () => { chamHangNghin(o); keo.value = String(so(id)); doi(); });
      for (const x of [o, keo]) x.addEventListener("change", chotGia);
    }
    for (const id of ["bg-may", "bg-lai"]) {
      $(id).addEventListener("input", (ev) => {
        if (id === "bg-may") chamHangNghin(ev.target);
        delete $("bg-muon").dataset.tuNhap;
        veBaoGia();
      });
    }
    $("bg-cho-bot").addEventListener("change", veBaoGia);
    $("bg-muon").addEventListener("input", (ev) => { chamHangNghin(ev.target); ev.target.dataset.tuNhap = "1"; veNguoc(); });
    $("khu-bao-gia").addEventListener("click", (ev) => {
      const nut = ev.target.closest("[data-goi-y]");
      if (!nut) return;
      const c = nut.dataset.goiY === "nguoc" ? bg.nguoc : bg.goiY[Number(nut.dataset.goiY)];
      const ten = c.them && c.bot ? "Đơn đổi cỡ" : `Đơn ${c.them ? "thêm" : "bớt"} ${c.them + c.bot} cái`;
      moSoDo(c.ke_hoach, ten, chuChinhDon(c.don, bg.don), nut);
    });
    $("dd-ban").addEventListener("input", () => {
      const v = Number($("dd-ban").value);
      dd.chon = Math.max(0, dd.duong.findLastIndex((p) => p.so_ban <= v));
      veDanhDoi();
    });
    for (const id of ["dd-lop", "dd-dai"]) $(id).addEventListener("input", keoGioiHan);
    $("btn-dd-mo").addEventListener("click", (ev) => {
      const p = dd.duong[dd.chon];
      const co = state.phuongAn.ds.findIndex((x) => x.khoa === p.khoa);
      if (co >= 0) { // đã có sẵn trong các phương án thì mở luôn
        chuyenKhu("so_do");
        G.chonPhuongAn(co);
        return;
      }
      moSoDo(p.ke_hoach, `Tự chọn, ${p.lop_nhat} lớp`, "", ev.currentTarget);
    });
    $("btn-bg-chep").addEventListener("click", (ev) => chepBaoGia(ev.currentTarget));
    $("btn-bg-chay").addEventListener("click", chayRoiVe);
    $("btn-bg-don-nho").addEventListener("click", chayDonNho);
    $("btn-doi-gia").addEventListener("click", () => chuyenKhu("bao_gia"));
    $("btn-ve-don-goc").addEventListener("click", () => G.chonPhuongAn(state.phuongAn.ds.findIndex((p) => !p.donChinh)));
    new ResizeObserver(() => { if (khung.dataset.khu === "bao_gia") veDanhDoi(); }).observe($("dd-bieu-do"));
  }

  // ======================================================================================
  // 3. Kiểm định file
  // ======================================================================================
  // tu_file: người dùng tự thả file kết quả vào, chứ không phải bản đang xem
  // kqCua: bản gốc mà `kq` đang hiện được chấm từ đó; khác `goc` nghĩa là file mới chưa chấm được
  const kd = { de: null, goc: null, dang: null, kq: null, kqCua: null, so_do: 0, loi: -1, manh: -1, seq: 0, dangKiem: false, xem: null, tu_file: false };

  const chep = (o) => JSON.parse(JSON.stringify(o));

  function deBenTrai() { // đề của kết quả đang xem, chưa chạy thì đề đang mở ở cột trái
    if (state.deDaChay) return { ...state.deDaChay };
    return state.de ? { de: state.de, ten: state.deTen, huong: $("de-huong").value } : null;
  }

  function moKiemDinh() {
    if (!kd.de) {
      const de = deBenTrai();
      if (de) datDe(de);
    }
    const co = Boolean(state.kqDe && state.phuongAn);
    $("btn-kd-dang-xem").disabled = !co;
    $("kd-trong").classList.toggle("hidden", Boolean(kd.kq) || co);
    veNutTrong("btn-kd-chay", "Chạy đề đang mở rồi kiểm");
    $("kd-trong-chu").textContent = "Thả file đề và file kết quả vào ô phía trên. Web kiểm đủ 8 điều kiện của đề và chỉ đúng chỗ sai trên hình."
      + (dangChay() ? " Máy đang tối ưu, giác xong thì file của kết quả đó được kiểm ngay tại đây." : "")
      + (dangXemSoDoLe() ? " Sơ đồ theo tỷ lệ đang xem chưa phải kế hoạch cả đơn nên không có file nộp để kiểm." : "");
    if (!kd.dang && co) kiemBanDangXem();
    else if (kd.kq) veHinhKiem();
  }

  function datDe(de) {
    kd.de = de;
    $("kd-de").textContent = de.ten || "file đề";
    if (de.huong) $("kd-huong").value = de.huong;
  }

  function huyLuotKiem() { // câu trả lời đang chờ không còn đúng với file đang giữ
    kd.seq += 1;
    datDangKiem(false);
  }

  function datKetQua(kq, ten, tuFile) {
    huyLuotKiem();
    kd.goc = kq;
    kd.dang = chep(kq);
    kd.tu_file = tuFile;
    kd.so_do = 0;
    kd.loi = kd.manh = -1;
    $("kd-ket-qua").textContent = ten;
    $("btn-kd-khoi-phuc").disabled = true;
  }

  function boKetQua() {
    huyLuotKiem();
    kd.goc = kd.dang = null;
    $("kd-ket-qua").textContent = "Chưa có";
    anKetQuaKiem();
  }

  function anKetQuaKiem() {
    kd.kq = kd.kqCua = null;
    $("kd-noi-dung").classList.add("hidden");
    $("kd-trong").classList.remove("hidden");
  }

  function loiKiem(chu) {
    $("kd-loi").textContent = chu || "";
    $("kd-loi").classList.toggle("hidden", !chu);
  }

  async function kiemBanDangXem() {
    loiKiem("");
    const nut = $("btn-kd-dang-xem"), seq = kd.seq, pa = state.phuongAn, viec = kd.xem = {};
    // Trong lúc chờ lấy file mà người dùng thả file khác vào hoặc có kết quả mới thì bỏ, không đè lên
    const cu = () => seq !== kd.seq || pa !== state.phuongAn || viec !== kd.xem;
    nut.setAttribute("aria-busy", "true");
    nut.disabled = true;
    try {
      await G.choKiemXong();
      const file = await G.layFileNop();
      const kq = JSON.parse(await file.text());
      if (cu()) return;
      datDe(deBenTrai());
      datKetQua(kq, file.name, false);
      await kiem();
    } catch (err) {
      if (!cu()) loiKiem(err.message || String(err));
    } finally {
      if (viec === kd.xem) { // lần bấm sau còn đang chạy thì để nó tự trả nút
        nut.removeAttribute("aria-busy");
        nut.disabled = !(state.kqDe && state.phuongAn);
      }
    }
  }

  // File nào có order và pieces là đề, có markers và placements là kết quả
  async function nhanFile(ds) {
    loiKiem("");
    try {
      let coDe = false, coKq = false;
      for (const f of ds) {
        let o;
        try {
          o = JSON.parse(await f.text());
        } catch (_) {
          throw new Error(`${f.name} không phải file JSON hợp lệ.`);
        }
        if (o && o.order && o.pieces) {
          datDe({ de: o, ten: f.name });
          coDe = true;
        } else if (o && o.markers && o.placements) {
          datKetQua(o, f.name, true);
          coKq = true;
        } else throw new Error(`${f.name} không phải file đề (cần W, order, pieces) và cũng không phải file kết quả (cần markers, placements).`);
      }
      if (!kd.de) throw new Error("Đã có file kết quả, còn thiếu file đề. Thả thêm file đề vào, hoặc chọn đề ở cột trái.");
      if (coDe && !coKq && !kd.tu_file) boKetQua(); // bản đang xem là của đề cũ, đem chấm với đề mới chỉ ra lỗi giả
      if (kd.dang) await kiem();
      else loiKiem(`Đã nhận đề ${kd.de.ten}. Thả thêm file kết quả của đề này để chấm.`);
    } catch (err) {
      loiKiem(err.message || String(err));
    }
  }

  // Bản đang xem thì chấm theo giới hạn đã chạy ra nó; file thả vào thì theo ô bên trái, nếu cùng một đề
  function gioiHanKiem() {
    const cungDe = (de) => kd.de.de === de || JSON.stringify(kd.de.de) === JSON.stringify(de); // thả lại đúng file đề đang mở vẫn là một đề
    if (!kd.tu_file && state.deDaChay && cungDe(state.deDaChay.de)) return state.deDaChay.gioiHan;
    if (!cungDe(state.de)) return {};
    return Object.fromEntries([["lop_toi_da", "de-lop"], ["ao_toi_da", "de-bo"], ["dai_toi_da", "de-dai"]]
      .filter(([, id]) => !G.laDeXuat($(id))).map(([k, id]) => [k, Number($(id).value)]));
  }

  // Trả về false khi máy chủ không chấm được bản đang giữ
  async function kiem() {
    const seq = ++kd.seq;
    datDangKiem(true);
    try {
      const kq = await goi("/api/kiem-dinh", { de: kd.de.de, kq: kd.dang, huong: $("kd-huong").value, ...gioiHanKiem(), tim_cap_sat: true });
      if (seq !== kd.seq) return true;
      loiKiem("");
      kd.kq = kq;
      kd.kqCua = kd.goc;
      kd.so_do = Math.min(kd.so_do, Math.max(0, kq.so_do.length - 1));
      // Trỏ ngay vào lỗi đầu tiên, ưu tiên chỗ chồng vì nhìn được trên hình
      kd.loi = kq.loi.findIndex((l) => l.diem);
      if (kd.loi < 0) kd.loi = kq.loi.length ? 0 : -1;
      if (kd.loi >= 0 && kq.loi[kd.loi].so_do !== null) kd.so_do = kq.loi[kd.loi].so_do;
      $("kd-noi-dung").classList.remove("hidden");
      $("kd-trong").classList.add("hidden");
      veKiemDinh();
      return true;
    } catch (err) {
      if (seq !== kd.seq) return true;
      loiKiem(err.message || String(err));
      if (kd.kqCua !== kd.goc) anKetQuaKiem(); // đừng để bảng điểm của file trước nằm dưới tên file này
      return false;
    } finally {
      if (seq === kd.seq) datDangKiem(false);
    }
  }

  function veKiemDinh() {
    const { kq } = kd;
    const soSai = kq.dieu_kien.filter((d) => d.so_loi).length;
    $("kd-dau").className = `kd-dau ${kq.dat ? "dat" : "khong-dat"}${kd.dangKiem ? " dang-kiem" : ""}`;
    $("kd-dau").innerHTML = `<strong>${kq.dat ? "Đạt" : "Không đạt"}</strong><span>${kq.dat
      ? `Đúng cả ${kq.dieu_kien.filter((d) => !d.bo_qua).length} điều kiện của đề, ${nguyen(kq.so_do.reduce((a, s) => a + s.chi_tiet.length, 0))} mảnh trên ${kq.so_do.length} sơ đồ.`
      : `${nguyen(kq.so_loi)} lỗi, vi phạm ${soSai} điều kiện của đề. Có lỗi thì bị xếp dưới mọi kết quả hợp lệ.`}</span>`;
    $("kd-dieu-kien").innerHTML = kq.dieu_kien.map((d) => {
      const [lop, dau, chu] = d.bo_qua ? ["bo-qua", "–", "chỉ xét khi bạn tự nhập giới hạn"] : d.so_loi ? ["sai", "✕", `${nguyen(d.so_loi)} lỗi`] : ["dung", "✓", "đạt"];
      return `<li class="${lop}"><i aria-hidden="true">${dau}</i><span>${escapeHtml(d.ten)}</span><small>${chu}</small></li>`;
    }).join("");
    $("kd-so-loi").textContent = kq.so_loi > kq.loi.length ? `hiện ${kq.loi.length} trong ${nguyen(kq.so_loi)}` : "";
    $("kd-ds-loi").innerHTML = kq.loi.length ? kq.loi.map((l, i) =>
      `<li><button type="button" data-loi="${i}"${i === kd.loi ? ' aria-current="true"' : ""} data-chu-thich="Bấm để tới đúng chỗ sai trên hình.">${escapeHtml(l.cau)}</button></li>`).join("")
      : '<li class="khong-loi">Không có lỗi nào.</li>';
    const c = kq.chi_tieu;
    $("kd-chi-tieu").innerHTML = [["Số sơ đồ", c.so_so_do], ["Số bàn trải", c.so_ban],
      ["Dài từng sơ đồ", c.dai_mm.map((d) => `${fmtNum(d / 1000, 3)} m`).join(", ")], ["Hiệu suất", `${fmtNum(c.hieu_suat_pct, 2)}%`],
      ["Tổng vải", `${fmtNum(c.tong_vai_m, 2)} m`], ["Định mức", `${fmtNum(c.dinh_muc_m, 4)} m/sp`], ["Vải thừa", `${fmtNum(c.vai_thua_m, 2)} m`],
      ["Đặt / cắt đủ bộ", kq.san_luong.map((s) => `${escapeHtml(s.size)}: ${s.dat}/${s.cat}`).join(", ")]]
      .map(([ten, v]) => `<div><dt>${ten}</dt><dd>${v}</dd></div>`).join("");
    veHinhKiem();
  }

  const loiCuaSoDo = () => kd.kq.loi.map((l, i) => ({ ...l, i })).filter((l) => l.so_do === kd.so_do);

  function veHinhKiem() {
    const { kq } = kd, sd = kq.so_do[kd.so_do];
    $("kd-tab").innerHTML = kq.so_do.map((s, i) => `<button type="button" class="marker-tab${i === kd.so_do ? " active" : ""}" data-kd-so-do="${i}" aria-pressed="${i === kd.so_do}" ` +
      `data-chu-thich="Xem sơ đồ này. Số lớp từng bàn: ${s.lop.join(" + ") || "thiếu"}.">Sơ đồ ${escapeHtml(s.ma)}` +
      `${kq.loi.some((l) => l.so_do === i) ? '<b class="dau-tab dau-loi" role="img" aria-label="có lỗi">!</b>' : ""}<span class="tab-sub">${fmtNum(s.hieu_suat_pct, 1)}%</span></button>`).join("");
    const svg = $("kd-hinh");
    if (!sd || !sd.chi_tiet.length) {
      svg.innerHTML = "";
      $("kd-lup").classList.add("hidden");
      return;
    }
    const kho = kq.kho_vai, ds = loiCuaSoDo();
    // Mảnh sai tô đỏ đặc; mảnh vốn đúng mà bộ của nó thiếu mảnh khác thì chỉ viền đứt, để chỗ sai thật không bị chìm
    const sai = new Set(ds.filter((l) => !l.ca_bo).flatMap((l) => l.manh)), thieu = new Set(ds.filter((l) => l.ca_bo).flatMap((l) => l.manh));
    // Khung nhìn gồm cả mảnh bị đẩy ra ngoài vải
    const xs = sd.chi_tiet.flatMap((c) => c.vertices.map((q) => q[0])), ys = sd.chi_tiet.flatMap((c) => c.vertices.map((q) => q[1]));
    const [x0, x1] = [Math.min(0, ...cucTri(xs)), Math.max(...cucTri(xs), sd.dai_mm)], [y0, y1] = [Math.min(0, ...cucTri(ys)), Math.max(kho, ...cucTri(ys))];
    const w = x1 - x0, h = y1 - y0, px = w / Math.max(300, svg.clientWidth || 1000); // px: số mm ứng với một điểm ảnh
    svg.setAttribute("viewBox", `${x0} ${kho - y1} ${w} ${h}`);
    svg.style.aspectRatio = `${w} / ${h}`;
    const diem = (c) => c.vertices.map(([x, y]) => `${x},${(kho - y).toFixed(4)}`).join(" ");
    const manh = sd.chi_tiet.map((c, i) => `<polygon data-manh="${i}" class="kd-manh${sai.has(i) ? " sai" : thieu.has(i) ? " thieu" : ""}${i === kd.manh ? " chon" : ""}" points="${diem(c)}"/>`);
    const so1 = ds.slice(0, 40).map((l) => {
      const [x, y] = l.diem || tamManh(sd.chi_tiet[l.manh[0]]) || [];
      if (x === undefined) return "";
      const nay = l.i === kd.loi;
      // Số thứ tự nằm chéo góc trên bên phải; sát mép hình thì lật sang phía còn chỗ
      const nx = x + (x + 32 * px > x1 ? -20 : 20) * px, ny = kho - y + (y + 30 * px > y1 ? 18 : -18) * px;
      return `<g class="kd-so${nay ? " nay" : ""}" data-loi="${l.i}">${l.diem ? `<circle class="vong" cx="${x}" cy="${kho - y}" r="${(nay ? 17 : 12) * px}"/>` : ""}` +
        `<circle class="nen" cx="${nx}" cy="${ny}" r="${10 * px}"/><text x="${nx}" y="${ny + 4 * px}" font-size="${12 * px}">${l.i + 1}</text></g>`;
    });
    svg.innerHTML = `<rect class="vai" x="0" y="0" width="${sd.dai_mm}" height="${kho}"/>${manh.join("")}${so1.join("")}`;
    veKinhLup(sd);
  }

  const cucTri = (ds) => ds.reduce(([a, b], v) => [Math.min(a, v), Math.max(b, v)], [Infinity, -Infinity]);
  const tamManh = (c) => c && [0, 1].map((k) => cucTri(c.vertices.map((q) => q[k])).reduce((a, b) => a + b) / 2);

  // Kính lúp: phóng to đúng chỗ chồng, vì 0,05 mm thì trên hình cả sơ đồ không thể thấy. Lỗi khác thì phóng to mảnh sai,
  // không có lỗi thì soi chỗ sát nhau nhất của sơ đồ
  function veKinhLup(sd) {
    const l = kd.kq.loi[kd.loi], loi = l && l.so_do === kd.so_do ? l : null, sat = sd.cap_sat;
    const mm = (v) => `<strong>${String(Number(v.toPrecision(v < 10 ? 2 : 3))).replace(".", ",")} mm</strong>`;
    let x, y, rong, cap = null, chu;
    if (loi && loi.diem && loi.sau) {
      [x, y] = loi.diem;
      rong = Math.min(400, Math.max(0.4, loi.sau * 12));
      cap = loi.manh;
      chu = `Phần đỏ là chỗ chồng, sâu ${mm(loi.sau)}. Khung này rộng ${mm(rong)} trên vải.`;
    } else if (loi && loi.manh.length && !loi.ca_bo) {
      const c = sd.chi_tiet[loi.manh[0]], [u, v] = [0, 1].map((k) => cucTri(c.vertices.map((q) => q[k])));
      [x, y] = tamManh(c);
      rong = 1.15 * Math.max(u[1] - u[0], v[1] - v[0]);
      chu = `Mảnh đang báo lỗi, tô đỏ. Khung này rộng ${mm(rong)} trên vải.`;
    } else if (!loi && sat) {
      [x, y] = sat.diem;
      rong = Math.max(0.05, sat.khe * 12);
      chu = `Chỗ sát nhau nhất của sơ đồ này: hở ${mm(sat.khe)}, chưa chồng. Khung này rộng ${mm(rong)} trên vải.`;
    }
    $("kd-lup").classList.toggle("hidden", !rong);
    if (!rong) return;
    // Chỉ vẽ mảnh có mặt trong khung, và tính quanh tâm khung để số nhỏ không mất chữ số lẻ
    const trong = (c) => [[0, x], [1, y]].every(([k, o]) => { const [a, b] = cucTri(c.vertices.map((q) => q[k])); return a < o + rong / 2 && b > o - rong / 2; });
    const ve = (cap || sd.chi_tiet.map((c, i) => i).filter((i) => trong(sd.chi_tiet[i])))
      .map((i, thu) => ({ d: sd.chi_tiet[i].vertices.map(([u, v]) => `${(u - x).toFixed(5)},${(y - v).toFixed(5)}`).join(" "),
        lop: loi && !cap && loi.manh.includes(i) ? "sai" : (cap ? thu : i === (sat || {}).manh) ? "b" : "a" }));
    $("kd-lup-hinh").setAttribute("viewBox", `${-rong / 2} ${-rong / 2} ${rong} ${rong}`);
    $("kd-lup-hinh").innerHTML = ve.map((m) => `<polygon class="${m.lop}" points="${m.d}"/>`).join("") +
      (cap ? `<defs><clipPath id="kd-cat"><polygon points="${ve[0].d}"/></clipPath></defs><polygon class="chong" points="${ve[1].d}" clip-path="url(#kd-cat)"/>` : "") +
      ve.map((m) => `<polygon class="vien" points="${m.d}"/>`).join("");
    $("kd-lup-chu").innerHTML = chu;
  }

  // --- Thử phá: sửa thẳng vào bản sao của file rồi kiểm lại ---
  const mucCua = (i) => kd.dang.placements[kd.kq.so_do[kd.so_do].chi_tiet[i].muc];
  function datDangKiem(co) {
    kd.dangKiem = co;
    $("kd-dau").classList.toggle("dang-kiem", co);
  }

  // Số thứ tự mảnh lấy từ lần chấm gần nhất, nên mỗi lần sửa phải chấm xong mới sửa tiếp; chấm lỗi thì trả lại như trước
  async function suaRoiKiem(sua) {
    if (kd.dangKiem) return;
    const truoc = chep(kd.dang), goc = kd.goc;
    sua();
    $("btn-kd-khoi-phuc").disabled = false;
    if (!(await kiem()) && kd.goc === goc) kd.dang = truoc;
  }

  function manhGiua(sd) { // mảnh đang chọn, chưa chọn thì mảnh gần giữa sơ đồ nhất
    if (kd.manh >= 0 && kd.manh < sd.chi_tiet.length) return kd.manh;
    const xa = sd.chi_tiet.map((c) => { const [x, y] = tamManh(c); return Math.hypot(x - sd.dai_mm / 2, y - kd.kq.kho_vai / 2); });
    return xa.indexOf(Math.min(...xa));
  }

  function phaFile(kieu) {
    const sd = kd.kq.so_do[kd.so_do];
    if (!sd || !sd.chi_tiet.length) return;
    const i = manhGiua(sd), [cx, cy] = tamManh(sd.chi_tiet[i]);
    const doi = (k, f) => { const p = mucCua(k); p.vertices = p.vertices.map(f); };
    const s = sd.cap_sat, m = kd.dang.markers.find((o) => o && String(o.marker_id) === sd.ma);
    if (kieu === "dich" && !s) return;
    if (kieu === "lop" && !(m && sd.lop.length)) return; // số lớp của sơ đồ này đang sai định dạng, không có gì để bớt
    suaRoiKiem(() => {
      if (kieu === "dich") {
        const xa = s.khe + 0.05;
        doi(s.manh, ([x, y]) => [x + s.huong[0] * xa, y + s.huong[1] * xa]);
      } else if (kieu === "xoay") {
        const [c, si] = [Math.cos(Math.PI / 60), Math.sin(Math.PI / 60)];
        doi(i, ([x, y]) => [cx + c * (x - cx) - si * (y - cy), cy + si * (x - cx) + c * (y - cy)]);
      } else if (kieu === "lat") doi(i, ([x, y]) => [2 * cx - x, y]);
      else if (kieu === "bo") kd.dang.placements.splice(sd.chi_tiet[i].muc, 1);
      else {
        m.spreads[m.spreads.length - 1] -= 1;
        if (!m.spreads[m.spreads.length - 1]) m.spreads.pop();
      }
      if (kieu !== "dich") kd.manh = -1;
    });
  }

  function initKeoManh() {
    const svg = $("kd-hinh");
    let keo = null;
    svg.addEventListener("pointerdown", (ev) => {
      const loi = ev.target.closest("[data-loi]");
      if (loi) {
        chonLoi(Number(loi.dataset.loi));
        return;
      }
      const el = ev.target.closest("[data-manh]");
      if (!el || ev.button || kd.dangKiem) return;
      ev.preventDefault();
      keo = { el, i: Number(el.dataset.manh), x: ev.clientX, y: ev.clientY, tyLe: 1 / svg.getScreenCTM().a, dx: 0, dy: 0 };
      kd.manh = keo.i;
      for (const o of svg.querySelectorAll(".chon")) o.classList.remove("chon");
      el.classList.add("chon");
      svg.setPointerCapture(ev.pointerId);
    });
    svg.addEventListener("pointermove", (ev) => {
      if (!keo) return;
      keo.dx = (ev.clientX - keo.x) * keo.tyLe;
      keo.dy = (ev.clientY - keo.y) * keo.tyLe;
      keo.el.setAttribute("transform", `translate(${keo.dx} ${keo.dy})`);
    });
    const tha = () => {
      if (!keo) return;
      const { i, dx, dy, tyLe } = keo;
      keo = null;
      if (Math.hypot(dx, dy) < 3 * tyLe) return; // chỉ là bấm chọn
      suaRoiKiem(() => {
        const p = mucCua(i);
        p.vertices = p.vertices.map(([x, y]) => [x + dx, y - dy]);
      });
    };
    svg.addEventListener("pointerup", tha);
    svg.addEventListener("pointercancel", tha);
  }

  function chonLoi(i) {
    kd.loi = i;
    if (kd.kq.loi[i].so_do !== null) kd.so_do = kd.kq.loi[i].so_do;
    for (const nut of $("kd-ds-loi").querySelectorAll("[data-loi]")) {
      if (Number(nut.dataset.loi) === i) nut.setAttribute("aria-current", "true"); else nut.removeAttribute("aria-current");
    }
    veHinhKiem();
  }

  function initKiemDinh() {
    $("btn-kd-dang-xem").addEventListener("click", kiemBanDangXem);
    $("btn-kd-chay").addEventListener("click", chayRoiVe);
    $("kd-file").addEventListener("change", async (ev) => {
      await nhanFile([...ev.target.files]);
      ev.target.value = ""; // chọn lại đúng file vừa sửa thì vẫn nhận
    });
    const tha = $("kd-tha"), khu = $("khu-kiem-dinh");
    khu.addEventListener("dragover", (ev) => { ev.preventDefault(); tha.classList.add("dang-keo"); });
    khu.addEventListener("dragleave", (ev) => { if (!khu.contains(ev.relatedTarget)) tha.classList.remove("dang-keo"); });
    khu.addEventListener("drop", (ev) => {
      ev.preventDefault();
      tha.classList.remove("dang-keo");
      if (ev.dataTransfer.files.length) nhanFile([...ev.dataTransfer.files]);
    });
    $("kd-huong").addEventListener("change", () => { if (kd.dang) kiem(); });
    $("kd-tab").addEventListener("click", (ev) => {
      const nut = ev.target.closest("[data-kd-so-do]");
      if (!nut) return;
      kd.so_do = Number(nut.dataset.kdSoDo);
      kd.manh = -1;
      kd.loi = kd.kq.loi.findIndex((l) => l.so_do === kd.so_do);
      veKiemDinh();
    });
    $("kd-ds-loi").addEventListener("click", (ev) => {
      const nut = ev.target.closest("[data-loi]");
      if (nut) chonLoi(Number(nut.dataset.loi));
    });
    for (const nut of document.querySelectorAll("[data-pha].btn")) nut.addEventListener("click", () => phaFile(nut.dataset.pha));
    $("btn-kd-khoi-phuc").addEventListener("click", async () => {
      kd.dang = chep(kd.goc);
      kd.manh = -1;
      $("btn-kd-khoi-phuc").disabled = true;
      if (!(await kiem())) anKetQuaKiem(); // hình đang hiện là của bản đã phá, không khớp bản vừa khôi phục
    });
    new ResizeObserver(() => { if (khung.dataset.khu === "kiem_dinh" && kd.kq) veHinhKiem(); }).observe($("kd-hinh").parentElement);
    initKeoManh();
  }

  // Có kết quả mới: số báo giá và bản đang kiểm của kết quả trước không còn đúng, trừ file người dùng tự thả vào
  document.addEventListener("giac:ket-qua", () => {
    bg = dd = null;
    if (hoiDuong) hoiDuong.abort();
    if (!kd.tu_file) {
      boKetQua();
      kd.de = null;
    }
    const ve = khung.dataset.khu === "so_do" && luot && luot.veKhu;
    if (luot) luot.veKhu = null;
    if (ve) chuyenKhu(ve);
    else if (khung.dataset.khu === "bao_gia") moBaoGia();
    else if (khung.dataset.khu === "kiem_dinh") moKiemDinh();
  });
  for (const nut of document.querySelectorAll("[data-khu-chon]")) nut.addEventListener("click", () => chuyenKhu(nut.dataset.khuChon));
  for (const nut of document.querySelectorAll(".nguon-btn")) nut.addEventListener("click", () => { if (state.nguon !== "de") chuyenKhu("so_do"); });
  initTrucTiep();
  initBaoGia();
  initKiemDinh();
})();
