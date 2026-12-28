"use strict";
const lab=require("./R17/motores/laboratory");
const {ReceiverNeural}=require("./receiver-neural.cjs");
const features=["old-discovery-size","old-confirm-size","new-discovery-size","new-confirm-size","new-by","old-abstention-share","old-replication-share","old-by"];
let s="";process.stdin.setEncoding("utf8");process.stdin.on("data",x=>{s+=x;if(s.length>4000000)process.exit(2)});
process.stdin.on("end",()=>{try{
 const a=JSON.parse(s),ledger=new Map();if(!Array.isArray(a.observations)||a.observations.length>1000)throw Error("observations");
 for(const e of a.observations){if(ledger.has(e.receipt))throw Error("duplicate objective proof");ledger.set(e.receipt,e)}
 const receiver="mrcf",project="civil-protocol-evaluability";
 const verify=e=>{const r=ledger.get(e.receipt);return !!r&&e.receiver===receiver&&e.project===project&&e.cycle===r.cycle&&e.y===r.y&&JSON.stringify(e.x)===JSON.stringify(r.x)};
 const model=new ReceiverNeural(lab,{receiver,project,features,verify,saved:a.saved||null});
 for(const e of a.observations){if(model.receipts.includes(e.receipt))continue;model.observe({...e,receiver,project,schema:model.schema})}
 const result=model.train();console.log(JSON.stringify({status:result.status,report:result,count:model.receipts.length,snapshot:model.export(),score_use:"disabled_pending_independent_domain_acceptance"}))
 }catch(e){console.log(JSON.stringify({error:String(e.message).slice(0,120)}));process.exitCode=1}});

