"use strict";
const Grafo=require("./R17/motores/grafo_aprendizado");
let data="";process.stdin.setEncoding("utf8");process.stdin.on("data",x=>{data+=x;if(data.length>4000000)process.exit(2)});
process.stdin.on("end",()=>{
 try{
  const a=JSON.parse(data),key="grafo-aprendizado:cain24-mrcf";
  let raw=a.graph||null;
  const storage={getItem:k=>k===key?raw:null,setItem:(k,v)=>{if(k===key)raw=v}};
  const g=new Grafo("cain24-mrcf",{tarefa:"review-civil",armazenamento:storage,maxEventos:5000});
  if(!["review-evidence","review-abstention"].includes(a.origin))throw Error("origin");
  if(a.mode==="feedback"){
   if(!/^[a-f0-9]{64}$/.test(a.receipt)||typeof a.ok!=="boolean"||typeof a.signature!=="string"||! /^[a-z0-9_>]{1,250}$/.test(a.signature))throw Error("feedback");
   g.registrar(a.origin,a.signature,"review-note",a.ok,1,{engine:"24.0.1"},a.receipt);
  } else if(a.mode!=="rank")throw Error("mode");
  console.log(JSON.stringify({graph:raw,stats:g.estatisticas(),rank:g.sugerir(a.origin,16)}));
 }catch(e){console.log(JSON.stringify({error:String(e.message).slice(0,100)}));process.exitCode=1}
});

