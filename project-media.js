// Record-driven screen catalog and palette explorer; originals work without JS.
(() => {
 const reduced=matchMedia('(prefers-reduced-motion: reduce)');
 const animations=new Map();
 const observer='IntersectionObserver' in window?new IntersectionObserver(entries=>{
  for(const entry of entries){const item=animations.get(entry.target);item.visible=entry.isIntersecting;update(entry.target);}
 }):null;
 function update(node){const item=animations.get(node);node.querySelector('img').src=item.enabled&&item.visible&&!document.hidden?node.dataset.motion:node.dataset.still;}
 function register(node,enabled){animations.set(node,{enabled,visible:!observer});observer?.observe(node);update(node);}
 document.addEventListener('visibilitychange',()=>{for(const node of animations.keys())update(node);});
 for(const gallery of document.querySelectorAll('[data-screen-gallery]')){
  const controls=gallery.querySelector('[data-screen-controls]');
  if(!controls)continue;
  controls.hidden=false;
  const figures=[...gallery.querySelectorAll('figure')];
  const filter=controls.querySelector('select');
  const search=controls.querySelector('input');
  const count=controls.querySelector('[data-screen-count]');
  const motion=controls.querySelector('[data-screen-motion]');
  const nodes=[...gallery.querySelectorAll('[data-motion]')];
  let enabled=!reduced.matches;
  nodes.forEach(node=>register(node,enabled));
  const motionLabel=()=>{motion.setAttribute('aria-pressed',String(enabled));motion.textContent=enabled?'Pause animations':'Animate visible screens';};
  motionLabel();
  motion.addEventListener('click',()=>{enabled=!enabled;nodes.forEach(node=>{animations.get(node).enabled=enabled;update(node);});motionLabel();});
  function apply(){
   let visible=0;
   for(const figure of figures){figure.hidden=!!((filter.value&&figure.dataset.screenCategory!==filter.value)||!figure.dataset.screenName.toLowerCase().includes(search.value.trim().toLowerCase()));if(!figure.hidden)visible++;}
   count.textContent=`${visible} of ${figures.length} examples`;
  }
  filter.addEventListener('change',apply);search.addEventListener('input',apply);apply();
 }
 for(const explorer of document.querySelectorAll('[data-palette-explorer]')){
  const stage=explorer.querySelector('[data-motion]');
  const picture=stage.querySelector('img');
  const choices=[...explorer.querySelectorAll('[data-palette-choice]')];
  const button=explorer.querySelector('[data-palette-motion]');
  let enabled=!reduced.matches;
  register(stage,enabled);button.hidden=false;
  const label=()=>{button.setAttribute('aria-pressed',String(enabled));button.textContent=enabled?'Pause animation':'Play animation';};label();
  button.addEventListener('click',()=>{enabled=!enabled;animations.get(stage).enabled=enabled;update(stage);label();});
  choices.forEach(choice=>choice.addEventListener('click',event=>{
   if(event.ctrlKey||event.metaKey||event.shiftKey||event.altKey||event.button!==0)return;
   event.preventDefault();
   choices.forEach(c=>{c.classList.toggle('selected',c===choice);c.setAttribute('aria-current',String(c===choice));});
   stage.dataset.motion=choice.dataset.preview;stage.dataset.still=choice.dataset.poster;
   picture.alt=choice.dataset.alt;update(stage);
   explorer.querySelector('[data-palette-name]').textContent=choice.dataset.name;
  }));
 }
})();
