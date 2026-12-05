const byId = name => document.getElementById(name);
const filters = ["search", "year", "topic"].map(byId);
let records = [];

function node(tag, text) {
  const element = document.createElement(tag);
  element.textContent = text;
  return element;
}
function render() {
  const [query, year, topic] = filters.map(input => input.value.trim().toLocaleLowerCase("ko"));
  const matches = records.filter(record =>
    (!year || record.date.startsWith(year)) &&
    (!topic || record.topics.some(value => value.toLocaleLowerCase("ko") === topic)) &&
    query.split(/\s+/).every(word =>
      [record.title, record.excerpt, ...record.topics].join(" ").toLocaleLowerCase("ko").includes(word)));
  const timeline = byId("timeline");
  timeline.replaceChildren();
  let previousYear = "";
  for (const record of matches) {
    const year = record.date.slice(0, 4);
    if (year !== previousYear) timeline.append(node("h2", year));
    previousYear = year;
    const item = node("article", "");
    const time = node("time", record.date);
    time.dateTime = record.date;
    item.append(time, node("h3", record.title), node("p", record.topics.join(" · ")));
    if (record.excerpt) item.append(node("p", record.excerpt));
    try {
      const url = new URL(record.source_url);
      if (url.protocol === "https:" && ["m.blog.naver.com", "blog.naver.com"].includes(url.hostname)) {
        const link = node("a", "네이버 원문 ↗");
        link.href = url.href;
        item.append(link);
      }
    } catch {}
    if (record.product_ids.length) {
      const link = node("a", "관련 ALL COLLECTOR 기록 ↗");
      link.href = "../#collection";
      item.append(node("p", `관련 상품 ID · ${record.product_ids.join(", ")}`), link);
    }
    timeline.append(item);
  }
  byId("status").textContent = matches.length ? `${matches.length}건` :
    records.length ? "검색 조건에 맞는 기록이 없습니다." : "공개로 선택된 아카이브 기록이 없습니다.";
}
async function init() {
  const response = await fetch("public-index.json");
  if (!response.ok) throw new Error();
  records = (await response.json()).items.sort((a, b) => b.date.localeCompare(a.date));
  for (const [id, values] of [
    ["year", records.map(record => record.date.slice(0, 4))],
    ["topic", records.flatMap(record => record.topics)],
  ]) {
    for (const value of [...new Set(values)].sort()) byId(id).append(new Option(value, value));
  }
  for (const input of filters) input.addEventListener("input", render);
  render();
}
init().catch(() => { byId("status").textContent = "아카이브 목록을 불러오지 못했습니다."; });
