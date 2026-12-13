(() => {
  const SCROLL_KEY = 'lr_preserve_scroll';
  let pendingMainInteraction = null;

  const restoreSamePageScroll = () => {
    try {
      const raw = sessionStorage.getItem(SCROLL_KEY);
      if (!raw) return;
      sessionStorage.removeItem(SCROLL_KEY);

      const saved = JSON.parse(raw);
      if (!saved || saved.path !== window.location.pathname) return;
      if (Date.now() - saved.ts > 5000) return;

      if ('scrollRestoration' in history) {
        history.scrollRestoration = 'manual';
      }

      const maxScroll = Math.max(0, document.documentElement.scrollHeight - window.innerHeight);
      const targetY = Math.min(saved.y, maxScroll);

      const root = document.documentElement;
      const prevBehavior = root.style.scrollBehavior;
      root.style.scrollBehavior = 'auto';
      window.scrollTo(0, targetY);
      requestAnimationFrame(() => {
        window.scrollTo(0, targetY);
        root.style.scrollBehavior = prevBehavior;
      });
    } catch {
      // Ignore storage errors in private browsing
    }
  };

  restoreSamePageScroll();

  const markInteraction = (target) => {
    if (!(target instanceof Element)) return;
    if (!target.closest('main')) return;
    if (target.closest('[data-scroll-top]')) return;
    if (target.closest('a, button, select, input[type="submit"], form')) {
      pendingMainInteraction = {
        path: window.location.pathname,
        y: window.scrollY,
        ts: Date.now(),
      };
    }
  };

  document.addEventListener('click', (e) => markInteraction(e.target), true);
  document.addEventListener('change', (e) => markInteraction(e.target), true);
  document.addEventListener('submit', (e) => markInteraction(e.target), true);

  window.addEventListener('beforeunload', () => {
    try {
      if (pendingMainInteraction && Date.now() - pendingMainInteraction.ts < 2000) {
        sessionStorage.setItem(SCROLL_KEY, JSON.stringify(pendingMainInteraction));
      } else {
        sessionStorage.removeItem(SCROLL_KEY);
      }
    } catch {
      // Ignore storage errors in private browsing
    }
  });
})();

window.addEventListener('pageshow', (event) => {
  const navEntries = performance.getEntriesByType('navigation');
  const isBackForward =
    event.persisted ||
    (navEntries.length > 0 && navEntries[0].type === 'back_forward');

  if (isBackForward && document.body.dataset.authenticated === 'true') {
    window.location.reload();
  }
});

document.addEventListener('DOMContentLoaded', () => {
  // 1. Mobile Navigation Toggle & Sliding Active Underline
  const navToggle = document.getElementById('navToggle');
  const navLinks = document.getElementById('navLinks');
  if (navToggle && navLinks) {
    navToggle.addEventListener('click', () => {
      navLinks.classList.toggle('mobile-open');
    });
  }

  const primaryNav = document.querySelector('.top-navbar .nav-links');
  if (primaryNav) {
    const items = Array.from(primaryNav.querySelectorAll('a'));
    const activeItem = primaryNav.querySelector('a.active');

    if (items.length) {
      const indicator = document.createElement('span');
      indicator.className = 'nav-sliding-indicator';
      indicator.setAttribute('aria-hidden', 'true');
      primaryNav.appendChild(indicator);
      primaryNav.classList.add('has-slider');

      const getMetrics = (el) => {
        const navRect = primaryNav.getBoundingClientRect();
        const elRect = el.getBoundingClientRect();
        return {
          left: Math.round((elRect.left - navRect.left) * 100) / 100,
          width: Math.round(elRect.width * 100) / 100,
        };
      };

      const moveIndicator = (metrics, instant = false) => {
        if (!metrics || metrics.width <= 0) {
          indicator.style.opacity = '0';
          return;
        }
        if (instant) {
          indicator.classList.add('no-transition');
        }
        indicator.style.width = `${metrics.width}px`;
        indicator.style.transform = `translateX(${metrics.left}px)`;
        indicator.style.opacity = '1';
        if (instant) {
          void indicator.offsetWidth;
          indicator.classList.remove('no-transition');
        }
      };

      let prevMetrics = null;
      try {
        const raw = sessionStorage.getItem('lr_nav_prev_rect');
        if (raw) {
          prevMetrics = JSON.parse(raw);
          sessionStorage.removeItem('lr_nav_prev_rect');
        }
      } catch {
        prevMetrics = null;
      }

      if (activeItem) {
        const targetMetrics = getMetrics(activeItem);
        if (prevMetrics && prevMetrics.width > 0) {
          moveIndicator(prevMetrics, true);
          requestAnimationFrame(() => moveIndicator(targetMetrics, false));
        } else {
          moveIndicator(targetMetrics, true);
        }
      }

      items.forEach((link) => {
        link.addEventListener('mouseenter', () => {
          moveIndicator(getMetrics(link), false);
        });

        link.addEventListener('click', () => {
          const originEl = activeItem || link;
          try {
            sessionStorage.setItem('lr_nav_prev_rect', JSON.stringify(getMetrics(originEl)));
          } catch {
            // Ignore storage errors in private browsing
          }
          moveIndicator(getMetrics(link), false);
        });
      });

      primaryNav.addEventListener('mouseleave', () => {
        if (activeItem) {
          moveIndicator(getMetrics(activeItem), false);
        } else {
          indicator.style.opacity = '0';
        }
      });

      window.addEventListener('resize', () => {
        if (activeItem) moveIndicator(getMetrics(activeItem), true);
      });

      if (document.fonts && document.fonts.ready) {
        document.fonts.ready.then(() => {
          if (activeItem) moveIndicator(getMetrics(activeItem), true);
        });
      }
    }
  }

  // 2. User Avatar Dropdown Menu
  const userMenuBtn = document.getElementById('userMenuTrigger') || document.getElementById('userMenuBtn');
  const userDropdown = document.getElementById('userDropdown');
  if (userMenuBtn && userDropdown) {
    userMenuBtn.addEventListener('click', (e) => {
      e.stopPropagation();
      userDropdown.classList.toggle('open');
    });
    document.addEventListener('click', () => {
      userDropdown.classList.remove('open');
    });
  }

  // 3. Property Card & Detail Multi-Photo Carousel
  document.querySelectorAll('[data-slider]').forEach((slider) => {
    const slides = slider.querySelectorAll('.card-slide, .slider-slide');
    const dots = slider.querySelectorAll('.slider-dot');
    const prevBtn = slider.querySelector('.slider-prev, [data-slider-prev]');
    const nextBtn = slider.querySelector('.slider-next, [data-slider-next]');
    if (slides.length <= 1) return;

    let idx = 0;
    const showSlide = (n) => {
      idx = (n + slides.length) % slides.length;
      slides.forEach((s, i) => s.classList.toggle('active', i === idx));
      dots.forEach((d, i) => d.classList.toggle('active', i === idx));
    };

    if (prevBtn) prevBtn.addEventListener('click', (e) => { e.preventDefault(); e.stopPropagation(); showSlide(idx - 1); });
    if (nextBtn) nextBtn.addEventListener('click', (e) => { e.preventDefault(); e.stopPropagation(); showSlide(idx + 1); });
  });

  // 4. AJAX Save / Favorite Toggle
  document.querySelectorAll('.js-save-form').forEach((form) => {
    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      const btn = form.querySelector('button');
      const csrf = form.querySelector('input[name="csrfmiddlewaretoken"]').value;
      try {
        const res = await fetch(form.action, {
          method: 'POST',
          headers: {
            'X-CSRFToken': csrf,
            'X-Requested-With': 'XMLHttpRequest',
          },
        });
        if (res.ok) {
          const data = await res.json();
          btn.classList.toggle('saved', data.saved);
          btn.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M20.84 4.61a5.5 5.5 0 0 0-7.78 0L12 5.67l-1.06-1.06a5.5 5.5 0 0 0-7.78 7.78l1.06 1.06L12 21.23l7.78-7.78 1.06-1.06a5.5 5.5 0 0 0 0-7.78z"></path></svg>';
        } else {
          form.submit();
        }
      } catch {
        form.submit();
      }
    });
  });

  // 5. Property Detail Gallery & Lightbox Modal
  const mainPhoto = document.getElementById('detailMainPhoto');
  const thumbs = document.querySelectorAll('.detail-thumb');
  const lightbox = document.getElementById('photoLightbox');
  const lightboxImg = document.getElementById('lightboxImg');
  if (mainPhoto && thumbs.length) {
    thumbs.forEach((t) => {
      t.addEventListener('click', () => {
        mainPhoto.src = t.dataset.full;
        thumbs.forEach((x) => x.classList.remove('active'));
        t.classList.add('active');
      });
    });
  }
  if (mainPhoto && lightbox && lightboxImg) {
    mainPhoto.addEventListener('click', () => {
      lightboxImg.src = mainPhoto.src;
      lightbox.classList.add('open');
    });
    lightbox.addEventListener('click', () => lightbox.classList.remove('open'));
  }

  // 6. Auto-scroll chat thread & Enter-to-send composer
  const chatScroll = document.getElementById('chatScrollArea');
  if (chatScroll) {
    chatScroll.scrollTop = chatScroll.scrollHeight;
  }
  const composerForm = document.getElementById('chatComposerForm');
  if (composerForm) {
    const textarea = composerForm.querySelector('textarea');
    if (textarea) {
      textarea.addEventListener('keydown', (e) => {
        if (e.key === 'Enter' && !e.shiftKey) {
          e.preventDefault();
          if (textarea.value.trim()) {
            composerForm.submit();
          }
        }
      });
    }
  }

  // 7. Live Search Filter in Messages Conversation List
  const convSearchInput = document.getElementById('convSearchInput');
  if (convSearchInput) {
    convSearchInput.addEventListener('input', () => {
      const q = convSearchInput.value.toLowerCase().trim();
      document.querySelectorAll('.msg-conv-item').forEach((item) => {
        const text = item.textContent.toLowerCase();
        item.style.display = text.includes(q) ? 'flex' : 'none';
      });
    });
  }

  // 8. Generic Modal Open / Close Triggers (Voice Call, Video Call, Contact Profile)
  document.querySelectorAll('[data-open-modal]').forEach((btn) => {
    btn.addEventListener('click', () => {
      const target = document.getElementById(btn.dataset.openModal);
      if (target) target.classList.add('open');
    });
  });
  document.querySelectorAll('[data-close-modal]').forEach((btn) => {
    btn.addEventListener('click', () => {
      const modal = btn.closest('.modal-backdrop');
      if (modal) modal.classList.remove('open');
    });
  });
  document.querySelectorAll('.modal-backdrop').forEach((backdrop) => {
    backdrop.addEventListener('click', (e) => {
      if (e.target === backdrop) backdrop.classList.remove('open');
    });
  });

  // 9. Collapsible Sidebar Toggle (persisted in localStorage)
  const appShell = document.getElementById('appShell');
  const sidebarCollapseBtn = document.getElementById('sidebarCollapseBtn');
  const sidebarExpandBtn = document.getElementById('sidebarExpandBtn');
  if (appShell) {
    if (localStorage.getItem('lr_sidebar_collapsed') === '1') {
      appShell.classList.add('sidebar-collapsed');
    }
    const toggleSidebar = () => {
      const collapsed = appShell.classList.toggle('sidebar-collapsed');
      localStorage.setItem('lr_sidebar_collapsed', collapsed ? '1' : '0');
    };
    if (sidebarCollapseBtn) sidebarCollapseBtn.addEventListener('click', toggleSidebar);
    if (sidebarExpandBtn) sidebarExpandBtn.addEventListener('click', toggleSidebar);
  }

  // 10. AJAX Hide / Archive Listing Toggle on Timeline Cards
  document.querySelectorAll('.js-hide-form').forEach((form) => {
    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      const csrf = form.querySelector('input[name="csrfmiddlewaretoken"]').value;
      const card = form.closest('.property-card');
      try {
        const res = await fetch(form.action, {
          method: 'POST',
          headers: {
            'X-CSRFToken': csrf,
            'X-Requested-With': 'XMLHttpRequest',
          },
        });
        if (res.ok) {
          if (card) {
            card.style.transition = 'opacity 0.2s ease, transform 0.2s ease';
            card.style.opacity = '0';
            card.style.transform = 'scale(0.97)';
            setTimeout(() => card.remove(), 210);
          } else {
            window.location.reload();
          }
        } else {
          form.submit();
        }
      } catch {
        form.submit();
      }
    });
  });

  // 11. Strict Numeric-Only & 11-Digit Cap for Mobile Number Fields
  document.querySelectorAll('#id_phone_number, [data-numeric-only="true"]').forEach((phoneInput) => {
    const sanitizeDigits = () => {
      const digitsOnly = phoneInput.value.replace(/\D/g, '').slice(0, 11);
      if (phoneInput.value !== digitsOnly) {
        phoneInput.value = digitsOnly;
      }
    };

    phoneInput.addEventListener('keydown', (e) => {
      if (e.ctrlKey || e.metaKey || e.altKey) return;
      const allowedKeys = [
        'Backspace', 'Delete', 'Tab', 'Escape', 'Enter',
        'ArrowLeft', 'ArrowRight', 'ArrowUp', 'ArrowDown', 'Home', 'End'
      ];
      if (allowedKeys.includes(e.key)) return;

      // Block any non-digit key
      if (!/^[0-9]$/.test(e.key)) {
        e.preventDefault();
        return;
      }

      // Block extra digits once 11 digits are reached (unless replacing selected text)
      const hasSelection = phoneInput.selectionStart !== phoneInput.selectionEnd;
      if (phoneInput.value.length >= 11 && !hasSelection) {
        e.preventDefault();
      }
    });

    phoneInput.addEventListener('input', sanitizeDigits);
    phoneInput.addEventListener('paste', () => {
      setTimeout(sanitizeDigits, 0);
    });

    sanitizeDigits();
  });

  // 12. Real-Time Registration Error Clearing
  const regForm = document.querySelector('.auth-split-card.register-wide form');
  if (regForm) {
    regForm.querySelectorAll('.form-group').forEach((group) => {
      if (group.querySelector('.field-error')) {
        group.classList.add('has-field-error');
      }
      const controls = group.querySelectorAll('input, select, textarea');
      controls.forEach((ctrl) => {
        const clearError = () => {
          group.classList.remove('has-field-error');
          group.querySelectorAll('.field-error').forEach((errEl) => errEl.remove());
        };
        ctrl.addEventListener('input', clearError);
        ctrl.addEventListener('change', clearError);
      });
    });
  }

  // 13. Smooth Auto-Dismiss for Flash Alerts
  document.querySelectorAll('.flash-stack .alert').forEach((alertEl) => {
    setTimeout(() => {
      alertEl.classList.add('alert-hiding');
      setTimeout(() => alertEl.remove(), 260);
    }, 5500);
  });

  // 14. Landing Page Interactive Lucena City Map & Location Popup Cards
  const mapEl = document.getElementById('lucenaLandingMap');
  const mapDataEl = document.getElementById('lucenaMapLocationsData');
  const mapModal = document.getElementById('lucenaMapModal');
  if (mapEl && mapDataEl && typeof L !== 'undefined') {
    let locations = [];
    try {
      locations = JSON.parse(mapDataEl.textContent || '[]');
    } catch {
      locations = [];
    }

    const lucenaCenter = [13.9373, 121.6174];
    const lucenaBounds = L.latLngBounds(
      [13.8850, 121.5550], // Southwest Lucena City
      [13.9950, 121.6750]  // Northeast Lucena City
    );

    const map = L.map(mapEl, {
      center: lucenaCenter,
      zoom: 13,
      minZoom: 12,
      maxZoom: 18,
      maxBounds: lucenaBounds,
      maxBoundsViscosity: 1.0,
      scrollWheelZoom: false,
    });

    L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
      attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors &bull; Lucena City, Quezon',
      maxZoom: 19,
      referrerPolicy: 'strict-origin-when-cross-origin',
    }).addTo(map);

    // Subtle Lucena City focus perimeter
    L.rectangle(lucenaBounds, {
      color: '#B92D4B',
      weight: 1.5,
      opacity: 0.35,
      fill: false,
      dashArray: '6, 6',
      interactive: false,
    }).addTo(map);

    const escapeHtml = (str) => {
      const div = document.createElement('div');
      div.textContent = str == null ? '' : String(str);
      return div.innerHTML;
    };

    const modalTitleEl = document.getElementById('lucenaMapModalTitle');
    const modalCountEl = document.getElementById('lucenaMapModalCount');
    const modalTimelineLink = document.getElementById('lucenaMapModalTimelineLink');
    const modalCardsEl = document.getElementById('lucenaMapModalCards');

    const openLocationPopup = (loc) => {
      if (!mapModal || !modalCardsEl) return;
      if (modalTitleEl) modalTitleEl.textContent = loc.location_name;
      if (modalCountEl) {
        modalCountEl.textContent = `${loc.count} Available ${loc.count === 1 ? 'Space' : 'Spaces'}`;
      }
      if (modalTimelineLink && loc.filter_url) {
        modalTimelineLink.href = loc.filter_url;
      }

      modalCardsEl.classList.toggle('single-card', loc.properties.length === 1);
      modalCardsEl.innerHTML = loc.properties.map((p, idx) => {
        const badgeNum = idx + 1 < 10 ? `0${idx + 1}` : `${idx + 1}`;
        const verifiedHtml = p.landlord_verified
          ? '<span style="color:var(--primary-action);font-weight:800;" title="Verified Lister">&#10003;</span>'
          : '';
        const landmarkHtml = p.landmark
          ? ` &bull; ${escapeHtml(p.landmark)}`
          : '';

        return `
          <article class="property-card lucena-map-prop-card">
            <a href="${escapeHtml(p.detail_url)}" class="card-stretched-link" aria-label="View ${escapeHtml(p.title)}"></a>
            <div class="card-media">
              <span class="card-index-badge">${badgeNum}</span>
              <div class="card-slides" style="display:block;">
                <img
                  src="${escapeHtml(p.image_url)}"
                  onerror="this.onerror=null;this.src='${escapeHtml(p.fallback_image_url)}';"
                  alt="${escapeHtml(p.title)}"
                  class="card-slide active"
                >
              </div>
            </div>
            <div class="card-body">
              <div class="card-meta-top">
                <span class="card-type-label">${escapeHtml(p.property_type)}</span>
                <span class="status-pill status-available">Available</span>
              </div>
              <h3 class="card-title">
                <a href="${escapeHtml(p.detail_url)}">${escapeHtml(p.title)}</a>
              </h3>
              <p class="card-location" style="margin-bottom:0.3rem;">
                ${escapeHtml(p.street_address)}, Brgy. ${escapeHtml(p.barangay)}${landmarkHtml}
              </p>
              <div class="lucena-map-prop-specs">
                <span>${escapeHtml(p.bedrooms)} BR</span>
                <span>&bull;</span>
                <span>${escapeHtml(p.bathrooms)} CR</span>
                <span>&bull;</span>
                <span>${escapeHtml(p.floor_area_sqm)} sqm</span>
              </div>
              <p style="font-size:0.76rem;color:var(--text-secondary);margin:0 0 0.85rem;">
                Listed by <a href="${escapeHtml(p.landlord_url)}" class="card-landlord-link" style="font-weight:700;color:var(--text-primary);">${escapeHtml(p.landlord_name)}</a> ${verifiedHtml}
              </p>
              <div class="card-footer-row">
                <div class="card-price">
                  &#8369;${escapeHtml(p.monthly_rent)} <span>/ month</span>
                </div>
                <div class="card-rating">
                  <span class="star-accent">&#9733;</span> ${escapeHtml(p.average_rating)}
                </div>
              </div>
            </div>
          </article>
        `;
      }).join('');

      mapModal.classList.add('open');
    };

    const markerGroup = L.featureGroup();

    locations.forEach((loc) => {
      const countBadge = loc.count > 1
        ? `<span class="lr-house-count-badge">${loc.count}</span>`
        : '';

      const houseIcon = L.divIcon({
        className: 'lr-leaflet-house-icon',
        iconSize: [44, 44],
        iconAnchor: [22, 22],
        tooltipAnchor: [0, -24],
        html: `
          <div class="lr-house-marker" role="button" tabindex="0" aria-label="${escapeHtml(loc.location_name)} — ${loc.count} available spaces">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
              <path d="M3 10.5L12 3l9 7.5"></path>
              <path d="M5 9.5V20h14V9.5"></path>
              <path d="M9.5 20v-6h5v6"></path>
            </svg>
            ${countBadge}
          </div>
        `,
      });

      const marker = L.marker([loc.lat, loc.lng], { icon: houseIcon });
      marker.bindTooltip(
        `${escapeHtml(loc.location_name)} &bull; ${loc.count} available ${loc.count === 1 ? 'space' : 'spaces'}`,
        { direction: 'top', className: 'lr-map-tooltip', opacity: 1 }
      );

      marker.on('mouseover', () => {
        const el = marker.getElement();
        const inner = el && el.querySelector('.lr-house-marker');
        if (inner) inner.classList.add('is-hovered');
      });

      marker.on('mouseout', () => {
        const el = marker.getElement();
        const inner = el && el.querySelector('.lr-house-marker');
        if (inner) inner.classList.remove('is-hovered');
      });

      marker.on('click', () => {
        openLocationPopup(loc);
      });

      marker.addTo(markerGroup);
    });

    markerGroup.addTo(map);

    const fitLucenaMarkers = () => {
      if (locations.length > 0) {
        map.fitBounds(markerGroup.getBounds().pad(0.25), { maxZoom: 14 });
      } else {
        map.setView(lucenaCenter, 13);
      }
    };

    fitLucenaMarkers();

    const resetBtn = document.getElementById('resetLucenaMapBtn');
    if (resetBtn) {
      resetBtn.addEventListener('click', fitLucenaMarkers);
    }

    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape' && mapModal.classList.contains('open')) {
        mapModal.classList.remove('open');
      }
    });
  }
  
  // 15. Popup-Only Log In & Registration Modal Controller
  const loginModal = document.getElementById('authLoginModal');
  const registerModal = document.getElementById('authRegisterModal');

  if (loginModal || registerModal) {
    const syncBodyScrollLock = () => {
      const anyOpen =
        (loginModal && loginModal.classList.contains('open')) ||
        (registerModal && registerModal.classList.contains('open'));
      document.body.classList.toggle('auth-modal-open', Boolean(anyOpen));
    };

    const setAuthNextUrl = (nextUrl) => {
      if (!nextUrl) return;
      document.querySelectorAll('.js-auth-next-input').forEach((input) => {
        input.value = nextUrl;
      });
    };

    const closeAllAuthModals = () => {
      [loginModal, registerModal].forEach((modal) => {
        if (modal) {
          modal.classList.remove('open');
          modal.setAttribute('aria-hidden', 'true');
        }
      });
      syncBodyScrollLock();
    };

    const openAuthModal = (mode, nextUrl = '') => {
      closeAllAuthModals();
      if (nextUrl) setAuthNextUrl(nextUrl);

      const target = mode === 'register' ? registerModal : loginModal;
      if (!target) return;

      target.classList.add('open');
      target.setAttribute('aria-hidden', 'false');
      syncBodyScrollLock();

      const firstInput = target.querySelector('input:not([type="hidden"]):not([type="radio"])');
      if (firstInput) setTimeout(() => firstInput.focus(), 60);
    };

    // Buttons with data-open-auth="login" or "register"
    document.querySelectorAll('[data-open-auth]').forEach((trigger) => {
      trigger.addEventListener('click', (e) => {
        e.preventDefault();
        const mode = trigger.dataset.openAuth;
        const nextUrl = trigger.dataset.authNext || (window.location.pathname + window.location.search);
        openAuthModal(mode, nextUrl);
      });
    });

    // Intercept any remaining /accounts/login/ or /accounts/register/ links site-wide
    document.querySelectorAll('a[href*="/accounts/login"], a[href*="/accounts/register"]').forEach((link) => {
      link.addEventListener('click', (e) => {
        e.preventDefault();
        const url = new URL(link.href, window.location.origin);
        const mode = url.pathname.includes('/register') ? 'register' : 'login';
        const nextParam = url.searchParams.get('next') || (window.location.pathname + window.location.search);
        openAuthModal(mode, nextParam);
      });
    });

    // Switch between Log In and Create Account inside the popup
    document.querySelectorAll('[data-switch-auth]').forEach((btn) => {
      btn.addEventListener('click', () => {
        openAuthModal(btn.dataset.switchAuth);
      });
    });

    // Close on 'X' button or clicking the blurred dark backdrop
    document.querySelectorAll('[data-close-auth-modal]').forEach((btn) => {
      btn.addEventListener('click', closeAllAuthModals);
    });

    [loginModal, registerModal].forEach((modal) => {
      if (!modal) return;
      modal.addEventListener('click', (e) => {
        if (e.target === modal) closeAllAuthModals();
      });
    });

    // Close on Escape key
    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape') closeAllAuthModals();
    });

    // Auto-open if redirected back with validation errors or ?next=
    if (
      (loginModal && loginModal.dataset.autoOpen === 'true') ||
      (registerModal && registerModal.dataset.autoOpen === 'true')
    ) {
      syncBodyScrollLock();
    }
  }
});
