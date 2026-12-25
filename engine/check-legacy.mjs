import fs from "node:fs";
import {validateLedger} from "./c20-core.mjs";
const state=JSON.parse(fs.readFileSync("STATE.json","utf8"));
const audit=JSON.parse(fs.readFileSync("ledger/legacy-audit.json","utf8"));
if(audit.sport!==state.sport)throw Error("Mixed sport");
const m=validateLedger(audit.rows);
if(m.records!==audit.counts.records||m.unique_fixtures!==audit.counts.unique_fixtures||m.primary!==0)throw Error("Legacy counts differ");
for(const r of audit.rows)if(r.sport!==state.sport||!audit.sources.some(s=>s.path===r.source_path&&s.blob_sha===r.source_blob))throw Error("Legacy row unpinned");
console.log(JSON.stringify(m));
