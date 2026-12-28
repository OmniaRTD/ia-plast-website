{
  // Menu on phones
  document.addEventListener('click', e => {
    const menu = e.target.closest('.menu');
    if (menu) {
      const open = menu.closest('.site').querySelector('nav').classList.toggle('open');
      menu.setAttribute('aria-expanded', open);
    }
    if (e.target.closest('.larger')) setLarge(!document.documentElement.classList.contains('large'));
  });

  // Larger text, remembered in this browser only
  const setLarge = on => {
    document.documentElement.classList.toggle('large', on);
    document.querySelectorAll('.larger').forEach(b => b.setAttribute('aria-pressed', on));
    try { localStorage.setItem('large', on ? '1' : ''); } catch {}
  };
  let saved = '';
  try { saved = localStorage.getItem('large'); } catch {}
  if (saved) setLarge(true);

  // Preview only: all pages are in one file, shown one at a time
  const views = document.querySelectorAll('.view');
  if (views.length) {
    const show = () => {
      const next = document.getElementById(location.hash.slice(1));
      const view = next?.classList.contains('view') ? next : views[0];
      views.forEach(v => { v.hidden = v !== view; });
      view.querySelector('nav').classList.remove('open');
      view.querySelector('.menu').setAttribute('aria-expanded', false);
      document.documentElement.lang = view.lang;
      document.title = view.dataset.title;
      scrollTo(0, 0);
    };
    addEventListener('hashchange', show);
    show();
  }
}
