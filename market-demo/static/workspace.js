const sections = {
  overview:'Overview', events:'Payments', alerts:'Alerts', directory:'Markets and vendors',
  checkout:'Checkout and inventory', weather:'Weather', pipeline:'Quarantine', reports:'Reports', queries:'SQL queries'
};
const queryNames=['Sales by vendor','Categories by revenue','Vendors with low inventory','Sales by region and date','Payment failures by vendor','Purchases by customer segment','Weather alerts and above-average payment failures','Vendors above their regional sales average'];
let ops, queryResult, queryIndex=1;
const el=(tag,text)=>{const node=document.createElement(tag);if(text!==undefined)node.textContent=text;return node;};
function card(parent,title,description){
  const node=el('section');node.className='panel';node.append(el('h2',title));
  if(description)node.append(el('p',description));parent.append(node);return node;
}
function table(parent,headers,rows){
  if(!rows.length){parent.append(el('p','No records for this period.'));return;}
  const wrap=el('div'),t=el('table'),head=t.createTHead().insertRow(),body=t.createTBody();wrap.className='scroll';
  headers.forEach(h=>head.append(el('th',h)));
  for(const values of rows){const row=body.insertRow();for(const v of values){const cell=row.insertCell();if(v instanceof Node)cell.append(v);else cell.textContent=v;}}
  wrap.append(t);parent.append(wrap);
}
function picker(parent,label,items){
  const field=el('label',label),sel=el('select');items.forEach(i=>sel.add(new Option(i,i)));field.append(sel);parent.append(field);return sel;
}
function field(parent,label,value,min,max){
  const wrap=el('label',label),input=el('input');input.type='number';Object.assign(input,{min,max,value,required:true});wrap.append(input);parent.append(wrap);return input;
}
function button(name,fn){
  const b=el('button',name);b.onclick=async()=>{b.disabled=true;try{await fn();}catch(e){$('warning').textContent=e.message;}finally{b.disabled=false;}};return b;
}
async function mutate(path,body,notice){
  const r=await fetch('/api/'+path,{method:'POST',headers:{'Content-Type':'application/json'},body:body?JSON.stringify(body):undefined});
  if(!r.ok){const err=await r.json();throw Error(typeof err.detail==='string'?err.detail:'Check the form fields.');}
  await sync();$('warning').textContent=notice;
}
function selects(parent,all=false){
  const v=picker(parent,'Vendor',ops.vendors.map(x=>x.name)),m=picker(parent,'Market',[]);
  function update(){const names=all?ops.markets.map(x=>x.name):ops.permits.filter(p=>p.vendor===v.value).map(p=>p.market);m.replaceChildren(...names.map(x=>new Option(x,x)));}
  update();v.addEventListener('change',update);return {v,m};
}
let selectedMarket = 'River Market';
let geoMap, mapView;
function marketMap(root){
  const panel=card(root,'Market map',window.L?'Ontario · Simulated market locations and alerts.':'Ontario · Offline map view.');
  panel.classList.add('market-map-panel');
  const map=el('div');map.className='market-map';map.setAttribute('role','group');map.setAttribute('aria-label','Map of markets in Niagara and Hamilton');
  const lake=el('span','Lake Ontario');lake.className='lake';map.append(lake);
  const north=el('span','↑ N');north.className='north';map.append(north);
  const details=el('div');details.className='map-details';
  panel.append(map,details);
  if(window.L){
    map.replaceChildren();map.className='geo-map';
    geoMap=L.map(map,{scrollWheelZoom:false});
    if(mapView)geoMap.setView(mapView.center,mapView.zoom);
    else geoMap.fitBounds(ops.markets.map(m=>[m.latitude,m.longitude]),{padding:[48,42],maxZoom:12});
    geoMap.on('moveend',()=>{mapView={center:geoMap.getCenter(),zoom:geoMap.getZoom()};});
    const tiles=L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png',{
      maxZoom:19,attribution:'© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
    });
    const message=el('p');message.hidden=true;panel.append(message);
    tiles.on('tileerror',()=>{message.textContent='Some map tiles are unavailable. You can still select a market.';message.hidden=false;});
    tiles.addTo(geoMap);
  }
  for(const market of ops.markets){
    const alerts=ops.weather.filter(w=>w.market===market.name && w.conditions!=='Normal' && !w.acknowledged);
    const label=alerts.some(a=>a.conditions==='High wind')?'High wind':alerts[0]?.conditions;
    const pin=el('button');pin.type='button';pin.className='map-pin'+(label?' flagged':'');
    pin.style.left=((Number(market.longitude)+80.06)/1.18*100)+'%';
    pin.style.top=((43.49-Number(market.latitude))/.55*100)+'%';
    pin.append(el('i'),el('b',market.name));
    if(label)pin.append(el('small','⚠ '+label));
    pin.setAttribute('aria-pressed',String(market.name===selectedMarket));
    pin.onclick=()=>{selectedMarket=market.name;renderWorkspace();const selected=root.querySelector('.map-pin[aria-pressed="true"]');selected?.focus({preventScroll:true});};
    if(geoMap){
      const marker=L.marker([market.latitude,market.longitude],{
        icon:L.divIcon({className:'geo-pin'+(label?' wind':''),iconSize:[18,18],iconAnchor:[9,9]}),
        title:market.name+(label?' · '+label:''),alt:market.name
      }).addTo(geoMap);
      marker.bindTooltip(el('span',label?market.name+' · ⚠ '+label:market.name),{
        permanent:Boolean(label),direction:'top',offset:[0,-8]
      });
      marker.on('click',()=>{selectedMarket=market.name;renderWorkspace();});
    }else map.append(pin);
    if(market.name===selectedMarket){
      details.append(el('strong',market.name),el('span',[market.city,market.province].join(', ')),el('span',market.latitude+'°, '+market.longitude+'°'));
      if(label){const link=el('a',label+' · View alert →');link.href='#alerts';details.append(link);}
      else details.append(el('span','No pending alerts'));
    }
  }
}
function directory(root){
  marketMap(root);
  const c=card(root,'Markets','Addresses and coordinates are sample data for this simulation.');
  table(c,['Market','Region','Address','Coordinates'],ops.markets.map(x=>[x.name,x.region,[x.address,x.city,x.province,x.postal,x.country].join(', '),x.latitude+', '+x.longitude]));
  const d=card(root,'Vendors and market authorizations');
  table(d,['Vendor','Business address','Authorized markets'],ops.vendors.map(v=>[v.name,[v.address,v.city,v.province,v.postal,v.country].join(', '),ops.permits.filter(p=>p.vendor===v.name).map(p=>p.market).join(' · ')]));
  const form=card(root,'Authorize a vendor'),{v,m}=selects(form,true);
  form.append(button('Authorize at this market',()=>mutate('permit',{vendor:v.value,market:m.value},'Market authorization saved.')));
}
function checkout(root){
  const form=card(root,'Record a sale','Checkout records the approved payment and sale and deducts stock in one transaction.');
  const {v,m}=selects(form),p=picker(form,'Product',[]),segment=picker(form,'Customer segment',['Households','Restaurants']),n=field(form,'Quantity',1,1,999);
  const products=()=>p.replaceChildren(...ops.stock.filter(x=>x.vendor===v.value).map(x=>new Option(x.product+' · '+money(x.cents),x.product)));
  v.addEventListener('change',products);products();
  form.append(button('Complete sale',()=>mutate('checkout',{id:crypto.randomUUID(),vendor:v.value,market:m.value,product:p.value,segment:segment.value,units:+n.value},'Sale completed and inventory updated.')));
  const c=card(root,'Inventory by vendor','Stock is low below five units. Each restock adds one unit.');
  table(c,['Vendor','Product','Category','On hand','Restock'],ops.stock.map(x=>[x.vendor,x.product,x.category,x.units+(x.units<5?' · low':''),button('Add one unit',()=>mutate('supply',{vendor:x.vendor,product:x.product,units:1},'Inventory restocked.'))]));
  const h=card(root,'Recent sales');table(h,['Date','Market','Product','Units','Total'],ops.sales.map(s=>[s.day,s.market,s.product,s.units,money(s.units*s.cents)]));
}
function weather(root){
  const c=card(root,'Record a weather observation','High wind and heavy rain trigger an alert for the selected market.');
  const m=picker(c,'Market',ops.markets.map(x=>x.name)),w=picker(c,'Condition',['Normal','High wind','Heavy rain']),t=field(c,'Temperature (°C)',16,-65,65);
  c.append(button('Submit observation',()=>mutate('weather',{market:m.value,conditions:w.value,temperature:+t.value},'Weather observation recorded.')));
  table(card(root,'Weather history'),['Time','Market','Condition','Temperature'],ops.weather.map(x=>[time(x.tick),x.market,x.conditions,x.temperature+' °C']));
}
function weatherAlerts(root){
  table(card(root,'Weather alerts'),['Market','Condition','Status'],ops.weather.filter(x=>x.conditions!=='Normal').map(x=>[x.market,x.conditions,x.acknowledged?'Acknowledged':button('Acknowledge',()=>mutate('weather/'+x.id+'/ack',null,'Alert acknowledged.'))]));
}
function pipeline(root){
  const c=card(root,'Quarantine and Replay Service','Simulate a terminal sending a payment attempt without a status. The event stays in quarantine until corrected.');
  const {v,m}=selects(c);c.append(button('Generate invalid event',()=>mutate('quarantine',{vendor:v.value,market:m.value},'Event sent to the dead-letter queue.')));
  table(card(root,'Dead-letter queue'),['Received','Vendor','Market','Resolution'],ops.dead.map(x=>[time(x.tick),x.vendor,x.market,x.replayed?'Replayed':button('Mark as failed and replay',()=>mutate('quarantine/'+x.id+'/replay',null,'Event replayed as a failed payment.'))]));
}
let selectedPeriod='weekly';
function reports(root){
  const c=card(root,'Batch processing','Results are saved until you run the report again for this period.');
  const period=picker(c,'Period',['Last 7 days','Last 90 days']);period.selectedIndex=selectedPeriod==='weekly'?0:1;
  period.onchange=()=>{selectedPeriod=period.selectedIndex?'seasonal':'weekly';renderWorkspace();};
  c.append(button('Run report',()=>mutate('batch/'+selectedPeriod,null,'Report updated.')));
  const b=ops.batch.find(x=>x.period===selectedPeriod);if(!b){c.append(el('p','Run the report to see results.'));return;}
  const r=b.result;c.append(el('p',r.start+' — '+r.end));
  for(const [title,headers,rows] of [
    ['Revenue by region',['Region','Total'],r.region.map(x=>[x.region,money(x.revenue)])],
    ['Categories',['Category','Units','Total'],r.category.map(x=>[x.category,x.units,money(x.revenue)])],
    ['Customer segments',['Customer segment','Category','Total'],r.segment.map(x=>[x.segment,x.category,money(x.revenue)])],
    ['Sales by vendor',['Vendor','Total'],r.vendors.map(x=>[x.vendor,money(x.revenue)])],
    ['Demand forecast from historical averages',['Market','Product','Expected units in the next 7 days'],r.forecast.map(x=>[x.market,x.product,x.next_week])],
    ['Most purchased product by customer segment',['Customer segment','Product','Units'],r.recommendations.map(x=>[x.segment,x.product,x.units])]
  ])table(card(root,title),headers,rows);
}
function queries(root){
  const c=card(root,'Task 2 queries','Run the original SQL against the report’s test data. The operational simulation uses a separate dataset.');
  const pick=picker(c,'Query',queryNames);pick.selectedIndex=queryIndex-1;pick.onchange=()=>{queryIndex=pick.selectedIndex+1;queryResult=null;renderWorkspace();};
  c.append(button('Run query',async()=>{const index=queryIndex,r=await fetch('/api/queries/'+index);if(!r.ok)throw Error('Could not run the query.');const result=await r.json();if(index===queryIndex){queryResult=result;renderWorkspace();}}));
  if(queryResult){const out=card(root,'Results');table(out,Object.keys(queryResult.rows[0]||{}),queryResult.rows.map(Object.values));card(root,'PostgreSQL query').append(el('pre',queryResult.sql));}
}
function renderWorkspace(){
  if(geoMap){geoMap.remove();geoMap=null;}
  const root=$('workspace'),view=page();root.replaceChildren();root.hidden=['overview','events'].includes(view);
  if(!ops||root.hidden)return;
  ({alerts:weatherAlerts,directory,checkout,weather,pipeline,reports,queries})[view](root);
}
