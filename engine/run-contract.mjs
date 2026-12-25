export function auditRun(report,state){
  const fail=m=>{throw Error(m)};
  if(report.sport!==state.sport||report.engine!==state.champion)fail("Wrong engine");
  if(!["manual","automatic","defer"].includes(report.mode))fail("Unknown trigger");
  if(![report.requested,report.fixtures,report.markers,report.groups].every(Array.isArray))fail("Missing explicit output sections");
  const req=new Map(report.requested.map(x=>[x.id,x])),seen=new Set(),codes=new Map();
  if(req.size!==report.requested.length||req.has(undefined))fail("Duplicate or missing requested fixture");
  for(const f of report.fixtures){
    if(!req.has(f.id)||seen.has(f.id))fail("Unexpected or duplicated fixture");
    seen.add(f.id);
    if(!["IN_SCOPE","NOT_VERIFIED_PRE","STARTED_OR_DUE","DEFERRED","OUTSIDE_AUTO_WINDOW"].includes(f.scope_status))fail("Invalid scope");
    if(report.mode==="manual"&&f.scope_status==="OUTSIDE_AUTO_WINDOW")fail("Automatic window applied to manual upload");
    if(f.scope_status!=="IN_SCOPE"){if(!f.reason||(f.markets??[]).length)fail("Invalid exclusion");continue;}
    const expected=req.get(f.id).requested_markets;
    if(!Array.isArray(expected)||!expected.length||new Set(expected).size!==expected.length||!Array.isArray(f.markets))fail("Missing market schema");
    const markets=new Set();
    for(const m of f.markets){
      if(!expected.includes(m.key)||markets.has(m.key)||!m.code||codes.has(m.code))fail("Duplicate/extra market");
      if(!["DIAGNOSTIC","PRIMARY","NOT_READY"].includes(m.status)||m.status==="NOT_READY"&&!m.reason||m.status==="PRIMARY"&&m.verified_gate!==true)fail("Invalid market state");
      markets.add(m.key);codes.set(m.code,{...m,fixture_id:f.id});
    }
    if(markets.size!==expected.length)fail("Market coverage incomplete");
    if(state.sport==="basketball"&&expected.slice().sort().join(",")!==["FT-handicap","FT-total","HT-handicap","HT-total"].join(","))fail("Basketball must account for all four markets");
  }
  if(seen.size!==req.size)fail("Fixture coverage incomplete");
  const markers=new Map(),selected=new Set();
  for(const m of report.markers){
    const q=codes.get(m.market_code);
    if(!m.id||markers.has(m.id)||!q||q.status==="NOT_READY"||m.fixture_id!==q.fixture_id||selected.has(m.fixture_id))fail("Invalid/duplicate marker");
    markers.set(m.id,m);selected.add(m.fixture_id);
  }
  const cap=Math.min(Math.ceil(req.size/5),Math.floor(selected.size/3));
  if(report.groups.length>cap)fail("Group cap exceeded");
  if(!report.groups.length&&!report.no_group_reason)fail("No-group reason missing");
  const groupIds=new Set();
  for(const g of report.groups){
    if(!g.id||groupIds.has(g.id)||!Array.isArray(g.legs)||g.legs.length!==3)fail("Invalid group");
    groupIds.add(g.id);
    const ids=g.legs.map(id=>markers.get(id)?.fixture_id);
    if(ids.some(x=>!x)||new Set(ids).size!==3)fail("Group repeats or missing fixture");
  }
  return {ok:true,fixtures:seen.size,markets:codes.size,markers:markers.size,groups:report.groups.length,cap};
}
