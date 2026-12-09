"use strict";
const $=id=>document.getElementById(id);
const el=(tag,value)=>{const e=document.createElement(tag);if(value!==undefined)e.textContent=value;return e};
const n=x=>Number(x).toLocaleString("en-GB"),f=(x,k=4)=>Number(x).toFixed(k);
function kv(id,pairs){for(const [label,value] of pairs){const d=el("div");d.append(el("dt",label),el("dd",value));$(id).append(d)}}
async function start(){try{
 const response=await fetch("/static/research-results.json");if(!response.ok)throw Error();const d=await response.json(),a=d.aggregate;
 for(const [label,value] of [["Snapshots",n(a.inventory.test2_snapshots)],["Channels",n(a.channels)],["Samples / channel",n(a.samples_per_snapshot)],["Archive size",f(a.source.bytes/1e9,2)+" GB"]]){const div=el("div");div.append(el("small",label),el("strong",value));$("source-metrics").append(div)}
 const max=Math.max(...a.assets.map(x=>Math.max(x.initial_median_rms,x.final_median_rms)));
 for(const ch of a.assets){const r=el("div");r.className="rms-row";const bars=el("div");bars.className="rms-bars";for(const [label,value] of [["Initial",ch.initial_median_rms],["Final",ch.final_median_rms]]){const p=el("progress");p.max=max;p.value=value;p.setAttribute("aria-label","Channel "+ch.channel+" "+label+" median RMS "+f(value));p.title=label+" "+f(value);bars.append(p)}r.append(el("span","CH-"+ch.channel),bars,el("strong",f(ch.final_median_rms/ch.initial_median_rms,2)+"×"));$("rms-comparison").append(r);
 const tr=el("tr");for(const v of ["CH-"+ch.channel,ch.first_alert?.replace("T"," ")||"None",n(ch.alert_snapshots)])tr.append(el("td",v));$("alerts").append(tr);
 const row=el("tr"),p=el("td",f(ch.forecast.persistence.mae)),t=el("td",f(ch.forecast.local_trend.mae));(ch.forecast.persistence.mae<=ch.forecast.local_trend.mae?p:t).className="winner";row.append(el("td","CH-"+ch.channel),p,t);$("forecast-results").append(row)}
 kv("provenance",[["Archive SHA-256",a.source.sha256],["Source revision",d.source_commit],["First snapshot",a.first_timestamp],["Last snapshot",a.last_timestamp],["Source",a.source.url]]);
 $("run-link").href="https://github.com/LeonardLeo/Industrial-Asset-Intelligence/actions/runs/"+d.workflow_run;
 $("research-body").hidden=false
}catch(e){$("research-error").textContent="Verified research snapshot unavailable; no substitute results have been provided."}}
start();
