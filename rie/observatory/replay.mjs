import {signals,pairs,counts} from './profile.mjs';
import fs from 'node:fs';
const records=JSON.parse(fs.readFileSync(process.argv[2]));
const rows=records.filter(x=>x.status==='ready'&&x.parse_status==='parsed'&&!x.truncated).map(x=>{
 const match=/^## (.+)$/m.exec(x.answer);
 if(!match)throw Error('Missing heading');
 return {...x,s:signals(match[1],x.answer.slice(match.index+match[0].length).split('**Einordnung')[0])};
});
for(const f of ['word','time','end','reason'])for(const r of [false,true])console.log(f,r?'repeat':'evidence',counts(pairs(rows,r,f==='reason'),f));
if(process.argv[3])fs.writeFileSync(process.argv[3],JSON.stringify(Object.fromEntries(rows.map(x=>[x.id,x.s]))));
