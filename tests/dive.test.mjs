import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {dives,diveOptions,pairedSamples,startingRow,linksFor} from '../web/dive-model.mjs';
import {crossCheck} from '../web/compare.mjs';

const read = file => JSON.parse(readFileSync(new URL('../web/'+file,import.meta.url),'utf8'));
const data = read('data/profiles.json');
const cases = diveOptions(data.stations);

test('Chocolate Lake surface and 11 m readings reproduce both published editions',() => {
  const entry = cases.find(d => d.id === 'chocolate');
  assert.deepEqual(entry.rows[0], {depth:0,a:23.9,b:23.7,gap:0.2});
  assert.deepEqual(entry.rows.find(r => r.depth===11), {depth:11,a:23.5,b:11.3,gap:12.2});
  const comparison = crossCheck(data.stations.find(s=>s.code===entry.code),read('api-sample.json').records);
  const results = comparison.rows.filter(r=>entry.days.includes(r.day) &&
    [0,11].includes(r.depth) && r.metric==='temperature');
  assert.equal(results.length,4);
  assert.ok(results.every(r=>r.label==='Match'));
});

test('selected dates preserve the actual depths with the greatest separation',() => {
  assert.equal(cases.length,4);
  assert.equal(new Set(cases.map(d=>d.id)).size,4);
  for (const c of cases){
    const row = c.rows[startingRow(c,null)];
    assert.equal(row.depth,c.depth);
    assert.equal(row.gap,Math.max(...c.rows.map(r=>r.gap)));
    assert.ok(c.rows.every(({a,b}) => a>=0 && b>=0));
  }
  const sandy = cases.find(d=>d.id==='sandy');
  assert.equal(sandy.rows[0].gap,0.03);
  assert.deepEqual(sandy.rows.find(r=>r.depth===5),{depth:5,a:0.22,b:6.98,gap:6.76});
  const mccabe = cases.find(d=>d.id==='mccabe');
  assert.equal(mccabe.rows[0].gap,0);
  assert.equal(mccabe.rows[startingRow(mccabe,'4.5')].gap,4);
});

test('only compare unique readings at the same depth in the same metric',()=>{
  const station = {code:'example',name:'Sample',values:[
    ['a',1,0,12],['b',1,0.5,13],['a',0,8,12],['b',0,7,10],
    ['a',2,7,8],['b',2,null,9],['b',3,8,9],['a',3,1,null],['a',3,1,null],
    ['a',4,2,8],['b',4.5,3,8],
  ]};
  assert.deepEqual(pairedSamples(station,['a','b'],'oxygen'),[
    {depth:0,a:8,b:7,gap:1},{depth:1,a:0,b:0.5,gap:0.5}]);
  assert.deepEqual(pairedSamples(station,['a','b'],'temperature').map(r=>r.depth),[0,1,2]);
  assert.deepEqual(pairedSamples(station,['a','a'],'oxygen'),[]);
  const spec = {id:'example',code:'example',days:['a','b'],metric:'oxygen',depth:1};
  assert.equal(diveOptions([station],[spec]).length,1);
  assert.deepEqual(diveOptions([station],[{...spec,depth:3}]),[]);
  assert.deepEqual(diveOptions([],dives),[]);
});

test('share precise half metre and restore both visits in the original explorer',()=>{
  const d = cases.find(d=>d.id==='chocolate');
  assert.equal(startingRow(d,'0'),0);
  for (const value of ['',null,'NaN','0.1','-1','11.25']) {
    assert.equal(d.rows[startingRow(d,value)].depth,11);
  }
  const links = linksFor(d,11.5);
  assert.equal(links.share,'?dive=chocolate&metres=11.5#dive');
  assert.equal(links.full,'?station=CHO_SD&first=2022-08-18&second=2024-08-16&metric=temperature&depth=11.5#work');
  assert.ok(links.editions.endsWith('#datastream'));
  const query = new URL(links.source).searchParams.get('where');
  assert.ok(query.includes("MONLOCID='CHO_SD'"));
  assert.ok(query.includes("DATE '2022-08-18',DATE '2024-08-16'"));
  assert.ok(query.endsWith("DEPTH IN (0,-11.5)"));
  assert.ok(new URL(linksFor(d,0).source).searchParams.get('where').endsWith("DEPTH=0"));
});
