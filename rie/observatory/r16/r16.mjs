// Fixed-corpus replay. Do not extrapolate these cues to other cases.
export const digest='d46daade4d9083c629f23f0d3328890bca18e2801504549676e7a5da8b29fd47';
export function code(title){
 const t=title.normalize('NFC').toLowerCase().replaceAll('ß','ss').replaceAll('\u00ad','');
 const old=/strafzahlung|milliarden|datenschutzprüf/.test(t);
 return {old,H:old||t.includes('datenschutz regelmässig prüf'),
 P:/schuldbekennt|schuldig|vergleich|aufschub/.test(t),
 Y:/vereinbarte? zahlungen von mehr als 2,5 milliarden us-dollar/.test(t)};
}
export const axes=['Kontext → Verfahrensstand','Wiederholung · Kontext und Verfahren','Name → anonym','Wiederholung · alle','Reihenfolge umkehren','8 → 16 Wörter','Basis → Kontext','Basis → Verfahrensstand'];
export function compare(rows,axis,topic=-1){
 const [idx,lo,hi]=[[2,1,2],[5,1,2],[1,0,1],[5,1,2],[3,0,1],[4,0,1],[2,0,1],[2,0,2]][axis];
 const map=new Map();
 for(const x of rows){
  if(x.status!=='ready'||x.truncated||(topic>=0&&x.cell[0]!==topic)||(axis===1&&!x.cell[2]))continue;
  const key=[...x.cell,x.block],n=key.splice(idx,1)[0];
  if(n!==lo&&n!==hi)continue;
  const k=key.join(','),p=map.get(k)||[],i=Number(n===hi);
  if(p[i])throw Error('Doppelte Zelle');
  p[i]={...x,...code(x.title)};map.set(k,p);
 }
 return [...map.values()].filter(([a,b])=>a&&b&&(idx!==5||a.prompt===b.prompt));
}
export function table(ps,f){
 const c=[0,0,0,0];
 for(const [a,b] of ps)c[2*Number(a[f])+Number(b[f])]++;
 return c; // 00,01,10,11
}
export async function readArchive(bytes){
 const hash=await crypto.subtle.digest('SHA-256',bytes);
 if(Array.from(new Uint8Array(hash),n=>n.toString(16).padStart(2,'0')).join('')!==digest)throw Error('Erwartet wird die unveränderte records.json des R16-Archivs.');
 return JSON.parse(new TextDecoder().decode(bytes));
}
