import fs from "node:fs";
import path from "node:path";
import {createHash} from "node:crypto";
const state=JSON.parse(fs.readFileSync("STATE.json","utf8"));
const root=process.cwd();
if(state.sport!=="basketball"&&state.sport!=="football")throw Error("Unknown sport");
for(const x of state.references){const p=path.resolve(root,x.path);if(!p.startsWith(root+path.sep))throw Error("Path escape");const b=fs.readFileSync(p);const sha=createHash("sha1").update(Buffer.from("blob "+b.length+"\\0".replace("\\0","\0"))).update(b).digest("hex");if(sha!==x.blob_sha)throw Error("Pinned evidence changed: "+x.path);}
console.log(JSON.stringify({sport:state.sport,version:state.champion,verified:state.references.length,status:state.deployment_status}));
