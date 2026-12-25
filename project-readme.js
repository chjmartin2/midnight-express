const readmePanel=document.querySelector('[data-readme-project]');
if(readmePanel){
  const status=readmePanel.querySelector('[data-readme-status]');
  const content=readmePanel.querySelector('[data-readme-content]');
  const expand=readmePanel.querySelector('[data-readme-expand]');
  const retry=readmePanel.querySelector('[data-readme-retry]');
  const source=readmePanel.querySelector('[data-readme-source]');
  let loaded=false,busy=false;
  async function load(){
    if(busy)return;busy=true;retry.hidden=true;status.textContent='Loading the latest README from GitHub…';
    content.setAttribute('aria-busy','true');
    try{
      const response=await fetch('/api/readme?project='+encodeURIComponent(readmePanel.dataset.readmeProject),{cache:'no-store',signal:AbortSignal.timeout(20000)});
      const data=await response.json();
      if(!response.ok||typeof data.html!=='string')throw Error('unavailable');
      // The same-origin endpoint renders Markdown and sanitizes HTML before returning it.
      content.innerHTML=data.html;
      source.href=data.sourceUrl;
      status.textContent='Branch: '+data.branch+' · Last refreshed: '+new Date(data.fetchedAt).toLocaleString()+'. Cached for up to 10 minutes.';
      content.hidden=false;expand.hidden=false;loaded=true;
    }catch{status.textContent='The README could not be loaded. Try again, or use “Open on GitHub” above.';retry.hidden=false;}
    finally{busy=false;content.setAttribute('aria-busy','false');}
  }
  const panel=readmePanel.closest('[data-project-panel]');
  const maybeLoad=()=>{if(!panel.hidden&&!loaded&&!busy)load();};
  new MutationObserver(maybeLoad).observe(panel,{attributes:true,attributeFilter:['hidden']});
  maybeLoad();retry.addEventListener('click',load);
  expand.addEventListener('click',()=>{
    const expanded=content.classList.toggle('readme-expanded');
    expand.setAttribute('aria-expanded',String(expanded));
    expand.textContent=expanded?'Use scrollable view':'Expand to full length';
  });
  content.addEventListener('click',event=>{
    const link=event.target.closest('a[href^="#readme-section-"]');
    if(!link||event.button!==0||event.ctrlKey||event.metaKey||event.shiftKey||event.altKey)return;
    let id;try{id=decodeURIComponent(link.hash.slice(1));}catch{return;}
    const target=document.getElementById(id);
    if(!target||!content.contains(target))return;
    event.preventDefault();event.stopPropagation();
    if(content.classList.contains('readme-expanded'))target.scrollIntoView({block:'center'});
    else content.scrollTop+=target.getBoundingClientRect().top-content.getBoundingClientRect().top-20;
  });
}
