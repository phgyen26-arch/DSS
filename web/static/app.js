/* GIAO DIỆN WEB: mỗi màn hình là một hàm trong đối tượng MAN_HINH ở cuối file */
"use strict";

// ---------------------------------------------------------------
// 1. HÀM DÙNG CHUNG
// ---------------------------------------------------------------
const KHU_VUC = { "Africa": "Châu Phi", "East Asia": "Đông Á", "Europe": "Châu Âu", "Middle East": "Trung Đông",
  "North America": "Bắc Mỹ", "Oceania": "Châu Đại Dương", "South America": "Nam Mỹ", "South Asia": "Nam Á" };
const TEN_UU_TIEN = { 1: "Khẩn cấp", 2: "Cần đặt", 3: "Đủ hàng" };
const kv = r => KHU_VUC[r] || r;
const muc = d => Number(d.priority[0]);
const so = (n, le = 0) => Number(n).toLocaleString("vi-VN", { maximumFractionDigits: le });
const ngayVN = s => s.split("-").reverse().join("/");
const trieu = n => n >= 1e6 ? so(n / 1e6, 2) + " triệu" : n >= 1e4 ? so(n / 1e3) + " nghìn" : so(n);
const $ = s => document.querySelector(s);
let KT = null;      // dữ liệu khởi tạo: danh sách thuốc, khu vực, cài đặt

/** Tạo phần tử HTML. Chữ luôn được chèn bằng textContent nên an toàn. */
function el(the, thuoc = {}, ...con) {
  const e = document.createElement(the);
  for (const [k, v] of Object.entries(thuoc)) {
    if (k.startsWith("on")) e.addEventListener(k.slice(2), v);
    else if (k in e && k !== "list") e[k] = v; else e.setAttribute(k, v);
  }
  e.append(...con.flat(Infinity).filter(c => c !== null && c !== undefined && c !== false));
  return e;
}
function sv(the, thuoc = {}, chu) {
  const e = document.createElementNS("http://www.w3.org/2000/svg", the);
  for (const [k, v] of Object.entries(thuoc)) e.setAttribute(k, v);
  if (chu !== undefined) e.textContent = chu;
  return e;
}
/** Gọi máy chủ. Có "gui" thì gửi dữ liệu lên, không có thì chỉ đọc. */
async function goi(duong, gui) {
  let r;
  try {
    r = await fetch(duong, gui && { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(gui) });
  } catch { throw new Error("Không kết nối được máy chủ. Kiểm tra cửa sổ chay_web.bat còn mở không."); }
  const d = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(d.loi || "Máy chủ gặp lỗi, xem chi tiết ở cửa sổ chay_web.bat.");
  return d;
}
function bao(chu, loi = false) {
  const o = el("div", { className: loi ? "loi" : "" }, chu);
  $("#thong-bao").append(o); setTimeout(() => o.remove(), loi ? 7000 : 3500);
}
/** Chạy một việc; nếu lỗi thì hiện thông báo. */
const thu = viec => async (...a) => { try { await viec(...a); } catch (e) { bao(e.message, true); } };
const nhan = d => el("span", { className: "nhan nhan-" + muc(d) }, TEN_UU_TIEN[muc(d)]);
const khung = (ten, ...con) => el("section", { className: "khung" }, el("header", {}, el("h2", {}, ten)), con);
const dau = (ten, phu, ...nut) => el("div", { className: "dau" }, el("div", {}, el("h1", {}, ten), el("p", { className: "phu" }, phu)), nut);
function bang(cot, dong) {   // cot: [[tên, có phải số không], ...]
  return el("div", { className: "cuon" }, el("table", {},
    el("thead", {}, el("tr", {}, cot.map(([t, s]) => el("th", { className: s ? "so" : "", scope: "col" }, t)))),
    el("tbody", {}, dong.map(d => el("tr", {}, d.map((o, i) => el("td", { className: cot[i][1] ? "so" : "" }, o)))))));
}
const chon = (ds, ten, doi, gt = "") => el("select", { onchange: e => doi(e.target.value) },
  el("option", { value: "" }, "Tất cả"), ds.map(x => el("option", { value: x, selected: x === gt }, ten(x))));
const nhanO = (chu, o) => el("label", {}, chu, o);

function hienChuGiai(e, tieuDe, dong) {
  const o = $("#chu-giai");
  o.replaceChildren(el("div", {}, tieuDe), ...dong.map(([gt, ten]) => el("div", {}, el("b", {}, gt), " " + ten)));
  o.hidden = false;
  const r = e.type === "focus" ? e.target.getBoundingClientRect() : { left: e.clientX, bottom: e.clientY };
  o.style.left = Math.min(r.left + 14, innerWidth - o.offsetWidth - 8) + "px";
  o.style.top = Math.min(r.bottom + 14, innerHeight - o.offsetHeight - 8) + "px";
}
const anChuGiai = () => { $("#chu-giai").hidden = true; };

// ---------------------------------------------------------------
// 2. BIỂU ĐỒ
// ---------------------------------------------------------------
/** Biểu đồ đường. chuoi: [{ten, mau, net, diem: [số hoặc null]}], nhanX: tên từng vị trí. */
function bieuDoDuong({ chuoi, nhanX, vachX, nguong, cao = 260, rong = 860, mo }) {
  const T = 16, P = 24, D = 26, tr = 62, W = rong - tr - P, H = cao - T - D, n = nhanX.length;
  const dinh = Math.max(...chuoi.flatMap(c => c.diem.filter(x => x !== null)), nguong ? nguong.so : 0) * 1.06;
  const buocTho = dinh / 4, mu = 10 ** Math.floor(Math.log10(buocTho));
  const buoc = [1, 2, 2.5, 5, 10].map(k => k * mu).find(b => b >= buocTho), max = Math.ceil(dinh / buoc) * buoc;
  const x = i => tr + i / (n - 1) * W, y = v => T + H - v / max * H;
  const s = sv("svg", { viewBox: `0 0 ${rong} ${cao}`, class: "bd", role: "img", "aria-label": mo });
  for (let v = 0; v <= max + 1; v += buoc) {
    s.append(sv("line", { x1: tr, x2: rong - P, y1: y(v), y2: y(v), stroke: "#e3eaec" }),
      sv("text", { x: tr - 8, y: y(v) + 4, "text-anchor": "end" }, v === 0 ? "0" : max >= 1e6 ? so(v / 1e6, 2) + " tr" : max >= 1e4 ? so(v / 1e3, 1) + " ng" : so(v)));
  }
  vachX.forEach(([i, chu]) => s.append(sv("text", { x: x(i), y: cao - 6, "text-anchor": i === n - 1 ? "end" : "middle" }, chu)));
  if (nguong) s.append(sv("line", { x1: tr, x2: rong - P, y1: y(nguong.so), y2: y(nguong.so), stroke: "#4c666e", "stroke-width": 1.5, "stroke-dasharray": "6 4" }),
    sv("text", { x: x(8.5), y: y(nguong.so) - 6 }, `${nguong.ten} ${so(nguong.so)}`));
  chuoi.forEach(c => {
    let d = "", truoc = false;
    c.diem.forEach((v, i) => { if (v !== null) d += `${truoc ? "L" : "M"}${x(i).toFixed(1)} ${y(v).toFixed(1)}`; truoc = v !== null; });
    s.append(sv("path", { d, fill: "none", stroke: c.mau, "stroke-width": 2, "stroke-linejoin": "round", "stroke-linecap": "round", ...(c.net && { "stroke-dasharray": "2 5" }) }));
  });
  const keo = sv("line", { y1: T, y2: T + H, stroke: "#4c666e", visibility: "hidden" }); s.append(keo);
  const vung = sv("rect", { x: tr, y: T, width: W, height: H, fill: "transparent" }); s.append(vung);
  vung.addEventListener("pointermove", e => {
    const b = vung.getBoundingClientRect(), i = Math.max(0, Math.min(n - 1, Math.round((e.clientX - b.left) / b.width * (n - 1))));
    keo.setAttribute("x1", x(i)); keo.setAttribute("x2", x(i)); keo.setAttribute("visibility", "visible");
    hienChuGiai(e, nhanX[i], chuoi.filter(c => c.diem[i] !== null).map(c => [so(c.diem[i]), c.ten]));
  });
  vung.addEventListener("pointerleave", () => { keo.setAttribute("visibility", "hidden"); anChuGiai(); });
  const chuThich = el("div", { className: "giai-thich" }, chuoi.map(c => {
    const g = sv("svg", { width: 26, height: 8, style: "margin-right:6px" });
    g.append(sv("line", { x1: 1, x2: 25, y1: 4, y2: 4, stroke: c.mau, "stroke-width": 2, "stroke-linecap": "round", ...(c.net && { "stroke-dasharray": "2 5" }) }));
    return el("span", {}, g, c.ten);
  }));
  return el("div", {}, chuThich, s);
}
/** Biểu đồ thanh ngang. dong: [{ten, so, chu, mau}] */
function bieuDoThanh(dong, mo, rong = 640, tr = 190) {
  const h = 36, W = rong - tr - 90, max = Math.max(...dong.map(d => d.so), 1);
  const s = sv("svg", { viewBox: `0 0 ${rong} ${dong.length * h}`, class: "bd", role: "img", "aria-label": mo });
  dong.forEach((d, i) => {
    const w = Math.max(d.so / max * W, 1), y = i * h + 8, r = Math.min(4, w);
    const p = sv("path", { d: `M${tr} ${y}h${w - r}q${r} 0 ${r} ${r}v${20 - 2 * r}q0 ${r} ${-r} ${r}h${r - w}z`, fill: d.mau || "#0b7a91" });
    p.addEventListener("pointermove", e => hienChuGiai(e, d.ten, [[d.chu, d.phu || ""]])); p.addEventListener("pointerleave", anChuGiai);
    s.append(sv("text", { x: tr - 10, y: y + 15, "text-anchor": "end", class: "dam" }, d.ten), p, sv("text", { x: tr + w + 8, y: y + 15, class: "dam" }, d.chu));
  });
  return s;
}

// ---------------------------------------------------------------
// 3. TỦ THUỐC: bảng 10 thuốc x 8 khu vực
// ---------------------------------------------------------------
function tuThuoc(dong) {
  const tra = new Map(dong.map(d => [d.medicine + "|" + d.region, d]));
  const tu = el("div", { className: "tu" }, el("span"), KT.khu_vuc.map(r => el("span", { className: "cot" }, kv(r))));
  for (const t of KT.thuoc) {
    tu.append(el("span", { className: "hang" }, t));
    for (const r of KT.khu_vuc) {
      const d = tra.get(t + "|" + r), rong = Math.min(d.position / d.reorder_point * 50, 100);
      const thanh = el("i"); thanh.style.width = rong + "%";
      const cg = e => hienChuGiai(e, `${t}, ${kv(r)}: ${TEN_UU_TIEN[muc(d)].toLowerCase()}`,
        [[so(d.on_hand), "tồn hiện có"], [so(d.in_transit), "đang về"], [so(d.reorder_point), "điểm đặt hàng"], [so(d.order_qty), "gợi ý đặt"]]);
      tu.append(el("button", { className: "ngan ngan-" + muc(d), onclick: () => moChiTiet(d.medicine, d.region), onpointermove: cg, onfocus: cg, onpointerleave: anChuGiai, onblur: anChuGiai,
        "aria-label": `${t}, ${kv(r)}: ${TEN_UU_TIEN[muc(d)]}, đủ bán ${so(d.days_left, 1)} ngày` },
        el("span", { className: "tren" }, el("span", {}, so(d.days_left, 1) + " ngày"), muc(d) < 3 && el("span", { "aria-hidden": "true" }, muc(d) === 1 ? "!!" : "!")),
        el("span", { className: "muc-ton" }, thanh, el("b"))));
    }
  }
  const mau = (m, chu) => { const i = el("i"); i.style.background = m; return el("span", {}, i, chu); };
  return el("div", {}, el("div", { className: "cuon" }, tu), el("p", { className: "giai-thich", style: "margin-top:12px;max-width:none" },
    mau("var(--do)", "!! Khẩn cấp: hết hàng trước khi lô mới về"), mau("var(--vang-dam)", "! Cần đặt"), mau("var(--ok)", "Đủ hàng"),
    el("span", {}, "Vạch đen giữa thanh là điểm đặt hàng. Số ngày là thời gian đủ bán.")));
}

// ---------------------------------------------------------------
// 4. BẢNG GIẢI THÍCH MỘT ĐỀ XUẤT
// ---------------------------------------------------------------
const moChiTiet = thu(async (t, r) => {
  anChuGiai();
  const { d, ts, duong } = await goi("/api/chi_tiet?" + new URLSearchParams({ medicine: t, region: r }));
  const het = duong.find(x => x.khong_dat === 0), hop = $("#chi-tiet"), dat = d.order_qty > 0;
  const kySau = d.target_level - d.reorder_point;
  const chuoi = [{ ten: "Nếu không đặt thêm", mau: "#7d9097", diem: duong.map(x => x.khong_dat) }];
  if (dat) chuoi.push({ ten: `Nếu đặt ${so(d.order_qty)}`, mau: "#0b7a91", diem: duong.map(x => x.co_dat) });
  hop.replaceChildren(
    el("header", {}, el("div", {}, el("h1", {}, `${t}, ${kv(r)}`), nhan(d)), el("button", { onclick: () => hop.close() }, "Đóng")),
    el("p", {}, dat
      ? `Tồn hiện có và hàng đang về là ${so(d.position)}, không vượt quá điểm đặt hàng ${so(d.reorder_point)}. Nên đặt ${so(d.order_qty)} đơn vị.`
      : `Tồn hiện có và hàng đang về là ${so(d.position)}, cao hơn điểm đặt hàng ${so(d.reorder_point)}. Chưa cần đặt.`),
    el("p", { style: "margin-top:6px" }, het ? `Nếu không đặt, hàng dự kiến hết vào ngày ${ngayVN(het.ngay)}.` : "Hàng dự kiến đủ bán ít nhất 45 ngày tới."),
    el("table", { className: "phep-tinh" }, el("tbody", {}, [
      [`Nhu cầu trong ${ts.L} ngày chờ giao (${so(d.avg_daily, 1)} mỗi ngày)`, so(d.lead_demand)],
      [`Tồn kho an toàn, mức phục vụ ${ts.phuc_vu}%`, "+ " + so(d.safety_stock)],
      ["Điểm đặt hàng", so(d.reorder_point), 1],
      ...(dat ? [[`Nhu cầu ${ts.so_ngay_dat} ngày tiếp theo`, "+ " + so(kySau)], ["Tồn hiện có", "− " + so(d.on_hand)], ["Hàng đang về", "− " + so(d.in_transit)], ["Lượng gợi ý đặt", so(d.order_qty), 1]] : []),
    ].map(([a, b, tong]) => el("tr", { className: tong ? "tong" : "" }, el("td", {}, a), el("td", { className: "so" }, b))))),
    el("h2", { style: "margin-bottom:8px" }, "Tồn kho dự kiến 45 ngày tới"),
    bieuDoDuong({ chuoi, nhanX: duong.map(x => ngayVN(x.ngay)), rong: 560, cao: 230, nguong: { ten: "Điểm đặt hàng hôm nay", so: d.reorder_point },
      vachX: [0, 14, 28, 42].filter(i => i < duong.length).map(i => [i, ngayVN(duong[i].ngay).slice(0, 5)]), mo: "Tồn kho dự kiến trong 45 ngày" }),
    el("p", { className: "phu", style: "margin-top:10px;font-size:13px" }, `Giả định hàng mới và hàng đang về đến sau ${ts.L} ngày. Hạn dùng còn ${so(d.expiry_days)} ngày.`));
  if (!hop.open) hop.showModal();
});

// ---------------------------------------------------------------
// 5. CÁC MÀN HÌNH
// ---------------------------------------------------------------
let loc = { tim: "", kv: "", muc: "can" }, daSua = {};    // bộ lọc và lượng duyệt người dùng đã sửa

const MAN_HINH = {
  async "tong-quan"(m) {
    const [{ dong, tong }, db] = await Promise.all([goi("/api/de_xuat"), goi("/api/du_bao")]);
    const can = tong["Tổng chuỗi cần đặt"], gap = tong["Khẩn cấp"], han = dong.filter(d => d.near_expiry).sort((a, b) => a.expiry_days - b.expiry_days);
    m.append(dau(can ? `${can} mặt hàng cần đặt, ${gap ? gap + " khẩn cấp" : "chưa có mặt hàng khẩn cấp"}` : "Tồn kho đang đủ, chưa cần đặt hàng",
      can ? `Tổng lượng gợi ý ${so(tong["Tổng lượng đặt"])} đơn vị, tính cho ngày ${ngayVN(KT.cai_dat.ngay)}. Một mặt hàng là một thuốc tại một khu vực.` : "Xem dự báo để chuẩn bị cho các tháng tới.",
      can > 0 && el("a", { className: "nut nut-chinh", href: "#de-xuat" }, "Xem và duyệt đề xuất")));
    m.append(khung("Tình trạng tủ thuốc", tuThuoc(dong)));
    const cot = el("div", { className: "hai-cot" }); m.append(cot);
    cot.append(khung("Nhu cầu toàn hệ thống", duongDuBao(db, 620)),
      khung("Sắp hết hạn", han.length ? el("ul", { className: "ds" }, han.map(d => el("li", {}, el("span", {}, `${d.medicine}, ${kv(d.region)}`), el("span", { className: "can-han" }, `còn ${so(d.expiry_days)} ngày`))))
        : el("p", { className: "trong" }, "Không có lô nào còn hạn từ 90 ngày trở xuống.")));
  },

  async "de-xuat"(m) {
    const { dong } = await goi("/api/de_xuat"), chonDong = new Set(dong.filter(d => d.order_qty > 0).map(d => d.medicine + "|" + d.region));
    const than = el("div"), chan = el("div", { className: "tao-don" }), ghiChu = el("input", { type: "text", placeholder: "Ghi chú cho đơn", maxLength: 300, "aria-label": "Ghi chú cho đơn" });
    const khoa = d => d.medicine + "|" + d.region, luong = d => daSua[khoa(d)] ?? d.order_qty;
    const tongSo = el("strong"), nutTao = el("button", { className: "nut-chinh", onclick: thu(async () => {
      const ds = dong.filter(d => chonDong.has(khoa(d))).map(d => ({ medicine: d.medicine, region: d.region, duyet: luong(d) }));
      nutTao.disabled = true;
      try { const { id } = await goi("/api/don", { dong: ds, ghi_chu: ghiChu.value }); daSua = {}; bao(`Đã tạo đơn số ${id}`); location.hash = "don-hang"; } finally { nutTao.disabled = false; }
    }) }, "Tạo đơn đặt hàng");
    chan.append(tongSo, ghiChu, nutTao);
    const capNhat = () => { const ds = dong.filter(d => chonDong.has(khoa(d))); tongSo.textContent = `${ds.length} mặt hàng, ${so(ds.reduce((s, d) => s + Number(luong(d)), 0))} đơn vị`; nutTao.disabled = !ds.length; };
    const ve = () => {
      const ds = dong.filter(d => (loc.muc === "tat" || (loc.muc === "can" ? muc(d) < 3 : muc(d) === 1)) && (!loc.kv || d.region === loc.kv) && d.medicine.toLowerCase().includes(loc.tim.toLowerCase()));
      than.replaceChildren(ds.length ? bang([["Chọn"], ["Tình trạng"], ["Thuốc"], ["Khu vực"], ["Tồn", 1], ["Đang về", 1], ["Đủ bán", 1], ["Điểm đặt", 1], ["Hạn còn", 1], ["Gợi ý", 1], ["Lượng duyệt", 1], [""]], ds.map(d => {
        const o = el("input", { type: "number", min: 1, value: luong(d), "aria-label": `Lượng duyệt ${d.medicine} ${kv(d.region)}`, oninput: e => { daSua[khoa(d)] = Number(e.target.value); chonDong[o.value > 0 ? "add" : "delete"](khoa(d)); hop.checked = o.value > 0; capNhat(); } });
        const hop = el("input", { type: "checkbox", checked: chonDong.has(khoa(d)), "aria-label": `Chọn ${d.medicine} ${kv(d.region)}`, onchange: e => {
          if (e.target.checked && !(luong(d) > 0)) { e.target.checked = false; o.focus(); return bao("Nhập lượng duyệt trước khi chọn mặt hàng này"); }
          chonDong[e.target.checked ? "add" : "delete"](khoa(d)); capNhat(); } });
        return [hop, nhan(d), el("b", {}, d.medicine), kv(d.region), so(d.on_hand), so(d.in_transit), so(d.days_left, 1) + " ngày", so(d.reorder_point),
          el("span", { className: d.near_expiry ? "can-han" : "" }, so(d.expiry_days) + " ngày"), so(d.order_qty), o, el("button", { className: "nut-chu", onclick: () => moChiTiet(d.medicine, d.region) }, "Vì sao?")];
      })) : el("p", { className: "trong" }, "Không có mặt hàng nào khớp bộ lọc. Chọn tình trạng \"Tất cả\" để xem toàn bộ."));
    };
    m.append(dau("Đề xuất đặt hàng", "Hệ thống gợi ý, bạn quyết định: sửa lượng duyệt, bỏ chọn mặt hàng không cần, rồi tạo đơn."),
      el("section", { className: "khung" }, el("div", { className: "loc" },
        nhanO("Tìm thuốc", el("input", { type: "search", value: loc.tim, oninput: e => { loc.tim = e.target.value; ve(); } })),
        nhanO("Khu vực", chon(KT.khu_vuc, kv, v => { loc.kv = v; ve(); }, loc.kv)),
        nhanO("Tình trạng", el("select", { onchange: e => { loc.muc = e.target.value; ve(); } }, [["can", "Cần đặt và khẩn cấp"], ["gap", "Chỉ khẩn cấp"], ["tat", "Tất cả"]].map(([v, t]) => el("option", { value: v, selected: v === loc.muc }, t))))), than), chan);
    ve(); capNhat();
  },

  async "don-hang"(m) {
    const ds = await goi("/api/don");
    m.append(dau("Đơn đặt hàng", "Khi hàng về, xác nhận đã nhận để cộng vào tồn kho."));
    if (!ds.length) return m.append(khung("Chưa có đơn nào", el("p", {}, "Duyệt các đề xuất để tạo đơn đầu tiên."), el("p", { style: "margin-top:14px" }, el("a", { className: "nut nut-chinh", href: "#de-xuat" }, "Xem đề xuất"))));
    const xuLy = (d, viec, hoi, xong) => thu(async () => { if (confirm(hoi)) { await goi(`/api/don/${d.id}/${viec}`, {}); bao(xong); await ve(); } });
    for (const d of ds) {
      const cho = d.trang_thai === "Chờ giao", tong = d.dong.reduce((s, x) => s + x.duyet, 0);
      const o = el("section", { className: "khung don" }, el("header", {}, el("div", {}, el("h2", {}, `Đơn số ${d.id} `, el("span", { className: "nhan nhan-" + (cho ? 2 : 3) }, d.trang_thai)),
        el("p", { className: "phu" }, `Tạo lúc ${d.tao_luc}, ${d.dong.length} mặt hàng, ${so(tong)} đơn vị`), d.ghi_chu && el("p", {}, "Ghi chú: " + d.ghi_chu)),
        el("div", { className: "nut-mau khong-in" }, cho && el("button", { className: "nut-chinh", onclick: xuLy(d, "nhan", `Xác nhận đã nhận đủ ${so(tong)} đơn vị của đơn số ${d.id}? Số này sẽ được cộng vào tồn kho.`, `Đã nhận đơn số ${d.id}. Vào Tồn kho để cập nhật hạn dùng của lô mới`) }, "Đã nhận hàng"),
          el("a", { className: "nut", href: `/api/don/${d.id}.csv` }, "Tải CSV"), el("button", { onclick: () => { o.classList.add("dang-in"); o.querySelector("details").open = true; print(); o.classList.remove("dang-in"); } }, "In phiếu"),
          cho && el("button", { className: "nut-chu nut-xoa", onclick: xuLy(d, "huy", `Hủy đơn số ${d.id}?`, `Đã hủy đơn số ${d.id}`) }, "Hủy đơn"))),
        el("details", { open: d === ds[0] }, el("summary", {}, "Danh sách mặt hàng"), bang([["Thuốc"], ["Khu vực"], ["Gợi ý", 1], ["Lượng duyệt", 1]], d.dong.map(x => [x.medicine, kv(x.region), so(x.goi_y), el("b", {}, so(x.duyet))]))));
      m.append(o);
    }
  },

  async "ton-kho"(m) {
    const { dong } = await goi("/api/de_xuat"); let tim = "", k = ""; const than = el("div");
    dong.sort((a, b) => a.medicine.localeCompare(b.medicine) || a.region.localeCompare(b.region));
    const veBang = () => than.replaceChildren(bang([["Thuốc"], ["Khu vực"], ["Tồn hiện có", 1], ["Đang về", 1], ["Hạn còn (ngày)", 1], ["Đủ bán", 1], ["Tình trạng"], [""]],
      dong.filter(d => (!k || d.region === k) && d.medicine.toLowerCase().includes(tim.toLowerCase())).map(d => {
        const nut = el("button", { disabled: true, onclick: thu(async () => { await goi("/api/ton", { medicine: d.medicine, region: d.region, on_hand: a.value, expiry_days: b.value }); bao(`Đã lưu tồn kho ${d.medicine}, ${kv(d.region)}`);
          Object.assign(d, (await goi("/api/de_xuat")).dong.find(x => x.medicine === d.medicine && x.region === d.region)); veBang(); demMenu(); }) }, "Lưu");
        const mo = () => { nut.disabled = false; }, a = el("input", { type: "number", min: 0, value: d.on_hand, oninput: mo, "aria-label": `Tồn ${d.medicine} ${kv(d.region)}` }), b = el("input", { type: "number", min: 0, value: d.expiry_days, oninput: mo, "aria-label": `Hạn ${d.medicine} ${kv(d.region)}` });
        return [el("b", {}, d.medicine), kv(d.region), a, so(d.in_transit), b, so(d.days_left, 1) + " ngày", nhan(d), nut];
      })));
    m.append(dau("Tồn kho", "Số ban đầu lấy từ file dữ liệu, ngày 31/12/2025. Sửa khi kiểm kê, đề xuất sẽ tính lại."), el("section", { className: "khung" }, el("div", { className: "loc" },
      nhanO("Tìm thuốc", el("input", { type: "search", oninput: e => { tim = e.target.value; veBang(); } })), nhanO("Khu vực", chon(KT.khu_vuc, kv, v => { k = v; veBang(); }))), than));
    veBang();
  },

  async "du-bao"(m) {
    let t = "", r = ""; const than = el("div");
    const tai = thu(async () => {
      const db = await goi("/api/du_bao?" + new URLSearchParams({ medicine: t, region: r }));
      const nam = db.thuc_te.filter(x => x.thang.startsWith("2025")), tong = a => a.reduce((s, x) => s + x.so, 0), cao = db.du_bao.reduce((a, b) => b.so > a.so ? b : a), thap = db.du_bao.reduce((a, b) => b.so < a.so ? b : a);
      const lech = (tong(db.du_bao) / tong(nam) - 1) * 100, thg = x => "tháng " + Number(x.thang.slice(5));
      than.replaceChildren(khung(`${t || "Tất cả thuốc"}, ${r ? kv(r) : "tất cả khu vực"}`,
        el("p", { style: "margin-bottom:14px" }, `Dự báo năm 2026 cần ${so(tong(db.du_bao))} đơn vị, ${Math.abs(lech) < .05 ? "gần bằng" : (lech > 0 ? "cao hơn " : "thấp hơn ") + so(Math.abs(lech), 1) + "% so với"} năm 2025. Cao nhất vào ${thg(cao)}, thấp nhất vào ${thg(thap)}.`), duongDuBao(db)),
        khung("Từng tháng năm 2026", bang([["Tháng"], ["Thực tế 2025", 1], ["Dự báo 2026", 1], ["Thay đổi", 1]], db.du_bao.map((x, i) => [x.thang.slice(5) + "/2026", so(nam[i].so), el("b", {}, so(x.so)), (x.so >= nam[i].so ? "+" : "−") + so(Math.abs(x.so / nam[i].so - 1) * 100, 1) + "%"]))));
    });
    m.append(dau("Dự báo nhu cầu", `Mô hình đang dùng: ${KT.mo_hinh}, học từ lượng bán 2022–2025.`), el("div", { className: "loc" }, nhanO("Thuốc", chon(KT.thuoc, x => x, v => { t = v; tai(); })), nhanO("Khu vực", chon(KT.khu_vuc, kv, v => { r = v; tai(); }))), than);
    await tai();
  },

  async "kich-ban"(m) {
    const cd = KT.cai_dat, goc = await goi("/api/de_xuat"), gt = { tang: 0, L: cd.L, phuc_vu: cd.phuc_vu }, than = el("div"), keo = {}; let hen, luot = 0;
    const tenGt = { tang: v => (v > 0 ? "+" : v < 0 ? "−" : "") + Math.abs(v) + "%", L: v => v + " ngày", phuc_vu: v => v + "%" };
    const tai = thu(async () => {
      const lan = ++luot, kq = await goi("/api/de_xuat?" + new URLSearchParams(gt)); if (lan !== luot) return;
      const a = goc.tong, b = kq.tong, ss = k => [so(a[k]), el("b", {}, so(b[k])), (b[k] >= a[k] ? "+" : "−") + so(Math.abs(b[k] - a[k]))];
      than.replaceChildren(khung(b["Khẩn cấp"] ? `${b["Khẩn cấp"]} mặt hàng sẽ hết trước khi hàng mới về` : `Không có mặt hàng khẩn cấp, ${b["Tổng chuỗi cần đặt"]} mặt hàng cần đặt`, tuThuoc(kq.dong),
        el("p", { className: "phu", style: "margin-top:8px;font-size:13px" }, "Bấm vào một ngăn để xem giải thích theo cài đặt hiện tại, không theo kịch bản.")),
        el("div", { className: "hai-cot" }, khung("So với hiện tại", bang([["Chỉ số"], ["Hiện tại", 1], ["Kịch bản", 1], ["Chênh lệch", 1]],
          [["Mặt hàng khẩn cấp", "Khẩn cấp"], ["Mặt hàng cần đặt (gồm khẩn cấp)", "Tổng chuỗi cần đặt"], ["Tổng lượng đặt", "Tổng lượng đặt"], ["Tồn kho an toàn cần giữ", "Tổng tồn kho an toàn"]].map(([t, k]) => [t, ...ss(k)]))),
          khung("Tổng lượng đặt", bieuDoThanh([{ ten: "Hiện tại", so: a["Tổng lượng đặt"], chu: trieu(a["Tổng lượng đặt"]), mau: "#7d9097", phu: "đơn vị" }, { ten: "Kịch bản", so: b["Tổng lượng đặt"], chu: trieu(b["Tổng lượng đặt"]), phu: "đơn vị" }], "So sánh tổng lượng đặt", 350, 85))));
    });
    const dat = moi => { Object.assign(gt, moi); for (const k in keo) { keo[k].o.value = gt[k]; keo[k].ra.textContent = tenGt[k](gt[k]); } clearTimeout(hen); hen = setTimeout(tai, 150); };
    const thanh = (k, chu, min, max, step = 1) => { const ra = el("output", {}, tenGt[k](gt[k])), o = el("input", { type: "range", min, max, step, "aria-label": chu }); o.value = gt[k]; o.addEventListener("input", () => dat({ [k]: Number(o.value) })); keo[k] = { o, ra }; return el("label", {}, chu, ra, o); };
    const g = { tang: 0, L: cd.L, phuc_vu: cd.phuc_vu };
    m.append(dau("Thử kịch bản", "Kéo các thanh để xem điều gì xảy ra. Kịch bản không làm thay đổi tồn kho hay đơn hàng."),
      khung("Tình huống", el("div", { className: "nut-mau", style: "margin-bottom:18px" }, [["Có dịch, nhu cầu tăng 60%", { ...g, tang: 60 }], ["Giao hàng chậm gấp đôi", { ...g, L: Math.min(cd.L * 2, 30) }], ["Nâng mức phục vụ lên 99%", { ...g, phuc_vu: 99 }], ["Về hiện tại", g]].map(([t, v]) => el("button", { onclick: () => dat(v) }, t))),
        el("div", { className: "thanh-keo" }, thanh("tang", "Nhu cầu thay đổi", -50, 100, 5), thanh("L", "Thời gian giao hàng", 1, 30), thanh("phuc_vu", "Mức phục vụ", 80, 99))), than);
    await tai();
  },

  async "cai-dat"(m) {
    const cd = KT.cai_dat, nk = await goi("/api/nhat_ky"), o = (k, t, min, max) => nhanO(t, el("input", { type: "number", name: k, min, max, required: true, value: cd[k] }));
    const form = el("form", { className: "loc", onsubmit: thu(async e => { e.preventDefault(); KT.cai_dat = await goi("/api/cai_dat", Object.fromEntries(new FormData(form))); daSua = {}; bao("Đã lưu cài đặt, đề xuất được tính lại"); await ve(); }) },
      nhanO("Ngày quyết định", el("input", { type: "date", name: "ngay", min: "2026-01-01", max: "2026-10-01", required: true, value: cd.ngay })), o("L", "Giao hàng (ngày)", 1, 30), o("phuc_vu", "Mức phục vụ (%)", 80, 99), o("so_ngay_dat", "Đặt đủ bán (ngày)", 7, 60), el("button", { className: "nut-chinh" }, "Lưu cài đặt"));
    const ss = [...KT.so_sanh].sort((a, b) => a[2] - b[2]);
    m.append(dau("Mô hình và cài đặt", "Các giả định dùng để tính đề xuất và cơ sở chọn mô hình dự báo."),
      khung("Tham số quyết định", form, el("p", { className: "phu" }, "File dữ liệu không có thời gian giao hàng và mức phục vụ nên đây là giả định. Khi đổi ngày quyết định, hãy cập nhật tồn kho của ngày đó.")),
      el("div", { className: "hai-cot" }, khung("Sai số dự báo năm 2025 (WAPE)", ss.length ? [bieuDoThanh(ss.map(d => ({ ten: d[0] + (d[0] === KT.mo_hinh ? " (đang dùng)" : d[0] === "Baseline" ? " (mốc)" : ""), so: d[2], chu: so(d[2], 2) + "%", phu: `năm 2025; ${so(d[1], 2)}% năm 2024`, mau: d[0] === KT.mo_hinh ? "#0b7a91" : "#a9b9be" })), "Sai số của các mô hình"),
          el("p", { className: "phu", style: "margin-top:12px" }, "Càng thấp càng tốt. Baseline chỉ là mốc so sánh; mô hình được chọn trong 3 thuật toán Holt-Winters, SARIMA và Prophet."),
          el("details", {}, el("summary", {}, "Xem dạng bảng"), bang([["Mô hình"], ["Năm 2024", 1], ["Năm 2025", 1]], ss.map(d => [d[0], so(d[1], 2) + "%", so(d[2], 2) + "%"])))]
          : el("p", { className: "trong" }, "Chưa có bảng so sánh. Chạy notebook bước 4 để tạo.")),
        khung("Nhật ký", el("ul", { className: "ds" }, nk.slice(0, 8).map(x => el("li", {}, el("span", {}, x.noi_dung.replace(/\((.+?)\)/, (_, k) => `(${kv(k)})`)), el("span", { className: "phu", style: "white-space:nowrap" }, x.luc)))))),
      khung("Cách tính và giới hạn", el("ul", {}, ["Tồn kho an toàn = z × σ × √L, với z theo mức phục vụ và L là số ngày giao hàng.", "Điểm đặt hàng = nhu cầu dự báo trong lúc chờ giao + tồn kho an toàn. Chỉ gợi ý đặt khi tồn và hàng đang về không vượt quá mức này.",
        "Bộ dữ liệu có đặc điểm của dữ liệu mô phỏng; chưa có chi phí đặt hàng và lưu kho.", "Mô hình không đoán trước được dịch bệnh hay đứt nguồn cung. Dùng màn hình Thử kịch bản để chuẩn bị."].map(t => el("li", {}, t)))),
      khung("Đặt lại dữ liệu", el("p", { style: "margin-bottom:12px" }, "Xóa mọi đơn hàng, chỉnh sửa tồn kho và cài đặt, đưa web về trạng thái ban đầu. Dùng trước khi thuyết trình."),
        el("button", { className: "nut-xoa", onclick: thu(async () => { if (confirm("Xóa toàn bộ đơn hàng và chỉnh sửa? Không thể hoàn tác.")) { await goi("/api/dat_lai", {}); KT = await goi("/api/khoi_tao"); daSua = {}; bao("Đã đưa về dữ liệu ban đầu"); await ve(); } }) }, "Đặt lại dữ liệu")));
  },
};
function duongDuBao(db, rong = 1000) {
  const thang = [...db.thuc_te, ...db.du_bao], n = db.thuc_te.length;
  return bieuDoDuong({ rong, nhanX: thang.map(x => `Tháng ${Number(x.thang.slice(5))}/${x.thang.slice(0, 4)}`), vachX: thang.flatMap((x, i) => x.thang.endsWith("-01") ? [[i, x.thang.slice(0, 4)]] : []), mo: "Lượng bán theo tháng và dự báo năm 2026",
    chuoi: [{ ten: "Đã bán", mau: "#7d9097", diem: thang.map((x, i) => i < n ? x.so : null) }, { ten: "Dự báo 2026", mau: "#0b7a91", diem: thang.map((x, i) => i >= n ? x.so : null) }] });
}

// ---------------------------------------------------------------
// 6. CHUYỂN MÀN HÌNH
// ---------------------------------------------------------------
async function demMenu() {
  const [dx, don] = await Promise.all([goi("/api/de_xuat"), goi("/api/don")]);
  $("#dem-de-xuat").textContent = dx.tong["Tổng chuỗi cần đặt"] || ""; $("#dem-don").textContent = don.filter(d => d.trang_thai === "Chờ giao").length || "";
}
let lanVe = 0;
async function ve() {
  const lan = ++lanVe, ten = MAN_HINH[location.hash.slice(1)] ? location.hash.slice(1) : "tong-quan", khungMoi = document.createDocumentFragment();
  anChuGiai();
  document.querySelectorAll("#menu a").forEach(a => a.hash === "#" + ten ? a.setAttribute("aria-current", "page") : a.removeAttribute("aria-current"));
  try { await MAN_HINH[ten](khungMoi); } catch (e) { khungMoi.replaceChildren(dau("Không tải được màn hình này", e.message)); }
  if (lan !== lanVe) return;
  $("#man-hinh").replaceChildren(khungMoi);
  const c = KT.cai_dat;
  $("#tham-so").replaceChildren(...[["Ngày quyết định", ngayVN(c.ngay)], ["Giao hàng", c.L + " ngày"], ["Mức phục vụ", c.phuc_vu + "%"], ["Dự báo bằng", KT.mo_hinh]].flatMap(([a, b]) => [el("dt", {}, a), el("dd", {}, b)]));
  demMenu().catch(() => {});
}
addEventListener("hashchange", () => { ve().then(() => { scrollTo(0, 0); $("#man-hinh").focus(); }); });
$("#chi-tiet").addEventListener("click", e => { if (e.target === e.currentTarget) e.currentTarget.close(); });
(async () => { try { KT = await goi("/api/khoi_tao"); await ve(); } catch (e) { $("#man-hinh").append(dau("Không mở được web", e.message)); } })();
