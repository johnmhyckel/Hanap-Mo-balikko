/* ============================================================
   HanapMo, BalikKo — Shared JavaScript
   ============================================================ */

'use strict';

/* ----------------------------------------------------------
   Skeleton loader
   Hides the skeleton container and reveals real content after
   a short simulated delay.
   Usage: revealAfterSkeleton(skeletonId, realId, delay?, cb?)
---------------------------------------------------------- */
function revealAfterSkeleton(skeletonId, realId, delay, callback) {
  var ms       = (typeof delay === 'number') ? delay : 1100;
  var skeleton = document.getElementById(skeletonId);
  var real     = document.getElementById(realId);
  if (!skeleton || !real) return;

  setTimeout(function () {
    skeleton.style.transition = 'opacity .35s';
    skeleton.style.opacity    = '0';

    setTimeout(function () {
      skeleton.setAttribute('hidden', '');
      skeleton.removeAttribute('aria-busy');

      real.removeAttribute('hidden');
      real.style.opacity    = '0';
      real.style.transition = 'opacity .35s';

      requestAnimationFrame(function () {
        requestAnimationFrame(function () {
          real.style.opacity = '1';
        });
      });

      if (typeof callback === 'function') callback();
    }, 370);
  }, ms);
}

/* ----------------------------------------------------------
   Active nav highlighting
   Marks the sidebar nav item whose href matches the current
   path so the correct item is highlighted on every page load.
   (Flask also sets active_page server-side via {% set %},
   so this is a belt-and-suspenders fallback.)
---------------------------------------------------------- */
(function highlightNav() {
  var path  = window.location.pathname;
  var links = document.querySelectorAll('.nav-item');
  links.forEach(function (link) {
    if (link.getAttribute('href') === path) {
      link.classList.add('active');
    }
  });
})();

/* ----------------------------------------------------------
   Mobile sidebar — open / close
---------------------------------------------------------- */
function toggleSidebar(btn) {
  var sidebar  = document.getElementById('sidebar');
  var overlay  = document.getElementById('sidebar-overlay');
  var expanded = btn.getAttribute('aria-expanded') === 'true';

  if (expanded) {
    closeSidebar();
  } else {
    sidebar.classList.add('open');
    overlay.classList.add('open');
    overlay.removeAttribute('aria-hidden');
    btn.setAttribute('aria-expanded', 'true');
    /* Trap focus inside sidebar while open */
    sidebar.querySelector('a, button').focus();
  }
}

function closeSidebar() {
  var sidebar = document.getElementById('sidebar');
  var overlay = document.getElementById('sidebar-overlay');
  var btn     = document.querySelector('.mobile-menu-btn');
  if (!sidebar) return;

  sidebar.classList.remove('open');
  overlay.classList.remove('open');
  overlay.setAttribute('aria-hidden', 'true');
  if (btn) btn.setAttribute('aria-expanded', 'false');
}

/* Close sidebar on Escape */
document.addEventListener('keydown', function (e) {
  if (e.key === 'Escape') {
    closeSidebar();

    /* Also close match alert */
    var alert = document.getElementById('match-alert');
    if (alert && alert.style.display !== 'none' && alert.style.opacity !== '0') {
      alert.style.transition = 'opacity .3s';
      alert.style.opacity    = '0';
      setTimeout(function () { alert.style.display = 'none'; }, 300);
    }
  }
});

/* ----------------------------------------------------------
   Smooth scroll for anchor links (e.g. #how-it-works)
---------------------------------------------------------- */
document.addEventListener('click', function (e) {
  var a = e.target.closest('a[href^="#"]');
  if (!a) return;
  var target = document.querySelector(a.getAttribute('href'));
  if (!target) return;
  e.preventDefault();
  target.scrollIntoView({ behavior: 'smooth', block: 'start' });
});

/* ----------------------------------------------------------
   Form: prevent double-submit
   Disables the submit button on first click and shows a
   loading state until the server responds (or 6 s timeout).
---------------------------------------------------------- */
(function setupFormSubmit() {
  var forms = document.querySelectorAll('form[method="post"]');
  forms.forEach(function (form) {
    form.addEventListener('submit', function () {
      var btn = form.querySelector('button[type="submit"]');
      if (!btn) return;
      btn.disabled          = true;
      btn.style.opacity     = '0.65';
      btn.style.cursor      = 'not-allowed';
      btn.dataset.original  = btn.innerHTML;
      btn.innerHTML         = '&#9203; Submitting…';

      setTimeout(function () {
        btn.disabled      = false;
        btn.style.opacity = '';
        btn.style.cursor  = '';
        btn.innerHTML     = btn.dataset.original;
      }, 6000);
    });
  });
})();

/* ----------------------------------------------------------
   Toast notification helper
   Usage: showToast('Your message', 'success' | 'error' | 'info')
---------------------------------------------------------- */
function showToast(message, type) {
  type = type || 'info';

  var container = document.getElementById('toast-container');
  if (!container) {
    container = document.createElement('div');
    container.id = 'toast-container';
    container.setAttribute('aria-live', 'polite');
    container.setAttribute('aria-atomic', 'true');
    Object.assign(container.style, {
      position:      'fixed',
      bottom:        '24px',
      right:         '24px',
      display:       'flex',
      flexDirection: 'column',
      gap:           '10px',
      zIndex:        '9999',
      maxWidth:      '340px',
      width:         'calc(100% - 48px)',
    });
    document.body.appendChild(container);
  }

  var icons = {
    success: '&#10003;',
    error:   '&#9888;',
    info:    '&#9432;',
  };
  var colors = {
    success: { bg: '#ecfdf5', border: '#86efac', text: '#166534' },
    error:   { bg: '#fef2f2', border: '#fca5a5', text: '#991b1b' },
    info:    { bg: '#eef3ff', border: '#a5b4fc', text: '#3730a3' },
  };
  var c = colors[type] || colors.info;

  var toast = document.createElement('div');
  toast.setAttribute('role', 'status');
  Object.assign(toast.style, {
    background:   c.bg,
    border:       '1.5px solid ' + c.border,
    color:        c.text,
    borderRadius: '8px',
    padding:      '12px 16px',
    fontSize:     '13px',
    fontWeight:   '600',
    fontFamily:   'Inter, sans-serif',
    display:      'flex',
    alignItems:   'center',
    gap:          '8px',
    boxShadow:    '0 4px 12px rgba(0,0,0,.10)',
    opacity:      '0',
    transform:    'translateY(8px)',
    transition:   'opacity .25s, transform .25s',
  });
  toast.innerHTML = '<span aria-hidden="true">' + (icons[type] || icons.info) + '</span>' + message;
  container.appendChild(toast);

  requestAnimationFrame(function () {
    requestAnimationFrame(function () {
      toast.style.opacity   = '1';
      toast.style.transform = 'translateY(0)';
    });
  });

  setTimeout(function () {
    toast.style.opacity   = '0';
    toast.style.transform = 'translateY(8px)';
    setTimeout(function () { toast.remove(); }, 270);
  }, 3800);
}

/* ----------------------------------------------------------
   Image lazy-load fallback
   Replaces broken images with a styled placeholder so layout
   never breaks when an external URL is unavailable.
---------------------------------------------------------- */
(function setupImgFallback() {
  function attachFallback(img) {
    img.addEventListener('error', function () {
      var ph = document.createElement('div');
      ph.className = 'item-card-img-placeholder';
      ph.setAttribute('aria-hidden', 'true');
      ph.textContent = '🖼';
      img.replaceWith(ph);
    });
  }

  /* Attach to images already in DOM */
  document.querySelectorAll('img.item-card-img').forEach(attachFallback);

  /* Also observe future images added by skeleton reveal */
  if (window.MutationObserver) {
    var observer = new MutationObserver(function (mutations) {
      mutations.forEach(function (m) {
        m.addedNodes.forEach(function (node) {
          if (node.nodeType !== 1) return;
          if (node.matches && node.matches('img.item-card-img')) {
            attachFallback(node);
          }
          node.querySelectorAll && node.querySelectorAll('img.item-card-img').forEach(attachFallback);
        });
      });
    });
    observer.observe(document.body, { childList: true, subtree: true });
  }
})();
