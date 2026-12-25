const container = document.querySelector('[data-comments-project]');
if (container) {
  const form = container.querySelector('form');
  const list = container.querySelector('[data-comment-list]');
  const feedback = container.querySelector('[data-comment-feedback]');
  const status = container.querySelector('[data-comment-status]');
  const more = container.querySelector('[data-more-comments]');
  const submit = form.querySelector('[type=submit]');
  const endpoint = '/api/comments?project='+encodeURIComponent(container.dataset.commentsProject);
  let cursor=null, token='', widget, started=false, loading=false;
  const text = (tag,value) => {const el=document.createElement(tag);el.textContent=value;return el;};
  function renderComment(comment) {
    const article=document.createElement('article');article.className='visitor-comment';
    article.append(text('h3',comment.name));
    const time=text('time',new Date(comment.created_at).toLocaleDateString(undefined,{year:'numeric',month:'short',day:'numeric'}));
    time.dateTime=comment.created_at;article.append(time,text('p',comment.message));list.append(article);
  }
  async function setupCheck(siteKey) {
    const slot=container.querySelector('[data-spam-check]');
    slot.replaceChildren(text('p','Loading spam protection…'));
    try {
      if (!window.turnstile) await new Promise((resolve,reject)=>{
        const script=document.createElement('script');
        script.src='https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit';
        script.onload=resolve;script.onerror=reject;document.head.append(script);
      });
      slot.replaceChildren();
      widget=window.turnstile.render(slot,{sitekey:siteKey,action:'project_comment',theme:'dark',size:'flexible',callback:value=>{token=value;submit.disabled=false;},'expired-callback':()=>{token='';submit.disabled=true;},'error-callback':()=>{token='';submit.disabled=true;feedback.textContent='Spam protection could not load. Please reload to try again.';}});
    } catch { feedback.textContent='Spam protection could not load. Please reload to try again.'; }
  }
  async function load(append=false) {
    if (loading) return;
    loading=true;more.disabled=true;
    try {
      const response=await fetch(endpoint+(append&&cursor?'&before='+encodeURIComponent(cursor):''));
      const result=await response.json();
      if (!response.ok) throw new Error(result.error||'Comments are unavailable.');
      if (!append) list.replaceChildren();
      result.comments.forEach(renderComment);cursor=result.next;more.hidden=!cursor;
      status.textContent=list.children.length?'':'No published comments yet. Start the conversation.';
      if (!started) {
        started=true;form.hidden=false;
        if (result.preview) {
          container.querySelector('[data-comment-preview]').hidden=false;
          submit.disabled=false;
        } else await setupCheck(result.siteKey);
      }
    } catch { status.textContent='Comments could not be loaded. Please try again.';container.querySelector('[data-retry-comments]').hidden=false; }
    finally { loading=false;more.disabled=false; }
  }
  container.querySelector('[data-retry-comments]').addEventListener('click',event=>{event.target.hidden=true;load();});
  more.addEventListener('click',()=>load(true));
  form.addEventListener('submit',async event=>{
    event.preventDefault();submit.disabled=true;feedback.textContent='Sending your comment…';
    const data=new FormData(form);
    try {
      const response=await fetch(endpoint,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({name:data.get('name'),message:data.get('message'),website:data.get('website'),token})});
      const result=await response.json();
      if (!response.ok) throw new Error(result.error||'Your comment could not be sent.');
      form.reset();feedback.textContent=result.message;
    } catch(error) {feedback.textContent=error.message||'Your comment could not be sent. Please try again.';}
    finally {
      if(widget!==undefined){token='';window.turnstile.reset(widget);}else submit.disabled=false;
    }
  });
  // Load only when this tab (or Show everything) is visible.
  const panel=container.closest('[data-project-panel]');
  const begin=()=>{if(!panel.hidden&&!started)load();};
  new MutationObserver(begin).observe(panel,{attributes:true,attributeFilter:['hidden']});
  begin();
}
