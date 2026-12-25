import {resultGate,quoteGate,instant} from "./c20-core.mjs";
function checkedResult(records,target,resultGate){
  if(!target||!target.fixture_id||!target.sport||!target.league||!target.period||!target.stat||!target.settlement_rule_id)return {ok:false,reason:"MISSING_TARGET_IDENTITY"};
  if(records.some(r=>r.fixture_id!==target.fixture_id||r.sport!==target.sport||r.league!==target.league))return {ok:false,reason:"FIXTURE_IDENTITY_MISMATCH"};
  return resultGate(records,target.period,target.stat,target.settlement_rule_id);
}
function checkedQuote(q,target,cutoff,quoteGate,instant){
  if(!target||!target.fixture_id||!target.sport||!target.league||!target.period||!target.stat||!target.kind||!target.side||!Number.isFinite(target.line)||!target.settlement_rule_id)return {ok:false,reason:"MISSING_TARGET_IDENTITY"};
  if(["fixture_id","sport","league","period","stat","kind","side","line","settlement_rule_id"].some(k=>q[k]!==target[k]))return {ok:false,reason:"QUOTE_TARGET_MISMATCH"};
  const gate=quoteGate(q);if(!gate.ok)return gate;
  try{return instant(q.observed_at)<instant(cutoff)?{ok:true}:{ok:false,reason:"QUOTE_AT_OR_AFTER_CUTOFF"}}catch{return {ok:false,reason:"INVALID_TIMESTAMP"};}
}
export const verifyResultIdentity=(r,t)=>checkedResult(r,t,resultGate);
export const verifyQuoteIdentity=(q,t,c)=>checkedQuote(q,t,c,quoteGate,instant);
