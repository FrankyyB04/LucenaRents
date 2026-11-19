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
});
