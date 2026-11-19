document.addEventListener('DOMContentLoaded', function () {
    document.querySelectorAll('[data-card-slider]').forEach((slider) => {
        const track = slider.querySelector('.card-slides');
        const slides = slider.querySelectorAll('.card-slide');
        const dots = slider.querySelectorAll('.mini-dot');
        const prevBtn = slider.querySelector('.mini-slider-btn.prev');
        const nextBtn = slider.querySelector('.mini-slider-btn.next');
        if (!track || slides.length <= 1) return;
        let current = 0;

        function goTo(index) {
            current = (index + slides.length) % slides.length;
            track.style.transform = `translateX(-${current * 100}%)`;
            dots.forEach((d, i) => d.classList.toggle('active', i === current));
        }
        if (prevBtn) prevBtn.addEventListener('click', (e) => { e.preventDefault(); e.stopPropagation(); goTo(current - 1); });
        if (nextBtn) nextBtn.addEventListener('click', (e) => { e.preventDefault(); e.stopPropagation(); goTo(current + 1); });
        dots.forEach((dot, idx) => dot.addEventListener('click', (e) => { e.preventDefault(); e.stopPropagation(); goTo(idx); }));
    });

    const mainGallery = document.getElementById('propertyGallery');
    if (mainGallery) {
        const track = mainGallery.querySelector('.gallery-track');
        const slides = mainGallery.querySelectorAll('.gallery-slide');
        const thumbs = document.querySelectorAll('.gallery-thumb');
        const prevBtn = mainGallery.querySelector('.gallery-nav.prev');
        const nextBtn = mainGallery.querySelector('.gallery-nav.next');
        const counter = document.getElementById('galleryCounter');
        const lightbox = document.getElementById('lightboxModal');
        const lightboxImg = document.getElementById('lightboxImage');
        const lightboxClose = document.getElementById('lightboxClose');
        let idx = 0;

        function updateGallery(newIdx) {
            if (!slides.length) return;
            idx = (newIdx + slides.length) % slides.length;
            track.style.transform = `translateX(-${idx * 100}%)`;
            thumbs.forEach((t, i) => t.classList.toggle('active', i === idx));
            if (counter) counter.textContent = `${idx + 1} / ${slides.length}`;
        }

        if (prevBtn) prevBtn.addEventListener('click', () => updateGallery(idx - 1));
        if (nextBtn) nextBtn.addEventListener('click', () => updateGallery(idx + 1));
        thumbs.forEach((thumb, i) => thumb.addEventListener('click', () => updateGallery(i)));

        document.addEventListener('keydown', (e) => {
            if (lightbox && lightbox.classList.contains('open')) {
                if (e.key === 'Escape') lightbox.classList.remove('open');
                if (e.key === 'ArrowLeft') { updateGallery(idx - 1); lightboxImg.src = slides[idx].querySelector('img').src; }
                if (e.key === 'ArrowRight') { updateGallery(idx + 1); lightboxImg.src = slides[idx].querySelector('img').src; }
                return;
            }
            if (e.key === 'ArrowLeft') updateGallery(idx - 1);
            if (e.key === 'ArrowRight') updateGallery(idx + 1);
        });

        let touchStartX = 0;
        mainGallery.addEventListener('touchstart', (e) => { touchStartX = e.changedTouches[0].screenX; }, { passive: true });
        mainGallery.addEventListener('touchend', (e) => {
            const deltaX = e.changedTouches[0].screenX - touchStartX;
            if (Math.abs(deltaX) > 40) updateGallery(deltaX < 0 ? idx + 1 : idx - 1);
        }, { passive: true });

        slides.forEach((slide) => {
            const img = slide.querySelector('img');
            if (img && lightbox && lightboxImg) {
                img.addEventListener('click', () => { lightboxImg.src = img.src; lightbox.classList.add('open'); });
            }
        });
        if (lightboxClose && lightbox) {
            lightboxClose.addEventListener('click', () => lightbox.classList.remove('open'));
            lightbox.addEventListener('click', (e) => { if (e.target === lightbox) lightbox.classList.remove('open'); });
        }
    }
});
