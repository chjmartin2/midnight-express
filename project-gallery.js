// Enhance ordinary image links; without JavaScript they still open the originals.
(() => {
  const links = [...document.querySelectorAll('[data-gallery-image]')];
  if (!links.length || typeof HTMLDialogElement === 'undefined') return;
  const dialog = document.createElement('dialog');
  dialog.className = 'gallery-viewer';
  dialog.setAttribute('aria-labelledby', 'gallery-viewer-title');
  dialog.innerHTML = `<div class="gallery-viewer-toolbar"><h2 id="gallery-viewer-title"></h2><button type="button" data-close aria-label="Close image viewer">Close ×</button></div>
    <div class="gallery-viewer-stage"><img alt=""></div>
    <p class="gallery-viewer-caption"></p><p class="image-view-count gallery-view-count" hidden></p>
    <div class="gallery-viewer-controls"><button type="button" data-previous aria-label="Previous image">← Previous</button><span role="status" aria-live="polite" aria-atomic="true"></span><button type="button" data-next aria-label="Next image">Next →</button><a target="_blank" rel="noopener" data-original>Open original ↗</a></div>`;
  document.body.append(dialog);
  const picture = dialog.querySelector('img');
  const title = dialog.querySelector('h2');
  const caption = dialog.querySelector('.gallery-viewer-caption');
  const status = dialog.querySelector('[role="status"]');
  const original = dialog.querySelector('[data-original]');
  const viewLabel=dialog.querySelector('.gallery-view-count');
  const project=document.querySelector('[data-image-project]')?.dataset.imageProject;
  const endpoint='/api/image-views?project='+encodeURIComponent(project||'');
  const counts=new Map(),labels=new Map(),pending=new Set();
  const storageKey='retro-image-view-session-v1';
  let session=null,seen=new Set(),activeImage=null;
  try{
    const saved=JSON.parse(sessionStorage.getItem(storageKey)||'null');
    if(saved&&typeof saved.id==='string'&&/^[a-f0-9-]{36}$/i.test(saved.id)){
      session=saved.id;seen=new Set(Array.isArray(saved.seen)?saved.seen:[]);
    }
  }catch{}
  if(!session&&globalThis.crypto?.randomUUID)session=crypto.randomUUID();
  function remember(){try{sessionStorage.setItem(storageKey,JSON.stringify({id:session,seen:[...seen]}));}catch{}}
  if(session)remember();
  const text=count=>`${count.toLocaleString()} ${count===1?'view':'views'}`;
  function update(id,value){
    if(!Number.isSafeInteger(value)||value<0)return;
    // An earlier GET must not overwrite the result of a newer increment.
    counts.set(id,Math.max(counts.get(id)||0,value));
    for(const label of labels.get(id)||[]){label.textContent=text(counts.get(id));label.hidden=false;}
    if(activeImage===id){viewLabel.textContent=text(counts.get(id));viewLabel.hidden=false;}
  }
  for(const link of links){
    const id=link.dataset.imageId;if(!id)continue;
    const label=document.createElement('span');label.className='image-view-count';label.hidden=true;
    label.title='Image openings, counted once per browser tab session; not unique visitors.';
    const figure=link.closest('figure');
    if(figure){let caption=figure.querySelector('figcaption');if(!caption){caption=document.createElement('figcaption');figure.append(caption);}caption.append(label);}
    else link.after(label);
    if(!labels.has(id))labels.set(id,[]);labels.get(id).push(label);
  }
  async function recordView(id){
    if(!project||!id||!session||seen.has(id)||pending.has(id))return;
    pending.add(id);
    try{
      const response=await fetch(endpoint,{method:'POST',headers:{'Content-Type':'application/json'},credentials:'same-origin',body:JSON.stringify({image:id,session}),signal:AbortSignal.timeout(8000)});
      if(!response.ok)return;const data=await response.json();
      if(data.image!==id||!Number.isSafeInteger(data.views)||data.views<0)return;
      seen.add(id);remember();update(id,data.views);
    }catch{}finally{pending.delete(id);}
  }
  if(project)fetch(endpoint,{credentials:'same-origin',signal:AbortSignal.timeout(8000)}).then(r=>r.ok?r.json():null).then(data=>{
    if(data?.counts)for(const [id,value] of Object.entries(data.counts))update(id,value);
  }).catch(()=>{});
  let index = 0;
  let activeLinks = links;
  let opener;
  function show(next) {
    index = (next + activeLinks.length) % activeLinks.length;
    const link = activeLinks[index];
    picture.src = link.href;
    picture.alt = link.querySelector('img').alt;
    // Raw CGA rasters have non-square pixels. Apply the record's intended
    // screen ratio in the enlarged view as well as in its thumbnail.
    const ratio = Number(link.querySelector('img').dataset.displayAspectRatio);
    const corrected = Number.isFinite(ratio) && ratio > 0 && ratio <= 4;
    picture.style.aspectRatio = corrected ? String(ratio) : '';
    picture.style.objectFit = corrected ? 'fill' : '';
    picture.style.width = corrected ? `min(100%, ${55 * ratio}vh)` : '';
    picture.style.maxHeight = corrected ? 'none' : '';

    title.textContent = link.dataset.title;
    caption.textContent = link.dataset.caption;
    original.href = link.href;
    activeImage=link.dataset.imageId;viewLabel.hidden=!counts.has(activeImage);
    viewLabel.textContent=counts.has(activeImage)?text(counts.get(activeImage)):'';
    void recordView(activeImage);
    status.textContent = `${index + 1} / ${activeLinks.length}`;
  }
  links.forEach((link, i) => {
    link.setAttribute('aria-haspopup', 'dialog');
    link.addEventListener('click', event => {
      if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey || event.button !== 0) return;
      event.preventDefault();
      opener = link;
      activeLinks = links.filter(item=>!item.closest('figure')?.hidden);
      show(activeLinks.indexOf(link));
      dialog.showModal();
      document.body.classList.add('gallery-viewer-open');
      dialog.querySelector('[data-close]').focus();
    });
  });
  dialog.querySelector('[data-close]').addEventListener('click', () => dialog.close());
  dialog.querySelector('[data-previous]').addEventListener('click', () => show(index - 1));
  dialog.querySelector('[data-next]').addEventListener('click', () => show(index + 1));
  dialog.addEventListener('keydown', event => {
    if (event.key === 'ArrowRight' || event.key === 'ArrowLeft') {
      event.preventDefault();
      show(index + (event.key === 'ArrowRight' ? 1 : -1));
    }
  });
  dialog.addEventListener('click', event => {
    if (event.target !== dialog) return;
    const r = dialog.getBoundingClientRect();
    if (event.clientX < r.left || event.clientX > r.right || event.clientY < r.top || event.clientY > r.bottom) dialog.close();
  });
  dialog.addEventListener('close', () => {
    document.body.classList.remove('gallery-viewer-open');
    opener?.focus({preventScroll: true});
  });
  document.documentElement.classList.add('gallery-enhanced');
})();
