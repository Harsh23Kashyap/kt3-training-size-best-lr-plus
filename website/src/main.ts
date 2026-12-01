import "./base.css";
import "./style.css";
import { loadData, type StudyData } from "./data";
import { downloadJson } from "./export";
import { Playback, reducedMotion } from "./playback";
import { readPrefs, writePrefs } from "./prefs";

interface Model { key: string; name: string; auc: string; claim: string; evidence: string }
interface Gap { value: string; lo: string; hi: string; claim: string; evidence?: string }
interface Setting {
  id?: string; title?: string; label?: string; train_students: string; test_students: string; models: Model[];
  acc: { best_lr: string; best_lr_plus: string; claim: string }; gap_full: Gap; gap_compact: Gap;
  discordant: { value: string; of: string; claim: string; evidence: string };
}
interface Paper { id: string; title: string; label: string; folds: string; best_lr: string; best_lr_plus: string; gap: string; students: string; claim: string }
interface Data extends StudyData {
  cases: Setting[]; reruns: Record<string, Setting>; paper: Paper;
  rerun: { matched: boolean; compared: string; differences: string; label: string; claim: string };
  primary: Gap & { verdict: string }; mechanism: Gap & { verdict: string }; labels: Record<string, string>;
}
type CompareKind = "other" | "paper" | "rerun";

const PREFS_KEY = "study-070-prefs";
const SETTING_CLAIMS = ["C1", "C2", "C3", "C4", "C5", "C7", "C19"];
const status = document.querySelector<HTMLElement>("#status")!;
const errorBox = document.querySelector<HTMLElement>("#error")!;
const app = document.querySelector<HTMLElement>("#app")!;

const esc = (s: string) => s.replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]!);
const range = (g: Gap) => `${g.value} (${g.lo} to ${g.hi})`;

function topKey(s: Setting): string {
  return s.models.reduce((a, b) => (parseFloat(b.auc) > parseFloat(a.auc) ? b : a)).key;
}

function evidenceSheet(s: Setting, heading: string, label: string): string {
  const top = topKey(s);
  const rows = s.models.map((m) => `
    <li><span class="bubble${m.key === top ? " filled" : ""}" aria-hidden="true"></span><span class="model">${esc(m.name)}${m.key === top ? ' <span class="tag">top score</span>' : ""}</span><span class="fig">${esc(m.auc)}</span></li>`).join("");
  const pointers = [...s.models.map((m) => [m.name, m.evidence]), ["Gaps", s.gap_full.evidence ?? ""], ["Different calls", s.discordant.evidence]]
    .map(([k, v]) => `<li>${esc(k)}: <code class="ptr">${esc(v)}</code></li>`).join("");
  return `
    <h3 id="case-title">${esc(heading)}</h3>
    <p class="note">Test AUC on ${esc(s.test_students)} test students; ${esc(label)}</p>
    <ol class="score-rows">${rows}</ol>
    <dl class="facts">
      <div><dt>Best-LR+ gain</dt><dd id="case-gap">${esc(range(s.gap_full))}</dd></div>
      <div><dt>Compact gain</dt><dd>${esc(range(s.gap_compact))}</dd></div>
      <div><dt>Different calls at 0.5</dt><dd>${esc(s.discordant.value)} of ${esc(s.discordant.of)}</dd></div>
    </dl>
    <p class="note">Gains: AUC points over Best-LR, 95% intervals</p>
    <details class="ptrs"><summary>Evidence pointers</summary><ul>${pointers}</ul></details>`;
}

function render(data: Data): void {
  const prefs = readPrefs(PREFS_KEY, { setting: "train-1000", compare: "other" as CompareKind });
  if (!data.cases.some((c) => c.id === prefs.setting)) prefs.setting = "train-1000";
  if (!["other", "paper", "rerun"].includes(prefs.compare)) prefs.compare = "other";
  const claim = (id: string) => data.claims.find((c) => c.id === id)!;

  app.innerHTML = `
    <div class="bench-grid">
      <fieldset class="sheet picker">
        <legend>Setting</legend>
        ${data.cases.map((c) => `<label class="choice"><input type="radio" name="setting" value="${esc(c.id!)}"> <span>${esc(c.title!)}</span></label>`).join("")}
      </fieldset>
      <section class="sheet evidence" id="evidence" aria-live="polite"></section>
      <fieldset class="sheet picker">
        <legend>Compare with</legend>
        <label class="choice"><input type="radio" name="compare" value="other"> <span>The other training size</span></label>
        <label class="choice"><input type="radio" name="compare" value="paper"> <span>The paper, full EdNet KT3</span></label>
        <label class="choice"><input type="radio" name="compare" value="rerun"> <span>Clean rerun of this setting</span></label>
      </fieldset>
    </div>
    <section class="sheet compare" id="compare" aria-live="polite"></section>
    <div class="export-row">
      <button id="export" type="button" class="primary">Download case sheet</button>
      <p class="note" id="export-note">JSON with the package version, data sha256 and claim ids</p>
    </div>
    <figure class="sheet chart" aria-labelledby="chart-title">
      <h3 id="chart-title">Gain over Best-LR at 1,000 and 8,000 students, and the paper's full data</h3>
      <div class="scroll-region" role="region" aria-label="Gain chart" tabindex="0">${chartSvg(data)}</div>
      <figcaption class="note">Filled: full Best-LR+. Ring: compact. Strokes: 95% intervals, ${esc(data.cases[0].test_students)} test students. Dashed: the paper's full-data gap.</figcaption>
      <div class="steps">
        <div class="step-controls">
          <button id="play" type="button">Play the four steps</button>
          <button id="pause" type="button">Pause</button>
          <button id="reset" type="button">Reset</button>
          <p class="note">Playback: <span id="playstate">Paused</span></p>
        </div>
        <p id="step-caption" class="step-caption" aria-live="polite"></p>
        <ol id="step-list" class="step-list" hidden></ol>
      </div>
    </figure>`;

  const cases = Object.fromEntries(data.cases.map((c) => [c.id!, c]));
  const g = (id: string) => cases[id];
  const captions = [
    `Full Best-LR+, 8,000 training students: ${range(g("train-8000").gap_full)} points over Best-LR`,
    `Full Best-LR+, 1,000 training students: ${range(g("train-1000").gap_full)} points; the gain grew by ${range(data.primary)} from 1,000 to 8,000`,
    `Compact, 1,000 training students: ${range(g("train-1000").gap_compact)} points`,
    `Compact, 8,000 training students: ${range(g("train-8000").gap_compact)} points; full lost ${range(data.mechanism)} more points than compact`,
  ];
  const order = ["full-8000", "full-1000", "compact-1000", "compact-8000"];
  const caption = app.querySelector<HTMLElement>("#step-caption")!;
  const playstate = app.querySelector<HTMLElement>("#playstate")!;
  const showStep = (i: number) => {
    caption.textContent = `Step ${i + 1} of 4. ${captions[i]}`;
    app.querySelectorAll(".mark").forEach((m) => m.classList.toggle("on", m.getAttribute("data-mark") === order[i]));
  };
  let playbackState: (s: "playing" | "paused" | "done") => void = () => {};
  const playback = new Playback(4, 1600, showStep, (s) => {
    playstate.textContent = s === "playing" ? "Playing" : s === "done" ? "Done" : "Paused";
    playbackState(s);
  });
  const stepList = app.querySelector<HTMLElement>("#step-list")!;
  const staticPath = () => {
    const reduced = reducedMotion.matches;
    app.querySelector<HTMLElement>(".step-controls")!.hidden = reduced;
    caption.hidden = reduced;
    stepList.hidden = !reduced;
    if (reduced) playback.pause();
  };
  stepList.innerHTML = captions.map((c) => `<li>${esc(c)}</li>`).join("");
  staticPath();
  reducedMotion.addEventListener("change", staticPath);
  let last: "playing" | "paused" | "done" | "idle" = "idle";
  playbackState = (st) => { last = st; };
  app.querySelector("#play")!.addEventListener("click", () => {
    if (last === "idle" || last === "done") playback.jump(0);
    playback.play();
  });
  app.querySelector("#pause")!.addEventListener("click", () => playback.pause());
  app.querySelector("#reset")!.addEventListener("click", () => { playback.reset(); last = "idle"; });
  caption.textContent = "Press Play to step through the four marks.";

  const evidence = app.querySelector<HTMLElement>("#evidence")!;
  const compare = app.querySelector<HTMLElement>("#compare")!;

  const compared = (): { kind: "setting" | "paper" | "rerun"; ref: string; values: object; claims: string[]; title: string } => {
    const sel = g(prefs.setting);
    if (prefs.compare === "paper") return { kind: "paper", ref: "paper", values: data.paper, claims: ["C11"], title: data.paper.title };
    if (prefs.compare === "rerun") return { kind: "rerun", ref: sel.id!, values: data.reruns[sel.id!], claims: [...SETTING_CLAIMS, "C15"], title: `Clean rerun, ${sel.title}` };
    const other = data.cases.find((c) => c.id !== sel.id)!;
    return { kind: "setting", ref: other.id!, values: other, claims: SETTING_CLAIMS, title: other.title! };
  };
  const differenceClaim = (): string | null => {
    if (prefs.compare === "other") return "C1";
    if (prefs.compare === "rerun") return "C15";
    return prefs.setting === "train-8000" ? "C20" : null;
  };

  const drawCompare = () => {
    const sel = g(prefs.setting);
    const other = compared();
    const diff = differenceClaim();
    let right: string;
    if (other.kind === "paper") {
      const p = data.paper;
      right = `<dl class="facts">
        <div><dt>Best-LR</dt><dd>${esc(p.best_lr)}</dd></div><div><dt>Best-LR+</dt><dd>${esc(p.best_lr_plus)}</dd></div>
        <div><dt>Compact Best-LR+</dt><dd>not in the paper</dd></div><div><dt>Best-LR+ gain</dt><dd>${esc(p.gap)}</dd></div></dl>
        <p class="note">${esc(p.folds)}-fold cross-validation over ${esc(p.students)} students; ${esc(p.label)}</p>`;
    } else {
      const s = other.values as Setting;
      const label = other.kind === "rerun" ? data.rerun.label : data.labels.C3;
      right = `<dl class="facts">${s.models.map((m) => `<div><dt>${esc(m.name)}</dt><dd>${esc(m.auc)}</dd></div>`).join("")}
        <div><dt>Best-LR+ gain</dt><dd>${esc(range(s.gap_full))}</dd></div></dl>${other.kind === "rerun" ? `<p class="note">${esc(label)}</p>` : ""}`;
    }
    const left = `<dl class="facts">${sel.models.map((m) => `<div><dt>${esc(m.name)}</dt><dd>${esc(m.auc)}</dd></div>`).join("")}
      <div><dt>Best-LR+ gain</dt><dd>${esc(range(sel.gap_full))}</dd></div></dl>`;
    const short: Record<string, string> = {
      C1: `From 1,000 to 8,000 training students the gap grew by ${range(data.primary)} points.`,
      C15: `${data.rerun.compared} of ${data.rerun.compared} compared fields matched, with ${data.rerun.differences} differences.`,
    };
    const statement = diff ? `<p class="difference">${esc(short[diff] ?? claim(diff).text)} <span class="note">Claim ${esc(diff)}, ${esc(data.labels[diff])}</span></p>`
      : `<p class="difference">No difference is computed for this pair; the setups differ.</p>`;
    compare.innerHTML = `
      <h3 id="compare-title">${esc(sel.title!)} beside ${esc(other.title)}</h3>
      <div class="compare-grid">
        <div><h4>${esc(sel.title!)}</h4>${left}</div>
        <div><h4>${esc(other.title)}</h4>${right}</div>
      </div>
      <p class="note">Test AUC per model; gain in AUC points over Best-LR</p>${statement}`;
  };

  const draw = () => {
    const sel = g(prefs.setting);
    evidence.innerHTML = evidenceSheet(sel, `Evidence sheet: ${sel.title}`, sel.label!);
    drawCompare();
    app.querySelectorAll<HTMLInputElement>("input[name=setting]").forEach((r) => { r.checked = r.value === prefs.setting; });
    app.querySelectorAll<HTMLInputElement>("input[name=compare]").forEach((r) => { r.checked = r.value === prefs.compare; });
    writePrefs(PREFS_KEY, prefs);
  };
  app.querySelectorAll<HTMLInputElement>("input[name=setting]").forEach((r) => r.addEventListener("change", () => { prefs.setting = r.value; draw(); }));
  app.querySelectorAll<HTMLInputElement>("input[name=compare]").forEach((r) => r.addEventListener("change", () => { prefs.compare = r.value as CompareKind; draw(); }));
  app.querySelector("#export")!.addEventListener("click", () => {
    const sel = g(prefs.setting);
    const other = compared();
    const diff = differenceClaim();
    const ids = [...new Set([...SETTING_CLAIMS, ...other.claims, ...(diff ? [diff] : [])])].sort((a, b) => parseInt(a.slice(1)) - parseInt(b.slice(1)));
    downloadJson(`case-sheet-${sel.id}-vs-${other.kind}-${other.ref}.json`, {
      selected: { kind: "setting", ref: sel.id, values: sel },
      compared: { kind: other.kind, ref: other.ref, values: other.values },
      difference: diff ? { claim: diff, text: claim(diff).text } : null,
    }, data, ids);
    app.querySelector<HTMLElement>("#export-note")!.textContent = `Downloaded the case sheet for ${sel.title} beside ${other.title}`;
  });
  draw();
}

function chartSvg(data: Data): string {
  const W = 680, H = 300, x0 = 200, x1 = 640, max = 2;
  const x = (v: string | number) => x0 + ((typeof v === "string" ? parseFloat(v) : v) / max) * (x1 - x0);
  const c = Object.fromEntries(data.cases.map((s) => [s.id!, s]));
  const rows = [
    { id: "full-1000", label: "Full, 1,000 students", g: c["train-1000"].gap_full, filled: true },
    { id: "compact-1000", label: "Compact, 1,000 students", g: c["train-1000"].gap_compact, filled: false },
    { id: "full-8000", label: "Full, 8,000 students", g: c["train-8000"].gap_full, filled: true },
    { id: "compact-8000", label: "Compact, 8,000 students", g: c["train-8000"].gap_compact, filled: false },
  ];
  const ticks = ["0", "0.5", "1.0", "1.5", "2.0"];
  const rowY = (i: number) => 56 + i * 52 + (i >= 2 ? 16 : 0);
  const paperX = x(data.paper.gap);
  const desc = rows.map((r) => `${r.label}: ${r.g.value} points, 95% interval ${r.g.lo} to ${r.g.hi}`).join("; ");
  return `<svg viewBox="0 0 ${W} ${H}" class="gain-chart" role="img" aria-label="Gain over Best-LR in AUC points. ${esc(desc)}. Paper, full data: ${esc(data.paper.gap)} points.">
    ${ticks.map((t) => `<line class="grid" x1="${x(t)}" x2="${x(t)}" y1="32" y2="${H - 40}"/><text class="tick" x="${x(t)}" y="${H - 18}" text-anchor="middle">${t}</text>`).join("")}
    ${rows.map((_r, i) => `<line class="rule" x1="16" x2="${x1 + 24}" y1="${rowY(i) + 22}" y2="${rowY(i) + 22}"/>`).join("")}
    <line class="paper" x1="${paperX}" x2="${paperX}" y1="24" y2="${H - 40}"/>
    <text class="paper-label" x="${paperX - 6}" y="20" text-anchor="end">Paper, full data: ${esc(data.paper.gap)}</text>
    ${rows.map((r, i) => {
      const y = rowY(i);
      return `<g class="mark" data-mark="${r.id}">
        <text class="row-label" x="16" y="${y + 5}">${esc(r.label)}</text>
        <line class="ci" x1="${x(r.g.lo)}" x2="${x(r.g.hi)}" y1="${y}" y2="${y}"/>
        <circle class="${r.filled ? "dot" : "ring"}" cx="${x(r.g.value)}" cy="${y}" r="7"/>
        <circle class="halo" cx="${x(r.g.value)}" cy="${y}" r="13"/>
        <text class="val" x="${x(r.g.lo) - 12}" y="${y + 5}" text-anchor="end">${esc(r.g.value)}</text>
      </g>`;
    }).join("")}
    <text class="axis" x="${x0}" y="${H - 2}">AUC points over Best-LR</text>
  </svg>`;
}

async function start(): Promise<void> {
  status.setAttribute("aria-busy", "true");
  status.textContent = "Loading saved results";
  errorBox.hidden = true;
  try {
    const data = (await loadData()) as Data;
    if (!Array.isArray(data.cases) || !data.paper || !data.reruns) throw new Error("unexpected data shape");
    render(data);
    app.hidden = false;
    app.setAttribute("data-ready", "");
    status.setAttribute("aria-busy", "false");
    status.textContent = "Saved results loaded";
  } catch {
    status.setAttribute("aria-busy", "false");
    status.textContent = "";
    errorBox.hidden = false;
  }
}

document.querySelector("#retry")!.addEventListener("click", () => void start());
void start();
