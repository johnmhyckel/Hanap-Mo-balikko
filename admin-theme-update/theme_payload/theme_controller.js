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
