import test from 'node:test';
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { mkdtempSync, readFileSync, writeFileSync, rmSync, existsSync } from 'node:fs';
import { join } from 'node:path';
import { tmpdir } from 'node:os';
import { fileURLToPath } from 'node:url';
import { parsePage } from '../lib/audit.mjs';
import { createMetadataSnapshot } from '../lib/metadata-drift.mjs';

const cli = fileURLToPath(new URL('../seo-review.mjs', import.meta.url));
const origin = 'https://example.test';
const url = origin + '/one?token=private';
const snapshot = createMetadataSnapshot([
  parsePage('<head><meta name="bingbot" content="noindex"><link rel="canonical" href="/new"></head>',url),
  parsePage('<title>Public</title>',origin+'/two')
], {origin});
const inventory = {
  origin, expected:[origin+'/two'], files:[
    {id:'main',urls:[url,url,origin+'/two/']}, {id:'other',urls:[url]}
  ]
};
function run(t, command, input, baseline) {
  const root = mkdtempSync(join(tmpdir(),'suede-evidence-'));
  t.after(()=>rmSync(root,{recursive:true,force:true}));
  const out = join(root,'out');
  const args = [cli,command,'--input',join(root,'input.json'),'--out',out];
  writeFileSync(args[3],JSON.stringify(input));
  if (baseline) {
    writeFileSync(join(root,'snapshot.json'),JSON.stringify(baseline));
    args.push('--snapshot',join(root,'snapshot.json'));
  }
  const result = spawnSync(process.execPath,args,{encoding:'utf8'});
  if (result.status !== 0) {
    assert.equal(existsSync(out),false);
    throw new Error(result.stderr);
  }
  const read = ext => readFileSync(join(out,command+'.'+ext),'utf8');
  return { report: JSON.parse(read('json')), md:read('md') };
}

test('sitemap compares exact identities, counts duplicate occurrences once and keeps evidence private', t=>{
  const {report:r,md} = run(t,'sitemap',inventory,snapshot);
  assert.deepEqual(r.counts,{entries:4,unique:2,withinFile:1,acrossFiles:1,unobserved:1});
  assert.deepEqual(r.conflicts,[{entry:'main:1',page:1,canonicalMismatch:true,restrictedAgents:['bingbot']}]);
  assert.deepEqual(r.notSeen,[1]);
  assert.equal(r.complete,false);
  assert.match(md,/partial/i);
  assert.doesNotMatch(md+JSON.stringify(r),/private|token|example\.test/);
  const full = run(t,'sitemap',{...inventory,complete:true},snapshot);
  assert.match(full.md,/absent from supplied inventory/i);
});
test('sitemap rejects invalid scope, repeated IDs, unsafe URLs, oversized files and inconsistent evidence', t=>{
  for (const bad of [
    {origin:'https://other.test'}, {complete:'yes'}, {files:[]},
    {files:[inventory.files[0],inventory.files[0]]},
    ...['/one', 'https://other.test/',origin+'/#','https://user@example.test/'].map(u=>({expected:[u]}))
  ]) assert.throws(()=>run(t,'sitemap',{...inventory,...bad},snapshot),/sitemap/i);
  assert.throws(()=>run(t,'sitemap',{...inventory,files:[{id:'big',urls:Array(50001).fill(url)}]},snapshot),/50000/);
  assert.throws(()=>run(t,'sitemap',inventory,{...snapshot,pages:[]}),/coverage/);
});

const scope = {business:'shop',query:'repair',grid:'north-v1',context:'Maps mobile en-US',depth:10};
const pair = {
  before:{...scope,date:'2026-09-01',points:{A:2,B:5,C:1,D:'failed',E:'outside'}},
  after:{...scope,date:'2026-10-01',points:{A:4,B:1,C:'failed',D:2,E:'outside',F:1}}
};
test('maps compares paired successes only, counts outside but never assigns it a rank', t=>{
  const {report:r,md} = run(t,'maps',pair);
  assert.deepEqual(r.excluded,['C','D','F']);
  assert.equal(r.matched,3);
  assert.deepEqual(r.entered,['B']);
  assert.deepEqual(r.left,['A']);
  assert.equal(r.deltaPoints,0);
  assert.match(md,/1\/3/);
  assert.match(md,/3 of 6/);
});
test('maps reports no measurement for disjoint grids and rejects scope changes or invalid observations', t=>{
  const change = changes=>run(t,'maps',{...pair,after:{...pair.after,...changes}});
  const empty = change({points:{Z:1}});
  assert.equal(empty.report.deltaPoints,null);
  assert.match(empty.md,/unmeasured/i);
  for(const bad of [{depth:5},{grid:'new'},{query:'other'},{business:'other'},{context:'desktop'},
    {date:'2026-02-30'},{date:pair.before.date},{points:{A:11}},{points:{A:0}},{points:{A:null}},
    {points:{'<script>':1}}]) assert.throws(()=>change(bad),/maps/i);
  assert.equal(change({points:{B:1,E:2}}).report.deltaPoints,100);
});

test('supplied marketing text stays out of both reports and cannot add instructions', t=>{
  const promo = 'Join our club at https://promo.example.test/';
  const changed = Object.fromEntries(Object.entries(pair).map(([key,row])=>[key,{...row,query:promo}]));
  const result = run(t,'maps',changed);
  assert.doesNotMatch(JSON.stringify(result),/promo\.example|Join our club/);
  const supplied = structuredClone(snapshot);
  supplied.pages[0].metadata.title = promo;
  const reviewed = run(t,'sitemap',inventory,supplied);
  assert.doesNotMatch(JSON.stringify(reviewed),/promo\.example|Join our club/);
});

test('a shared URL repeated in the second file is counted once per extra occurrence', t=>{
  const files = [{id:'x',urls:[url]},{id:'y',urls:[url,url]}];
  const {report} = run(t,'sitemap',{origin,files},snapshot);
  assert.deepEqual(report.duplicates,[
    {entry:'y:1',prior:'x:1',kind:'acrossFiles'},
    {entry:'y:2',prior:'y:1',kind:'withinFile'}
  ]);
  assert.equal(report.conflicts.length,1);
  assert.equal(report.expectedCount,0);
});
