const byId = id => document.getElementById(id);
const version = byId("version");
const platform = byId("platform");
const asset = byId("asset");
const form = byId("form");
const fields = form.elements;
const metrics = ["views", "actions", "clicks"];
let state;

function element(tag, value) {
  const node = document.createElement(tag);
  node.textContent = value ?? "";
  return node;
}
function options(select, entries) {
  select.replaceChildren(...entries.map(([value, label]) => new Option(label, value)));
}
function mediaUrl(file) {
  return `/media/${encodeURIComponent(version.value)}/${encodeURIComponent(file)}`;
}
function assetLabel(file) {
  const known = {"vertical.mp4":"세로 영상 · 9:16", "landscape.mp4":"가로 영상 · 16:9",
    "thumbnail.jpg":"썸네일", "ko.srt":"한국어 자막", "en.srt":"영어 자막", "drafts.json":"플랫폼별 초안"};
  return known[file] ?? `캐러셀 ${file.match(/\d+/)[0]}`;
}
function showAsset() {
  const file = asset.value;
  const isVideo = file.endsWith(".mp4");
  const view = element(isVideo ? "video" : "img");
  view.src = mediaUrl(file);
  if (isVideo) {
    view.controls = true;
    view.preload = "metadata";
    view.playsInline = true;
    view.setAttribute("aria-label", assetLabel(file));
  } else {
    view.alt = assetLabel(file);
  }
  byId("media").replaceChildren(view);
}
function showPlatform(updateMedia = true, clearMessage = true) {
  const {drafts} = state.projects[version.value];
  const draft = drafts[platform.value];
  const row = state.history.find(item => item.version === version.value && item.platform === platform.value);
  byId("draft-title").textContent = draft.title;
  byId("draft-en").textContent = draft.title_en;
  byId("draft-description").textContent = draft.description;
  byId("draft-link").textContent = draft.link;
  fields.status.value = row?.status ?? "검토 대기";
  fields.scheduled.value = row?.scheduled ?? "";
  for (const key of metrics) fields[key].value = row?.[key] ?? "";
  if (clearMessage) byId("message").textContent = "";
  if (updateMedia) { asset.value = draft.asset; showAsset(); }
}
function showSummary() {
  const history = state.history.filter(row => row.version === version.value);
  const body = byId("summary");
  body.replaceChildren();
  for (const name of Object.keys(state.projects[version.value].drafts)) {
    const row = history.find(item => item.platform === name);
    const rate = row?.views > 0 && row.actions !== null ? `${(100 * row.actions / row.views).toFixed(1)}%` : "—";
    const numbers = metrics.map(key => row?.[key]?.toLocaleString("ko-KR") ?? "—");
    const tr = element("tr");
    for (const value of [name, row?.status ?? "검토 대기", row?.scheduled || "—", ...numbers, rate]) {
      tr.append(element("td", value));
    }
    body.append(tr);
  }
  byId("history").replaceChildren(...history.map(row => element("li",
    `${row.recorded} UTC · ${row.platform} · ${row.status} · 예정일 ${row.scheduled || "미정"} · 조회/반응/클릭 ${metrics.map(key => row[key] ?? "—").join("/")}`)));
}
function showProject() {
  const {assets, drafts} = state.projects[version.value];
  byId("title").closest(".hero").style.backgroundImage =
    `linear-gradient(90deg,#101218 4%,#101218dd 30%,#10121822 80%),url("${mediaUrlFor(version.value)}")`;
  options(platform, Object.keys(drafts).map(key => [key, key]));
  options(asset, assets.filter(file => /\.(jpg|mp4)$/.test(file)).map(file => [file, assetLabel(file)]));
  byId("downloads").replaceChildren(...assets.map(file => {
    const link = element("a", assetLabel(file));
    link.href = mediaUrl(file);
    link.download = file;
    return link;
  }));
  showPlatform();
  showSummary();
}
async function load() {
  const response = await fetch("/api/state");
  if (!response.ok) throw new Error("작업실 데이터를 불러오지 못했습니다.");
  state = await response.json();
}
async function init() {
  await load();
  const keys = Object.keys(state.projects);
  byId("blog-preview").hidden = !state.blog_preview;
  byId("empty").hidden = keys.length > 0;
  byId("workspace").hidden = keys.length === 0;
  if (!keys.length) return;
  options(version, keys.map(key => [key, key]));
  version.value = keys.find(key => key.startsWith("garage-")) ?? keys[0];
  showProject();
}
function mediaUrlFor(key) {
  return `/media/${encodeURIComponent(key)}/thumbnail.jpg`;
}
version.addEventListener("change", showProject);
platform.addEventListener("change", () => showPlatform());
asset.addEventListener("change", showAsset);
form.addEventListener("submit", async event => {
  event.preventDefault();
  const message = byId("message");
  const submit = form.querySelector("button");
  const data = Object.fromEntries(new FormData(form));
  data.version = version.value;
  for (const key of metrics) data[key] = data[key] === "" ? null : Number(data[key]);
  submit.disabled = true;
  try {
    const response = await fetch("/api/review", {method: "POST", body: JSON.stringify(data),
      headers: {"Content-Type":"application/json", "X-Billcox-Review":"1"}});
    if (!response.ok) throw new Error((await response.json()).error);
    await load();
    showSummary();
    if (version.value === data.version && platform.value === data.platform) message.textContent = "저장했습니다.";
  } catch (error) {
    message.textContent = error.message;
  } finally {
    submit.disabled = false;
  }
});
init().catch(error => {
  byId("empty").textContent = error.message;
  byId("empty").hidden = false;
});
