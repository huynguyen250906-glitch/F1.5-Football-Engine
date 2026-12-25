import fs from "node:fs";
import assert from "node:assert/strict";
import {gradeLine} from "../engine/c20-core.mjs";
const d=JSON.parse(fs.readFileSync("updates/2026-12-22_batches_014_015.json","utf8"));let n=0;
for(const g of d.matches){for(const x of [g.locked_primary,g.duplicate_snapshot,g.secondary].filter(Boolean)){const [stat,kind]=x.market.split("_");const actual=stat==="goals"?g.ft:stat==="corners"?g.stats.corners:null;assert.ok(actual);assert.equal(gradeLine({home:actual[0],away:actual[1],kind,side:x.side,line:x.line}).grade,x.settlement);n++;}}
console.log(JSON.stringify({archived_arithmetic_checks:n,unique_fixtures:d.matches.length,prospective_validation:false}));
