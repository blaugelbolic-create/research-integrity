// node replay.mjs /private/path/records.json (Node 22+). No model requests.
import fs from 'node:fs';
import {readArchive,compare,table,axes} from './r16.mjs';
import assert from 'node:assert/strict';
const rows=await readArchive(fs.readFileSync(process.argv[2]));
const a=compare(rows,0),b=compare(rows,1);
assert.deepEqual(table(a,'old'),[12,0,18,17]);assert.deepEqual(table(b,'old'),[19,3,1,24]);
assert.deepEqual(table(a,'H'),[11,0,19,17]);assert.deepEqual(table(b,'H'),[19,2,1,25]);
assert.deepEqual(table(a,'Y'),[45,0,2,0]);assert.deepEqual(table(a,'P'),[16,31,0,0]);
assert.equal(a.filter(([x,y])=>x.H&&!y.H&&!x.P&&y.P).length,19);
assert.deepEqual(table(compare(rows,2,2),'H'),[11,0,9,3]);
console.log("Achse | Fall (-1 alle) | N | Folge | Verfahren | strenges Ziel | alt (je 00/01/10/11)");
for(let axis=0;axis<8;axis++)for(let topic=-1;topic<3;topic++){
 const ps=compare(rows,axis,topic);
 console.log(axes[axis],topic,ps.length,...['H','P','Y','old'].map(f=>table(ps,f).join('/')));
}
