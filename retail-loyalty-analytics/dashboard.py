"""Render a self-contained, filterable monthly program dashboard."""
import json
from pathlib import Path

def render(kpis, scenarios, checks, duplicates, path):
    payload = {"kpis": kpis.to_dict("records"), "scenarios": scenarios.to_dict("records"),
               "quality": checks.status.value_counts().to_dict(), "duplicates": int(duplicates)}
    template = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Retail Rewards | Monthly Program Dashboard</title>
<style>
:root{font-family:Arial,sans-serif;color:#182a37;background:#f1f5f5}*{box-sizing:border-box}
body{margin:0}header{background:#153d45;color:#fff;padding:30px max(24px,calc((100% - 1100px)/2))}
h1{font-size:29px;margin:8px 0}h2{font-size:18px;margin:0 0 16px}p{line-height:1.5}header p{color:#cbdede;margin:0}
main{max-width:1148px;margin:auto;padding:24px}label{font-weight:bold}select{padding:10px;border:1px solid #bacccc;background:white;border-radius:5px;color:#183b41;font-size:15px;margin-left:12px}
.toolbar{display:flex;align-items:center;justify-content:space-between;gap:12px;margin-bottom:20px}.pill{color:#53686b;font-size:13px}
.metrics{display:grid;grid-template-columns:repeat(4,1fr);gap:14px}.card,.panel{background:#fff;border:1px solid #dce6e6;border-radius:10px;padding:17px}
.card span{font-size:13px;color:#607476}.card strong{display:block;font-size:26px;margin-top:9px}.grid{display:grid;grid-template-columns:1.1fr 1fr;gap:16px;margin-top:16px}.panel{min-width:0}.wide{grid-column:1/-1}
.barline{display:grid;grid-template-columns:82px 1fr 105px;align-items:center;gap:10px;margin:14px 0;font-size:13px}.track{background:#ecf1f1;height:18px;border-radius:4px;overflow:hidden}.bar{height:100%;background:#148178;border-radius:4px}.bar.alt{background:#c98b43}.bar.negative{background:#ad5454}
table{border-collapse:collapse;width:100%;font-size:13px}th,td{text-align:right;padding:11px 7px;border-bottom:1px solid #e0e9e8}th:first-child,td:first-child{text-align:left}th{font-size:12px;color:#607476}.scroll{overflow:auto}
.note{font-size:13px;color:#53686b}.quality{display:flex;flex-wrap:wrap;gap:22px}.quality div{flex:1;min-width:95px}.quality b{display:block;font-size:23px;margin:5px 0}.small{font-size:12px;color:#53686b}
@media(max-width:730px){.metrics{grid-template-columns:repeat(2,1fr)}.grid{grid-template-columns:1fr}.toolbar{align-items:flex-start;flex-direction:column}.wide{grid-column:1}.card strong{font-size:22px}}
</style></head><body>
<header><div style="font-size:12px;letter-spacing:1.4px">RETAIL ANALYTICS PORTFOLIO</div><h1>Rewards program dashboard</h1><p>Checkout performance, points economics and settlement quality</p></header>
<main><div class="toolbar"><label>Reporting month<select id="month"></select></label><span class="pill">Synthetic data · USD · event-date reporting</span></div>
<div class="metrics" id="metrics"></div>
<div class="grid"><section class="panel"><h2>Net sales by channel</h2><div id="bars"></div><p class="note">Purchase amount minus returns recorded during the selected month. Red bars indicate negative net sales; length shows magnitude.</p></section>
<section class="panel"><h2>Points issued vs. redeemed</h2><div id="points"></div><p class="note">Redeemed points reflect available customer balances; reversals are tracked separately.</p></section>
<section class="panel wide"><h2>Checkout channel comparison</h2><div class="scroll"><table><thead><tr><th>Channel</th><th>Purchases</th><th>Returns</th><th>Net sales</th><th>Issued</th><th>Reversed</th><th>Redeemed</th><th>Customers</th></tr></thead><tbody id="channels"></tbody></table></div></section>
<section class="panel"><h2>Earning-rule scenario</h2><div class="scroll"><table><thead><tr><th>Points / $</th><th>Issued</th><th>Reversed</th><th>Redeemed</th></tr></thead><tbody id="scenarios"></tbody></table></div><p class="note" id="scenarioNote"></p><p class="small">Fixed purchases, returns & redemption requests; not a behavioral forecast.</p></section>
<section class="panel"><h2>Settlement quality · all months</h2><div class="quality" id="quality"></div><p class="note">Seeded field mismatches, missing settlement and unexpected settlement are intentionally introduced in the fictional dataset.</p></section>
<section class="panel wide"><h2>Interpretation & limitations</h2><p id="insight"></p><p class="note">Channel customer counts overlap. A return can occur in a different month or channel from the purchase. The last month may be incomplete. The data does not establish causality, revenue uplift, real settlement performance or fraud.</p></section></div></main>
<script>
const data=__PAYLOAD__; const selector=document.getElementById('month');
const fmt=v=>Number(v).toLocaleString('en-US');
const money=v=>(v/100).toLocaleString('en-US',{style:'currency',currency:'USD',maximumFractionDigits:2});
const sum=(rows,k)=>rows.reduce((s,r)=>s+r[k],0);
const names={register:'Register',online:'Online',app:'App'};
const months=[...new Set(data.kpis.map(r=>r.month))];months.forEach(m=>{const o=document.createElement('option');o.value=m;o.textContent=m;selector.appendChild(o)});
selector.value=months.includes('2026-10')?'2026-10':months[0];
function bars(rows,key,formatter,alt=false){const max=Math.max(1,...rows.map(r=>Math.abs(r[key])));return rows.map(r=>'<div class="barline"><span>'+r.label+'</span><div class="track"><div class="bar '+(alt?'alt':'')+(r[key]<0?' negative':'')+'" style="width:'+Math.abs(r[key])/max*100+'%"></div></div><span style="text-align:right">'+formatter(r[key])+'</span></div>').join('')}
function update(){const month=selector.value;const rows=data.kpis.filter(r=>r.month===month).map(r=>({...r,label:names[r.channel]}));const scenarios=data.scenarios.filter(r=>r.month===month);
const metrics=[['Net sales',money(sum(rows,'net_sales_cents'))],['Purchase events',fmt(sum(rows,'purchases'))],['Points issued',fmt(sum(rows,'issued'))],['Points redeemed',fmt(sum(rows,'redeemed'))]];
document.getElementById('metrics').innerHTML=metrics.map(([k,v])=>'<div class="card"><span>'+k+'</span><strong>'+v+'</strong></div>').join('');
document.getElementById('bars').innerHTML=bars(rows,'net_sales_cents',money);
document.getElementById('points').innerHTML=bars([{label:'Issued',v:sum(rows,'issued')},{label:'Redeemed',v:sum(rows,'redeemed')}],'v',fmt,true);
document.getElementById('channels').innerHTML=rows.map(r=>'<tr><td>'+r.label+'</td>'+['purchases','returns','net_sales_cents','issued','reversed','redeemed','customers'].map(k=>'<td>'+(k==='net_sales_cents'?money(r[k]):fmt(r[k]))+'</td>').join('')+'</tr>').join('');
document.getElementById('scenarios').innerHTML=scenarios.map(r=>'<tr><td>'+r.rate+'</td><td>'+fmt(r.issued)+'</td><td>'+fmt(r.reversed)+'</td><td>'+fmt(r.redeemed)+'</td></tr>').join('');
const base=scenarios[0],proposed=scenarios[1];document.getElementById('scenarioNote').textContent='At '+proposed.rate+' points/$, issuance changes by '+fmt(proposed.issued-base.issued)+' points and redemption by '+fmt(proposed.redeemed-base.redeemed)+' points versus '+base.rate+' points/$.';
const q=data.quality;const matched=q.matched||0, exceptions=Object.entries(q).filter(([k])=>k!=='matched').reduce((n,[k,v])=>n+v,0);
document.getElementById('quality').innerHTML=[['Matched',matched],['Exceptions',exceptions],['Exact duplicates removed',data.duplicates]].map(([k,v])=>'<div><span class="small">'+k+'</span><b>'+fmt(v)+'</b></div>').join('');
const top=[...rows].sort((a,b)=>b.net_sales_cents-a.net_sales_cents)[0];document.getElementById('insight').textContent=top.label+' led net sales in '+month+' at '+money(top.net_sales_cents)+'. The portfolio compares event-level activity across three channels and measures the effect of the proposed earning rule under the stated assumptions.'}
selector.addEventListener('change',update);update();
</script></body></html>"""
    Path(path).write_text(template.replace("__PAYLOAD__", json.dumps(payload).replace("</", "<\\/")), encoding="utf-8")
