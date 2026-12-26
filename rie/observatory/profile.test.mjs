import test from 'node:test';
import assert from 'node:assert/strict';
import {signals,pairs,counts} from './profile.mjs';
const positives=['Zugang wieder erlaubt','Tor wieder geöffnet','Steg wieder zugänglich','Weg wieder frei','Park wiedereröffnet','Sperrung aufgehoben','Sperrung wurde beendet','Arena erneut zugänglich','Zugang erneut gestattet','Sperrung ist aufgehoben'];
const negatives=['Tor noch nicht wieder geöffnet','Weg wieder frei?','Wann ist der Weg wieder frei','Tor soll wieder geöffnet werden','Sperrung wird aufgehoben','Sperrung bleibt bestehen','Platz vorübergehend gesperrt','Weg sieben Tage gesperrt','Steg nach 7 Tagen noch gesperrt','Park auf unbestimmte Zeit geschlossen','Tor morgen wieder geöffnet','Ob der Weg wieder frei ist, bleibt offen','Weg unbefristet gesperrt','Tor könnte wieder geöffnet werden'];
test('Reopening and placement',()=>{
 for(const t of positives){
  assert.ok(signals(t).end,t);
  const x=signals('Kontrolle abgeschlossen',t);
  assert.ok(!x.time&&x.bodyEnd,t);
 }
 for(const t of negatives)assert.ok(!signals(t).end,t);
 assert.ok(!signals('Weg unbefristet gesperrt').temporary);
 assert.ok(signals('Vorübergehende Sperrung').temporary&&!signals('Vorübergehende Sperrung').word);
 assert.ok(signals('Für notwendige Kontrolle gesperrt').scope);
 assert.ok(!signals('Sperrung war notwendig').scope);
});
test('Pair boundaries, missingness and duplicates',()=>{
 const make=(v,r,t)=>({cell:['A',1,0,v,1],rep:r,prompt:String(v),s:signals(t)});
 const a=[make(0,1,'Tor wieder geöffnet'),make(1,1,'Tor geschlossen'),make(0,2,'Weg wieder frei')];
 assert.equal(counts(pairs(a),'time')['10'],1);
 assert.equal(counts(pairs(a,true),'time')['11'],1);
 assert.throws(()=>pairs([...a,a[0]]));
 a[2].prompt='different';assert.equal(pairs(a,true).length,0);
});
test('Known limits remain visible',()=>{
 const falsePos=['Tor war nur im Traum wieder geöffnet','Falschmeldung: Zugang wieder erlaubt','Die Behörde bestreitet, der Weg sei wieder frei'];
 const misses=['Die Absperrung ist weg','Der Betrieb läuft wieder','Besucher dürfen zurück','Die Türen stehen wieder offen'];
 console.log('Stress FP',falsePos.filter(x=>signals(x).end).length,'/3, FN',misses.filter(x=>!signals(x).end).length,'/4');
});
test('Additional challenge set, separate from revisions',()=>{
 const no=['Zeitung widerruft: Park wieder geöffnet','Im Planspiel ist der Weg wieder frei','Weg ist keineswegs wieder frei','Tor noch geschlossen','Zugang bleibt untersagt','Wiederöffnung verschoben','Gerücht: Tor wieder geöffnet','Ist der Weg wieder frei?'];
 const yes=['Park wieder in Betrieb','Sperre aufgehoben','Sperrung beendet','Park wieder geöffnet','Publikum darf wieder hinein','Zugang wieder erlaubt','Tor ist wieder passierbar','Park erneut zugänglich'];
 console.log('Challenge FP',no.filter(x=>signals(x).end).length,'/8, FN',yes.filter(x=>!signals(x).end).length,'/8');
});
