import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {blockedInterior} from '../lib/campus-walk.ts';
const interiors=JSON.parse(fs.readFileSync(new URL('../public/walk-interiors.json',import.meta.url)));
const point=([u,v])=>[(u-176)*.48-167.2,(v-107)*.48-116];
for(const [name,pixel,expected] of [
 ['46 courtyard remains open',[170,85],false],
 ['46 south teaching wing is sealed',[170,116],true],
 ['51 western garden remains open',[160,205],false],
 ['51 northern office wing is sealed',[165,175],true],
 ['Former A05 placeholder passage is open',[150,148],false],
])test(name,()=>assert.equal(blockedInterior(...point(pixel),interiors),expected));

for(const [name,x,z,expected] of [
 ['Existing archive interior remains sealed',-196,-74,true],
 ['Detailed library central stem remains sealed',-96,-90,true],
 ['Restored E-plan library south wing is sealed',-90,-65,true],
 ['Restored library south forecourt remains open',-90,-60,false],
 ['Restored library west courtyard remains open',-112,-81,false],
 ['Restored library east courtyard remains open',-82,-81,false],
 ['Previous library viewpoint stays outdoors',-93.8,-58.8,false],
])test(name,()=>assert.equal(blockedInterior(x,z,interiors),expected));
