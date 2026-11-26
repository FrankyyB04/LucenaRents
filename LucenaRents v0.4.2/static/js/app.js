document.addEventListener('DOMContentLoaded', () => {
  // 1. Mobile Navigation Toggle
  const navToggle = document.getElementById('navToggle');
  const navLinks = document.getElementById('navLinks');
  if (navToggle && navLinks) {
    navToggle.addEventListener('click', () => {
      navLinks.classList.toggle('mobile-open');
    });
  }

  // 2. User Avatar Dropdown Menu
  const userMenuBtn = document.getElementById('userMenuBtn');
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

  // 3. Property Card Multi-Photo Carousel
  document.querySelectorAll('[data-slider]').forEach((slider) => {
    const slides = slider.querySelectorAll('.card-slide');
    const dots = slider.querySelectorAll('.slider-dot');
    const prevBtn = slider.querySelector('.slider-prev');
    const nextBtn = slider.querySelector('.slider-next');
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
          btn.innerHTML = data.saved ? '♥' : '♡';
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
});
