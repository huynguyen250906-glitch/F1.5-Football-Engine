import {auditRun} from "../engine/run-contract.mjs";
function contractTests(){
  let n=0;const check=(v,m)=>{if(!v)throw Error(m);n++};const bad=fn=>{let t=false;try{fn()}catch{t=true}check(t,"Expected error")};
  const state={sport:"basketball",champion:"B1.4.4"},ids=["a","b","c","d","e"],keys=["FT-total","HT-total","FT-handicap","HT-handicap"];
  const r={sport:"basketball",engine:"B1.4.4",mode:"manual",requested:ids.map(id=>({id,requested_markets:keys})),fixtures:ids.map(id=>({id,scope_status:"IN_SCOPE",markets:keys.map(key=>({key,code:id+"-"+key,status:"DIAGNOSTIC"}))})),markers:ids.map(id=>({id:"M-"+id,market_code:id+"-FT-total",fixture_id:id})),groups:[{id:"G1",legs:["M-a","M-b","M-c"]}]};
  check(auditRun(r,state).markets===20,"20 markets");
  bad(()=>auditRun({...r,fixtures:r.fixtures.slice(0,1)},state));
  bad(()=>auditRun({...r,fixtures:[{id:"a",scope_status:"OUTSIDE_AUTO_WINDOW",reason:"far"},...r.fixtures.slice(1)]},state));
  bad(()=>auditRun({...r,groups:[]},state));
  check(auditRun({...r,groups:[],no_group_reason:"Research quality gate not met"},state).groups===0,"No force");
  bad(()=>auditRun({...r,groups:[{id:"G1",legs:["M-a","M-a","M-c"]}]},state));
  bad(()=>auditRun({...r,groups:[r.groups[0],{id:"G2",legs:["M-c","M-d","M-e"]}]},state));
  bad(()=>auditRun({...r,markers:[...r.markers,{id:"Mx",market_code:"a-HT-total",fixture_id:"a"}]},state));
  bad(()=>auditRun({...r,fixtures:r.fixtures.map((f,i)=>i?f:{...f,markets:f.markets.slice(1)})},state));
  bad(()=>auditRun({...r,engine:"F1.5"},state));
  return n;
}
console.log(JSON.stringify({passed:contractTests(),failed:0}));
