const $ = id => document.getElementById(id);
const money = cents => new Intl.NumberFormat('en-CA', {style:'currency',currency:'CAD'}).format(cents/100);
const time = tick => new Date(tick*1000).toISOString().slice(11,19);
let data, busy=false, socket;
function page() {
  const key=location.hash.slice(1);
  return Object.hasOwn(sections,key)?key:'overview';
}
function plot(){
  if(!data || page()!=='overview')return;
  const canvas=$('plot'), w=canvas.clientWidth, h=canvas.clientHeight;
  const scale=window.devicePixelRatio||1;
  canvas.width=w*scale;canvas.height=h*scale;
  const c=canvas.getContext('2d');c.scale(scale,scale);
  const left=25,right=w-13,top=12,bottom=h-28;
  const end=Math.floor(data.tick/900)*900,start=end-16*900;
  const values=Array.from({length:17},(_,i)=>data.buckets.find(b=>b.time===start+i*900)||{attempts:0,failed:0});
  const max=Math.max(4,...values.map(v=>v.attempts));
  const x=i=>left+(right-left)*i/16, y=v=>bottom-(bottom-top)*v/max;
  c.font='11px monospace';c.fillStyle='#99aaa8';
  for(let i=0;i<=4;i++){
    const n=Math.round(i*max/4);
    c.strokeStyle='#ffffff18';c.beginPath();c.moveTo(left,y(n));c.lineTo(right,y(n));c.stroke();
    c.fillText(n,3,y(n)+4);
  }
  for(let i=0;i<=16;i+=4){c.textAlign=i===16?'right':i===0?'left':'center';c.fillText(time(start+i*900).slice(0,5),x(i),h-5);}
  for(const [field,color] of [['attempts','#9ee6c4'],['failed','#f0a382']]){
    const path=new Path2D();values.forEach((v,i)=>i?path.lineTo(x(i),y(v[field])):path.moveTo(x(i),y(v[field])));
    if(field==='attempts'){
      const area=new Path2D(path);area.lineTo(right,bottom);area.lineTo(left,bottom);area.closePath();
      const fill=c.createLinearGradient(0,top,0,bottom);fill.addColorStop(0,'#75d9af59');fill.addColorStop(1,'#75d9af04');c.fillStyle=fill;c.fill(area);
    }
    c.strokeStyle=color;c.lineWidth=2.2;c.lineJoin='round';c.stroke(path);
  }
}
function options(id,items){if(!$(id).options.length){for(const v of items)$(id).add(new Option(v,v));}}
function render(){
  const view=page(), overview=view==='overview';
  $('title').textContent=sections[view];
  $('overview').hidden=!overview;$('eventpanel').hidden=!overview && view!=='events';$('alertpanel').hidden=view!=='alerts';
  $('all').hidden=!overview;$('filter').hidden=overview;
  document.querySelectorAll('nav a').forEach(a=>a.classList.toggle('active',a.hash==='#'+view));
  renderWorkspace();
  if(!data)return;
  options('vendor',data.vendors);const allowed=ops.permits.filter(p=>p.vendor===$('vendor').value).map(p=>p.market);
  const previous=$('market').value;
  $('market').replaceChildren(...allowed.map(x=>new Option(x,x)));
  if(allowed.includes(previous))$('market').value=previous;
  $('clock').textContent='Simulation clock · '+time(data.tick);
  $('revenue').textContent=money(data.stats.revenue);$('attempts').textContent=data.stats.attempts;
  $('success').textContent=((1-data.stats.failed/data.stats.attempts)*100).toLocaleString('en-CA',{maximumFractionDigits:1})+'%';
  $('failed').textContent=data.stats.failed+' failed attempts';
  const count=data.counts[$('vendor').value]||0;
  $('count').textContent=count+' / 6';$('meter').innerHTML=Array.from({length:6},(_,i)=>'<i class="'+(i<count?'on':'')+'"></i>').join('');
  $('eventsTitle').textContent=overview?'Latest payments':'Recent payment history';
  const visible=data.events.filter(e=>overview||!$('filter').value||e.status===$('filter').value).slice(0,overview?5:100);
  $('rows').innerHTML=visible.map(e=>`<tr><td>${time(e.tick)}</td><td>${e.vendor}</td><td>${e.market}</td><td>${money(e.cents)}</td><td><span class="pill ${e.status==='FAILED'?'bad':''}">${e.status==='FAILED'?'Failed':'Approved'}</span></td></tr>`).join('');
  $('badge').textContent=data.alerts.filter(a=>a.active&&!a.acknowledged).length+ops.weather.filter(x=>x.conditions!=='Normal'&&!x.acknowledged).length;
  $('alertsList').innerHTML=data.alerts.length?data.alerts.map(a=>`<div class="incident"><div><b>${a.vendor}</b><small>${time(a.tick)} · High priority · ${a.active?'Active window':'Window closed'}</small></div>${a.acknowledged?'Acknowledged':'<button data-alert="'+a.id+'">Acknowledge</button>'}</div>`).join(''):'<p>No incidents. Generate six failures for one vendor on the Overview screen.</p>';
  plot();
}
async function sync(){
  const response=await fetch('/api/state',{cache:'no-store'});if(!response.ok)throw Error('Could not load payment data.');
  const next=await response.json();
  if(data && next.revision<data.revision)return;
  if(data && next.alerts.length>data.alerts.length)$('warning').textContent='High-priority alert · '+next.alerts[0].vendor+' reached six failures in ten minutes.';
  const responseOps=await fetch('/api/operations',{cache:'no-store'});if(!responseOps.ok)throw Error('Could not load operational data.');
  const details=await responseOps.json();if(data && next.revision<data.revision)return;
  ops=details;data=next;render();
}
async function action(path,payload){
  if(busy)return;busy=true;
  try{
    const r=await fetch('/api/'+path,{method:'POST',headers:{'Content-Type':'application/json'},body:payload?JSON.stringify(payload):undefined});
    if(!r.ok)throw Error('Could not complete the operation.');
    $('warning').textContent='';await sync();
  }catch(e){$('warning').textContent=e.message;}finally{busy=false;}
}
function emit(status){return action('events',{id:crypto.randomUUID(),vendor:$('vendor').value,market:$('market').value,status});}
$('pay').onclick=()=>emit('PAID');$('fail').onclick=()=>emit('FAILED');$('advance').onclick=()=>action('advance');
$('reset').onclick=()=>$('confirm').showModal();$('cancel').onclick=()=>$('confirm').close();$('yes').onclick=()=>{$('confirm').close();action('reset');};
$('alertsList').onclick=e=>{if(e.target.dataset.alert)action('alerts/'+e.target.dataset.alert+'/ack');};
$('filter').onchange=render;$('vendor').onchange=render;window.onhashchange=()=>{$('warning').textContent='';render();};window.onresize=plot;
function connect(){
  socket=new WebSocket((location.protocol==='https:'?'wss://':'ws://')+location.host+'/ws');
  socket.onopen=()=>{$('connection').textContent='● WebSocket connected';};
  socket.onmessage=async m=>{try{if(JSON.parse(m.data).revision!==data?.revision)await sync();}catch(e){$('warning').textContent=e.message;}};
  socket.onclose=()=>{$('connection').textContent='Reconnecting…';setTimeout(connect,2000);};
}
render();sync().catch(e=>{$('warning').textContent=e.message;});connect();
