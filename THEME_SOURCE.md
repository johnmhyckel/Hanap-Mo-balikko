# Complete theme additions

Run the updater to combine these with your actual source.

## theme_head.html

```html
<!-- HBK_ADMIN_THEME_V1_HEAD -->
<script id="hbk-admin-theme-bootstrap">
(function () {
  'use strict';
  var key = 'hanapmo.admin.theme.v1';
  var root = document.documentElement;
  var modes = ['light', 'dark', 'system'];
  var media = null;
  try { media = window.matchMedia('(prefers-color-scheme: dark)'); } catch (error) {}
  var mode = 'system';
  var canPersist = true;
  try {
    var stored = window.localStorage.getItem(key);
    if (modes.indexOf(stored) !== -1) mode = stored;
  } catch (error) { canPersist = false; }
  var timer;
  function resolved() { return mode === 'system' ? (media && media.matches ? 'dark' : 'light') : mode; }
  function apply(next, persist, animate) {
    mode = modes.indexOf(next) !== -1 ? next : 'system';
    if (persist) {
      try { window.localStorage.setItem(key, mode); canPersist = true; }
      catch (error) { canPersist = false; }
    }
    if (animate) {
      root.classList.add('admin-theme-changing');
      window.clearTimeout(timer);
      timer = window.setTimeout(function () { root.classList.remove('admin-theme-changing'); }, 240);
    }
    var theme = resolved();
    root.setAttribute('data-admin-theme-mode', mode);
    root.setAttribute('data-admin-theme', theme);
    root.style.colorScheme = theme;
    var meta = document.querySelector('meta[name="color-scheme"]');
    if (meta) meta.content = theme;
    if (animate) window.dispatchEvent(new CustomEvent('hanapmo:admin-theme-change', {
      detail: { mode: mode, resolved: theme, persistent: canPersist }
    }));
    return theme;
  }
  window.HanapMoAdminTheme = {
    getMode: function () { return mode; },
    getResolved: resolved,
    canPersist: function () { return canPersist; },
    setMode: function (next) { if (modes.indexOf(next) !== -1) apply(next, true, true); }
  };
  apply(mode, false, false);
  function systemChanged() { if (mode === 'system') apply(mode, false, true); }
  if (media && media.addEventListener) media.addEventListener('change', systemChanged);
  else if (media && media.addListener) media.addListener(systemChanged);
  window.addEventListener('storage', function (event) {
    if (event.key === key || event.key === null) {
      apply(event.key === null ? 'system' : event.newValue, false, true);
    }
  });
}());
</script>
<!-- /HBK_ADMIN_THEME_V1_HEAD -->

```

## theme_control.html

```html
<!-- HBK_ADMIN_THEME_V1_CONTROL -->
<details class="admin-theme-menu" id="admin-theme-menu">
  <summary class="admin-theme-trigger" aria-label="Choose admin color theme">
    <svg class="i theme-mode-icon" data-mode-icon="light" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" aria-hidden="true"><circle cx="12" cy="12" r="4"/><path d="M12 2v2m0 16v2M2 12h2m16 0h2M5 5l1.5 1.5m11 11L19 19M5 19l1.5-1.5m11-11L19 5"/></svg>
    <svg class="i theme-mode-icon" data-mode-icon="dark" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20.9 13a9 9 0 0 1-9.9-9.9A9 9 0 1 0 20.9 13Z"/></svg>
    <svg class="i theme-mode-icon" data-mode-icon="system" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="3" y="3" width="18" height="14" rx="2"/><path d="M8 21h8m-4-4v4"/></svg>
    <span class="theme-trigger-label" id="admin-theme-label">System</span>
    <svg class="i theme-chevron" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" aria-hidden="true"><path d="m8 10 4 4 4-4"/></svg>
  </summary>
  <div class="admin-theme-popover">
    <fieldset class="theme-options-fieldset">
      <legend>Appearance</legend>
      <p class="theme-help" id="admin-theme-help">Choose how your admin workspace looks.</p>
      <label class="theme-choice">
        <input type="radio" name="hbk-admin-theme" value="light" aria-describedby="admin-theme-help">
        <svg class="i" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" aria-hidden="true"><circle cx="12" cy="12" r="4"/><path d="M12 2v2m0 16v2M2 12h2m16 0h2M5 5l1.5 1.5m11 11L19 19M5 19l1.5-1.5m11-11L19 5"/></svg><span>Light<small>Emerald &amp; white</small></span>
      </label>
      <label class="theme-choice">
        <input type="radio" name="hbk-admin-theme" value="dark" aria-describedby="admin-theme-help">
        <svg class="i" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20.9 13a9 9 0 0 1-9.9-9.9A9 9 0 1 0 20.9 13Z"/></svg><span>Dark<small>Charcoal &amp; emerald</small></span>
      </label>
      <label class="theme-choice">
        <input type="radio" name="hbk-admin-theme" value="system" aria-describedby="admin-theme-help">
        <svg class="i" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="3" y="3" width="18" height="14" rx="2"/><path d="M8 21h8m-4-4v4"/></svg><span>System<small>Follow your device</small></span>
      </label>
    </fieldset>
    <p class="theme-resolved" id="admin-theme-resolved" aria-live="polite"></p>
    <p class="theme-storage-status" id="admin-theme-storage" role="status" hidden>Theme applied for this page. Browser storage is unavailable.</p>
  </div>
</details>
<!-- /HBK_ADMIN_THEME_V1_CONTROL -->

```

## theme_controller.js

```javascript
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

```

## theme_styles.css

```css
/* HBK_ADMIN_THEME_V1_STYLES */
html[data-admin-theme="light"] {
  color-scheme: light;
  --admin-chart-lost:#b8801c; --admin-chart-found:#1d8953; --admin-chart-matched:#649a77;
  --admin-chart-grid:#edf2ee; --admin-chart-label:#637569; --admin-chart-empty:#637569;
  --admin-chart-track:#eef4ef;
}
html[data-admin-theme="dark"] {
  color-scheme:dark;
  background:#111827;
  --admin-chart-lost:#fbbf24; --admin-chart-found:#4ade80; --admin-chart-matched:#93c5fd;
  --admin-chart-grid:#374151; --admin-chart-label:#cbd5e1; --admin-chart-empty:#9ca3af;
  --admin-chart-track:#374151;
}
html:not([data-admin-theme]) .theme-mode-icon {display:none}
.theme-mode-icon {display:none}
html[data-admin-theme-mode="light"] [data-mode-icon="light"],
html[data-admin-theme-mode="dark"] [data-mode-icon="dark"],
html[data-admin-theme-mode="system"] [data-mode-icon="system"] {display:block}
.admin-ui .admin-theme-menu {position:relative;flex-shrink:0;z-index:40;color:#385c46;font-size:11px}
.admin-ui .admin-theme-trigger {list-style:none;display:flex;align-items:center;gap:7px;min-height:38px;padding:8px 10px;border:1px solid #e6ece8;border-radius:10px;background:#fff;cursor:pointer;user-select:none}
.admin-ui .admin-theme-trigger::-webkit-details-marker {display:none}
.admin-ui .admin-theme-trigger>.i {width:17px;height:17px}
.admin-ui .admin-theme-trigger>.theme-chevron {width:13px;height:13px;color:#738a7b;transition:transform 160ms ease}
.admin-ui .admin-theme-menu[open] .theme-chevron {transform:rotate(180deg)}
.admin-ui .admin-theme-trigger:hover {background:#f2f8f4;border-color:#bcd7c5}
.admin-ui .admin-theme-popover {position:absolute;right:0;top:calc(100% + 10px);width:252px;max-width:calc(100vw - 30px);background:#fff;border:1px solid #e0e9e3;border-radius:14px;padding:15px;box-shadow:0 14px 40px #133c241c;animation:theme-popover-in 120ms ease}
.admin-ui .theme-options-fieldset {border:0;padding:0;margin:0;min-width:0}
.admin-ui .theme-options-fieldset legend {font-size:12px;font-weight:650;color:#254631;padding:0;margin-bottom:5px}
.admin-ui .theme-help {font-size:10px;color:#637569;margin-bottom:12px;line-height:1.6}
.admin-ui .theme-choice {display:flex;align-items:center;gap:10px;padding:10px;border-radius:9px;margin:4px 0;cursor:pointer;border:1px solid transparent;min-height:48px}
.admin-ui .theme-choice:hover {background:#f2f8f4}
.admin-ui .theme-choice:has(input:checked) {background:#eef9f1;border-color:#c5e7ce}
.admin-ui .theme-choice:focus-within {outline:2px solid #16a34a;outline-offset:1px}
.admin-ui .theme-choice input {margin:0;width:15px;height:15px;accent-color:#16683d;flex:0 0 auto;cursor:pointer}
.admin-ui .theme-choice>.i {width:17px;height:17px;color:#548060}
.admin-ui .theme-choice>span {font-size:11px;font-weight:600;color:#315c40}
.admin-ui .theme-choice small {display:block;font-size:9px;font-weight:400;color:#637569;margin-top:1px}
.admin-ui .theme-resolved {font-size:9px;color:#637569;margin-top:12px;padding-top:11px;border-top:1px solid #e6ece8;line-height:1.6}
.admin-ui .theme-storage-status {font-size:10px;color:#996b17;background:#fff8e8;border:1px solid #f3e5be;padding:8px;margin-top:8px;border-radius:7px;line-height:1.5}
.admin-ui .legend-dot.lost {background:var(--admin-chart-lost,#dfa13a)}
.admin-ui .legend-dot.found {background:var(--admin-chart-found,#1d8953)}
.admin-ui .legend-dot.matched {background:var(--admin-chart-matched,#8dcfa4)}
html[data-admin-theme="dark"] .admin-ui {
  --adm-deep:#4ade80;--adm-emerald:#22c55e;--adm-mint:#166534;
  --adm-bg:#111827;--adm-surface:#1f2937;--adm-text:#f9fafb;
  --adm-muted:#9ca3af;--adm-border:#374151;--adm-shadow:0 4px 20px #00000024;
  --color-bg:#111827;--color-surface:#1f2937;--color-text:#f9fafb;--color-muted:#9ca3af;--color-border:#374151;
  --slate-50:#111827;--slate-100:#263548;--slate-200:#374151;--slate-300:#526179;
  --slate-400:#9ca3af;--slate-500:#b4becb;--slate-600:#cbd5e1;--slate-700:#dbe3ed;--slate-800:#f9fafb;--slate-900:#fff;
  --blue-50:#123927;--blue-100:#166534;--blue-400:#4ade80;--blue-500:#22c55e;--blue-600:#4ade80;
  background:#111827;color:#f9fafb;
}
html[data-admin-theme="dark"] .admin-ui .admin-sidebar {background:#0b1f17;color:#c0d8c9}
html[data-admin-theme="dark"] .admin-ui .admin-brand {border-color:#254333}
html[data-admin-theme="dark"] .admin-ui .brand-mark {background:#14532d;border-color:#24633b;color:#dcfce7}
html[data-admin-theme="dark"] .admin-ui .brand-copy strong {color:#f0fdf4}
html[data-admin-theme="dark"] .admin-ui .brand-copy small,
html[data-admin-theme="dark"] .admin-ui .nav-caption {color:#93b69f}
html[data-admin-theme="dark"] .admin-ui .workspace-chip {background:#102b1e;border-color:#254333;color:#c5d9cb}
html[data-admin-theme="dark"] .admin-ui .workspace-avatar {background:#17462b;color:#bbf7d0}
html[data-admin-theme="dark"] .admin-ui .admin-nav-link .i {color:#95b9a1}
html[data-admin-theme="dark"] .admin-ui .admin-nav-link:not(.is-unavailable):hover {background:#143324;color:#f0fdf4}
html[data-admin-theme="dark"] .admin-ui .admin-nav-link.is-active {background:#143b26;color:#dcfce7;box-shadow:inset 3px 0 #4ade80}
html[data-admin-theme="dark"] .admin-ui .admin-nav-link.is-active .i {color:#86efac}
html[data-admin-theme="dark"] .admin-ui .sidebar-footer {border-color:#254333}
html[data-admin-theme="dark"] .admin-ui .profile-avatar {background:#17462b;color:#bbf7d0}
html[data-admin-theme="dark"] .admin-ui .sidebar-logout {background:#102b1e;border-color:#254333;color:#c5d9cb}
html[data-admin-theme="dark"] .admin-ui .sidebar-logout:hover {background:#193f2b}
html[data-admin-theme="dark"] .admin-ui .admin-topbar {background:#0f172af2;border-color:#374151}
html[data-admin-theme="dark"] .admin-ui .icon-button {color:#a8b7c6}
html[data-admin-theme="dark"] .admin-ui .icon-button:hover {background:#263548;color:#86efac}
html[data-admin-theme="dark"] .admin-ui .breadcrumb,
html[data-admin-theme="dark"] .admin-ui .live-label {color:#9ca3af}
html[data-admin-theme="dark"] .admin-ui .breadcrumb strong {color:#dbe3ed}
html[data-admin-theme="dark"] .admin-ui .breadcrumb span {color:#64748b}
html[data-admin-theme="dark"] .admin-ui .topbar-avatar {background:#143b2b;color:#86efac;border-color:#0f172a;box-shadow:0 0 0 1px #374151}
html[data-admin-theme="dark"] .admin-ui .live-label>span {background:#4ade80}
html[data-admin-theme="dark"] .admin-ui .eyebrow {color:#9bb9a7}
html[data-admin-theme="dark"] .admin-ui .date-pill {background:#1f2937;color:#cbd5e1;border-color:#374151}
html[data-admin-theme="dark"] .admin-ui .metric-card,
html[data-admin-theme="dark"] .admin-ui .panel {background:#1f2937;border-color:#374151;box-shadow:0 2px 6px #00000014}
html[data-admin-theme="dark"] .admin-ui .metric-value {color:#f9fafb}
html[data-admin-theme="dark"] .admin-ui .metric-top,
html[data-admin-theme="dark"] .admin-ui .metric-card p {color:#b4becb}
html[data-admin-theme="dark"] .admin-ui .metric-icon {background:#143b2b;color:#4ade80}
html[data-admin-theme="dark"] .admin-ui .panel-header {border-color:#374151}
html[data-admin-theme="dark"] .admin-ui .panel-header p,
html[data-admin-theme="dark"] .admin-ui .section-heading p,
html[data-admin-theme="dark"] .admin-ui .panel-header>.i,
html[data-admin-theme="dark"] .admin-ui .subtle-label,
html[data-admin-theme="dark"] .admin-ui .page-description {color:#9ca3af}
html[data-admin-theme="dark"] .admin-ui .text-link {color:#86efac!important}
html[data-admin-theme="dark"] .admin-ui .donut-center strong {color:#f9fafb}
html[data-admin-theme="dark"] .admin-ui .donut-center span,
html[data-admin-theme="dark"] .admin-ui .chart-legend li {color:#b4becb}
html[data-admin-theme="dark"] .admin-ui .chart-legend strong {color:#f9fafb}
html[data-admin-theme="dark"] .admin-ui .quick-link {border-color:#374151}
html[data-admin-theme="dark"] .admin-ui .quick-link:hover {background:#263548}
html[data-admin-theme="dark"] .admin-ui .quick-icon {background:#143b2b;color:#86efac}
html[data-admin-theme="dark"] .admin-ui .quick-link small,
html[data-admin-theme="dark"] .admin-ui .quick-link>.i {color:#9ca3af}
html[data-admin-theme="dark"] .admin-ui .activity-row {border-color:#374151}
html[data-admin-theme="dark"] .admin-ui .activity-symbol {background:#3b3020;color:#fbbf24}
html[data-admin-theme="dark"] .admin-ui .activity-symbol.is-registration {background:#143b2b;color:#4ade80}
html[data-admin-theme="dark"] .admin-ui .activity-row p,
html[data-admin-theme="dark"] .admin-ui .activity-row time,
html[data-admin-theme="dark"] .admin-ui .scope-note,
html[data-admin-theme="dark"] .admin-ui .scope-note .i {color:#9ca3af}
html[data-admin-theme="dark"] .admin-ui .search-field {background:#111827;border-color:#374151}
html[data-admin-theme="dark"] .admin-ui .search-field input {color:#f9fafb}
html[data-admin-theme="dark"] .admin-ui .search-field .i {color:#9ca3af}
html[data-admin-theme="dark"] .admin-ui .search-field:focus-within {border-color:#22c55e;box-shadow:0 0 0 3px #22c55e22}
html[data-admin-theme="dark"] .admin-ui input::placeholder {color:#9ca3af;opacity:1}
html[data-admin-theme="dark"] .admin-ui select,
html[data-admin-theme="dark"] .admin-ui select option,
html[data-admin-theme="dark"] .admin-ui .date-field input,
html[data-admin-theme="dark"] .admin-ui .account-editor select {background:#111827;color:#e5e7eb;border-color:#4b5563;color-scheme:dark}
html[data-admin-theme="dark"] .admin-ui .admin-btn.primary {background:#22c55e;border-color:#22c55e;color:#052e16!important;box-shadow:none}
html[data-admin-theme="dark"] .admin-ui .admin-btn.primary:hover {background:#4ade80;border-color:#4ade80}
html[data-admin-theme="dark"] .admin-ui .admin-btn.secondary {background:#263548;border-color:#4b5563;color:#e5e7eb}
html[data-admin-theme="dark"] .admin-ui .admin-btn.secondary:hover {background:#304158;border-color:#64748b}
html[data-admin-theme="dark"] .admin-ui .admin-table th {background:#182333;border-color:#374151;color:#b4becb}
html[data-admin-theme="dark"] .admin-ui .admin-table td {border-color:#374151;color:#d1d5db}
html[data-admin-theme="dark"] .admin-ui .admin-table tbody tr:hover {background:#263548}
html[data-admin-theme="dark"] .admin-ui .table-avatar {background:#143b2b;color:#86efac}
html[data-admin-theme="dark"] .admin-ui .person-cell strong {color:#f9fafb}
html[data-admin-theme="dark"] .admin-ui .person-cell small,
html[data-admin-theme="dark"] .admin-ui .muted {color:#9ca3af}
html[data-admin-theme="dark"] .admin-ui .status-badge.emerald {background:#143b2b;border-color:#23593c;color:#86efac}
html[data-admin-theme="dark"] .admin-ui .status-badge.amber {background:#3b3020;border-color:#5f4b23;color:#fbbf24}
html[data-admin-theme="dark"] .admin-ui .status-badge.blue {background:#1e3653;border-color:#2f527c;color:#93c5fd}
html[data-admin-theme="dark"] .admin-ui .status-badge.neutral {background:#263548;border-color:#475569;color:#cbd5e1}
html[data-admin-theme="dark"] .admin-ui .role-badge {background:#263548;border-color:#475569;color:#cbd5e1}
html[data-admin-theme="dark"] .admin-ui .count-badge {background:#143b2b;color:#86efac}
html[data-admin-theme="dark"] .admin-ui .action-trigger {color:#86efac}
html[data-admin-theme="dark"] .admin-ui .account-editor {background:#182333;border-color:#374151}
html[data-admin-theme="dark"] .admin-ui .account-editor label,
html[data-admin-theme="dark"] .admin-ui .field-help,
html[data-admin-theme="dark"] .admin-ui .date-field,
html[data-admin-theme="dark"] .admin-ui .empty-state {color:#9ca3af}
html[data-admin-theme="dark"] .admin-ui .empty-state h3 {color:#e5e7eb}
html[data-admin-theme="dark"] .admin-ui .empty-state>.i {color:#86b99a}
html[data-admin-theme="dark"] .admin-ui .report-image {background:#182333}
html[data-admin-theme="dark"] .admin-ui .image-placeholder {color:#a7b8ad}
html[data-admin-theme="dark"] .admin-ui .report-category {color:#86c79a}
html[data-admin-theme="dark"] .admin-ui .report-body h2 {color:#f9fafb}
html[data-admin-theme="dark"] .admin-ui .report-description,
html[data-admin-theme="dark"] .admin-ui .report-meta,
html[data-admin-theme="dark"] .admin-ui .report-details dt {color:#b4becb}
html[data-admin-theme="dark"] .admin-ui .report-details {border-color:#374151}
html[data-admin-theme="dark"] .admin-ui .report-details summary {color:#86efac}
html[data-admin-theme="dark"] .admin-ui .chart-controls select {background:#111827;color:#e5e7eb;border-color:#4b5563}
html[data-admin-theme="dark"] .admin-ui .check-label,
html[data-admin-theme="dark"] .admin-ui .inline-legend {color:#b4becb}
html[data-admin-theme="dark"] .admin-ui .check-label input {accent-color:#22c55e}
html[data-admin-theme="dark"] .admin-ui .chart-tooltip {background:#263548;color:#f9fafb;border:1px solid #475569;box-shadow:0 6px 20px #00000033}
html[data-admin-theme="dark"] .admin-ui .category-row>div:first-child {color:#b4becb}
html[data-admin-theme="dark"] .admin-ui .category-row strong {color:#f9fafb}
html[data-admin-theme="dark"] .admin-ui .category-track {background:#374151}
html[data-admin-theme="dark"] .admin-ui .category-track>span {background:#4ade80}
html[data-admin-theme="dark"] .admin-ui .audit-details summary {color:#86efac}
html[data-admin-theme="dark"] .admin-ui .audit-details pre {background:#111827;color:#e5e7eb;border:1px solid #374151}
html[data-admin-theme="dark"] .admin-ui .admin-pagination,
html[data-admin-theme="dark"] .admin-ui .admin-footer,
html[data-admin-theme="dark"] .admin-ui .admin-footer>span:first-child {color:#9ca3af}
html[data-admin-theme="dark"] .admin-ui .admin-footer {border-color:#374151}
html[data-admin-theme="dark"] .admin-ui .notice {background:#143b2b;border-color:#23593c;color:#86efac}
html[data-admin-theme="dark"] .admin-ui .notice-error {background:#42282e;border-color:#6e3942;color:#fca5a5}
html[data-admin-theme="dark"] .admin-ui .confirm-dialog {background:#1f2937;color:#f9fafb;border-color:#4b5563;box-shadow:0 30px 90px #00000066}
html[data-admin-theme="dark"] .admin-ui .confirm-dialog p {color:#b4becb}
html[data-admin-theme="dark"] .admin-ui .confirm-dialog::backdrop {background:#020617b8}
html[data-admin-theme="dark"] .admin-ui .dialog-symbol {background:#143b2b;border-color:#23593c;color:#86efac}
html[data-admin-theme="dark"] .admin-ui .drawer-backdrop {background:#020617b8}
html[data-admin-theme="dark"] .admin-ui .admin-theme-menu {color:#e5e7eb}
html[data-admin-theme="dark"] .admin-ui .admin-theme-trigger {background:#1f2937;border-color:#4b5563;color:#e5e7eb}
html[data-admin-theme="dark"] .admin-ui .admin-theme-trigger:hover {background:#263548;border-color:#648072}
html[data-admin-theme="dark"] .admin-ui .theme-chevron {color:#b4becb}
html[data-admin-theme="dark"] .admin-ui .admin-theme-popover {background:#1f2937;border-color:#4b5563;box-shadow:0 14px 40px #00000055}
html[data-admin-theme="dark"] .admin-ui .theme-options-fieldset legend {color:#f9fafb}
html[data-admin-theme="dark"] .admin-ui .theme-help,
html[data-admin-theme="dark"] .admin-ui .theme-choice small {color:#b4becb}
html[data-admin-theme="dark"] .admin-ui .theme-choice:hover {background:#263548}
html[data-admin-theme="dark"] .admin-ui .theme-choice:has(input:checked) {background:#143b2b;border-color:#287446}
html[data-admin-theme="dark"] .admin-ui .theme-choice>span {color:#f9fafb}
html[data-admin-theme="dark"] .admin-ui .theme-choice>.i {color:#86efac}
html[data-admin-theme="dark"] .admin-ui .theme-choice input {accent-color:#22c55e;color-scheme:dark}
html[data-admin-theme="dark"] .admin-ui .theme-resolved {color:#b4becb;border-color:#374151}
html[data-admin-theme="dark"] .admin-ui .theme-storage-status {color:#fde68a;background:#3b3020;border-color:#5f4b23}
html[data-admin-theme="dark"] .admin-ui .is-saving::after {border-color:#052e1644;border-top-color:#052e16}
html[data-admin-theme="dark"] .admin-ui .skeleton {background:linear-gradient(90deg,#263548 25%,#374151 50%,#263548 75%);background-size:600px 100%}
html[data-admin-theme="dark"] .admin-ui :focus-visible {outline-color:#4ade80}
html[data-admin-theme="dark"] .admin-ui .skip-link {background:#263548;color:#f9fafb;border:1px solid #4b5563}
html[data-admin-theme="dark"] .admin-ui,
html[data-admin-theme="dark"] .admin-ui * {scrollbar-color:#526179 #111827;scrollbar-width:thin}
html[data-admin-theme="dark"] .admin-ui ::-webkit-scrollbar {width:9px;height:9px}
html[data-admin-theme="dark"] .admin-ui ::-webkit-scrollbar-track {background:#111827}
html[data-admin-theme="dark"] .admin-ui ::-webkit-scrollbar-thumb {background:#526179;border:2px solid #111827;border-radius:6px}
html[data-admin-theme="dark"] .admin-ui ::selection {background:#166534;color:#f9fafb}
.admin-theme-changing .admin-ui :is(.admin-topbar,.admin-main,.metric-card,.panel,.admin-sidebar,.admin-table th,.admin-table td,.admin-theme-trigger,.admin-theme-popover,.confirm-dialog,.admin-btn,.date-pill,.account-editor,.report-image,.search-field,input,select,.notice) {transition:background-color 180ms ease,color 180ms ease,border-color 180ms ease}
.admin-theme-changing .admin-ui {transition:background-color 180ms ease,color 180ms ease}
.admin-theme-changing .admin-ui .admin-sidebar {transition:width 180ms ease,transform 180ms ease,background-color 180ms ease,color 180ms ease}
@keyframes theme-popover-in {from{opacity:0;transform:translateY(-3px)}to{opacity:1;transform:none}}
@media(max-width:800px){.admin-ui .admin-theme-trigger{min-height:44px}.admin-ui .topbar-end{gap:8px}}
@media(max-width:560px){.admin-ui .theme-trigger-label{display:none}.admin-ui .admin-theme-trigger{padding:9px;gap:3px}.admin-ui .admin-theme-popover{right:-8px;width:245px}.admin-ui .theme-choice{min-height:48px}.admin-ui .breadcrumb{max-width:calc(100vw - 190px);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}}
@media(prefers-reduced-motion:reduce){.admin-ui .admin-theme-popover,.admin-ui .theme-chevron,.admin-theme-changing .admin-ui,.admin-theme-changing .admin-ui *{animation:none!important;transition:none!important}}

/* Keep the existing light layout; strengthen small-text contrast. */
html[data-admin-theme="light"] .admin-ui :is(.page-description,.panel-header p,.section-heading p,.subtle-label,.field-help,.report-description,.report-meta,.activity-row p,.activity-row time,.scope-note,.quick-link small,.donut-center span,.chart-legend li,.metric-top,.metric-card p,.empty-state,.empty-state p,.date-field,.check-label,.inline-legend,.admin-pagination,.admin-footer,.admin-footer>span:first-child,.breadcrumb,.live-label,.person-cell small,.muted,.role-badge,.eyebrow,.report-category) {color:#637569}
html[data-admin-theme="light"] .admin-ui .category-row>div:first-child {color:#637569}
html[data-admin-theme="light"] .admin-ui :focus-visible {outline-color:#16683d}

/* /HBK_ADMIN_THEME_V1_STYLES */

```
