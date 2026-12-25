// nim_duilib website - theme, language, navigation, hero preview,
// gallery filter + lightbox, copy buttons, scroll reveal.

(function () {
  'use strict';

  var html = document.documentElement;
  var $ = function (sel, root) { return (root || document).querySelector(sel); };
  var $$ = function (sel, root) { return Array.prototype.slice.call((root || document).querySelectorAll(sel)); };
  var reduceMotion = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  var META = {
    cn: {
      title: 'nim_duilib - 跨平台 C++ 桌面 UI 框架',
      desc: 'nim_duilib 是一款基于 C++20 的跨平台桌面 UI 框架：XML 驱动布局 + Skia 渲染，支持 Windows、Linux、macOS 与 FreeBSD。',
      copyOk: '已复制到剪贴板',
      copyFail: '复制失败，请手动复制',
      langLabel: 'EN',
      langAria: '切换语言',
      themeAria: '切换主题',
      menuAria: '切换菜单'
    },
    en: {
      title: 'nim_duilib - Cross-platform C++ Desktop UI Framework',
      desc: 'nim_duilib is a C++20 cross-platform desktop UI framework with XML-driven layouts and Skia rendering for Windows, Linux, macOS and FreeBSD.',
      copyOk: 'Copied to clipboard',
      copyFail: 'Copy failed — please copy manually',
      langLabel: '中',
      langAria: 'Switch language',
      themeAria: 'Switch theme',
      menuAria: 'Toggle menu'
    }
  };

  function currentLang() {
    return html.getAttribute('data-lang') === 'en' ? 'en' : 'cn';
  }

  /* ------------------------------------------------------------------
     Theme
     ------------------------------------------------------------------ */
  var themeKey = 'nim-theme';

  function applyTheme(theme) {
    html.setAttribute('data-theme', theme);
    var meta = $('meta[name="theme-color"]');
    if (meta) meta.setAttribute('content', theme === 'light' ? '#f5f7fc' : '#070b14');
  }

  function initTheme() {
    var saved = null;
    try { saved = localStorage.getItem(themeKey); } catch (e) { /* ignore */ }
    var theme = saved === 'light' || saved === 'dark'
      ? saved
      : (html.getAttribute('data-theme') || 'dark');
    applyTheme(theme);
  }

  /* ------------------------------------------------------------------
     Language
     ------------------------------------------------------------------ */
  var langKey = 'nim-lang';

  function applyLang(lang) {
    lang = lang === 'en' ? 'en' : 'cn';
    var meta = META[lang];

    html.setAttribute('data-lang', lang);
    html.lang = lang === 'en' ? 'en' : 'zh-CN';

    document.title = meta.title;
    var desc = $('meta[name="description"]');
    if (desc) desc.setAttribute('content', meta.desc);

    var langLabel = $('#lang-label');
    if (langLabel) langLabel.textContent = meta.langLabel;

    var langBtn = $('#lang-toggle');
    if (langBtn) {
      langBtn.setAttribute('aria-label', meta.langAria);
      langBtn.setAttribute('title', meta.langAria);
    }

    var themeBtn = $('#theme-toggle');
    if (themeBtn) {
      themeBtn.setAttribute('aria-label', meta.themeAria);
      themeBtn.setAttribute('title', meta.themeAria);
    }

    var navToggle = $('#nav-toggle');
    if (navToggle) navToggle.setAttribute('aria-label', meta.menuAria);

    $$('[data-cn-href]').forEach(function (a) {
      var href = lang === 'en' ? a.getAttribute('data-en-href') : a.getAttribute('data-cn-href');
      if (href) a.setAttribute('href', href);
    });

    if (lightbox && lightbox.classList.contains('active')) renderLightbox();
  }

  function initLang() {
    var saved = null;
    try { saved = localStorage.getItem(langKey); } catch (e) { /* ignore */ }
    var lang;
    if (saved === 'cn' || saved === 'en') {
      lang = saved;
    } else if (html.getAttribute('data-lang') === 'en' || html.getAttribute('data-lang') === 'cn') {
      lang = html.getAttribute('data-lang');
    } else {
      // /en/ 页面通过 data-default-lang 固定英文，避免爬虫与首次访问看到中文
      var fallback = html.getAttribute('data-default-lang');
      lang = (fallback === 'en' || fallback === 'cn')
        ? fallback
        : ((navigator.language || 'zh').toLowerCase().indexOf('zh') === 0 ? 'cn' : 'en');
    }
    applyLang(lang);
  }

  /* ------------------------------------------------------------------
     Toast
     ------------------------------------------------------------------ */
  var toastEl = $('#toast');
  var toastTimer = null;

  function showToast(message) {
    if (!toastEl) return;
    toastEl.textContent = message;
    toastEl.classList.add('show');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function () {
      toastEl.classList.remove('show');
    }, 1800);
  }

  /* ------------------------------------------------------------------
     Copy buttons
     ------------------------------------------------------------------ */
  function copyText(text) {
    if (navigator.clipboard && window.isSecureContext) {
      return navigator.clipboard.writeText(text).then(function () { return true; }).catch(function () {
        return legacyCopy(text);
      });
    }
    return Promise.resolve(legacyCopy(text));
  }

  function legacyCopy(text) {
    try {
      var ta = document.createElement('textarea');
      ta.value = text;
      ta.setAttribute('readonly', '');
      ta.style.position = 'fixed';
      ta.style.top = '-9999px';
      document.body.appendChild(ta);
      ta.select();
      var ok = document.execCommand('copy');
      document.body.removeChild(ta);
      return ok;
    } catch (e) {
      return false;
    }
  }

  function initCopyButtons() {
    $$('.copy-btn[data-copy]').forEach(function (btn) {
      btn.addEventListener('click', function () {
        var text = btn.getAttribute('data-copy') || '';
        copyText(text).then(function (ok) {
          var lang = currentLang();
          showToast(ok ? META[lang].copyOk : META[lang].copyFail);
          if (ok) {
            btn.classList.add('copied');
            setTimeout(function () { btn.classList.remove('copied'); }, 1600);
          }
        });
      });
    });
  }

  /* ------------------------------------------------------------------
     Mobile navigation + header state + active link
     ------------------------------------------------------------------ */
  var lightbox = null;
  var renderLightbox = function () {};

  function initNavigation() {
    var nav = $('#nav');
    var navToggle = $('#nav-toggle');
    var navLinks = $('#nav-links');
    var toTop = $('#to-top');

    function closeNav() {
      if (!navLinks || !navToggle) return;
      navLinks.classList.remove('open');
      navToggle.classList.remove('active');
      navToggle.setAttribute('aria-expanded', 'false');
    }

    if (navToggle && navLinks) {
      navToggle.addEventListener('click', function () {
        var open = navLinks.classList.toggle('open');
        navToggle.classList.toggle('active', open);
        navToggle.setAttribute('aria-expanded', open ? 'true' : 'false');
      });
      $$('a', navLinks).forEach(function (a) {
        a.addEventListener('click', closeNav);
      });
      document.addEventListener('click', function (e) {
        if (!navLinks.classList.contains('open')) return;
        if (!navLinks.contains(e.target) && !navToggle.contains(e.target)) closeNav();
      });
      document.addEventListener('keydown', function (e) {
        if (e.key === 'Escape') closeNav();
      });
    }

    function onScroll() {
      if (nav) nav.classList.toggle('scrolled', window.scrollY > 8);
      if (toTop) toTop.classList.toggle('show', window.scrollY > 600);
    }

    window.addEventListener('scroll', onScroll, { passive: true });
    onScroll();

    if (toTop) {
      toTop.addEventListener('click', function () {
        window.scrollTo({ top: 0, behavior: reduceMotion ? 'auto' : 'smooth' });
      });
    }

    // Active nav link via IntersectionObserver
    var anchors = $$('#nav-links a[href^="#"]');
    var sections = $$('main section[id]').filter(function (sec) {
      return anchors.some(function (a) { return a.getAttribute('href') === '#' + sec.id; });
    });

    function setActive(id) {
      anchors.forEach(function (a) {
        a.classList.toggle('active', a.getAttribute('href') === '#' + id);
      });
    }

    if ('IntersectionObserver' in window && sections.length) {
      var spy = new IntersectionObserver(function (entries) {
        entries.forEach(function (entry) {
          if (entry.isIntersecting) setActive(entry.target.id);
        });
      }, { rootMargin: '-45% 0px -50% 0px', threshold: 0 });
      sections.forEach(function (sec) { spy.observe(sec); });
    }
  }

  /* ------------------------------------------------------------------
     Hero preview switcher
     ------------------------------------------------------------------ */
  function initHeroPreview() {
    var shots = $$('.hero-shot');
    var tabs = $$('.hero-tab');
    if (!shots.length || !tabs.length) return;

    var index = 0;
    var timer = null;
    var manual = false;

    function setShot(next) {
      index = (next + shots.length) % shots.length;
      shots.forEach(function (img, i) {
        img.classList.toggle('active', i === index);
      });
      tabs.forEach(function (btn, i) {
        var on = i === index;
        btn.classList.toggle('active', on);
        btn.setAttribute('aria-selected', on ? 'true' : 'false');
      });
    }

    function stopAuto() {
      if (timer) {
        clearInterval(timer);
        timer = null;
      }
    }

    function startAuto() {
      if (reduceMotion || manual || timer) return;
      timer = setInterval(function () { setShot(index + 1); }, 6000);
    }

    tabs.forEach(function (btn) {
      btn.addEventListener('click', function () {
        manual = true;
        stopAuto();
        setShot(parseInt(btn.getAttribute('data-shot'), 10) || 0);
      });
    });

    var visual = $('.hero-visual');
    if (visual) {
      visual.addEventListener('mouseenter', stopAuto);
      visual.addEventListener('mouseleave', startAuto);
      visual.addEventListener('focusin', stopAuto);
      visual.addEventListener('focusout', startAuto);
    }

    startAuto();
  }

  /* ------------------------------------------------------------------
     Quick start tabs
     ------------------------------------------------------------------ */
  function initTabs() {
    var buttons = $$('.tab-btn');
    var panels = $$('.tab-panel');
    if (!buttons.length) return;

    buttons.forEach(function (btn) {
      btn.addEventListener('click', function () {
        var tab = btn.getAttribute('data-tab');
        buttons.forEach(function (b) {
          var on = b === btn;
          b.classList.toggle('active', on);
          b.setAttribute('aria-selected', on ? 'true' : 'false');
        });
        panels.forEach(function (p) {
          p.classList.toggle('active', p.getAttribute('data-panel') === tab);
        });
      });
    });
  }

  /* ------------------------------------------------------------------
     Gallery filter + lightbox
     ------------------------------------------------------------------ */
  function initGallery() {
    var shots = $$('#gallery-grid .shot');
    var filters = $$('.filter-btn');
    if (!shots.length) return;

    var activeFilter = 'all';

    function visibleShots() {
      return shots.filter(function (s) { return !s.classList.contains('hide'); });
    }

    function applyFilter(filter) {
      activeFilter = filter;
      filters.forEach(function (btn) {
        var on = btn.getAttribute('data-filter') === filter;
        btn.classList.toggle('active', on);
        btn.setAttribute('aria-pressed', on ? 'true' : 'false');
      });
      shots.forEach(function (shot) {
        var show = filter === 'all' || shot.getAttribute('data-cat') === filter;
        shot.classList.toggle('hide', !show);
      });
    }

    filters.forEach(function (btn) {
      btn.addEventListener('click', function () {
        applyFilter(btn.getAttribute('data-filter') || 'all');
      });
    });

    lightbox = $('#lightbox');
    var lbImg = $('#lightbox-img');
    var lbCaption = $('#lightbox-caption');
    var lbCounter = $('#lightbox-counter');
    var lbClose = $('.lb-close', lightbox);
    var lbPrev = $('.lb-prev', lightbox);
    var lbNext = $('.lb-next', lightbox);
    if (!lightbox || !lbImg) return;

    var list = [];
    var index = 0;
    var trigger = null;

    function captionFor(shot) {
      var lang = currentLang();
      var el = shot.querySelector('.shot-caption .i18n-' + lang);
      if (!el) el = shot.querySelector('.shot-caption > span');
      return el ? el.textContent.trim() : '';
    }

    renderLightbox = function () {
      if (!list.length) return;
      var shot = list[index];
      var img = shot.querySelector('img');
      if (!img) return;
      lbImg.src = img.getAttribute('src');
      lbImg.alt = img.getAttribute('alt') || '';
      if (lbCaption) lbCaption.textContent = captionFor(shot);
      if (lbCounter) lbCounter.textContent = (index + 1) + ' / ' + list.length;
      var multiple = list.length > 1;
      if (lbPrev) lbPrev.style.display = multiple ? '' : 'none';
      if (lbNext) lbNext.style.display = multiple ? '' : 'none';
    };

    function openLightbox(shot) {
      list = visibleShots();
      index = Math.max(0, list.indexOf(shot));
      trigger = shot;
      renderLightbox();
      lightbox.classList.add('active');
      document.body.style.overflow = 'hidden';
      if (lbClose) lbClose.focus();
    }

    function closeLightbox() {
      lightbox.classList.remove('active');
      document.body.style.overflow = '';
      if (trigger && typeof trigger.focus === 'function') trigger.focus();
    }

    function step(delta) {
      if (list.length < 2) return;
      index = (index + delta + list.length) % list.length;
      renderLightbox();
    }

    shots.forEach(function (shot) {
      shot.setAttribute('tabindex', '0');
      shot.setAttribute('role', 'button');
      shot.addEventListener('click', function () { openLightbox(shot); });
      shot.addEventListener('keydown', function (e) {
        if (e.key === 'Enter' || e.key === ' ') {
          e.preventDefault();
          openLightbox(shot);
        }
      });
    });

    if (lbClose) lbClose.addEventListener('click', closeLightbox);
    if (lbPrev) lbPrev.addEventListener('click', function () { step(-1); });
    if (lbNext) lbNext.addEventListener('click', function () { step(1); });

    lightbox.addEventListener('click', function (e) {
      if (e.target === lightbox) closeLightbox();
    });

    document.addEventListener('keydown', function (e) {
      if (!lightbox.classList.contains('active')) return;
      if (e.key === 'Escape') closeLightbox();
      else if (e.key === 'ArrowLeft') step(-1);
      else if (e.key === 'ArrowRight') step(1);
    });
  }

  /* ------------------------------------------------------------------
     Scroll reveal
     ------------------------------------------------------------------ */
  function initReveal() {
    if (reduceMotion || !('IntersectionObserver' in window)) return;

    var selector = '.bento-card, .shot, .platform-card, .doc-card, .faq-item, .stat, .step, .ai-tool, .cmd, .matrix-wrap';
    var items = $$(selector);
    if (!items.length) return;

    items.forEach(function (el, i) {
      el.classList.add('reveal');
      el.style.setProperty('--d', ((i % 6) * 55) + 'ms');
    });

    var io = new IntersectionObserver(function (entries, observer) {
      entries.forEach(function (entry) {
        if (entry.isIntersecting) {
          entry.target.classList.add('in');
          observer.unobserve(entry.target);
        }
      });
    }, { threshold: 0.08, rootMargin: '0px 0px -40px 0px' });

    items.forEach(function (el) { io.observe(el); });
  }

  /* ------------------------------------------------------------------
     Init
     ------------------------------------------------------------------ */
  function init() {
    initTheme();
    initLang();
    initNavigation();
    initHeroPreview();
    initTabs();
    initGallery();
    initCopyButtons();
    initReveal();

    var year = $('#year');
    if (year) year.textContent = String(new Date().getFullYear());

    var themeBtn = $('#theme-toggle');
    if (themeBtn) {
      themeBtn.addEventListener('click', function () {
        var next = html.getAttribute('data-theme') === 'light' ? 'dark' : 'light';
        applyTheme(next);
        try { localStorage.setItem(themeKey, next); } catch (e) { /* ignore */ }
      });
    }

    var langBtn = $('#lang-toggle');
    if (langBtn) {
      langBtn.addEventListener('click', function () {
        var next = currentLang() === 'cn' ? 'en' : 'cn';
        // 本地化页面（/ 与 /en/）由 data-alt-href 声明另一语言的地址：
        // 点击时跳转到对应语言页，语言偏好跟随目标页面，避免同一 URL 出现两套内容。
        var alt = html.getAttribute('data-alt-href');
        if (alt) {
          try { localStorage.setItem(langKey, next); } catch (e) { /* ignore */ }
          window.location.href = alt;
          return;
        }
        applyLang(next);
        try { localStorage.setItem(langKey, next); } catch (e) { /* ignore */ }
      });
    }
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
