// =========================================================================
// CHOLOKA // SHOTA CHOLOKAVA PORTFOLIO — main.js v8 (Sculptural 3D Edition)
// =========================================================================
document.addEventListener('DOMContentLoaded', () => {

  const prefersReducedMotion = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const hasFinePointer = window.matchMedia && window.matchMedia('(pointer: fine)').matches;

  function escHtml(s) {
    if (!s) return '';
    return String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
  }

  async function copyTextSafe(text) {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      try {
        await navigator.clipboard.writeText(text);
        return true;
      } catch (_) {}
    }
    const ta = document.createElement('textarea');
    ta.value = text;
    ta.style.position = 'fixed';
    ta.style.opacity = '0';
    document.body.appendChild(ta);
    ta.select();
    let ok = false;
    try { ok = document.execCommand('copy'); } catch (_) {}
    document.body.removeChild(ta);
    return ok;
  }

  // ─── 1. THEME TOGGLE (LIGHT-FIRST) ───────────────────────────────────
  const html      = document.documentElement;
  const toggleBtn = document.getElementById('themeToggleBtn');
  const iconMoon  = document.getElementById('icon-moon');
  const iconSun   = document.getElementById('icon-sun');

  function applyTheme(t) {
    const isDark = (t === 'dark');
    html.classList.toggle('dark', isDark);
    html.classList.toggle('light', !isDark);
    if (iconMoon) iconMoon.style.display = isDark ? 'none' : '';
    if (iconSun)  iconSun.style.display  = isDark ? '' : 'none';
  }

  applyTheme(localStorage.getItem('portfolio-theme-v6') || 'light');

  if (toggleBtn) {
    toggleBtn.addEventListener('click', () => {
      const next = html.classList.contains('dark') ? 'light' : 'dark';
      localStorage.setItem('portfolio-theme-v6', next);
      applyTheme(next);
    });
  }

  // ─── 2. MOBILE NAVIGATION DRAWER ─────────────────────────────────────
  const mobileBtn    = document.getElementById('mobileMenuBtn');
  const mobileDrawer = document.getElementById('mobileDrawer');
  const mobileIcon   = document.getElementById('mobileMenuIcon');

  function setDrawer(open) {
    if (!mobileDrawer) return;
    mobileDrawer.classList.toggle('open', open);
    if (mobileBtn) mobileBtn.setAttribute('aria-expanded', open ? 'true' : 'false');
    if (mobileIcon) mobileIcon.className = open ? 'fa-solid fa-xmark' : 'fa-solid fa-bars';
  }

  if (mobileBtn && mobileDrawer) {
    mobileBtn.addEventListener('click', () => setDrawer(!mobileDrawer.classList.contains('open')));
    mobileDrawer.querySelectorAll('a, button').forEach(el => {
      el.addEventListener('click', () => setDrawer(false));
    });
  }

  // ─── 3. EMAIL CONTACT MODAL (shota.cholokava17@gmail.com) ────────────
  const emailModal     = document.getElementById('emailModal');
  const closeEmailBtn  = document.getElementById('closeEmailModal');
  const copyEmailBtn   = document.getElementById('copyEmailBtn');
  const copyEmailIcon  = document.getElementById('copyEmailIcon');
  const copyEmailLabel = document.getElementById('copyEmailLabel');

  function openEmailModal() {
    if (!emailModal) return;
    setDrawer(false);
    emailModal.classList.add('open');
    document.body.style.overflow = 'hidden';
  }
  function closeEmailModal() {
    if (!emailModal) return;
    emailModal.classList.remove('open');
    document.body.style.overflow = '';
  }

  document.querySelectorAll('[data-open-email-modal]').forEach(trigger => {
    trigger.addEventListener('click', e => {
      e.preventDefault();
      openEmailModal();
    });
  });

  if (closeEmailBtn) closeEmailBtn.addEventListener('click', closeEmailModal);
  if (emailModal) {
    emailModal.addEventListener('click', e => {
      if (e.target === emailModal) closeEmailModal();
    });
    document.addEventListener('keydown', e => {
      if (e.key === 'Escape' && emailModal.classList.contains('open')) closeEmailModal();
    });
  }

  if (copyEmailBtn) {
    copyEmailBtn.addEventListener('click', async () => {
      const addr = copyEmailBtn.getAttribute('data-email') || 'shota.cholokava17@gmail.com';
      await copyTextSafe(addr);
      if (copyEmailIcon) copyEmailIcon.className = 'fa-solid fa-check';
      if (copyEmailLabel) copyEmailLabel.textContent = 'დაკოპირდა!';
      copyEmailBtn.style.background = 'var(--emerald)';
      setTimeout(() => {
        if (copyEmailIcon) copyEmailIcon.className = 'fa-regular fa-copy';
        if (copyEmailLabel) copyEmailLabel.textContent = 'კოპირება';
        copyEmailBtn.style.background = '';
      }, 2200);
    });
  }

  // ─── 4. CURSOR-TRACKING SPECULAR SHEEN ON BENTO CARDS ────────────────
  document.querySelectorAll('.bento-card').forEach(card => {
    card.addEventListener('mousemove', e => {
      const rect = card.getBoundingClientRect();
      card.style.setProperty('--mx', (e.clientX - rect.left) + 'px');
      card.style.setProperty('--my', (e.clientY - rect.top) + 'px');
    });
  });

  // ─── 5. SMART WIDE-LOGO AUTO-FRAMING ─────────────────────────────────
  function checkBannerAspect(img) {
    if (!img || !img.naturalWidth || !img.naturalHeight) return;
    if ((img.naturalWidth / img.naturalHeight) > 2.05) {
      img.classList.add('is-banner-img');
      const wrap = img.closest('.ambient-media');
      if (wrap) wrap.classList.add('is-banner');
    }
  }
  document.querySelectorAll('.photo-slide-img, .ambient-fg, .activity-card-img > img').forEach(img => {
    if (img.complete) checkBannerAspect(img);
    else img.addEventListener('load', () => checkBannerAspect(img), { once: true });
  });

  // ─── 6. ABOUT SHOWCASE PHOTO CAROUSEL ────────────────────────────────
  const carouselBox = document.getElementById('aboutPhotoCarousel');
  const photoSlides = Array.from(document.querySelectorAll('#aboutPhotoCarousel .photo-slide-img'));
  const photoDots   = Array.from(document.querySelectorAll('.photo-dot-item'));
  const photoPrev   = document.getElementById('photoPrevBtn');
  const photoNext   = document.getElementById('photoNextBtn');
  const photoCap    = document.getElementById('photoCaptionText');
  let photoCurrent  = 0;
  let photoTimer    = null;

  function updatePhotoSlide(idx) {
    if (photoSlides.length === 0) return;
    photoCurrent = (idx + photoSlides.length) % photoSlides.length;
    photoSlides.forEach((s, i) => s.classList.toggle('active', i === photoCurrent));
    photoDots.forEach((d, i) => d.classList.toggle('active', i === photoCurrent));
    if (photoCap && photoSlides[photoCurrent]) {
      const cap = photoSlides[photoCurrent].getAttribute('data-caption') || 'შოთა ჭოლოკავა — STEM, Robotics & ROTECH';
      photoCap.innerHTML = `<i class="fa-solid fa-circle-dot" style="color:var(--accent);font-size:10px;"></i><span>${escHtml(cap)}</span>`;
    }
  }

  function startPhotoAuto() {
    if (photoSlides.length > 1) {
      clearInterval(photoTimer);
      photoTimer = setInterval(() => updatePhotoSlide(photoCurrent + 1), 5200);
    }
  }

  if (photoSlides.length > 1) {
    startPhotoAuto();
    if (photoNext) photoNext.addEventListener('click', () => { updatePhotoSlide(photoCurrent + 1); startPhotoAuto(); });
    if (photoPrev) photoPrev.addEventListener('click', () => { updatePhotoSlide(photoCurrent - 1); startPhotoAuto(); });
    photoDots.forEach((dot, i) => dot.addEventListener('click', () => { updatePhotoSlide(i); startPhotoAuto(); }));
    if (carouselBox) {
      carouselBox.addEventListener('mouseenter', () => clearInterval(photoTimer));
      carouselBox.addEventListener('mouseleave', startPhotoAuto);
    }
  }

  // ─── 7. PORTFOLIO FILTER, SEARCH & LOAD MORE ─────────────────────────
  const filterBtns     = document.querySelectorAll('[data-filter]');
  const actCards       = Array.from(document.querySelectorAll('.activity-card'));
  const searchInput    = document.getElementById('searchInput');
  const loadMoreBtn    = document.getElementById('loadMoreBtn');
  const loadMoreWrap   = document.getElementById('loadMoreWrap');
  const resultsCounter = document.getElementById('resultsCounter');
  const emptyState     = document.getElementById('emptyState');

  let activeFilter = 'all';
  let searchQuery  = '';
  let expandedAll  = false;

  function updatePortfolioView() {
    if (actCards.length === 0) return;
    const isFiltered = (activeFilter !== 'all' || searchQuery.length > 0);
    let matchedTotal = 0;
    let shownCount   = 0;

    actCards.forEach(card => {
      const cat     = card.getAttribute('data-category') || '';
      const title   = (card.getAttribute('data-title') || '').toLowerCase();
      const desc    = (card.getAttribute('data-desc') || '').toLowerCase();
      const isExtra = card.getAttribute('data-extra') === 'true';
      const matched = (activeFilter === 'all' || cat === activeFilter) && (!searchQuery || title.includes(searchQuery) || desc.includes(searchQuery));

      if (matched) {
        matchedTotal++;
        if (isFiltered || expandedAll || !isExtra) {
          card.style.display = '';
          shownCount++;
        } else {
          card.style.display = 'none';
        }
      } else {
        card.style.display = 'none';
      }
    });

    if (emptyState) emptyState.style.display = matchedTotal === 0 ? '' : 'none';
    if (loadMoreWrap) loadMoreWrap.style.display = (!isFiltered && !expandedAll && matchedTotal > shownCount) ? '' : 'none';
    if (resultsCounter) {
      resultsCounter.textContent = isFiltered ? `ნაპოვნია ${matchedTotal} ჩანაწერი` : `ნაჩვენებია ${shownCount} / ${matchedTotal}`;
    }
  }

  filterBtns.forEach(btn => {
    btn.addEventListener('click', () => {
      filterBtns.forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
      activeFilter = btn.getAttribute('data-filter') || 'all';
      updatePortfolioView();
    });
  });

  if (searchInput) {
    searchInput.addEventListener('input', e => {
      searchQuery = e.target.value.toLowerCase().trim();
      updatePortfolioView();
    });
  }
  if (loadMoreBtn) {
    loadMoreBtn.addEventListener('click', () => {
      expandedAll = true;
      updatePortfolioView();
    });
  }
  updatePortfolioView();

  // ─── 8. ONLINE NEWSPAPER RUBRIC FILTER & SEARCH (/articles) ──────────
  const rubricBtns      = document.querySelectorAll('[data-article-filter]');
  const articleItems    = Array.from(document.querySelectorAll('.article-searchable'));
  const articleSearch   = document.getElementById('articleSearchInput');
  const articleEmptyMsg = document.getElementById('articleEmptySearch');
  let activeRubric = 'all';
  let articleQuery = '';

  function filterArticles() {
    if (articleItems.length === 0) return;
    let visible = 0;
    articleItems.forEach(item => {
      const rub   = item.getAttribute('data-rubric') || '';
      const title = (item.getAttribute('data-title') || '').toLowerCase();
      const sub   = (item.getAttribute('data-sub') || '').toLowerCase();
      const ok    = (activeRubric === 'all' || rub === activeRubric) && (!articleQuery || title.includes(articleQuery) || sub.includes(articleQuery));
      item.style.display = ok ? '' : 'none';
      if (ok) visible++;
    });
    if (articleEmptyMsg) articleEmptyMsg.style.display = visible === 0 ? '' : 'none';
  }

  rubricBtns.forEach(btn => {
    btn.addEventListener('click', () => {
      rubricBtns.forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
      activeRubric = btn.getAttribute('data-article-filter') || 'all';
      filterArticles();
    });
  });
  if (articleSearch) {
    articleSearch.addEventListener('input', e => {
      articleQuery = e.target.value.toLowerCase().trim();
      filterArticles();
    });
  }

  // ─── 9. ARTICLE READER PROGRESS BAR & COPY LINK ──────────────────────
  const progressBar = document.getElementById('readProgressBar');
  if (progressBar) {
    window.addEventListener('scroll', () => {
      const h = document.documentElement;
      const max = h.scrollHeight - h.clientHeight;
      const pct = max > 0 ? Math.min(100, Math.max(0, (window.scrollY / max) * 100)) : 0;
      progressBar.style.width = pct + '%';
    }, { passive: true });
  }

  const copyArtBtn   = document.getElementById('copyArticleLinkBtn');
  const copyArtLabel = document.getElementById('copyArticleLinkLabel');
  if (copyArtBtn) {
    copyArtBtn.addEventListener('click', async () => {
      await copyTextSafe(window.location.href);
      if (copyArtLabel) copyArtLabel.textContent = 'ბმული დაკოპირდა!';
      setTimeout(() => {
        if (copyArtLabel) copyArtLabel.textContent = 'ბმულის კოპირება';
      }, 2000);
    });
  }

  // ─── 10. LIGHTBOX MODAL ──────────────────────────────────────────────
  const modal    = document.getElementById('lightboxModal');
  const lbImg    = document.getElementById('lightboxImage');
  const lbCap    = document.getElementById('lightboxCaption');
  const btnClose = document.getElementById('closeLightbox');
  const btnPrev  = document.getElementById('prevLightbox');
  const btnNext  = document.getElementById('nextLightbox');

  const thumbs  = Array.from(document.querySelectorAll('.gallery-thumb'));
  const sources = thumbs.map(t => ({
    src: t.getAttribute('data-src') || '',
    cap: t.getAttribute('data-caption') || ''
  }));
  let lbCurrent = 0;

  function openLb(i) {
    if (!modal || sources.length === 0) return;
    lbCurrent = (i + sources.length) % sources.length;
    lbImg.src = sources[lbCurrent].src;
    if (lbCap) {
      lbCap.textContent = sources[lbCurrent].cap;
      lbCap.style.display = sources[lbCurrent].cap ? '' : 'none';
    }
    if (btnPrev) btnPrev.style.display = sources.length > 1 ? '' : 'none';
    if (btnNext) btnNext.style.display = sources.length > 1 ? '' : 'none';
    modal.classList.add('open');
    document.body.style.overflow = 'hidden';
  }
  function closeLb() {
    if (!modal) return;
    modal.classList.remove('open');
    document.body.style.overflow = '';
  }

  thumbs.forEach((t, i) => t.addEventListener('click', () => openLb(i)));
  if (btnClose) btnClose.addEventListener('click', closeLb);
  if (btnPrev)  btnPrev.addEventListener('click', () => openLb(lbCurrent - 1));
  if (btnNext)  btnNext.addEventListener('click', () => openLb(lbCurrent + 1));
  if (modal) {
    modal.addEventListener('click', e => { if (e.target === modal) closeLb(); });
    document.addEventListener('keydown', e => {
      if (!modal.classList.contains('open')) return;
      if (e.key === 'Escape')     closeLb();
      if (e.key === 'ArrowLeft')  openLb(lbCurrent - 1);
      if (e.key === 'ArrowRight') openLb(lbCurrent + 1);
    });
  }

  // ─── 11. CHAT WIDGET ─────────────────────────────────────────────────
  const chatBubble   = document.getElementById('chatBubble');
  const chatPanel    = document.getElementById('chatPanel');
  const chatCloseBtn = document.getElementById('chatCloseBtn');
  const chatIconOpen = document.getElementById('chatIconOpen');
  const chatIconCls  = document.getElementById('chatIconClose');
  const chatSendBtn  = document.getElementById('chatSendBtn');
  const chatMsgInput = document.getElementById('chatMsg');
  const chatMessages = document.getElementById('chatMessages');
  const chatName     = document.getElementById('chatName');
  const chatEmail    = document.getElementById('chatEmail');
  const chatFields   = document.getElementById('chatFields');
  const openChatCta  = document.getElementById('openChatFromCta');

  let chatOpen = false, chatNameSaved = '', chatEmailSaved = '';

  function setChat(open) {
    if (!chatPanel) return;
    chatOpen = open;
    chatPanel.style.display = chatOpen ? 'block' : 'none';
    if (chatIconOpen) chatIconOpen.style.display = chatOpen ? 'none' : '';
    if (chatIconCls)  chatIconCls.style.display  = chatOpen ? '' : 'none';
    if (chatOpen && chatMsgInput) setTimeout(() => chatMsgInput.focus(), 120);
  }

  function addMessage(text, isOut = false, who = '') {
    if (!chatMessages) return;
    const div = document.createElement('div');
    div.className = 'chat-msg ' + (isOut ? 'chat-msg-out' : 'chat-msg-in');
    div.innerHTML = `<div class="chat-bubble-msg">${escHtml(text)}</div>
                     <div class="chat-time">${escHtml(who || (isOut ? 'თქვენ' : 'შოთა'))}</div>`;
    chatMessages.appendChild(div);
    chatMessages.scrollTop = chatMessages.scrollHeight;
  }

  if (chatBubble)   chatBubble.addEventListener('click', () => setChat(!chatOpen));
  if (chatCloseBtn) chatCloseBtn.addEventListener('click', () => setChat(false));
  if (openChatCta)  openChatCta.addEventListener('click', () => setChat(true));

  async function sendChat() {
    if (!chatSendBtn) return;
    const name    = (chatName && chatName.value.trim()) || chatNameSaved;
    const email   = (chatEmail && chatEmail.value.trim()) || chatEmailSaved;
    const message = chatMsgInput ? chatMsgInput.value.trim() : '';

    if (!name) { if (chatName) chatName.focus(); return; }
    if (!email || !email.includes('@')) { if (chatEmail) chatEmail.focus(); return; }
    if (!message) return;

    chatNameSaved = name;
    chatEmailSaved = email;
    if (chatFields) chatFields.style.display = 'none';

    addMessage(message, true, name);
    chatMsgInput.value = '';
    chatSendBtn.disabled = true;

    try {
      const res = await fetch('/contact', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ name, email, message })
      });
      const data = await res.json();
      if (data.ok) {
        addMessage('შეტყობინება წარმატებით გაიგზავნა. პასუხს მალე მიიღებთ მითითებულ ელ-ფოსტაზე.', false);
      } else {
        addMessage('შეცდომა: ' + (data.error || 'ვერ გაიგზავნა.'), false);
        if (chatFields) chatFields.style.display = '';
      }
    } catch {
      addMessage('კავშირის შეცდომა. სცადეთ მოგვიანებით.', false);
      if (chatFields) chatFields.style.display = '';
    } finally {
      chatSendBtn.disabled = false;
    }
  }

  if (chatSendBtn) chatSendBtn.addEventListener('click', sendChat);
  if (chatMsgInput) {
    chatMsgInput.addEventListener('keydown', e => {
      if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); sendChat(); }
    });
  }

  // ─── 12. ACTIVE NAV, SCROLL ELEVATION & REVEAL ───────────────────────
  const path = window.location.pathname;
  document.querySelectorAll('.navbar-nav .nav-link, .mobile-drawer .nav-link').forEach(link => {
    const rawHref  = link.getAttribute('href') || '';
    const hrefPath = rawHref.split('#')[0];
    const hasHash  = rawHref.includes('#');
    if (hrefPath && hrefPath !== '/' && (path === hrefPath || path.startsWith(hrefPath + '/') || (hrefPath === '/articles' && path.startsWith('/article/')))) {
      link.classList.add('active');
    } else if (hrefPath === '/' && path === '/' && !hasHash) {
      link.classList.add('active');
    }
  });

  const nav = document.getElementById('mainNav');
  const siteScrollLine = document.getElementById('siteScrollLine');
  if (nav || siteScrollLine) {
    const onScroll = () => {
      if (nav) nav.classList.toggle('scrolled', window.scrollY > 12);
      if (siteScrollLine) {
        const h = document.documentElement;
        const max = h.scrollHeight - h.clientHeight;
        const pct = max > 0 ? Math.min(100, Math.max(0, (window.scrollY / max) * 100)) : 0;
        siteScrollLine.style.width = pct.toFixed(1) + '%';
      }
    };
    window.addEventListener('scroll', onScroll, { passive: true });
    onScroll();
  }

  const reveals = document.querySelectorAll('.reveal');
  if ('IntersectionObserver' in window && reveals.length > 0) {
    const io = new IntersectionObserver((entries) => {
      entries.forEach(entry => {
        if (entry.isIntersecting) {
          entry.target.classList.add('visible');
          io.unobserve(entry.target);
        }
      });
    }, { threshold: 0.01, rootMargin: '0px 0px 280px 0px' });
    reveals.forEach(el => io.observe(el));
    document.querySelectorAll('a[href*="#"]').forEach(a => {
      a.addEventListener('click', () => reveals.forEach(el => el.classList.add('visible')));
    });
  } else {
    reveals.forEach(el => el.classList.add('visible'));
  }

  // ═════════════════════════════════════════════════════════════════════
  // v8 SCULPTURAL 3D MOTION ENGINES
  // ═════════════════════════════════════════════════════════════════════

  // ─── 13. INTERACTIVE 3D ORBITAL POLYHEDRON CANVAS (#hero3dCanvas) ────
  const heroCanvas = document.getElementById('hero3dCanvas');
  if (heroCanvas && heroCanvas.getContext) {
    const ctx = heroCanvas.getContext('2d');
    const phi = (1 + Math.sqrt(5)) / 2;
    const rawVerts = [
      [-1,  phi, 0], [ 1,  phi, 0], [-1, -phi, 0], [ 1, -phi, 0],
      [ 0, -1,  phi], [ 0,  1,  phi], [ 0, -1, -phi], [ 0,  1, -phi],
      [ phi, 0, -1], [ phi, 0,  1], [-phi, 0, -1], [-phi, 0,  1]
    ];
    const verts = rawVerts.map(([x, y, z]) => {
      const len = Math.hypot(x, y, z) || 1;
      return [x / len, y / len, z / len];
    });
    const edges = [];
    for (let i = 0; i < verts.length; i++) {
      for (let j = i + 1; j < verts.length; j++) {
        const d = Math.hypot(
          verts[i][0] - verts[j][0],
          verts[i][1] - verts[j][1],
          verts[i][2] - verts[j][2]
        );
        if (d < 1.15) edges.push([i, j]);
      }
    }

    // Orbit ring sample points
    const ringPts = [];
    const RING_STEPS = 44;
    for (let i = 0; i < RING_STEPS; i++) {
      const a = (i / RING_STEPS) * Math.PI * 2;
      ringPts.push([Math.cos(a) * 1.46, Math.sin(a) * 0.42, Math.sin(a) * 1.38]);
    }

    let cw = 0, ch = 0;
    let rotX = 0.42, rotY = 0.25, timeT = 0;
    let targetMX = 0, targetMY = 0, currMX = 0, currMY = 0;
    let isHeroVisible = true;
    let rafId = null;

    function resizeCanvas() {
      const rect = heroCanvas.getBoundingClientRect();
      if (!rect.width || !rect.height) return;
      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      cw = rect.width;
      ch = rect.height;
      heroCanvas.width  = Math.round(cw * dpr);
      heroCanvas.height = Math.round(ch * dpr);
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    }

    function project3D(pt, rx, ry, cx, cy, scale) {
      const [x0, y0, z0] = pt;
      const cosY = Math.cos(ry), sinY = Math.sin(ry);
      const x1 = x0 * cosY - z0 * sinY;
      const z1 = x0 * sinY + z0 * cosY;
      const cosX = Math.cos(rx), sinX = Math.sin(rx);
      const y2 = y0 * cosX - z1 * sinX;
      const z2 = y0 * sinX + z1 * cosX;
      const persp = 3.2 / (3.2 - z2 * 0.72);
      return {
        x: cx + x1 * scale * persp,
        y: cy + y2 * scale * persp,
        z: z2,
        p: persp
      };
    }

    function drawFrame() {
      if (!cw || !ch) return;
      ctx.clearRect(0, 0, cw, ch);

      const isDark = html.classList.contains('dark');
      const isNarrow = cw < 960;
      const cx = isNarrow ? cw * 0.80 : cw * 0.56;
      const cy = isNarrow ? ch * 0.22 : ch * 0.46;
      const scale = Math.min(cw, ch) * (isNarrow ? 0.22 : 0.27);

      const rx = rotX + currMY * 0.32;
      const ry = rotY + currMX * 0.42;

      // 1. Subtle architectural orbital ellipse
      ctx.beginPath();
      ringPts.forEach((pt, idx) => {
        const pr = project3D(pt, rx * 0.65 + 0.3, ry * 0.85, cx, cy, scale);
        if (idx === 0) ctx.moveTo(pr.x, pr.y);
        else ctx.lineTo(pr.x, pr.y);
      });
      ctx.closePath();
      ctx.strokeStyle = isDark ? 'rgba(56, 189, 248, 0.16)' : 'rgba(2, 132, 199, 0.13)';
      ctx.lineWidth = 1;
      ctx.setLineDash([4, 6]);
      ctx.stroke();
      ctx.setLineDash([]);

      // 2. Project icosahedron vertices
      const projected = verts.map(v => project3D(v, rx, ry, cx, cy, scale));

      // 3. Draw crystalline wireframe edges with depth-based opacity
      edges.forEach(([a, b]) => {
        const pa = projected[a];
        const pb = projected[b];
        const depth = ((pa.z + pb.z) * 0.5 + 1.2) / 2.4;
        const alpha = (isDark ? 0.09 : 0.06) + Math.max(0, depth) * (isDark ? 0.22 : 0.14);
        ctx.beginPath();
        ctx.moveTo(pa.x, pa.y);
        ctx.lineTo(pb.x, pb.y);
        ctx.strokeStyle = isDark
          ? `rgba(130, 114, 255, ${alpha.toFixed(3)})`
          : `rgba(79, 23, 255, ${alpha.toFixed(3)})`;
        ctx.lineWidth = 1.05;
        ctx.stroke();
      });

      // 4. Glowing telemetry vertex nodes
      projected.forEach((p, idx) => {
        const depth = Math.max(0, (p.z + 1.2) / 2.4);
        const radius = 1.8 + depth * 2.2;
        ctx.beginPath();
        ctx.arc(p.x, p.y, radius, 0, Math.PI * 2);
        const isCyanNode = idx % 3 === 0;
        if (isCyanNode) {
          ctx.fillStyle = isDark
            ? `rgba(56, 189, 248, ${(0.25 + depth * 0.55).toFixed(3)})`
            : `rgba(2, 132, 199, ${(0.18 + depth * 0.42).toFixed(3)})`;
        } else {
          ctx.fillStyle = isDark
            ? `rgba(165, 180, 252, ${(0.22 + depth * 0.52).toFixed(3)})`
            : `rgba(79, 23, 255, ${(0.18 + depth * 0.38).toFixed(3)})`;
        }
        ctx.fill();
      });

      // 5. Two smooth orbiting telemetry nodes on the outer ring
      [timeT * 0.65, timeT * 0.65 + Math.PI].forEach((ang, i) => {
        const orb = [Math.cos(ang) * 1.46, Math.sin(ang) * 0.42, Math.sin(ang) * 1.38];
        const po = project3D(orb, rx * 0.65 + 0.3, ry * 0.85, cx, cy, scale);
        ctx.beginPath();
        ctx.arc(po.x, po.y, i === 0 ? 3.5 : 2.6, 0, Math.PI * 2);
        ctx.fillStyle = i === 0
          ? (isDark ? 'rgba(56, 189, 248, 0.72)' : 'rgba(2, 132, 199, 0.52)')
          : (isDark ? 'rgba(130, 114, 255, 0.68)' : 'rgba(79, 23, 255, 0.48)');
        ctx.fill();
      });
    }

    function tick() {
      if (!isHeroVisible || document.hidden) {
        rafId = null;
        return;
      }
      timeT += 0.012;
      rotY  += 0.0032;
      rotX  += 0.0014;
      currMX += (targetMX - currMX) * 0.05;
      currMY += (targetMY - currMY) * 0.05;
      drawFrame();
      rafId = requestAnimationFrame(tick);
    }

    function startLoop() {
      if (prefersReducedMotion) {
        drawFrame();
        return;
      }
      if (!rafId && isHeroVisible && !document.hidden) {
        rafId = requestAnimationFrame(tick);
      }
    }

    resizeCanvas();
    window.addEventListener('resize', () => { resizeCanvas(); if (prefersReducedMotion) drawFrame(); }, { passive: true });

    if (hasFinePointer && !prefersReducedMotion) {
      const heroSec = heroCanvas.closest('.hero-section') || document;
      heroSec.addEventListener('mousemove', e => {
        const rect = heroCanvas.getBoundingClientRect();
        if (!rect.width || !rect.height) return;
        targetMX = ((e.clientX - rect.left) / rect.width - 0.5) * 2;
        targetMY = ((e.clientY - rect.top) / rect.height - 0.5) * 2;
      }, { passive: true });
    }

    if ('IntersectionObserver' in window) {
      const heroObs = new IntersectionObserver(entries => {
        isHeroVisible = entries[0] ? entries[0].isIntersecting : true;
        if (isHeroVisible) startLoop();
      }, { threshold: 0.01 });
      heroObs.observe(heroCanvas);
    }
    document.addEventListener('visibilitychange', () => {
      if (!document.hidden && isHeroVisible) startLoop();
    });
    startLoop();
  }

  // ─── 14. 3D PERSPECTIVE TILT & SPECULAR GLARE ([data-tilt-3d]) ───────
  if (hasFinePointer && !prefersReducedMotion) {
    document.querySelectorAll('[data-tilt-3d]').forEach(el => {
      const maxTilt = 5.5;
      el.addEventListener('mousemove', e => {
        const rect = el.getBoundingClientRect();
        if (!rect.width || !rect.height) return;
        const px = (e.clientX - rect.left) / rect.width;
        const py = (e.clientY - rect.top) / rect.height;
        const rotY = (px - 0.5) * (maxTilt * 2);
        const rotX = (0.5 - py) * (maxTilt * 2);
        el.style.transform = `rotateX(${rotX.toFixed(2)}deg) rotateY(${rotY.toFixed(2)}deg)`;
        el.style.setProperty('--gx', (px * 100).toFixed(1) + '%');
        el.style.setProperty('--gy', (py * 100).toFixed(1) + '%');
      });
      el.addEventListener('mouseleave', () => {
        el.style.transform = 'rotateX(0deg) rotateY(0deg)';
      });
    });
  }

  // ─── 15. KINETIC ROLE ROTATOR (#heroRoleRotator) ─────────────────────
  const roleRotator = document.getElementById('heroRoleRotator');
  if (roleRotator && !prefersReducedMotion) {
    const rawRoles = (roleRotator.getAttribute('data-roles') || '')
      .split(',')
      .map(r => r.trim())
      .filter(Boolean);

    if (rawRoles.length > 1) {
      let roleIdx = 0;
      setInterval(() => {
        if (document.hidden) return;
        roleRotator.classList.add('out');
        setTimeout(() => {
          roleIdx = (roleIdx + 1) % rawRoles.length;
          roleRotator.textContent = rawRoles[roleIdx];
          roleRotator.classList.remove('out');
          roleRotator.classList.add('in-prep');
          void roleRotator.offsetWidth;
          roleRotator.classList.remove('in-prep');
        }, 340);
      }, 3100);
    }
  }

  // ─── 16. ANIMATED METRIC COUNTERS ([data-count-text]) ────────────────
  const countEls = Array.from(document.querySelectorAll('[data-count-text]'));
  if (countEls.length > 0 && !prefersReducedMotion && 'IntersectionObserver' in window) {
    function runCounter(el) {
      const raw = (el.getAttribute('data-count-text') || el.textContent || '').trim();
      const match = raw.match(/^([^\d]*)(\d+)(.*)$/);
      if (!match) return;
      const prefix = match[1];
      const target = parseInt(match[2], 10);
      const suffix = match[3];
      if (!Number.isFinite(target) || target <= 0) return;

      const startVal = (target >= 1900 && target <= 2100) ? Math.max(0, target - 14) : 0;
      const duration = 1150;
      const t0 = performance.now();

      function step(now) {
        const progress = Math.min(1, (now - t0) / duration);
        const eased = progress === 1 ? 1 : 1 - Math.pow(2, -10 * progress);
        const val = Math.round(startVal + (target - startVal) * eased);
        el.textContent = prefix + val + suffix;
        if (progress < 1) requestAnimationFrame(step);
        else el.textContent = raw;
      }
      requestAnimationFrame(step);
    }

    const countObs = new IntersectionObserver(entries => {
      entries.forEach(entry => {
        if (entry.isIntersecting) {
          runCounter(entry.target);
          countObs.unobserve(entry.target);
        }
      });
    }, { threshold: 0.25 });

    countEls.forEach(el => countObs.observe(el));
  }

  // ─── 17. SUBTLE MAGNETIC CTA HOVER ([data-magnetic]) ─────────────────
  if (hasFinePointer && !prefersReducedMotion) {
    document.querySelectorAll('[data-magnetic]').forEach(btn => {
      btn.addEventListener('mousemove', e => {
        const rect = btn.getBoundingClientRect();
        const dx = ((e.clientX - rect.left) / rect.width - 0.5) * 10;
        const dy = ((e.clientY - rect.top) / rect.height - 0.5) * 8;
        btn.style.transform = `translate3d(${dx.toFixed(1)}px, ${(dy - 1).toFixed(1)}px, 0)`;
      });
      btn.addEventListener('mouseleave', () => {
        btn.style.transform = '';
      });
    });
  }

});
