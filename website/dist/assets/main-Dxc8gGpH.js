(function(){const s=document.createElement("link").relList;if(s&&s.supports&&s.supports("modulepreload"))return;for(const i of document.querySelectorAll('link[rel="modulepreload"]'))p(i);new MutationObserver(i=>{for(const l of i)if(l.type==="childList")for(const r of l.addedNodes)r.tagName==="LINK"&&r.rel==="modulepreload"&&p(r)}).observe(document,{childList:!0,subtree:!0});function d(i){const l={};return i.integrity&&(l.integrity=i.integrity),i.referrerPolicy&&(l.referrerPolicy=i.referrerPolicy),i.crossOrigin==="use-credentials"?l.credentials="include":i.crossOrigin==="anonymous"?l.credentials="omit":l.credentials="same-origin",l}function p(i){if(i.ep)return;i.ep=!0;const l=d(i);fetch(i.href,l)}})();async function H(){const e=await fetch(new URL("data.json",document.baseURI),{cache:"no-store"});if(!e.ok)throw new Error(`HTTP ${e.status}`);const s=await e.json();if(s.schema!==1||!Array.isArray(s.claims))throw new Error("unexpected data shape");return s}function I(e,s,d,p){const i={schema:1,package_version:d.package_version,data_sha256:d.data_sha256,claim_ids:p,exported_at:new Date().toISOString(),...s},l=new Blob([JSON.stringify(i,null,1)],{type:"application/json"}),r=document.createElement("a");r.href=URL.createObjectURL(l),r.download=e,r.click(),URL.revokeObjectURL(r.href)}const R=window.matchMedia("(prefers-reduced-motion: reduce)");class N{constructor(s,d,p,i){this.steps=s,this.intervalMs=d,this.onStep=p,this.onState=i,document.addEventListener("visibilitychange",()=>{document.hidden&&this.pause()})}steps;intervalMs;onStep;onState;timer;step=0;play(){if(R.matches){this.jump(this.steps-1);return}this.timer===void 0&&(this.onState("playing"),this.timer=window.setInterval(()=>{if(this.step>=this.steps-1){this.stop("done");return}this.jump(this.step+1)},this.intervalMs))}pause(){this.timer!==void 0&&this.stop("paused")}reset(){this.stop("paused"),this.jump(0)}jump(s){this.step=Math.max(0,Math.min(s,this.steps-1)),this.onStep(this.step)}stop(s){window.clearInterval(this.timer),this.timer=void 0,this.onState(s)}}function D(e,s){try{const d=localStorage.getItem(e);if(!d)return s;const p=JSON.parse(d);return typeof p=="object"&&p!==null?{...s,...p}:s}catch{return s}}function G(e,s){try{localStorage.setItem(e,JSON.stringify(s))}catch{}}const P="study-070-prefs",_=["C1","C2","C3","C4","C5","C7","C19"],b=document.querySelector("#status"),B=document.querySelector("#error"),c=document.querySelector("#app"),a=e=>e.replace(/[&<>"']/g,s=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"})[s]),m=e=>`${e.value} (${e.lo} to ${e.hi})`;function J(e){return e.models.reduce((s,d)=>parseFloat(d.auc)>parseFloat(s.auc)?d:s).key}function K(e,s,d){const p=J(e),i=e.models.map(r=>`
    <li><span class="bubble${r.key===p?" filled":""}" aria-hidden="true"></span><span class="model">${a(r.name)}${r.key===p?' <span class="tag">top score</span>':""}</span><span class="fig">${a(r.auc)}</span></li>`).join(""),l=[...e.models.map(r=>[r.name,r.evidence]),["Gaps",e.gap_full.evidence??""],["Different calls",e.discordant.evidence]].map(([r,h])=>`<li>${a(r)}: <code class="ptr">${a(h)}</code></li>`).join("");return`
    <h3 id="case-title">${a(s)}</h3>
    <p class="note">Test AUC on ${a(e.test_students)} test students; ${a(d)}</p>
    <ol class="score-rows">${i}</ol>
    <dl class="facts">
      <div><dt>Best-LR+ gain</dt><dd id="case-gap">${a(m(e.gap_full))}</dd></div>
      <div><dt>Compact gain</dt><dd>${a(m(e.gap_compact))}</dd></div>
      <div><dt>Different calls at 0.5</dt><dd>${a(e.discordant.value)} of ${a(e.discordant.of)}</dd></div>
    </dl>
    <p class="note">Gains: AUC points over Best-LR, 95% intervals</p>
    <details class="ptrs"><summary>Evidence pointers</summary><ul>${l}</ul></details>`}function W(e){const s=D(P,{setting:"train-1000",compare:"other"});e.cases.some(t=>t.id===s.setting)||(s.setting="train-1000"),["other","paper","rerun"].includes(s.compare)||(s.compare="other");const d=t=>e.claims.find(o=>o.id===t);c.innerHTML=`
    <div class="bench-grid">
      <fieldset class="sheet picker">
        <legend>Setting</legend>
        ${e.cases.map(t=>`<label class="choice"><input type="radio" name="setting" value="${a(t.id)}"> <span>${a(t.title)}</span></label>`).join("")}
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
      <div class="scroll-region" role="region" aria-label="Gain chart" tabindex="0">${Y(e)}</div>
      <figcaption class="note">Filled: full Best-LR+. Ring: compact. Strokes: 95% intervals, ${a(e.cases[0].test_students)} test students. Dashed: the paper's full-data gap.</figcaption>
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
    </figure>`;const p=Object.fromEntries(e.cases.map(t=>[t.id,t])),i=t=>p[t],l=[`Full Best-LR+, 8,000 training students: ${m(i("train-8000").gap_full)} points over Best-LR`,`Full Best-LR+, 1,000 training students: ${m(i("train-1000").gap_full)} points; the gain grew by ${m(e.primary)} from 1,000 to 8,000`,`Compact, 1,000 training students: ${m(i("train-1000").gap_compact)} points`,`Compact, 8,000 training students: ${m(i("train-8000").gap_compact)} points; full lost ${m(e.mechanism)} more points than compact`],r=["full-8000","full-1000","compact-1000","compact-8000"],h=c.querySelector("#step-caption"),x=c.querySelector("#playstate"),w=t=>{h.textContent=`Step ${t+1} of 4. ${l[t]}`,c.querySelectorAll(".mark").forEach(o=>o.classList.toggle("on",o.getAttribute("data-mark")===r[t]))};let y=()=>{};const g=new N(4,1600,w,t=>{x.textContent=t==="playing"?"Playing":t==="done"?"Done":"Paused",y(t)}),L=c.querySelector("#step-list"),n=()=>{const t=R.matches;c.querySelector(".step-controls").hidden=t,h.hidden=t,L.hidden=!t,t&&g.pause()};L.innerHTML=l.map(t=>`<li>${a(t)}</li>`).join(""),n(),R.addEventListener("change",n);let v="idle";y=t=>{v=t},c.querySelector("#play").addEventListener("click",()=>{(v==="idle"||v==="done")&&g.jump(0),g.play()}),c.querySelector("#pause").addEventListener("click",()=>g.pause()),c.querySelector("#reset").addEventListener("click",()=>{g.reset(),v="idle"}),h.textContent="Press Play to step through the four marks.";const $=c.querySelector("#evidence"),M=c.querySelector("#compare"),j=()=>{const t=i(s.setting);if(s.compare==="paper")return{kind:"paper",ref:"paper",values:e.paper,claims:["C11"],title:e.paper.title};if(s.compare==="rerun")return{kind:"rerun",ref:t.id,values:e.reruns[t.id],claims:[..._,"C15"],title:`Clean rerun, ${t.title}`};const o=e.cases.find(u=>u.id!==t.id);return{kind:"setting",ref:o.id,values:o,claims:_,title:o.title}},q=()=>s.compare==="other"?"C1":s.compare==="rerun"?"C15":s.setting==="train-8000"?"C20":null,T=()=>{const t=i(s.setting),o=j(),u=q();let S;if(o.kind==="paper"){const f=e.paper;S=`<dl class="facts">
        <div><dt>Best-LR</dt><dd>${a(f.best_lr)}</dd></div><div><dt>Best-LR+</dt><dd>${a(f.best_lr_plus)}</dd></div>
        <div><dt>Compact Best-LR+</dt><dd>not in the paper</dd></div><div><dt>Best-LR+ gain</dt><dd>${a(f.gap)}</dd></div></dl>
        <p class="note">${a(f.folds)}-fold cross-validation over ${a(f.students)} students; ${a(f.label)}</p>`}else{const f=o.values,F=o.kind==="rerun"?e.rerun.label:e.labels.C3;S=`<dl class="facts">${f.models.map(A=>`<div><dt>${a(A.name)}</dt><dd>${a(A.auc)}</dd></div>`).join("")}
        <div><dt>Best-LR+ gain</dt><dd>${a(m(f.gap_full))}</dd></div></dl>${o.kind==="rerun"?`<p class="note">${a(F)}</p>`:""}`}const k=`<dl class="facts">${t.models.map(f=>`<div><dt>${a(f.name)}</dt><dd>${a(f.auc)}</dd></div>`).join("")}
      <div><dt>Best-LR+ gain</dt><dd>${a(m(t.gap_full))}</dd></div></dl>`,E={C1:`From 1,000 to 8,000 training students the gap grew by ${m(e.primary)} points.`,C15:`${e.rerun.compared} of ${e.rerun.compared} compared fields matched, with ${e.rerun.differences} differences.`},U=u?`<p class="difference">${a(E[u]??d(u).text)} <span class="note">Claim ${a(u)}, ${a(e.labels[u])}</span></p>`:'<p class="difference">No difference is computed for this pair; the setups differ.</p>';M.innerHTML=`
      <h3 id="compare-title">${a(t.title)} beside ${a(o.title)}</h3>
      <div class="compare-grid">
        <div><h4>${a(t.title)}</h4>${k}</div>
        <div><h4>${a(o.title)}</h4>${S}</div>
      </div>
      <p class="note">Test AUC per model; gain in AUC points over Best-LR</p>${U}`},C=()=>{const t=i(s.setting);$.innerHTML=K(t,`Evidence sheet: ${t.title}`,t.label),T(),c.querySelectorAll("input[name=setting]").forEach(o=>{o.checked=o.value===s.setting}),c.querySelectorAll("input[name=compare]").forEach(o=>{o.checked=o.value===s.compare}),G(P,s)};c.querySelectorAll("input[name=setting]").forEach(t=>t.addEventListener("change",()=>{s.setting=t.value,C()})),c.querySelectorAll("input[name=compare]").forEach(t=>t.addEventListener("change",()=>{s.compare=t.value,C()})),c.querySelector("#export").addEventListener("click",()=>{const t=i(s.setting),o=j(),u=q(),S=[...new Set([..._,...o.claims,...u?[u]:[]])].sort((k,E)=>parseInt(k.slice(1))-parseInt(E.slice(1)));I(`case-sheet-${t.id}-vs-${o.kind}-${o.ref}.json`,{selected:{kind:"setting",ref:t.id,values:t},compared:{kind:o.kind,ref:o.ref,values:o.values},difference:u?{claim:u,text:d(u).text}:null},e,S),c.querySelector("#export-note").textContent=`Downloaded the case sheet for ${t.title} beside ${o.title}`}),C()}function Y(e){const r=n=>200+(typeof n=="string"?parseFloat(n):n)/2*440,h=Object.fromEntries(e.cases.map(n=>[n.id,n])),x=[{id:"full-1000",label:"Full, 1,000 students",g:h["train-1000"].gap_full,filled:!0},{id:"compact-1000",label:"Compact, 1,000 students",g:h["train-1000"].gap_compact,filled:!1},{id:"full-8000",label:"Full, 8,000 students",g:h["train-8000"].gap_full,filled:!0},{id:"compact-8000",label:"Compact, 8,000 students",g:h["train-8000"].gap_compact,filled:!1}],w=["0","0.5","1.0","1.5","2.0"],y=n=>56+n*52+(n>=2?16:0),g=r(e.paper.gap),L=x.map(n=>`${n.label}: ${n.g.value} points, 95% interval ${n.g.lo} to ${n.g.hi}`).join("; ");return`<svg viewBox="0 0 680 300" class="gain-chart" role="img" aria-label="Gain over Best-LR in AUC points. ${a(L)}. Paper, full data: ${a(e.paper.gap)} points.">
    ${w.map(n=>`<line class="grid" x1="${r(n)}" x2="${r(n)}" y1="32" y2="260"/><text class="tick" x="${r(n)}" y="282" text-anchor="middle">${n}</text>`).join("")}
    ${x.map((n,v)=>`<line class="rule" x1="16" x2="664" y1="${y(v)+22}" y2="${y(v)+22}"/>`).join("")}
    <line class="paper" x1="${g}" x2="${g}" y1="24" y2="260"/>
    <text class="paper-label" x="${g-6}" y="20" text-anchor="end">Paper, full data: ${a(e.paper.gap)}</text>
    ${x.map((n,v)=>{const $=y(v);return`<g class="mark" data-mark="${n.id}">
        <text class="row-label" x="16" y="${$+5}">${a(n.label)}</text>
        <line class="ci" x1="${r(n.g.lo)}" x2="${r(n.g.hi)}" y1="${$}" y2="${$}"/>
        <circle class="${n.filled?"dot":"ring"}" cx="${r(n.g.value)}" cy="${$}" r="7"/>
        <circle class="halo" cx="${r(n.g.value)}" cy="${$}" r="13"/>
        <text class="val" x="${r(n.g.lo)-12}" y="${$+5}" text-anchor="end">${a(n.g.value)}</text>
      </g>`}).join("")}
    <text class="axis" x="200" y="298">AUC points over Best-LR</text>
  </svg>`}async function O(){b.setAttribute("aria-busy","true"),b.textContent="Loading saved results",B.hidden=!0;try{const e=await H();if(!Array.isArray(e.cases)||!e.paper||!e.reruns)throw new Error("unexpected data shape");W(e),c.hidden=!1,c.setAttribute("data-ready",""),b.setAttribute("aria-busy","false"),b.textContent="Saved results loaded"}catch{b.setAttribute("aria-busy","false"),b.textContent="",B.hidden=!1}}document.querySelector("#retry").addEventListener("click",()=>{O()});O();
