/* ================= 云购生活 · 数据大屏逻辑 ================= */
const DESIGN_W = 1920;
const DESIGN_H = 1080;

/* ---------- 1. 整体 scale 自适应 ---------- */
function resizeScreen() {
  const screen = document.getElementById('screen');
  const scale = Math.min(window.innerWidth / DESIGN_W, window.innerHeight / DESIGN_H);
  screen.style.transform = `translate(-50%, -50%) scale(${scale})`;
}
window.addEventListener('resize', () => {
  resizeScreen();
  Object.values(charts).forEach(c => c && c.resize());
});

/* ---------- 2. 图表实例管理 ---------- */
const charts = {};
function initChart(id) {
  const el = document.getElementById(id);
  if (!el) return null;
  const inst = echarts.init(el, null, { renderer: 'canvas' });
  charts[id] = inst;
  return inst;
}

const AXIS_TEXT = { color: '#8fb4d8', fontSize: 12 };
const SPLIT_LINE = { lineStyle: { color: 'rgba(64,158,255,0.12)' } };
const BASE_GRID = { left: 46, right: 18, top: 24, bottom: 28 };

/* ---------- 3. 数据请求 ---------- */
async function fetchJSON(path) {
  const res = await fetch(path, { cache: 'no-store' });
  if (!res.ok) throw new Error(`${path} -> HTTP ${res.status}`);
  const body = await res.json();
  if (body.code !== 0) throw new Error(body.msg || '接口返回异常');
  return body.data;
}

function fmtMoney(v) {
  if (v === null || v === undefined) return '--';
  const n = Number(v);
  if (n >= 1e8) return (n / 1e8).toFixed(2) + ' 亿';
  if (n >= 1e4) return (n / 1e4).toFixed(2) + ' 万';
  return n.toFixed(2);
}
function fmtInt(v) {
  if (v === null || v === undefined) return '--';
  return Number(v).toLocaleString('zh-CN');
}

/* ---------- 4. 各图表渲染 ---------- */

// 4.1 KPI 卡片
async function renderKpi() {
  const d = await fetchJSON('/api/kpi');
  document.getElementById('kpiGmv').textContent = fmtMoney(d.gmv);
  document.getElementById('kpiOrders').textContent = fmtInt(d.order_cnt);
  document.getElementById('kpiAov').textContent = fmtMoney(d.aov);
  document.getElementById('kpiUsers').textContent = fmtInt(d.active_users);
  document.getElementById('kpiRepurchase').textContent =
    d.repurchase_rate != null ? (Number(d.repurchase_rate) * 100).toFixed(1) + '%' : '--';
}

// 4.2 渠道占比饼图
async function renderChannel() {
  const inst = initChart('chartChannel');
  const rows = await fetchJSON('/api/channel');
  inst.setOption({
    tooltip: { trigger: 'item', formatter: '{b}<br/>GMV: {c}<br/>占比: {d}%' },
    legend: { bottom: 0, textStyle: AXIS_TEXT, itemWidth: 10, itemHeight: 10 },
    series: [{
      type: 'pie',
      radius: ['42%', '68%'],
      center: ['50%', '44%'],
      itemStyle: { borderColor: '#06101f', borderWidth: 2 },
      label: { color: '#cfe4ff', fontSize: 12, formatter: '{b}\n{d}%' },
      labelLine: { lineStyle: { color: 'rgba(64,158,255,0.4)' } },
      data: rows.map(r => ({ name: r.channel, value: r.gmv })),
    }],
    color: ['#2fa7ff', '#00e5c0', '#ffd166', '#ff7b7b', '#9d7bff'],
  });
}

// 4.3 品类销售额柱状图
async function renderCategory() {
  const inst = initChart('chartCategory');
  const rows = await fetchJSON('/api/category');
  const data = rows.slice(0, 8).reverse();
  inst.setOption({
    tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' } },
    grid: { ...BASE_GRID, left: 84 },
    xAxis: { type: 'value', axisLabel: { ...AXIS_TEXT, formatter: v => fmtMoney(v) }, splitLine: SPLIT_LINE },
    yAxis: { type: 'category', data: data.map(r => r.category), axisLabel: AXIS_TEXT, axisLine: { lineStyle: { color: 'rgba(64,158,255,0.3)' } } },
    series: [{
      type: 'bar',
      data: data.map(r => r.sales_amount),
      barWidth: '58%',
      itemStyle: {
        borderRadius: [0, 4, 4, 0],
        color: new echarts.graphic.LinearGradient(0, 0, 1, 0, [
          { offset: 0, color: 'rgba(47,167,255,0.35)' },
          { offset: 1, color: '#2fa7ff' },
        ]),
      },
      label: { show: true, position: 'right', color: '#bfe0ff', fontSize: 11, formatter: p => fmtMoney(p.value) },
    }],
  });
}

// 4.4 销售趋势折线图
async function renderTrend() {
  const inst = initChart('chartTrend');
  const rows = await fetchJSON('/api/trend?days=30');
  inst.setOption({
    tooltip: { trigger: 'axis' },
    legend: { top: 0, right: 10, textStyle: AXIS_TEXT, data: ['GMV', '订单量'] },
    grid: { ...BASE_GRID, top: 36, left: 62, right: 54 },
    xAxis: {
      type: 'category',
      data: rows.map(r => (r.order_date || '').slice(5)),
      axisLabel: AXIS_TEXT,
      axisLine: { lineStyle: { color: 'rgba(64,158,255,0.3)' } },
      boundaryGap: false,
    },
    yAxis: [
      { type: 'value', name: 'GMV', nameTextStyle: AXIS_TEXT, axisLabel: { ...AXIS_TEXT, formatter: v => fmtMoney(v) }, splitLine: SPLIT_LINE },
      { type: 'value', name: '订单量', nameTextStyle: AXIS_TEXT, axisLabel: AXIS_TEXT, splitLine: { show: false } },
    ],
    series: [
      {
        name: 'GMV', type: 'line', smooth: true, symbol: 'none',
        data: rows.map(r => r.gmv),
        lineStyle: { width: 2.4, color: '#2fa7ff' },
        areaStyle: {
          color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: 'rgba(47,167,255,0.45)' },
            { offset: 1, color: 'rgba(47,167,255,0.02)' },
          ]),
        },
      },
      {
        name: '订单量', type: 'bar', yAxisIndex: 1, barWidth: '42%',
        data: rows.map(r => r.order_cnt),
        itemStyle: { color: 'rgba(0,229,192,0.45)', borderRadius: [3, 3, 0, 0] },
      },
    ],
  });
}

// 4.5 时段 × 品类 热力图
async function renderHeatmap() {
  const inst = initChart('chartHeatmap');
  const rows = await fetchJSON('/api/heatmap');
  const hours = Array.from({ length: 24 }, (_, i) => String(i).padStart(2, '0') + ':00');
  const cats = [...new Set(rows.map(r => r.category))].filter(Boolean);
  const catIndex = new Map(cats.map((c, i) => [c, i]));
  const points = rows
    .filter(r => r.category && r.hour_slot != null)
    .map(r => [Number(r.hour_slot), catIndex.get(r.category), Number(r.cnt) || 0]);
  const maxVal = points.reduce((m, p) => Math.max(m, p[2]), 0);

  inst.setOption({
    tooltip: { position: 'top', formatter: p => `${hours[p.value[0]]}<br/>${cats[p.value[1]]}<br/>订单量: ${p.value[2]}` },
    grid: { ...BASE_GRID, left: 84, top: 16, bottom: 52 },
    xAxis: { type: 'category', data: hours, axisLabel: { ...AXIS_TEXT, interval: 2 }, splitArea: { show: true } },
    yAxis: { type: 'category', data: cats, axisLabel: AXIS_TEXT, splitArea: { show: true } },
    visualMap: {
      min: 0, max: maxVal || 1, calculable: true, orient: 'horizontal',
      left: 'center', bottom: 0, itemWidth: 10, itemHeight: 80,
      textStyle: AXIS_TEXT,
      inRange: { color: ['#0b2a52', '#1b6ba8', '#2fa7ff', '#00e5c0', '#ffd166'] },
    },
    series: [{
      type: 'heatmap', data: points,
      label: { show: false },
      emphasis: { itemStyle: { shadowBlur: 8, shadowColor: 'rgba(0,0,0,0.5)' } },
    }],
  });
}

// 4.6 区域地图（失败自动降级为横向柱状）
let chinaMapReady = false;
async function loadChinaMap() {
  if (chinaMapReady) return true;
  try {
    const geo = await fetch('data/china.json').then(r => r.json());
    echarts.registerMap('china', geo);
    chinaMapReady = true;
    return true;
  } catch (e) {
    console.warn('中国地图 GeoJSON 加载失败，降级为省份柱状图', e);
    return false;
  }
}

async function renderMap() {
  const inst = initChart('chartMap');
  const rows = await fetchJSON('/api/region');
  const ok = await loadChinaMap();

  if (ok) {
    const maxVal = Math.max(...rows.map(r => Number(r.gmv) || 0), 1);
    inst.setOption({
      tooltip: { formatter: p => `${p.name}<br/>GMV: ${fmtMoney(p.value)}` },
      visualMap: {
        min: 0, max: maxVal, left: 8, bottom: 8, calculable: false,
        text: ['高', '低'], textStyle: AXIS_TEXT,
        inRange: { color: ['#0b2a52', '#1b6ba8', '#2fa7ff', '#00e5c0'] },
      },
      series: [{
        type: 'map', map: 'china', roam: false,
        zoom: 1.15, center: [104, 36],
        label: { show: false },
        itemStyle: { borderColor: 'rgba(88,184,255,0.45)', borderWidth: 0.8, areaColor: '#0b2a52' },
        emphasis: { label: { show: true, color: '#fff', fontSize: 10 }, itemStyle: { areaColor: '#00e5c0' } },
        data: rows.map(r => ({ name: r.province, value: r.gmv })),
      }],
    });
  } else {
    const data = rows.slice(0, 10).reverse();
    inst.setOption({
      tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' } },
      grid: { ...BASE_GRID, left: 74 },
      xAxis: { type: 'value', axisLabel: { ...AXIS_TEXT, formatter: v => fmtMoney(v) }, splitLine: SPLIT_LINE },
      yAxis: { type: 'category', data: data.map(r => r.province), axisLabel: AXIS_TEXT },
      series: [{
        type: 'bar', data: data.map(r => r.gmv), barWidth: '55%',
        itemStyle: { borderRadius: [0, 4, 4, 0], color: new echarts.graphic.LinearGradient(0, 0, 1, 0, [
          { offset: 0, color: 'rgba(0,229,192,0.35)' }, { offset: 1, color: '#00e5c0' },
        ]) },
      }],
    });
  }
}

// 4.7 品类散点图（销售额 vs 订单量，气泡=销量）
async function renderScatter() {
  const inst = initChart('chartScatter');
  const rows = await fetchJSON('/api/scatter');
  const maxQty = Math.max(...rows.map(r => Number(r.quantity) || 0), 1);
  inst.setOption({
    tooltip: {
      formatter: p => {
        const r = p.data.raw;
        return `${r.category}<br/>销售额: ${fmtMoney(r.sales_amount)}<br/>订单量: ${fmtInt(r.order_cnt)}<br/>销量: ${fmtInt(r.quantity)}`;
      },
    },
    grid: { ...BASE_GRID, left: 64, bottom: 40 },
    xAxis: {
      type: 'value', name: '订单量', nameTextStyle: AXIS_TEXT,
      axisLabel: { ...AXIS_TEXT, formatter: v => fmtInt(v) }, splitLine: SPLIT_LINE,
    },
    yAxis: {
      type: 'value', name: '销售额', nameTextStyle: AXIS_TEXT,
      axisLabel: { ...AXIS_TEXT, formatter: v => fmtMoney(v) }, splitLine: SPLIT_LINE,
    },
    series: [{
      type: 'scatter',
      data: rows.map(r => ({
        value: [r.order_cnt, r.sales_amount],
        raw: r,
        symbolSize: 14 + 26 * ((Number(r.quantity) || 0) / maxQty),
      })),
      itemStyle: {
        color: new echarts.graphic.RadialGradient(0.4, 0.3, 1, [
          { offset: 0, color: 'rgba(0,229,192,0.95)' },
          { offset: 1, color: 'rgba(47,167,255,0.35)' },
        ]),
        borderColor: '#2fa7ff', borderWidth: 1,
      },
      label: { show: true, position: 'top', color: '#9dc4e8', fontSize: 10, formatter: p => p.data.raw.category },
    }],
  });
}

/* ---------- 5. 时钟与刷新 ---------- */
function tickClock() {
  const d = new Date();
  const p = n => String(n).padStart(2, '0');
  document.getElementById('clock').textContent = `${p(d.getHours())}:${p(d.getMinutes())}:${p(d.getSeconds())}`;
}

function setStatus(text, ok) {
  const el = document.getElementById('status');
  el.textContent = text;
  el.className = 'status ' + (ok ? 'ok' : 'err');
}

const TASKS = [renderKpi, renderTrend, renderCategory, renderChannel, renderMap, renderScatter, renderHeatmap];

async function refreshAll() {
  const results = await Promise.allSettled(TASKS.map(fn => fn()));
  const failed = results.filter(r => r.status === 'rejected');
  failed.forEach(r => console.error(r.reason));
  if (failed.length === 0) setStatus('数据正常', true);
  else setStatus(`部分接口异常(${failed.length})`, false);
}

/* ---------- 6. 启动 ---------- */
window.addEventListener('DOMContentLoaded', () => {
  resizeScreen();
  tickClock();
  setInterval(tickClock, 1000);
  refreshAll();
  setInterval(refreshAll, 60000);
});
