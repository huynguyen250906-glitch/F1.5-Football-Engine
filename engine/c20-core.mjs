// C20 research governance and reference arithmetic. No trained model or live betting execution.
export function instant(value) {
  if(typeof value!=="string" || !/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})$/.test(value)) throw Error("Timezone-aware ISO timestamp required");
  const n=Date.parse(value);
  if(!Number.isFinite(n)) throw Error("Invalid timestamp");
  const [y,m,d]=value.slice(0,10).split("-").map(Number);
  const day=new Date(Date.UTC(y,m-1,d));
  if(day.getUTCFullYear()!==y||day.getUTCMonth()!==m-1||day.getUTCDate()!==d) throw Error("Invalid calendar date");
  return n;
}

export function need(ok,message){if(!ok) throw Error(message);}

export function classifyFixtures(fixtures, mode, now, rules) {
  need(["manual","automatic","defer"].includes(mode),"Invalid mode");
  const clock=instant(now), seen=new Set();
  return fixtures.map(f=>{
    need(typeof f.id==="string"&&f.id&&!seen.has(f.id),"Missing or duplicate fixture ID");
    seen.add(f.id);
    const t=instant(f.start_at), minutes=(t-clock)/60000;
    let status;
    if(f.status!=="PRE") status="NOT_VERIFIED_PRE";
    else if(minutes<=0) status="STARTED_OR_DUE";
    else if(mode==="defer") status="DEFERRED";
    else if(mode==="automatic" && minutes>rules.automatic_base_minutes+rules.automatic_extension_minutes) status="OUTSIDE_AUTO_WINDOW";
    else status="IN_SCOPE";
    return {id:f.id,minutes,status,boundary:mode==="automatic"&&status==="IN_SCOPE"&&minutes>rules.automatic_base_minutes};
  });
}

export function asOfEvidence(record, cutoff){
  try{
    if(!record.source||!record.available_at_basis||!record.available_at||!record.observed_at||!record.collected_at) return {ok:false,reason:"MISSING_PROVENANCE"};
    const c=instant(cutoff),a=instant(record.available_at),o=instant(record.observed_at),g=instant(record.collected_at);
    if(a>o||o>g) return {ok:false,reason:"INCONSISTENT_TIMELINE"};
    if(a>=c||o>=c||g>c) return {ok:false,reason:"POST_CUTOFF_OR_UNVERIFIED_AS_OF"};
    return {ok:true,reason:null};
  }catch{return {ok:false,reason:"INVALID_TIMESTAMP"};}
}

export function freezeGate(record){
  try{
    if(!record.rule_commit||!/^[0-9a-f]{40}$/.test(record.rule_commit)||!record.input_sha256||!/^[0-9a-f]{64}$/.test(record.input_sha256)||!record.freeze_commit||!/^[0-9a-f]{40}$/.test(record.freeze_commit))return {ok:false,reason:"MISSING_LOCK_IDENTIFIERS"};
    if(record.commit_time_verified!==true||record.actual_start_verified!==true)return {ok:false,reason:"UNVERIFIED_FREEZE_OR_START"};
    const rule=instant(record.rule_locked_at),cut=instant(record.cutoff),f=instant(record.frozen_at),start=instant(record.actual_start_at);
    return rule<=cut&&cut<=f&&f<start?{ok:true,reason:null}:{ok:false,reason:"INVALID_LOCK_ORDER"};
  }catch{return {ok:false,reason:"INVALID_TIMESTAMP"};}
}

export function quoteGate(q){
  const required=["source","bookmaker","observed_at","period","stat","kind","side","odds_format","line","odds","settlement_rule_id"];
  const missing=required.filter(k=>q[k]===null||q[k]===undefined||q[k]==="");
  if(missing.length) return {ok:false,missing};
  try{
    instant(q.observed_at);
    need(["HT","FT"].includes(q.period),"Period");
    need(["total","handicap"].includes(q.kind),"Market");
    need((q.kind==="total"?["over","under"]:["home","away"]).includes(q.side),"Side");
    need(Number.isFinite(q.line)&&Number.isInteger(q.line*4),"Line");
    need(Number.isFinite(q.odds)&&(q.odds_format==="HK"?q.odds>0:q.odds_format==="DECIMAL"&&q.odds>1),"Odds");
    need(q.source_kind==="observed_market"&&q.period_rule_verified===true&&q.settlement_rule_verified===true,"Quote provenance");
    return {ok:true,missing:[]};
  }catch(e){return {ok:false,missing:[],reason:e.message};}
}

export function resultGate(records, period, stat, settlementRuleId) {
  if(!settlementRuleId)return {ok:false,reason:"UNVERIFIED_RULE"};
  const groups=new Map();
  for(const r of records){
    if(r.status!=="FINAL"||r.period!==period||r.stat!==stat||r.settlement_rule_id!==settlementRuleId||!r.source||!r.origin_group||!["A","B"].includes(r.tier)||![r.home,r.away].every(x=>Number.isInteger(x)&&x>=0))continue;
    const k=`${r.home}:${r.away}`;
    if(!groups.has(k)) groups.set(k,[]);
    groups.get(k).push(r);
  }
  if(groups.size!==1)return {ok:false,reason:groups.size?"SOURCE_CONFLICT":"NO_ELIGIBLE_RESULT"};
  const v=[...groups.values()][0], origins=new Set(v.filter(r=>r.tier==="B").map(r=>r.origin_group));
  return v.some(r=>r.tier==="A")||origins.size>=2?{ok:true,home:v[0].home,away:v[0].away}:{ok:false,reason:"SINGLE_SECONDARY_ORIGIN"};
}

export function gradeLine({home,away,kind,side,line}) {
  need([home,away].every(x=>Number.isInteger(x)&&x>=0),"Actual scores required");
  need(Number.isFinite(line)&&Number.isInteger(line*4),"Unsupported line precision");
  need(kind==="total"||kind==="handicap","Unsupported market");
  need((kind==="total"?["over","under"]:["home","away"]).includes(side),"Invalid side");
  need(kind!=="total"||line>=0,"Invalid total line");
  const parts=Number.isInteger(line*2)?[line]:[Math.floor(line*2)/2,Math.ceil(line*2)/2];
  const outcomes=parts.map(l=>Math.sign(kind==="total"?(side==="over"?home+away-l:l-home-away):(side==="home"?home-away:away-home)+l));
  const unit=outcomes.reduce((a,b)=>a+b,0)/outcomes.length;
  return {grade:({"1":"W","0.5":"HW","0":"P","-0.5":"HL","-1":"L"})[String(unit)],parts,outcomes};
}

export function validateLedger(rows){
  const ids=new Set(),primary=new Set();
  for(const r of rows){
    need(r.prediction_id&&!ids.has(r.prediction_id),"Duplicate or missing prediction_id");
    ids.add(r.prediction_id);
    need(["PRIMARY","DIAGNOSTIC","LEGACY","QUARANTINED"].includes(r.role),"Invalid role");
    need([r.sport,r.league,r.fixture_id,r.period,r.stat,r.kind].every(x=>typeof x==="string"&&x),"Missing canonical market key");
    if(r.role==="PRIMARY"){
      const k=JSON.stringify([r.sport,r.league,r.fixture_id,r.period,r.stat,r.kind]);
      need(!primary.has(k),"Duplicate primary for same fixture market");
      primary.add(k);
      need(freezeGate(r).ok,"Primary without verified freeze");
    }
  }
  return {records:rows.length,primary:primary.size,unique_fixtures:new Set(rows.map(r=>JSON.stringify([r.sport,r.league,r.fixture_id]))).size};
}

export function historicalWindows(rows,cutoff,n=20,days=60){
  const c=instant(cutoff), ids=new Set();
  const eligible=rows.filter(r=>r.status==="FINAL"&&asOfEvidence(r,cutoff).ok&&instant(r.game_at)<c&&instant(r.game_at)>=c-days*86400000).sort((a,b)=>instant(b.game_at)-instant(a.game_at));
  for(const r of eligible){need(r.fixture_id&&!ids.has(r.fixture_id),"Duplicate team-game");ids.add(r.fixture_id);need([r.pf,r.pa].every(x=>Number.isFinite(x)&&x>=0),"Missing actual period score");}
  if(eligible.length<n)return {ready:false,coverage:eligible.length};
  return {ready:true,rows:eligible.slice(0,n)};
}

export function baselineA1(homeRows,awayRows,cutoff){
  const h=historicalWindows(homeRows,cutoff),a=historicalWindows(awayRows,cutoff);
  if(!h.ready||!a.ready)return {ready:false,coverage:{home:h.coverage??h.rows.length,away:a.coverage??a.rows.length},probability:null};
  const avg=(r,k,n)=>r.slice(0,n).reduce((s,x)=>s+x[k],0)/n;
  const window=n=>({home:(avg(h.rows,"pf",n)+avg(a.rows,"pa",n))/2,away:(avg(a.rows,"pf",n)+avg(h.rows,"pa",n))/2});
  const w7=window(7),w20=window(20),home=(w7.home+w20.home)/2,away=(w7.away+w20.away)/2;
  return {ready:true,w7,w20,home,away,total:home+away,margin:home-away,probability:null,grade:"U",model:"A1-reconstructed"};
}

export function metrics(rows){
  need(rows.length>0,"Empty evaluation set");
  const ids=new Set();
  for(const r of rows){need(r.fixture_id&&!ids.has(r.fixture_id),"Repeated fixture in metric stratum");ids.add(r.fixture_id);need([r.actual,r.predicted,r.market_line].every(Number.isFinite),"Missing paired prediction or market line");}
  const calc=k=>{const e=rows.map(r=>r.actual-r[k]);return {MAE:e.reduce((s,x)=>s+Math.abs(x),0)/e.length,RMSE:Math.sqrt(e.reduce((s,x)=>s+x*x,0)/e.length),bias:e.reduce((s,x)=>s+x,0)/e.length};};
  return {n:rows.length,model:calc("predicted"),market:calc("market_line")};
}

export function chronologicalSplit(rows,{trainEnd,calibrationEnd,testEnd}){
  const a=instant(trainEnd),b=instant(calibrationEnd),c=instant(testEnd);
  need(a<b&&b<c,"Invalid chronological intervals");
  const ids=new Set(),out={train:[],calibration:[],test:[],excluded:[]};
  for(const r of rows){need(r.fixture_id&&!ids.has(r.fixture_id),"Duplicate fixture across splits");ids.add(r.fixture_id);const t=instant(r.event_at);out[t<a?"train":t<b?"calibration":t<c?"test":"excluded"].push(r);}
  return out;
}

export function probabilityMetrics(rows){
  need(rows.length>0,"Empty probability evaluation");
  const seen=new Set();
  let b=0,l=0,mb=0,ml=0;
  for(const r of rows){need(r.fixture_id&&!seen.has(r.fixture_id),"Repeated fixture");seen.add(r.fixture_id);need([0,1].includes(r.outcome),"Binary outcomes only; push/quarter separate");need([r.p,r.market_p].every(x=>Number.isFinite(x)&&x>0&&x<1),"Valid explicit probabilities required");const y=r.outcome;b+=(r.p-y)**2;mb+=(r.market_p-y)**2;l-=y*Math.log(r.p)+(1-y)*Math.log(1-r.p);ml-=y*Math.log(r.market_p)+(1-y)*Math.log(1-r.market_p);}
  return {n:rows.length,brier:b/rows.length,market_brier:mb/rows.length,log_loss:l/rows.length,market_log_loss:ml/rows.length,brier_skill:mb>0?1-b/mb:null};
}

export function collectorHealth(report){
  const issues=[];
  need(report.path&&report.collected_at&&report.results,"Invalid collector report");
  instant(report.collected_at);
  for(const [day,leagues] of Object.entries(report.results))for(const [league,r] of Object.entries(leagues)){
    if(r.status==="FAILED"||r.status==="EMPTY_UNVERIFIED"||!["OK","EMPTY_CONFIRMED"].includes(r.status))issues.push({day,league,status:r.status});
    if(r.status==="OK"&&(!Number.isInteger(r.rows)||r.rows<=0||!/^[0-9a-f]{64}$/.test(r.sha256??"")))issues.push({day,league,status:"INVALID_NONEMPTY_RECORD"});
    if(r.status==="EMPTY_CONFIRMED"&&(!r.empty_confirmation_source||r.rows!==0))issues.push({day,league,status:"UNVERIFIED_EMPTY_CONFIRMATION"});
  }
  return {transport_ok:!issues.some(x=>x.status==="FAILED"),coverage_complete:false,unresolved:issues,ready_for_review:issues.length===0,note:"Nonempty payload is not verified schedule completeness or final results."};
}
