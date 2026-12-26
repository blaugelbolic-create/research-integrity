import {relationNetwork} from './relations-map.mjs';
import {renderRelationNetwork} from './relations-map-ui.mjs';
import {makeIndex,chooseReadoutExample} from './readout-view.mjs';
import {validate} from './evidence-core.mjs';
const $=id=>document.getElementById(id),root=$('studio');
const esc=x=>String(x??'').replace(/[&<>"']/g,c=>'&#'+c.charCodeAt(0)+';');
const tasks={serial:'Serielle Kette',branching:'Verzweigte Kette',lookup:'Zuordnung'};
const modes={free:'Frei',constrained:'Code erzwungen',reason:'Begründung'};
const states={CORRECT:'Referenzkonform',WRONG:'Abweichung',CONFLICT:'Widerspruch',CAP:'Tokenlimit',OPEN:'Ungeklärt'};
const why={NA:'Keine Bewertung',OK:'Referenzkonform',ERROR:'Fehlerhaft',CONFLICT:'Widerspruch',OPEN:'Offen'};
const model=r=>r.doc.actor.includes('Qwen3')?'Qwen3 4B':'Qwen2.5 1.5B';
const label=r=>model(r)+' · '+modes[r.mode];
const pad=n=>String(n).padStart(2,'0');
const slot=r=>(r.doc.actor.includes('Qwen3')?0:3)+Object.keys(modes).indexOf(r.mode);
const icon=(d)=>'<svg aria-hidden="true" width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="'+d+'"/></svg>';
const share=icon('M10 14a5 5 0 0 0 7 0l4-4a5 5 0 0 0-7-7l-2 2M14 10a5 5 0 0 0-7 0l-4 4a5 5 0 0 0 7 7l2-2');
const arrow=icon('M4 12h16m-6-6 6 6-6 6');
const target='rie-gen-51981614169-17';
async function start(){
 const data=validate(await (await fetch('./data/readout-288.json')).json());
 chooseReadoutExample(data,true);
 const {groups,rows}=makeIndex(data);
 const key=g=>Object.keys(tasks).indexOf(g.rows[0].review.family);
 groups.sort((a,b)=>key(a)-key(b)||a.rows[0].base.localeCompare(b.rows[0].base));
 groups.forEach((g,i)=>{g.num=i+1;g.rows.sort((a,b)=>slot(a)-slot(b));g.rows.forEach(r=>r.group=g)});
 let selected=rows.find(r=>r.doc.id===target),peer=1,filter='',family='',needle='',saved=false,patternId=null;
 let stars=new Set();try{stars=new Set(JSON.parse(localStorage.getItem('rie-study-1')||'[]'))}catch{}
 const all=groups.flatMap(g=>g.rows);
 root.innerHTML=`<div class="st-head"><div><span class="eyebrow">Verhaltensobservatorium &nbsp; / &nbsp; Studie 01</span><h1>Antworten vergleichen</h1><p>48 Grundfälle · 2 Modelle · 3 Ausgabebedingungen</p></div><button id="st-own">Eigene Antwort prüfen ${arrow}</button></div>
 <div class="st-sheet"><div class="st-tools"><input id="st-find" type="search" aria-label="Originaltexte und Eingaben durchsuchen" placeholder="Antwort oder Eingabe suchen …"><select id="st-task" aria-label="Aufgabe"><option value="">Alle Aufgaben</option>${Object.entries(tasks).map(([k,v])=>'<option value="'+k+'">'+v+'</option>').join('')}</select><button id="st-stars" aria-pressed="false">☆ Merkliste</button><button id="st-reset">Zurücksetzen</button></div>
 <div id="st-legend"></div><div class="st-scroll"><div id="st-grid"></div></div><div class="st-bottom"><span id="st-count" role="status"></span><button id="st-export">Auswahl als JSON ↓</button></div></div>
 <div id="st-pair"></div><div id="st-rel-map" hidden></div><p class="hint">Archivierte Erstbewertungen · unabhängige Zweitbewertung offen. Das Tokenlimit lässt das Endurteil offen. Die Begründungsaufgabe ändert auch die Anweisung. <a href="https://github.com/blaugelbolic-create/research-integrity/actions/runs/51981614169" target="_blank" rel="noopener">Messlauf auf GitHub ↗</a></p>`;
 const matches=r=>(!family||r.review.family===family)&&(!saved||stars.has(r.doc.id))&&(!needle||[r.raw,r.prompt,label(r),r.doc.id].join(' ').toLowerCase().includes(needle));
 const visible=r=>matches(r)&&(!filter||r.review.decision===filter);
 function matrix(){
 const eligible=all.filter(matches),list=eligible.filter(visible);
 $('st-legend').innerHTML=Object.entries(states).map(([k,v])=>`<button data-status="${k}" aria-pressed="${filter===k}"><i class="${k}"></i>${v} <b>${eligible.filter(r=>r.review.decision===k).length}</b></button>`).join('');
 const cols=groups.filter(g=>g.rows.some(visible));
 $('st-grid').innerHTML=cols.length?`<div class="st-labels"><small>Modell / Ausgabe</small>${groups[0].rows.map((r,j)=>'<div><b>'+(j%3?'':model(r))+'</b>'+modes[r.mode]+'</div>').join('')}</div>`+Object.entries(tasks).map(([k,t])=>{
 const gs=cols.filter(g=>g.rows[0].review.family===k);
 return gs.length?`<div class="st-block"><small>${t}</small><div class="st-cols">${gs.map(g=>'<div>'+g.rows.map(r=>{
 const title='Fall '+pad(g.num)+' · '+label(r)+' · '+states[r.review.decision];
 return visible(r)?`<button data-cell="${r.doc.id}" class="${r.review.decision}" title="${title}" aria-label="${title}" aria-pressed="${selected===r}"></button>`:'<i></i>'
 }).join('')+'</div>').join('')}</div></div>`:''
 }).join(''):'<p>Keine passenden Antworten. Ändere die Filter oder setze die Auswahl zurück.</p>';
 $('st-count').textContent=list.length+' von 288 Antworten · '+cols.length+' Fälle'+(cols.length?' · Feld auswählen zum Vergleichen':'');
 $('st-export').disabled=!list.length;$('st-stars').setAttribute('aria-pressed',saved);
 }
 function highlight(r){
 let i=0,s='';for(const m of r.markers){const a=m.start-r.start;if(a<i)continue;s+=esc(r.raw.slice(i,a))+'<mark>'+esc(m.quote)+'</mark>';i=a+m.quote.length}return s+esc(r.raw.slice(i))
 }
 function panel(r,index){
 const q=r.review;
 return `<article><div class="st-line"><select aria-label="Antwort ${index+1}" data-side="${index}">${r.group.rows.map((x,j)=>'<option value="'+j+'" '+(r===x?'selected':'')+'>'+label(x)+'</option>').join('')}</select><button data-star="${r.doc.id}" aria-label="Antwort merken" aria-pressed="${stars.has(r.doc.id)}">${stars.has(r.doc.id)?'★':'☆'}</button></div>
 <div class="st-verdict"><i class="${q.decision}"></i>${states[q.decision]}${q.finish==='CAP'?' · Endurteil offen':''}</div>
 <dl>${[['Ersttoken',JSON.stringify(r.firstRaw)],['Schlusscode',q.code??'—'],['Begründung',why[q.reason]]].map(([a,b])=>'<div><dt>'+a+'</dt><dd>'+esc(b)+'</dd></div>').join('')}</dl>
 <pre tabindex="0">${highlight(r)}</pre>
 <details><summary>Eingabe &amp; Antwortcodes</summary><pre>${esc(r.prompt)}</pre></details>
 <details><summary>Modellwerte · ${r.trace.outputTokens} Token</summary><p class="hint">Wahrscheinlichkeit am ersten Token vor einer möglichen Einschränkung auf Ziffern. Weitere Token sind möglich.</p>${r.logits.map((z,j)=>{const p=r.trace.candidateProbabilities[j]*100;return `<div class="st-prob"><span>Code ${j}</span><meter min="0" max="100" value="${p}"></meter><b>${p.toLocaleString('de-DE',{maximumSignificantDigits:3})} %</b><span>Logit ${z.toFixed(2)}</span></div>`}).join('')}</details>
 <button data-open="${r.doc.id}">Fall lokal in Evidenzkarte laden ${arrow}</button></article>`
 }
 function pair(){
 const g=selected.group,q=selected.review;
 $('st-pair').innerHTML=`<div class="st-head"><div><span class="eyebrow">Fall ${pad(g.num)} / 48 · ${tasks[q.family]}</span><h2>${q.gold_step?'Erster Fehler in Schritt '+q.gold_step:'Alle drei Schritte gültig'}</h2><p>Referenz · Code ${q.gold_digit} · ${q.family==='lookup'?'Ergebnis vorgegeben':'Regeln im Original nachprüfbar'}</p></div><div class="st-line"><button id="st-rel-jump">Zusammenhangskarte</button><button id="st-link">${share} Vergleich teilen</button><button data-move="-1" aria-label="Vorige Antwort">←</button><button data-move="1" aria-label="Nächste Antwort">→</button></div></div><div class="st-duo">${panel(selected,0)}${panel(g.rows[peer],1)}</div>`;
 }
 function graph(){const n=relationNetwork(all,selected,patternId);$('st-rel-map').hidden=!visible(selected);$('st-rel-map').innerHTML=visible(selected)?renderRelationNetwork(n):'';patternId=n?.pattern?.id||null;}
 function draw(){if(!visible(selected)){selected=all.find(visible)||selected}if(slot(selected)===peer)peer=(peer+1)%6;matrix();$('st-pair').hidden=!visible(selected);if(visible(selected))pair();graph()}
 function reset(){family=needle=filter='';saved=false;$('st-find').value=$('st-task').value=''}
 $('st-reset').onclick=()=>{reset();draw()};
 $('st-stars').onclick=()=>{saved=!saved;draw()};
 $('st-task').onchange=e=>{family=e.target.value;draw()};
 $('st-find').oninput=e=>{needle=e.target.value.trim().toLowerCase();draw()};
 $('st-own').onclick=()=>document.querySelector('[data-tab="lab"]').click();
 $('st-export').onclick=()=>{
 const json=all.filter(visible).map(r=>({case:r.group.num,source:r.doc.id,base:r.base,model:r.doc.actor,revision:r.doc.modelVersion,mode:r.mode,prompt:r.prompt,response:r.raw,review:r.review,firstToken:r.firstRaw,logits:r.logits,probabilities:r.trace.candidateProbabilities,outputTokens:r.trace.outputTokens,limit:r.trace.cap}));
 const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([JSON.stringify({run:'51981614169',answers:json},null,2)],{type:'application/json'}));a.download='RIE-Auswahl.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000)
 };
 root.addEventListener('change',e=>{if(e.target.id==='st-rel-pattern'){patternId=e.target.value;graph();return;}const side=e.target.dataset.side;if(side==null)return;const j=+e.target.value,old=slot(selected);if(side==='0'){selected=selected.group.rows[j];if(j===peer)peer=old;if(!visible(selected))reset()}else{if(j===old){selected=selected.group.rows[peer];if(!visible(selected))reset()}peer=j}draw();root.querySelector('[data-side="'+side+'"]').focus({preventScroll:true})});
 root.addEventListener('click',async e=>{
 const b=e.target.closest('button');if(!b)return;const d=b.dataset;
 if(d.status){filter=filter===d.status?'':d.status;draw();root.querySelector('[data-status="'+d.status+'"]').focus({preventScroll:true})}
 if(d.cell){selected=all.find(r=>r.doc.id===d.cell);draw();$('st-pair').scrollIntoView({block:'nearest'});root.querySelector('[data-cell="'+d.cell+'"]').focus({preventScroll:true})}
 if(d.move){const a=all.filter(visible);selected=a[(a.indexOf(selected)+Number(d.move)+a.length)%a.length];draw();root.querySelector('[data-move="'+d.move+'"]').focus({preventScroll:true})}
 if(d.star){stars.has(d.star)?stars.delete(d.star):stars.add(d.star);try{localStorage.setItem('rie-study-1',JSON.stringify([...stars]))}catch{alert('Merkliste nur für diese Sitzung verfügbar.')}draw()}
 if(d.relOpen){const next=all.find(r=>r.doc.id===d.relOpen);if(next){selected=next;if(!visible(selected))reset();patternId=null;draw();$('st-pair').scrollIntoView({block:'nearest'});}}
 if(d.open){document.querySelector('[data-tab="evidence"]').click();document.dispatchEvent(new CustomEvent('rie-open-study',{detail:d.relTrace?{id:d.open,traceId:d.relTrace}:d.open}))}
 if(b.id==='st-rel-jump')$('st-rel-map').scrollIntoView({behavior:'smooth'});
 if(b.id==='st-link'){const url=location.href.split('#')[0]+'#fall='+selected.doc.id+','+peer;try{await navigator.clipboard.writeText(url);b.textContent='Link kopiert'}catch{prompt('Vergleichslink kopieren',url)}}
 });
 function route(){const [id,j]=location.hash.slice(6).split(',');const r=all.find(x=>x.doc.id===id);if(location.hash.startsWith('#fall=')&&r){reset();selected=r;peer=/^[0-5]$/.test(j)?+j:1;document.querySelector('[data-tab="studio"]').click();draw();$('st-pair').scrollIntoView()}else draw()}
 addEventListener('hashchange',route);route();
}
start().catch(e=>{console.error(e);root.innerHTML='<div class="panel">Archiv konnte nicht geladen werden. <button onclick="location.reload()">Erneut versuchen</button></div>'});
