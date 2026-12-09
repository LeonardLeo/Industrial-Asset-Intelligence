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
 const multi=d.multi_run.aggregate,ml=d.buildml.aggregate;
 for(const run of multi.runs){const tr=el("tr");for(const v of ["Test "+run.run,n(run.observed_count),n(run.analysis_count),run.channels.length])tr.append(el("td",v));$("run-inventory").append(tr);const section=el("div");section.className="burden-run";section.append(el("strong","Test "+run.run));for(const ch of run.channels){const row=el("div");row.className="burden-row";const p=el("progress");p.max=1;p.value=ch.default.post_reference_alert_fraction;p.setAttribute("aria-label","Test "+run.run+" channel "+ch.channel+" alert fraction");row.append(el("span","CH "+ch.channel),p,el("span",f(p.value*100,1)+"%"));section.append(row)}$("run-burden").append(section)}
 for(const ch of ml.channels){const tr=el("tr"),v=[ch.baselines.test.persistence.mae,ch.baselines.test.trend.mae,ch.models.lag_only.test.mae,ch.models.lag_plus_signal.test.mae];tr.append(el("td",ch.id));for(const value of v){const cell=el("td",f(value,4));if(value===Math.min(...v))cell.className="winner";tr.append(cell)}$("ml-results").append(tr)}
 $("multi-link").href="https://github.com/LeonardLeo/Industrial-Asset-Intelligence/actions/runs/"+d.multi_run.workflow_run;
 $("ml-link").href="https://github.com/LeonardLeo/Industrial-Asset-Intelligence/actions/runs/"+d.buildml.workflow_run;
 for(const ch of d.topology.aggregate.channels){const tr=el("tr");const v=[ch.feature_sets.conventional.test.mae,ch.feature_sets.conventional_plus_topology.test.mae,Math.min(ch.baselines.test.persistence.mae,ch.baselines.test.trend.mae)];tr.append(el("td","CH-"+ch.channel));for(const x of v){const td=el("td",f(x,5));if(x===Math.min(...v))td.className="winner";tr.append(td)}$("topology-results").append(tr)}$("topo-link").href="https://github.com/LeonardLeo/Industrial-Asset-Intelligence/actions/runs/"+d.topology.workflow_run;
 for(const r of d.regime.aggregate.regime){for(const c of r.channels){const tr=el("tr");for(const v of ["T"+r.run+" / CH "+c.channel,f(c.absolute_four_feature.post_reference_alert_fraction*100,1),f(c.relative_rms.post_reference_alert_fraction*100,1),f(r.shared_rms.post_reference_alert_fraction*100,1)])tr.append(el("td",v));$("regime-results").append(tr)}}
 for(const t of d.regime.aggregate.transfer){const tr=el("tr");for(const v of ["Test "+t.test_run,t.selected,f(t.test_persistence.mae,5),f(t.test_model.mae,5)])tr.append(el("td",v));$("transfer-results").append(tr)}
 $("regime-link").href="https://github.com/LeonardLeo/Industrial-Asset-Intelligence/actions/runs/"+d.regime.workflow_run;
 $("research-body").hidden=false
}catch(e){$("research-error").textContent="Verified research snapshot unavailable; no substitute results have been provided."}}
start();
