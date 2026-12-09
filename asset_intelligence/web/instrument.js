"use strict";
const $=id=>document.getElementById(id), NS="http://www.w3.org/2000/svg";
let data,selected=0,index=0,requestId=0,timer=null;
const el=(tag,text)=>{const e=document.createElement(tag);if(text!==undefined)e.textContent=text;return e};
const svg=(tag,attrs={},text)=>{const e=document.createElementNS(NS,tag);for(const [k,v] of Object.entries(attrs))e.setAttribute(k,v);if(text!==undefined)e.textContent=text;return e};
const fmt=(x,n=3)=>Number(x).toFixed(n);
function plot(id,series,{width=640,height=180,min=0,max=1,xMax=1,xLabel="",unit="",reference=0,cursor=null,alerts=[]}={}){
 const root=$(id);width=Math.min(width,Math.max(260,Math.round(root.clientWidth)));if(width<500)height=190;root.replaceChildren();const s=svg("svg",{viewBox:"0 0 "+width+" "+height,role:"img","aria-label":id+" plot, "+unit+" against "+xLabel});
 const left=58,right=width-14,top=12,bottom=height-30,x=v=>left+v/Math.max(xMax,1e-9)*(right-left),y=v=>bottom-(v-min)/Math.max(max-min,1e-9)*(bottom-top);
 if(reference)s.append(svg("rect",{x:left,y:top,width:x(reference)-left,height:bottom-top,fill:"#dce9f5"}));
 for(let i=0;i<=4;i++){const v=min+(max-min)*i/4,xx=xMax*i/4;s.append(svg("line",{x1:left,x2:right,y1:y(v),y2:y(v),stroke:"#d9e2ea"}),svg("text",{x:left-6,y:y(v)+4,fill:"#53697d","font-size":10,"text-anchor":"end"},Number(v.toPrecision(3)).toString()),svg("text",{x:x(xx),y:bottom+15,fill:"#53697d","font-size":10,"text-anchor":"middle"},xLabel.includes("Snapshot")?String(Math.round(xx)):Number(xx.toPrecision(3)).toString()))}
 for(const a of series){if(a.envelope){for(const [xx,lo,hi] of a.values)s.append(svg("line",{x1:x(xx),x2:x(xx),y1:y(lo),y2:y(hi),stroke:a.color,"stroke-width":1.3}));}else s.append(svg("polyline",{points:a.values.map(([xx,v])=>x(xx)+","+y(v)).join(" "),fill:"none",stroke:a.color,"stroke-width":1.8,"stroke-linejoin":"round"}))}
 for(const [xx,v] of alerts)s.append(svg("circle",{cx:x(xx),cy:y(v),r:2.4,fill:"#c56a29"}));
 if(cursor!==null)s.append(svg("line",{x1:x(cursor),x2:x(cursor),y1:top,y2:bottom,stroke:"#142c43","stroke-dasharray":"4 3"}));
 s.append(svg("text",{x:(left+right)/2,y:height-3,"text-anchor":"middle",fill:"#53697d","font-size":10},xLabel));root.append(s)
}
function kv(id,values){$(id).replaceChildren();for(const [k,v] of values){const d=el("div");d.append(el("dt",k),el("dd",v));$(id).append(d)}}
async function show(){
 const a=data.assets[selected],rows=a.monitor.rows,r=rows[index],token=++requestId;
 $("error").textContent="";$("wave").replaceChildren(el("p","Loading selected signal…"));$("spectrum").replaceChildren(el("p","Loading selected spectrum…"));
 $("cursor").value=index;$("cursor").max=rows.length-1;$("index").textContent=(index+1)+" / "+rows.length;$("stamp").textContent=r.timestamp;
 $("prev").disabled=index===0;$("next").disabled=index===rows.length-1;
 $("channels").replaceChildren();data.assets.forEach((asset,i)=>{const row=asset.monitor.rows[index],b=el("button");b.className="channel";b.setAttribute("aria-pressed",String(i===selected));const st=el("span",row.state);st.className="state "+row.state;b.append(st,el("span",asset.label),el("b",fmt(row.rms)),el("small","RMS amplitude"));b.onclick=()=>{selected=i;show();$("channels").children[i].focus()};$("channels").append(b)});
 const history=rows.slice(0,index+1),max=Math.max(.01,...history.map(v=>v.rms))*1.1;
 plot("trend",[{color:"#2268a3",values:history.map((v,i)=>[i,v.rms])}],{width:1100,height:220,max,xMax:rows.length-1,xLabel:"Snapshot index (zero based)",unit:"RMS amplitude",reference:a.monitor.reference_count-1,cursor:index,alerts:history.flatMap((v,i)=>v.state==="alert"?[[i,v.rms]]:[])});
 $("signal-state").textContent=r.state;$("signal-state").className="state "+r.state;$("peak-frequency").textContent=fmt(r.dominant_hz,1)+" Hz peak";
 kv("features",[["RMS",fmt(r.rms)],["Crest factor",fmt(r.crest)],["Pearson kurtosis",fmt(r.kurtosis)],["2–5 kHz power fraction",fmt(r.band_2000_5000*100,1)+"%"],["5–10 kHz power fraction",fmt(r.band_5000_10000*100,1)+"%"]]);
 const box=el("div");box.className="alert-box "+r.state;box.append(el("span",r.state.toUpperCase()),el("strong",fmt(r.score,2)+" robust score"),el("p",r.state==="alert"?"Persistent threshold crossing: inspect evidence.":r.state==="watch"?"Threshold crossed; persistence not yet met.":r.state==="reference"?"Reference fitting interval; no alert issued.":"No persistent threshold crossing."));$("alert-detail").replaceChildren(box);
 kv("forecast",[["Held-out targets",a.forecast.test_targets],["Persistence MAE",fmt(a.forecast.persistence.mae,4)],["Local trend MAE",fmt(a.forecast.local_trend.mae,4)]]);
 try{const resp=await fetch("/api/trace/"+a.id+"/"+index);if(!resp.ok)throw Error();const t=await resp.json();if(token!==requestId)return;
 const limit=Math.max(.001,...t.trace.flat().map(Math.abs))*1.05;plot("wave",[{envelope:true,color:"#2268a3",values:t.trace.map(([lo,hi],i)=>[i*data.sample_count/data.sample_rate_hz/(t.trace.length-1),lo,hi])}],{min:-limit,max:limit,xMax:data.sample_count/data.sample_rate_hz,xLabel:"Elapsed seconds",unit:"Amplitude"});
 plot("spectrum",[{color:"#2268a3",values:t.spectrum}],{max:Math.max(1e-12,...t.spectrum.map(v=>v[1]))*1.1,xMax:data.sample_rate_hz/2,xLabel:"Frequency (Hz)",unit:"Power density"});
 }catch(e){if(token===requestId){$("wave").replaceChildren();$("spectrum").replaceChildren();$("error").textContent="Signal trace unavailable."}}
}
let resizeTimer=null;window.addEventListener("resize",()=>{clearTimeout(resizeTimer);resizeTimer=setTimeout(()=>{if(data)show()},100)});
function stop(){if(timer!==null)clearInterval(timer);timer=null;$("play").textContent="Play";$("play").setAttribute("aria-label","Play replay")}
async function start(){try{const r=await fetch("/api/replay");if(!r.ok)throw Error();data=await r.json();$("cursor").oninput=e=>{stop();index=Number(e.target.value);show()};$("prev").onclick=()=>{stop();index=Math.max(0,index-1);show()};$("next").onclick=()=>{stop();index=Math.min(data.assets[0].monitor.rows.length-1,index+1);show()};$("latest").onclick=()=>{stop();index=data.assets[0].monitor.rows.length-1;show()};$("play").onclick=()=>{if(timer!==null){stop();return}if(index===data.assets[0].monitor.rows.length-1)index=0;$("play").textContent="Pause";$("play").setAttribute("aria-label","Pause replay");show();timer=setInterval(()=>{if(index===data.assets[0].monitor.rows.length-1){stop();return}index++;show()},250)};show()}catch(e){$("error").textContent="Replay data unavailable. Generate the demonstration first."}}
start();
