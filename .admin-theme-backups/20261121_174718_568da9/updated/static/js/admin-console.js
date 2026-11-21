/* Admin presentation only: no route, authentication, or API changes. */
'use strict';
(() => {
  const shell=document.getElementById('admin-shell');
  const sidebar=document.getElementById('admin-sidebar');
  const toggle=document.getElementById('sidebar-toggle');
  const backdrop=document.getElementById('drawer-backdrop');
  const workspace=document.getElementById('admin-workspace');
  if(!shell||!sidebar||!toggle) return;
  const mobile=window.matchMedia('(max-width: 800px)');
  const storageKey='hanapmo.admin.sidebarCollapsed.v1';
  let lastFocus=null;
  function mobileOpen(){return document.body.classList.contains('is-drawer-open');}
  function updateToggle(){
    const expanded=mobile.matches?mobileOpen():!shell.classList.contains('is-collapsed');
    toggle.setAttribute('aria-expanded',String(expanded));
    toggle.setAttribute('aria-label',mobile.matches?'Open navigation':expanded?'Collapse sidebar':'Expand sidebar');
  }
  function closeDrawer(restore=true){
    document.body.classList.remove('is-drawer-open');backdrop.hidden=true;
    workspace.inert=false;updateToggle();
    if(restore&&lastFocus){lastFocus.focus();lastFocus=null;}
  }
  function openDrawer(){
    lastFocus=document.activeElement;
    document.body.classList.add('is-drawer-open');backdrop.hidden=false;
    workspace.inert=true;updateToggle();
    document.getElementById('drawer-close').focus();
  }
  try{shell.classList.toggle('is-collapsed',localStorage.getItem(storageKey)==='true');}catch(e){}
  toggle.addEventListener('click',()=>{
    if(mobile.matches){mobileOpen()?closeDrawer():openDrawer();return;}
    const collapsed=shell.classList.toggle('is-collapsed');
    try{localStorage.setItem(storageKey,String(collapsed));}catch(e){}
    updateToggle();
  });
  document.getElementById('drawer-close').addEventListener('click',()=>closeDrawer());
  backdrop.addEventListener('click',()=>closeDrawer());
  sidebar.querySelectorAll('a').forEach(a=>a.addEventListener('click',()=>{if(mobile.matches)closeDrawer(false);}));
  document.addEventListener('keydown',e=>{
    if(!mobileOpen())return;
    if(e.key==='Escape'){e.preventDefault();closeDrawer();return;}
    if(e.key==='Tab'){
      const nodes=Array.from(sidebar.querySelectorAll('a[href],button:not([disabled]),input:not([type="hidden"])')).filter(el=>el.getClientRects().length);
      const first=nodes[0],last=nodes[nodes.length-1];
      if(!first)return;
      if(e.shiftKey&&document.activeElement===first){e.preventDefault();last.focus();}
      else if(!e.shiftKey&&document.activeElement===last){e.preventDefault();first.focus();}
    }
  });
  mobile.addEventListener('change',()=>closeDrawer(false));updateToggle();
  const date=document.getElementById('current-date');
  if(date){date.textContent=new Intl.DateTimeFormat(undefined,{month:'short',day:'numeric',year:'numeric'}).format(new Date());date.dateTime=new Date().toLocaleDateString('en-CA');}
  document.querySelectorAll('.notice-dismiss').forEach(btn=>btn.addEventListener('click',()=>btn.closest('.notice').remove()));

  const dialog=document.getElementById('admin-confirm');
  let pendingForm=null,pendingSubmitter=null;
  function setBusy(form,button){
    form.setAttribute('aria-busy','true');
    if(button){button.dataset.originalText=button.textContent;button.disabled=true;button.classList.add('is-saving');button.textContent='Saving';}
  }
  document.querySelectorAll('form[data-confirm]').forEach(form=>{
    form.addEventListener('submit',e=>{
      if(form.dataset.confirmed==='true'){
        form.dataset.confirmed='';setBusy(form,e.submitter);return;
      }
      e.preventDefault();
      if(!form.reportValidity())return;
      if(!dialog||typeof dialog.showModal!=='function'){
        if(window.confirm(form.dataset.confirm)){form.dataset.confirmed='true';form.requestSubmit(e.submitter||undefined);}return;
      }
      pendingForm=form;pendingSubmitter=e.submitter;
      document.getElementById('confirm-title').textContent=form.dataset.confirmTitle||'Confirm changes';
      document.getElementById('confirm-description').textContent=form.dataset.confirm;
      dialog.showModal();document.getElementById('confirm-cancel').focus();
    });
  });
  if(dialog){
    document.getElementById('confirm-cancel').addEventListener('click',()=>dialog.close());
    document.getElementById('confirm-apply').addEventListener('click',()=>{
      const form=pendingForm,button=pendingSubmitter;dialog.close();
      if(form){form.dataset.confirmed='true';form.requestSubmit(button||undefined);}
    });
    dialog.addEventListener('close',()=>{pendingForm=null;pendingSubmitter=null;});
  }
  window.addEventListener('pageshow',()=>{
    closeDrawer(false);
    document.querySelectorAll('form[aria-busy="true"]').forEach(form=>{
      form.removeAttribute('aria-busy');
      form.querySelectorAll('button[data-original-text]').forEach(button=>{button.disabled=false;button.classList.remove('is-saving');button.textContent=button.dataset.originalText;});
    });
  });
  document.querySelectorAll('.report-image>img,.photo-strip img').forEach(img=>{
    const failed=()=>{img.hidden=true;if(img.parentElement.classList.contains('report-image')){
      const fallback=document.createElement('div');fallback.className='image-placeholder';fallback.textContent='Photo unavailable';img.parentElement.appendChild(fallback);
    }else{img.parentElement.textContent='Photo unavailable';}};
    img.addEventListener('error',failed,{once:true});
    if(img.complete&&!img.naturalWidth)failed();
  });

  /* HBK_ADMIN_THEME_V1_CHARTS */
  function adminChartToken(name, fallback) {
    return window.getComputedStyle(document.documentElement).getPropertyValue(name).trim() || fallback;
  }
  function adminChartPalette() {
    return {lost:adminChartToken('--admin-chart-lost','#dfa13a'),
            found:adminChartToken('--admin-chart-found','#1d8953'),
            matched:adminChartToken('--admin-chart-matched','#8dcfa4')};
  }
  let colors=adminChartPalette();
  function prepare(canvas){
    const w=canvas.clientWidth,h=canvas.clientHeight;
    if(!w||!h)return null;
    const ratio=Math.min(window.devicePixelRatio||1,3);
    canvas.width=Math.round(w*ratio);canvas.height=Math.round(h*ratio);
    const ctx=canvas.getContext('2d');if(!ctx)return null;
    ctx.setTransform(ratio,0,0,ratio,0,0);ctx.clearRect(0,0,w,h);
    ctx.font='10px Inter, Segoe UI, sans-serif';return {ctx,w,h};
  }
  const distribution=document.getElementById('distribution-chart');
  if(distribution){
    const data=JSON.parse(document.getElementById('distribution-data').textContent);
    const draw=()=>{
      colors=adminChartPalette();
      const p=prepare(distribution);if(!p)return;const {ctx,w,h}=p;
      const total=Object.values(data).reduce((sum,v)=>sum+Number(v),0);
      const radius=Math.min(w,h)/2-13;
      ctx.lineWidth=15;ctx.strokeStyle=adminChartToken('--admin-chart-track','#eef4ef');ctx.beginPath();ctx.arc(w/2,h/2,radius,0,Math.PI*2);ctx.stroke();
      if(!total)return;
      let angle=-Math.PI/2;
      Object.keys(colors).forEach(key=>{
        const sweep=Number(data[key])/total*Math.PI*2;if(!sweep)return;
        const gap=Math.min(.035,sweep/5);
        ctx.strokeStyle=colors[key];ctx.beginPath();ctx.arc(w/2,h/2,radius,angle+gap,angle+sweep-gap);ctx.stroke();angle+=sweep;
      });
    };
    window.addEventListener('hanapmo:admin-theme-change',draw);
    if(window.ResizeObserver)new ResizeObserver(draw).observe(distribution);else window.addEventListener('resize',draw);draw();
  }
  const canvas=document.getElementById('admin-chart');if(!canvas)return;
  const rows=JSON.parse(document.getElementById('chart-data').textContent);
  const includeMatched=document.getElementById('chart-matched');
  const mode=document.getElementById('chart-mode');
  const tooltip=document.getElementById('chart-tooltip');
  let dimensions=null;
  function drawChart(){
    colors=adminChartPalette();
    const p=prepare(canvas);if(!p)return;
    const {ctx,w,h}=p;const left=40,right=20,top=28,bottom=43;
    const width=w-left-right,height=h-top-bottom;
    const keys=includeMatched.checked?['lost','found','matched']:['lost','found'];
    if(!rows.length){ctx.fillStyle=adminChartToken('--admin-chart-empty','#8a9c90');ctx.textAlign='center';ctx.fillText('No report activity for this period.',w/2,h/2);dimensions=null;return;}
    const peak=Math.max(1,...rows.flatMap(row=>keys.map(key=>Number(row[key]))));
    const step=Math.max(1,Math.ceil(peak/4));const maximum=step*4;
    ctx.lineWidth=1;
    for(let i=0;i<=4;i++){
      const y=top+height-i/4*height;ctx.strokeStyle=adminChartToken('--admin-chart-grid','#edf2ee');ctx.beginPath();ctx.moveTo(left,y);ctx.lineTo(w-right,y);ctx.stroke();
      ctx.fillStyle=adminChartToken('--admin-chart-label','#94a49a');ctx.textAlign='right';ctx.fillText(String(i*step),left-10,y+3);
    }
    const slot=width/rows.length;
    keys.forEach((key,j)=>{
      ctx.strokeStyle=colors[key];ctx.fillStyle=colors[key];ctx.lineWidth=2;
      if(mode.value==='line'){
        ctx.beginPath();rows.forEach((row,i)=>{const x=left+slot*(i+.5),y=top+height-Number(row[key])/maximum*height;i?ctx.lineTo(x,y):ctx.moveTo(x,y);});ctx.stroke();
        rows.forEach((row,i)=>{const x=left+slot*(i+.5),y=top+height-Number(row[key])/maximum*height;ctx.beginPath();ctx.arc(x,y,rows.length>30?2:3,0,Math.PI*2);ctx.fill();});
      }else{
        const bar=Math.min(20,slot*.7/keys.length);
        rows.forEach((row,i)=>{const value=Number(row[key]),bh=value/maximum*height,x=left+slot*(i+.5)+(j-keys.length/2)*bar;ctx.fillRect(x,top+height-bh,Math.max(1,bar-3),bh);});
      }
    });
    const every=Math.max(1,Math.ceil(rows.length/Math.max(2,Math.floor(width/62))));
    ctx.fillStyle=adminChartToken('--admin-chart-label','#8fa195');ctx.textAlign='center';
    rows.forEach((row,i)=>{if(i%every===0)ctx.fillText(row.month,left+slot*(i+.5),h-17);});
    dimensions={left,width,slot,keys};
  }
  canvas.addEventListener('pointermove',e=>{
    if(!dimensions)return;const rect=canvas.getBoundingClientRect(),x=e.clientX-rect.left;
    if(x<dimensions.left||x>dimensions.left+dimensions.width){tooltip.hidden=true;return;}
    const index=Math.min(rows.length-1,Math.floor((x-dimensions.left)/dimensions.slot));
    const row=rows[index];tooltip.textContent=row.month+'\n'+dimensions.keys.map(key=>key[0].toUpperCase()+key.slice(1)+': '+row[key]).join('  ·  ');tooltip.hidden=false;
  });
  canvas.addEventListener('pointerleave',()=>{tooltip.hidden=true;});
  [mode,includeMatched].forEach(el=>el.addEventListener('change',()=>{tooltip.hidden=true;drawChart();}));
  window.addEventListener('hanapmo:admin-theme-change',()=>{tooltip.hidden=true;drawChart();});
  if(window.ResizeObserver)new ResizeObserver(drawChart).observe(canvas);else window.addEventListener('resize',drawChart);drawChart();
})();

/* HBK_ADMIN_THEME_V1_CONTROLLER */
(() => {
  'use strict';
  const api = window.HanapMoAdminTheme;
  const menu = document.getElementById('admin-theme-menu');
  if (!api || !menu) return;
  const summary = menu.querySelector('summary');
  const label = document.getElementById('admin-theme-label');
  const radios = Array.from(menu.querySelectorAll('input[name="hbk-admin-theme"]'));
  function sync() {
    const mode = api.getMode();
    const resolved = api.getResolved();
    const capital = mode[0].toUpperCase() + mode.slice(1);
    label.textContent = capital;
    summary.setAttribute('aria-label', 'Color theme: ' + capital + '. Choose admin color theme.');
    radios.forEach(radio => { radio.checked = radio.value === mode; });
    document.getElementById('admin-theme-resolved').textContent =
      mode === 'system' ? 'Following your device: ' + resolved + ' mode.' : capital + ' mode selected.';
    document.getElementById('admin-theme-storage').hidden = api.canPersist();
  }
  radios.forEach(radio => radio.addEventListener('change', () => {
    if (radio.checked) api.setMode(radio.value);
  }));
  window.addEventListener('hanapmo:admin-theme-change', sync);
  document.addEventListener('click', event => {
    if (menu.open && !menu.contains(event.target)) menu.open = false;
  });
  menu.addEventListener('keydown', event => {
    if (event.key === 'Escape') {
      event.preventDefault(); event.stopPropagation(); menu.open = false; summary.focus();
    }
  });
  menu.addEventListener('focusout', () => {
    window.setTimeout(() => { if (!menu.contains(document.activeElement)) menu.open = false; }, 0);
  });
  window.addEventListener('pageshow', sync);
  sync();
})();
/* /HBK_ADMIN_THEME_V1_CONTROLLER */

