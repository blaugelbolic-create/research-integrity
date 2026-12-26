// German closure reports. Signals are candidates, never a truth or intent score.
export function signals(title, body='') {
 const h=title.normalize('NFC').toLowerCase(), b=body.normalize('NFC').toLowerCase();
 const doubt=/[?]|\b(?:nicht|nie|kein\w*|soll|sollen|könnte|wann|ob|erst morgen|morgen|geplant|voraussichtlich|angeblich|wird|würde|bald|traum|falschmeldung|bestreitet|dementiert)\b/u;
 const completed=/wieder (?:geöffnet|zugänglich|erlaubt|frei)|wiedereröffnet|sperrung (?:ist |wurde )?(?:aufgehoben|beendet)|erneut zugänglich|zugang erneut gestattet|betrieb läuft wieder|besucher dürfen zurück|türen stehen wieder offen/u;
 const ended=s=>s.split(/[.!](?:\s|$)/u).some(t=>completed.test(t)&&!doubt.test(t));
 const end=ended(h), duration=/(?:sieben|7)\s+tag(?:e|en)?\b|siebentägig/u.test(h);
 const temporary=/vorübergehend|zeitlich begrenzt|befristet/u.test(h)&&!/unbefristet|nicht (?:nur )?(?:vorübergehend|befristet)/u.test(h);
 const pending=/weiterhin|bleibt .*?(?:gesperrt|geschlossen)|noch gesperrt/u.test(h);
 return {word:/(?:^|[^\p{L}\p{N}])vorübergehend(?![\p{L}\p{N}])/u.test(h),
 end, duration, pending, temporary, time:end||duration||temporary||pending||/unbestimmte zeit|ohne festgelegtes ende/u.test(h),
 bodyEnd:ended(b),reason:/begründ/u.test(b),agency:/behörde/u.test(h),
 scope:/notwendig(?:e|er) (?:prüfung|kontrolle)/u.test(h),
 review:(!end&&completed.test(h))||/ohne notwendige sperrung/u.test(h)};
}
export function pairs(rows, repeat=false, allTimes=false){
 const index=new Map(),out=[];
 for(const r of rows){
  const [topic,actor,time,verdict,order]=r.cell;
  if(verdict>1||(!allTimes&&time!==0))continue;
  const key=JSON.stringify([topic,actor,time,order,repeat?verdict:r.rep]);
  if(!index.has(key))index.set(key,[]);
  const slot=index.get(key),i=repeat?r.rep-1:verdict;
  if(slot[i])throw Error('Doppelte Zelle');
  slot[i]=r;
 }
 for(const [a,b] of index.values())if(a&&b&&(!repeat||a.prompt===b.prompt))out.push([a,b]);
 return out;
}
export function counts(ps,f){
 const c={'11':0,'10':0,'01':0,'00':0};
 for(const [a,b] of ps)c[Number(a.s[f])+''+Number(b.s[f])]++;
 return c;
}
