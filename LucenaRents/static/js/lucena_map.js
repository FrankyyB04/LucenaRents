document.addEventListener('DOMContentLoaded', () => {
  const mapEl = document.getElementById('lucenaCityMap');
  const dataEl = document.getElementById('lucena-map-locations-data');
  const modalEl = document.getElementById('mapLocationModal');

  if (!mapEl || !dataEl || typeof L === 'undefined') return;

  let locations = [];
  try {
    locations = JSON.parse(dataEl.textContent || '[]');
  } catch {
    locations = [];
  }

  const lucenaCenter = [13.9373, 121.6174];
  const lucenaBounds = L.latLngBounds(
    [13.8850, 121.5550],
    [13.9950, 121.6750]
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

  const subtitleEl = document.getElementById('mapModalSubtitle');
  const titleEl = document.getElementById('mapModalTitle');
  const filterLinkEl = document.getElementById('mapModalFilterLink');
  const cardsGridEl = document.getElementById('mapModalCardsGrid');

  const openLocationModal = (loc) => {
    if (!modalEl || !cardsGridEl) return;

    const countLabel = `${loc.count} Available ${loc.count === 1 ? 'Space' : 'Spaces'}`;
    if (subtitleEl) {
      subtitleEl.textContent = `${loc.location_name.toUpperCase()} • ${countLabel.toUpperCase()}`;
    }
    if (titleEl) {
      titleEl.textContent = `Available Rentals in ${loc.location_name}`;
    }
    if (filterLinkEl && loc.filter_url) {
      filterLinkEl.href = loc.filter_url;
    }

    const props = Array.isArray(loc.properties) ? loc.properties : [];
    cardsGridEl.classList.toggle('single-card', props.length === 1);

    cardsGridEl.innerHTML = props.map((p, idx) => {
      const badgeNum = idx + 1 < 10 ? `0${idx + 1}` : `${idx + 1}`;
      const verifiedHtml = p.landlord_verified
        ? '<span style="color:var(--primary-action);font-weight:800;" title="Verified Lister">&#10003;</span>'
        : '';
      const landmarkHtml = p.landmark ? ` &bull; ${escapeHtml(p.landmark)}` : '';
      const sqmText = p.floor_area_sqm ? `${escapeHtml(p.floor_area_sqm)} sqm` : 'Standard';

      return `
        <article class="property-card lucena-map-prop-card">
          <a href="${escapeHtml(p.detail_url)}" class="card-stretched-link" aria-label="View ${escapeHtml(p.title)}"></a>
          <div class="card-media">
            <span class="card-index-badge">${badgeNum}</span>
            <div class="card-slides">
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
            <p class="card-location" style="margin-bottom:0.35rem;">
              ${escapeHtml(p.street_address)}, Brgy. ${escapeHtml(p.barangay)}${landmarkHtml}
            </p>
            <div class="lucena-map-prop-specs">
              <span>${escapeHtml(p.bedrooms)} BR</span>
              <span>&bull;</span>
              <span>${escapeHtml(p.bathrooms)} CR</span>
              <span>&bull;</span>
              <span>${sqmText}</span>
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

    modalEl.classList.add('open');
    modalEl.setAttribute('aria-hidden', 'false');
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
      openLocationModal(loc);
    });

    marker.addTo(markerGroup);
  });

  markerGroup.addTo(map);

  if (locations.length > 0) {
    map.fitBounds(markerGroup.getBounds().pad(0.25), { maxZoom: 14 });
  } else {
    map.setView(lucenaCenter, 13);
  }

  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape' && modalEl && modalEl.classList.contains('open')) {
      modalEl.classList.remove('open');
      modalEl.setAttribute('aria-hidden', 'true');
    }
  });
});
