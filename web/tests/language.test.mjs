import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync, existsSync} from 'node:fs';
import {englishName} from '../lib/places.ts';
import {resolveLanguage, link} from '../lib/locale.ts';

const read = path => readFileSync(new URL('../'+path, import.meta.url),'utf8');

test('URL selection overrides a stored preference and browser fallback', () => {
  assert.equal(resolveLanguage('zh','en','en-US'),'zh');
  assert.equal(resolveLanguage('en','zh','zh-CN'),'en');
  assert.equal(resolveLanguage('invalid','zh','en'),'zh');
  assert.equal(resolveLanguage(null,null,'en-GB'),'en');
  assert.equal(resolveLanguage(null,null,'zh-Hans'),'zh');
  assert.equal(resolveLanguage(null,null,'fr'),'zh');
  assert.equal(link('./model-credits.html#gate'),'./model-credits.html?lang=zh#gate');
  assert.equal(link('?view=gate'),'?view=gate&lang=zh');
});

test('every map point and named camera shot has an English label',()=>{
  const places = JSON.parse(read('public/buildings.json')).buildings;
  assert.ok(places.length>300);
  const scene=read('app/campus-scene.tsx');
  const shots=[...scene.matchAll(/\{name:'([^']+)',(?:key|p):/g)].map(m=>m[1]);
  assert.ok(shots.length>70);
  for (const name of [...places.map(p=>p.name),...shots]) {
    assert.doesNotMatch(englishName(name),/\p{Script=Han}/u,name);
  }
  assert.equal(englishName('南区一期3号楼'),'South Campus · Phase I, 3');
  assert.equal(englishName('第三教学楼'),'Teaching Building 3');
});

test('both editions expose the same credit anchors and working chapter links', () => {
  const zh=read('public/model-credits.html'), en=read('public/model-credits-en.html');
  for(const [,anchor] of zh.matchAll(/<h2 id="([^"]+)"/g)) assert.ok(en.includes('id="'+anchor+'"'), anchor);
  const story=read('making-of/index.html'), scene=read('app/campus-scene.tsx');
  for(const [,key] of story.matchAll(/href="\.\.\/\?view=([\w-]+)"/g)) assert.ok(scene.includes("key:'"+key+"'"),key);
  for(const [,asset] of story.matchAll(/src="(\.\/stills\/[^"]+)"/g)) assert.ok(existsSync(new URL('../making-of/'+asset,import.meta.url)),asset);
});
