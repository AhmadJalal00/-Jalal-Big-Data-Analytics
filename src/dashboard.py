import csv,json
from pathlib import Path
p=Path('.');out=p/'dashboard';out.mkdir(exist_ok=True)
cols=['year','store_city','category_name','sales_bottles','sales_dollars','case_order','pack','actual_cost','county_fips_code']
rows=[[r[k] if k in ['store_city','category_name','county_fips_code'] else float(r[k]) if r[k] else None for k in cols] for r in csv.DictReader((p/'data/analysis.csv').open())]
monthly=list(csv.DictReader((p/'results/population_monthly.csv').open()))
geo=json.loads((p/'data/iowa_counties.geojson').read_text())
html='''<!doctype html><html><head><meta charset="utf-8"><title>Jalal | Iowa replenishment</title><script src="../figures/plotly.min.js"></script><style>
body{margin:0;background:#f2f6f5;color:#173447;font:16px Arial}header{background:#15374a;color:white;padding:28px 5%}h1{margin:0 0 8px;font-size:30px}nav{padding:18px 5%;background:white;position:sticky;top:0;z-index:10}select,button{padding:10px;margin-right:15px;font:inherit}main{margin:22px 5%}.cards,.grid{display:grid;grid-template-columns:repeat(2,1fr);gap:18px}.cards{grid-template-columns:repeat(4,1fr)}.card,.chart{background:white;border-radius:6px;padding:16px}.card strong{display:block;font-size:28px;color:#007668;margin-bottom:5px}.chart{height:350px}.wide{grid-column:span 2}.note{line-height:1.5;color:#4c6471}table{width:100%;background:white;border-collapse:collapse}td,th{text-align:left;padding:10px;border-bottom:1px solid #ddd}a{color:#087768}footer{margin:30px 5%;font-size:13px;line-height:1.6}@media(max-width:850px){.grid,.cards{grid-template-columns:1fr}.wide{grid-column:auto}}</style></head><body>
<header><h1>Iowa store replenishment</h1><div>Jalal · 2021–2025 · Actual public Iowa purchase records</div></header>
<nav><label>Year <select id="year"><option value="">All years</option></select></label><label>City <select id="city"><option value="">All cities</option></select></label><button id="clear">Clear filters</button><a href="#forecast">Forecast</a> · <a href="#detail">Detail tables</a></nav>
<main><div class="cards" id="cards"></div><p class="note">The sample keeps 500 lines per month. Sample totals describe those selected lines. The forecast uses full population totals and remains independent of sample filters. Recorded margins cover only the lines whose historical cost is known.</p>
<div class="grid"><div id="bars" class="chart"></div><div id="pie" class="chart"></div><div id="scatter" class="chart"></div><div id="heat" class="chart"></div><div id="tree" class="chart"></div><div id="funnel" class="chart"></div><div id="gauge" class="chart"></div><div id="waterfall" class="chart"></div><div id="forecast" class="chart wide"></div><div id="map" class="chart wide"></div></div>
<h2 id="detail">City detail</h2><table id="cities"></table><h2>Category detail</h2><table id="categories"></table><p class="note">Showing the ten highest groups in the selected sample. Clear filters restores all 30,000 lines.</p></main>
<footer>Sources · Iowa Department of Revenue · <a href="https://data.iowa.gov/catalog/dataset/1080">Hy-Vee purchases</a> and <a href="https://data.iowa.gov/catalog/dataset/1029">product catalog</a> · CC BY 4.0<br>Forecast method · Same-month previous-year sales. Backtest on 2025 mean absolute error $877,725.71. This baseline has no confidence interval.<br>AI-assisted analysis. See the report for test-set errors, historical-cost coverage and limitations.</footer><script>
const rows=DATA,monthly=MONTHLY,geo=GEO,teal='#007d71',blue='#38799c';
const money=v=>'$'+v.toLocaleString('en-US',{minimumFractionDigits:2,maximumFractionDigits:2}),sum=(a,k)=>a.reduce((s,r)=>s+(r[k]??0),0);
const esc=s=>String(s).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;');
for(let y of [...new Set(rows.map(r=>r[0]))].sort())year.add(new Option(y,y));for(let c of [...new Set(rows.map(r=>r[1]))].sort())city.add(new Option(c,c));
function groups(a,k){let g={};for(let r of a)(g[r[k]]??=[]).push(r);return Object.entries(g).map(([name,rs])=>({name,rs,usd:sum(rs,4),units:sum(rs,3),count:rs.length})).sort((a,b)=>b.usd-a.usd)}
function plot(id,traces,title,more={}){Plotly.react(id,traces,{title:{text:title,font:{size:16}},margin:{t:65,b:65,l:65,r:22},paper_bgcolor:'white',plot_bgcolor:'white',font:{family:'Arial',size:11,color:'#16384b'},...more},{responsive:true,displaylogo:false})}
function table(id,g){document.getElementById(id).innerHTML='<tr><th>Group</th><th>Lines</th><th>Bottles</th><th>Sales USD</th></tr>'+g.slice(0,10).map(x=>'<tr><td>'+esc(x.name)+'</td><td>'+x.count+'</td><td>'+x.units.toLocaleString()+'</td><td>'+money(x.usd)+'</td></tr>').join('')}
function draw(){
let a=rows.filter(r=>(!year.value||r[0]==year.value)&&(!city.value||r[1]==city.value)),gs=groups(a,1),cats=groups(a,2),share=a.length?sum(a,5)/a.length:0;
cards.innerHTML=[[a.length.toLocaleString(),'Sample lines'],[sum(a,3).toLocaleString(),'Bottles'],[money(sum(a,4)),'Gross sales'],[(100*share).toFixed(1)+'%','At least one case']].map(([v,k])=>'<div class="card"><strong>'+v+'</strong>'+k+'</div>').join('');
plot('bars',[{type:'bar',orientation:'h',y:gs.slice(0,5).map(g=>g.name),x:gs.slice(0,5).map(g=>g.usd),marker:{color:gs.slice(0,5).map((_,i)=>i?'#087D70':'#B34C1B')}}],'Top five cities · maximum highlighted',{yaxis:{autorange:'reversed'},xaxis:{title:'USD'},margin:{t:65,b:65,l:135,r:22}});
plot('pie',[{type:'pie',labels:['At least a case','Below a case'],values:[sum(a,5),a.length-sum(a,5)],marker:{colors:[teal,blue]}}],'Order lines by case size');
plot('scatter',[{type:'scatter',mode:'markers',x:gs.map(g=>g.units/g.count),y:gs.map(g=>g.usd/g.count),text:gs.map(g=>g.name),marker:{color:teal,size:gs.map(g=>Math.max(6,Math.sqrt(g.count)))}}],'City averages',{xaxis:{title:'Bottles per line'},yaxis:{title:'USD per line'}});
let years=[2021,2022,2023,2024,2025],top=gs.slice(0,8);
plot('heat',[{type:'heatmap',x:years,y:top.map(g=>g.name),z:top.map(g=>years.map(y=>sum(g.rs.filter(r=>r[0]===y),4))),colorscale:[[0,'#edf6f4'],[1,teal]]}],'City × year sales heat map',{margin:{t:65,b:60,l:125,r:30}});
plot('tree',[{type:'treemap',labels:cats.map(g=>g.name),parents:cats.map(_=>''),values:cats.map(g=>g.units),marker:{colors:cats.map(_=>teal)}}],'Bottles by category');
plot('funnel',[{type:'funnel',y:['All lines','At least one case','At least two cases'],x:[a.length,sum(a,5),a.filter(r=>r[3]>=2*r[6]).length],marker:{color:[blue,teal,'#143b50']}}],'Nested order-size groups',{margin:{t:65,b:60,l:125,r:25}});
plot('gauge',[{type:'indicator',mode:'gauge+number',value:share*100,number:{suffix:'%'},gauge:{axis:{range:[0,100]},bar:{color:teal},threshold:{value:75,line:{color:'#b34c1b',width:4}}}}],'Case share · illustrative 75% benchmark');
let costed=a.filter(r=>r[7]!==null),revenue=sum(costed,4),cost=sum(costed,7);
plot('waterfall',[{type:'waterfall',x:['Recorded sales','Bottle costs','Gross margin'],measure:['relative','relative','total'],y:[revenue,-cost,0],totals:{marker:{color:teal}}}],'Recorded margin · '+costed.length+' costed lines',{yaxis:{title:'USD'}});
let cg=groups(a,8).filter(g=>g.name);
let vals=Object.fromEntries(cg.map(g=>[g.name,g.units])),max=Math.max(1,...Object.values(vals));
let features=geo.features,points=features.flatMap(f=>f.geometry.type==='Polygon'?f.geometry.coordinates.flat():f.geometry.coordinates.flat(2));
let xs=points.map(p=>p[0]),ys=points.map(p=>p[1]),xmin=Math.min(...xs),xmax=Math.max(...xs),ymin=Math.min(...ys),ymax=Math.max(...ys);
let path=(ring)=>ring.map((v,i)=>(i?'L':'M')+(45+(v[0]-xmin)/(xmax-xmin)*680).toFixed(1)+','+(280-(v[1]-ymin)/(ymax-ymin)*220).toFixed(1)).join(' ')+'Z';
let svg='<svg viewBox="0 0 800 320" style="width:100%;height:100%" role="img" aria-label="Bottles by Iowa county"><text x="30" y="28" font-size="16" fill="#173447">Sample bottles by Iowa county</text>';
for(let f of features){let n=vals[f.id]||0,v=Math.sqrt(n/max),c=n?'rgb('+Math.round(230-230*v)+','+Math.round(245-120*v)+','+Math.round(241-130*v)+')':'#eeeeee',rings=f.geometry.type==='Polygon'?f.geometry.coordinates:f.geometry.coordinates.flat();
svg+='<path d="'+rings.map(path).join(' ')+'" fill="'+c+'" stroke="white" stroke-width="1"><title>'+esc(f.id)+' · '+n.toLocaleString()+' bottles</title></path>'}
svg+='<text x="40" y="310" font-size="12" fill="#486270">Darker = more bottles · Hover for county FIPS and quantity · Gray = no sampled lines</text></svg>';
document.getElementById('map').innerHTML=svg;
table('cities',gs);table('categories',cats);
}
year.onchange=draw;city.onchange=draw;clear.onclick=()=>{year.value='';city.value='';draw()};
plot('forecast',[{type:'scatter',mode:'lines',name:'Actual population sales',x:monthly.map(r=>r.month),y:monthly.map(r=>+r.sales_cents/100),line:{color:teal}},{type:'scatter',mode:'lines',name:'2026 seasonal naive forecast',x:monthly.slice(-12).map(r=>r.month.replace('2025','2026')),y:monthly.slice(-12).map(r=>+r.sales_cents/100),line:{color:'#b34c1b',dash:'dash'}}],'Full population gross sales and forecast',{yaxis:{title:'USD'},legend:{orientation:'h',y:1.15}});
draw();
</script></body></html>'''
html=html.replace('DATA',json.dumps(rows,separators=(',',':'))).replace('MONTHLY',json.dumps(monthly)).replace('GEO',json.dumps(geo))
(out/'Jalal dashboard.html').write_text(html,encoding='utf8')
print('Offline dashboard',len(rows),'actual rows')
