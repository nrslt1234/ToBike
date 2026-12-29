(function () {
  'use strict';

  document.documentElement.classList.remove('no-js');

  /* ---------- Год в подвале ---------- */
  var year = document.getElementById('year');
  if (year) year.textContent = new Date().getFullYear();

  /* ---------- Появление при скролле ---------- */
  var reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  var revealEls = document.querySelectorAll('.reveal');

  if (revealEls.length) {
    if ('IntersectionObserver' in window && !reduceMotion) {
      var io = new IntersectionObserver(function (entries, observer) {
        entries.forEach(function (entry) {
          if (entry.isIntersecting) {
            entry.target.classList.add('is-in');
            observer.unobserve(entry.target);
          }
        });
      }, { threshold: 0.12, rootMargin: '0px 0px -6% 0px' });

      revealEls.forEach(function (el) { io.observe(el); });
    } else {
      revealEls.forEach(function (el) { el.classList.add('is-in'); });
    }
  }

  /* ---------- Уведомления ---------- */
  var toastEl = document.getElementById('toast');
  var toastTimer = null;

  window.tbToast = function (message, type) {
    if (!toastEl) return;
    toastEl.textContent = message;
    toastEl.classList.toggle('is-error', type === 'error');
    toastEl.hidden = false;
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function () {
      toastEl.hidden = true;
    }, 4500);
  };

  window.tbErrorText = function (data, fallback) {
    if (data && typeof data.detail === 'string') return data.detail;
    if (data && Array.isArray(data.detail)) {
      var messages = data.detail.map(function (item) {
        return item && (item.msg || item.message);
      }).filter(Boolean);
      if (messages.length) return messages.join('; ');
    }
    return fallback;
  };

  /* ---------- Поиск и мобильное меню ---------- */
  var searchPanel = document.getElementById('searchPanel');
  var searchInput = document.getElementById('siteSearch');
  var mobileMenu = document.getElementById('mobileMenu');
  var backdrop = document.querySelector('[data-panel-close]');
  var lastFocus = null;

  function closeSearch(restoreFocus) {
    if (!searchPanel || searchPanel.hidden) return;
    searchPanel.hidden = true;
    document.body.classList.remove('is-search-open');
    if (backdrop) backdrop.hidden = true;
    if (restoreFocus && lastFocus && typeof lastFocus.focus === 'function') {
      lastFocus.focus();
    }
  }

  function openSearch(trigger) {
    if (!searchPanel) return;
    if (mobileMenu && !mobileMenu.hidden) closeMenu(false);
    lastFocus = trigger || document.activeElement;
    searchPanel.hidden = false;
    document.body.classList.add('is-search-open');
    if (backdrop) backdrop.hidden = false;
    if (searchInput) searchInput.focus();
  }

  function closeMenu(restoreFocus) {
    if (!mobileMenu || mobileMenu.hidden) return;
    mobileMenu.hidden = true;
    document.body.classList.remove('is-menu-open');
    var openBtn = document.querySelector('[data-menu-open]');
    if (openBtn) openBtn.setAttribute('aria-expanded', 'false');
    if (restoreFocus && lastFocus && typeof lastFocus.focus === 'function') {
      lastFocus.focus();
    }
  }

  function openMenu(trigger) {
    if (!mobileMenu) return;
    if (searchPanel && !searchPanel.hidden) closeSearch(false);
    lastFocus = trigger || document.activeElement;
    mobileMenu.hidden = false;
    document.body.classList.add('is-menu-open');
    var openBtn = document.querySelector('[data-menu-open]');
    if (openBtn) openBtn.setAttribute('aria-expanded', 'true');
    var closeBtn = mobileMenu.querySelector('[data-menu-close]');
    if (closeBtn) closeBtn.focus();
  }

  document.querySelectorAll('[data-search-open]').forEach(function (btn) {
    btn.addEventListener('click', function () { openSearch(btn); });
  });

  document.querySelectorAll('[data-search-close]').forEach(function (btn) {
    btn.addEventListener('click', function () { closeSearch(true); });
  });

  document.querySelectorAll('[data-menu-open]').forEach(function (btn) {
    btn.addEventListener('click', function () { openMenu(btn); });
  });

  document.querySelectorAll('[data-menu-close]').forEach(function (btn) {
    btn.addEventListener('click', function () { closeMenu(true); });
  });

  if (backdrop) {
    backdrop.addEventListener('click', function () { closeSearch(true); });
  }

  document.addEventListener('keydown', function (event) {
    if (event.key !== 'Escape') return;
    if (searchPanel && !searchPanel.hidden) {
      closeSearch(true);
    } else if (mobileMenu && !mobileMenu.hidden) {
      closeMenu(true);
    }
  });

  /* Переход по якорю внутри мобильного меню закрывает его */
  if (mobileMenu) {
    mobileMenu.querySelectorAll('a[href^="#"]').forEach(function (link) {
      link.addEventListener('click', function () { closeMenu(false); });
    });
  }

})();
