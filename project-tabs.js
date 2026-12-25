// Progressive enhancement: without JavaScript every section remains readable.
const views = document.querySelector('[data-project-views]');
if (views) {
  const nav = views.querySelector('.project-tabs');
  const bar = views.querySelector('.project-tabbar');
  const tabs = [...views.querySelectorAll('[data-project-tab]')];
  const panels = [...views.querySelectorAll('[data-project-panel]')];
  const showAll = views.querySelector('[data-show-all]');
  const positions = new Map();
  let active;
  nav.setAttribute('role', 'tablist');
  nav.setAttribute('aria-orientation', 'vertical');
  tabs.forEach(tab => {
    tab.setAttribute('role', 'tab');
    tab.setAttribute('aria-controls', tab.dataset.projectTab);
  });
  panels.forEach(panel => panel.setAttribute('tabindex', '0'));
  views.classList.add('tabs-ready');


  function targetFor(hash) {
    let id;
    try { id = decodeURIComponent(hash.slice(1)); } catch { id = ''; }
    const target = document.getElementById(id);
    const panel = target?.closest('[data-project-panel]');
    return { id: id === 'all' ? 'all' : panel?.id || panels[0].id, target: panel ? target : null };
  }
  function remember() {
    if (active) positions.set(active, Math.max(0, window.scrollY - (views.getBoundingClientRect().top + window.scrollY)));
  }
  function activate(hash, {scroll = false, restore = false} = {}) {
    const {id, target} = targetFor(hash);
    active = id;
    panels.forEach(panel => {
      panel.hidden = id !== 'all' && panel.id !== id;
      if (id === 'all') panel.removeAttribute('role');
      else panel.setAttribute('role', 'tabpanel');
    });
    tabs.forEach((tab, i) => {
      const selected = tab.dataset.projectTab === id;
      tab.setAttribute('aria-selected', String(selected));
      tab.tabIndex = selected || (id === 'all' && i === 0) ? 0 : -1;
    });
    if (id === 'all') showAll.setAttribute('aria-current', 'true');
    else showAll.removeAttribute('aria-current');
    if (scroll) {
      if (target && target.id !== id) target.scrollIntoView({block:'start'});
      else window.scrollTo({top: Math.max(0, views.getBoundingClientRect().top + window.scrollY + (restore ? positions.get(id) || 0 : 0)), behavior:'instant'});
    }
  }
  // Handle in-page references as well as tabs, revealing their containing panel.
  document.addEventListener('click', event => {
    const anchor = event.target.closest('a[href^="#"]');
    if (!anchor || event.button !== 0 || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    const hash = anchor.getAttribute('href');
    const next = targetFor(hash);
    if (!next.target && hash !== '#all') return;
    event.preventDefault();
    remember();
    if (location.hash !== hash) history.pushState(null, '', hash);
    activate(hash, {scroll:true, restore:anchor.hasAttribute('data-project-tab') || anchor === showAll});
    if (!anchor.hasAttribute('data-project-tab') && anchor !== showAll) {
      next.target.setAttribute('tabindex', '-1');
      next.target.focus({preventScroll:true});
    }
  });
  nav.addEventListener('keydown', event => {
    const index = tabs.indexOf(event.target);
    if (index < 0 || !['ArrowLeft','ArrowRight','ArrowUp','ArrowDown','Home','End'].includes(event.key)) return;
    event.preventDefault();
    const next = event.key === 'Home' ? 0 : event.key === 'End' ? tabs.length - 1 : (index + (event.key === 'ArrowRight' || event.key === 'ArrowDown' ? 1 : -1) + tabs.length) % tabs.length;
    tabs[next].focus();
    tabs[next].click();
  });
  window.addEventListener('hashchange', () => { remember(); activate(location.hash, {scroll:true}); });
  // Browser history navigation updates the hash; pushState clicks are handled above.
  activate(location.hash);
  if (location.hash) {
    const align = () => activate(location.hash, {scroll:true});
    if (document.readyState === 'complete') align();
    else window.addEventListener('load', align, {once:true});
  }
}
