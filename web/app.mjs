import { by, el, choices, cards, row, csv } from "./common.mjs";
import { visitDates, fields, atDepth, format } from "./model.mjs";
let data, compare;
let initial = new URLSearchParams(location.search);
function requested(key, options, fallback) {
  const value = initial?.get(key);
  return options.includes(value) ? value : fallback;
}
function station() {
  return data.stations.find((s) => s.code === by("station").value);
}
function visits() {
  const days = visitDates(station().values),
    both = days.map((v) => [v, v]);
  choices(
    "earlier",
    both,
    requested(
      "first",
      days,
      days.includes("2023-04-18") ? "2023-04-18" : days[0],
    ),
  );
  choices(
    "later",
    both,
    requested(
      "second",
      days,
      days.find((x) => x.startsWith("2023-08") && x !== by("earlier").value) ??
        days.filter((x) => x !== by("earlier").value).at(-1) ?? days[0],
    ),
  );
  depths();
}
function depths() {
  const days = [by("earlier").value, by("later").value];
  const available = [
    ...new Set(
      station()
        .values.filter((r) => days.includes(r[0]))
        .map((r) => r[1]),
    ),
  ].sort((a, b) => a - b);
  const shared = available.filter(depth => days.every(day => station().values.some(r => r[0] === day && r[1] === depth)));
  const target = station().code === "BAN_SD" && shared.includes(10) ? "10" : String(shared.includes(6) ? 6 : shared.at(-1) ?? available[0]),
    old = by("depth").value;
  choices(
    "depth",
    available.map((v) => [String(v), v === 0 ? "Surface (0 m)" : v + " m"]),
    requested(
      "depth",
      available.map(String),
      available.includes(Number(old)) &&
        old &&
        by("depth").dataset.code === station().code
        ? old
        : target,
    ),
  );
  by("depth").dataset.code = station().code;
  render();
}
function chart(records, metric, first) {
  const box = by("chart"), depth = Number(by("depth").value);
  const ns = "http://www.w3.org/2000/svg";
  const svg = document.createElementNS(ns, "svg");
  const width = Math.max(250, box.clientWidth || 600), height = 340;
  const left = 67, right = width - 24, top = 32, bottom = height - 56;
  svg.setAttribute("viewBox", `0 0 ${width} ${height}`);
  svg.setAttribute("role", "img");
  svg.setAttribute("aria-label", metric.name + " by depth, increasing downwards. Selected depth " +
    depth + " m. All readings are available in the table.");
  function draw(tag, attrs, text, parent = svg) {
    const n = document.createElementNS(ns, tag);
    for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, v);
    if (text != null) n.textContent = text;
    parent.append(n);
    return n;
  }
  const points = records.filter(r => Number.isFinite(r[metric.index]));
  if (!points.length) {
    box.replaceChildren(el("p", "No measured values for these dates."));
    return;
  }
  const depths = [...by("depth").options].map(o => Number(o.value));
  const maxDepth = Math.max(1, ...depths);
  const upper = Math.ceil(Math.max(1, ...points.map(r => r[metric.index])));
  const lower = Math.floor(Math.min(0, ...points.map(r => r[metric.index])));
  const X = v => left + (v - lower) / (upper - lower) * (right - left);
  const Y = d => top + d / maxDepth * (bottom - top);
  const gradient = draw("linearGradient", {id:"water", x2:0, y2:1}, null, draw("defs", {}));
  draw("stop", {offset:0, "stop-color":"#125574"}, null, gradient);
  draw("stop", {offset:1, "stop-color":"#061a36"}, null, gradient);
  draw("rect", {x:left, y:top, width:right-left, height:bottom-top, fill:"url(#water)"});
  draw("text", {x:left, y:18}, "Surface");
  for (let i=0; i<=4; i++) {
    const d = maxDepth*i/4, y = Y(d), val = lower + (upper-lower)*i/4;
    draw("line", {x1:left,x2:right,y1:y,y2:y,stroke:i ? "#537589" : "#8ce8ed"});
    draw("text", {x:left-10,y:y+5,"text-anchor":"end"}, format(d)+" m");
    draw("text", {x:X(val),y:bottom+24,"text-anchor":"middle"}, format(val));
  }
  draw("text", {x:(left+right)/2,y:height-5,"text-anchor":"middle"},metric.name+" ("+metric.unit+")");
  draw("line", {id:"level",x1:left,x2:right,y1:Y(depth),y2:Y(depth),stroke:"white","stroke-dasharray":"6 4","stroke-width":2});
  for (const r of points) {
    const x=X(r[metric.index]), y=Y(r[1]), selected=r[1]===depth;
    const style={stroke:selected?"white":"#04182d","stroke-width":selected?2:1};
    const mark = r[0] === first
      ? draw("circle",{cx:x,cy:y,r:selected?8:6,fill:"#53eeef",...style})
      : draw("rect",{x:x-4.5,y:y-4.5,width:9,height:9,fill:"#ffc052",...style});
    mark.dataset.depth = String(r[1]);
    draw("title",{},r[0]+" · "+r[1]+" m · "+format(r[metric.index])+" "+metric.unit,mark);
  }
  svg.onclick = event => {
    const y = new DOMPoint(event.clientX,event.clientY).matrixTransform(svg.getScreenCTM().inverse()).y;
    if (y < top-10 || y > bottom+10) return;
    const closest = depths.reduce((a,b) => Math.abs(Y(a)-y)<=Math.abs(Y(b)-y) ? a : b);
    by("depth").value = event.target.dataset.depth ?? String(closest);
    render();
  };
  box.replaceChildren(svg);
}
function render() {
  const s = station(),
    first = by("earlier").value,
    second = by("later").value,
    m = fields[by("metric").value],
    depth = Number(by("depth").value);
  compare?.(s, first, second, depth, by("metric").value);
  const a = atDepth(s.values, first, depth, m.index),
    b = atDepth(s.values, second, depth, m.index);
  const label = (v) =>
    v.length ? v.map(format).join(" / ") + " " + m.unit : "Unavailable";
  const reading = (values, day) => values.length
    ? label(values) + " on " + day
    : "no reading on " + day;
  const comparison = first === second ? reading(a, first) : reading(a, first) + " and " + reading(b, second);
  by("finding").textContent = s.name + " · " + m.name + " at " + depth + " m — " + comparison + ".";
  const delta = a.length === 1 && b.length === 1 ? b[0] - a[0] : null;
  cards([
    [first, label(a), m.name + " at " + depth + " m"],
    [second, label(b), m.name + " at " + depth + " m"],
    [
      "Change",
      delta === null
        ? "—"
        : (delta > 0 ? "+" : "") + format(delta) + " " + m.unit,
      delta === null
        ? "Requires one reading for each visit at this depth."
        : "Second visit minus first at " + depth + " m",
    ],
  ]);
  const rec = s.values.filter((r) => r[0] === first || r[0] === second);
  by("plot-title").textContent = s.name + " · " + depth + " m";
  const legend = by("legend");
  legend.replaceChildren(el("span","●  " + first));
  if (first !== second) legend.append(el("span","■  " + second));
  const picker = by("depth");
  by("up").disabled = picker.selectedIndex <= 0;
  by("down").disabled = picker.selectedIndex >= picker.options.length - 1;
  chart(rec, m, first);
  by("sample-id").textContent = "Station " + s.code + " · " + depth + " m";
  by("rows").replaceChildren(
    ...rec.map(r => {
      const tr = row(r.map(x => x ?? "Unreported"));
      if (r[1] === depth) tr.className = "selected";
      return tr;
    }),
  );
  const link = new URL(location.href);
  link.search = new URLSearchParams({
    station: s.code,
    first,
    second,
    metric: by("metric").value,
    depth: String(depth),
  }).toString();
  if (link.hash === "#dive" || link.hash.startsWith("#rainbow=")) link.hash = "#work";
  by("permalink").href = link.href;
  by("csv").onclick = () =>
    csv("lake-profiles-" + s.code + ".csv", [
      [
        "station",
        "visit",
        "depth_m",
        "oxygen_mg_L",
        "temperature_C",
        "instrument",
        "retrieved",
      ],
      ...rec.map((r) => [s.code, ...r, data.retrieved]),
    ]);
}
try {
  const res = await fetch("./data/profiles.json");
  if (!res.ok) throw Error();
  data = await res.json();
  by("meta").textContent =
    data.stations.length + " monitoring stations · " + data.count.toLocaleString("en-CA") +
    " readings · " +
    data.start +
    " to " +
    data.end +
    " · Retrieved " +
    data.retrieved +
    " UTC";
  choices(
    "station",
    data.stations.map((s) => [s.code, s.name]),
    requested(
      "station",
      data.stations.map((s) => s.code),
      "BAN_SD",
    ),
  );
  choices(
    "metric",
    Object.entries(fields).map(([k, v]) => [k, v.name]),
    requested("metric", Object.keys(fields), "oxygen"),
  );
  by("station").onchange = visits;
  by("metric").onchange = render;
  by("depth").onchange = render;
  by("earlier").onchange = depths;
  by("later").onchange = depths;
  for (const [id, step] of [["up",-1],["down",1]]) {
    by(id).onclick = () => {
      by("depth").selectedIndex += step;
      render();
    };
  }
  visits();
  initial = null;
  by("work").hidden = false;
  if (location.hash === "#work") by("work").scrollIntoView();
  import("./dive.mjs").then(({ startDive }) => startDive(data))
    .catch(() => { by("dive").hidden = by("dive-notes").hidden = true; });
  import("./datastream.mjs")
    .then(module => module.loadComparison(data.stations))
    .then(fn => {
      compare = fn;
      render();
      if (location.hash === "#datastream") by("datastream").scrollIntoView();
    }).catch(() => {
      compare = null;
      by("ds-summary").textContent = "The DataStream sample could not load. The municipal profiles remain available.";
    });
  let width;
  new ResizeObserver(([entry]) => {
    if (entry.contentRect.width === width) return;
    width = entry.contentRect.width;
    const a = by("earlier").value, b = by("later").value;
    chart(station().values.filter(r => r[0] === a || r[0] === b), fields[by("metric").value], a);
  }).observe(by("chart"));
} catch {
  by("meta").textContent =
    "The lake snapshot could not load. Open the municipal source below or reload.";
}
