import { api, ApiError, clearTokens, getApiBase, getTokens, queryString, saveApiBase, saveTokens } from './api.js';

const appRoot = document.querySelector('#app');
const modalRoot = document.querySelector('#modal-root');
const toastRegion = document.querySelector('#toast-region');
const RECENT_KEY = 'smarthome.recent.v1';
const FALLBACK_IMAGE = 'https://images.unsplash.com/photo-1600585154340-be6161a56a0c?auto=format&fit=crop&w=1400&q=85';
const PLACEHOLDER_IMAGE = './assets/home-placeholder.svg';
const state = {
  user: null,
  favorites: new Set(),
  wizard: null,
  mobileMenu: false,
};

const iconPaths = {
  pin: '<path d="M20 10c0 5-8 12-8 12S4 15 4 10a8 8 0 1 1 16 0Z"/><circle cx="12" cy="10" r="2.5"/>',
  bed: '<path d="M3 20v-8h18v8M3 16h18M6 12V7h5a3 3 0 0 1 3 3v2M14 12V9a2 2 0 0 1 2-2h2a3 3 0 0 1 3 3v2"/>',
  bath: '<path d="M4 12h16l-1.2 6.2A2 2 0 0 1 16.8 20H7.2a2 2 0 0 1-2-1.8L4 12ZM6 12V6a2 2 0 0 1 4 0v1M3 12h18M7 20v2m10-2v2"/>',
  area: '<rect x="4" y="4" width="16" height="16" rx="2"/><path d="M9 4v3m4-3v2m4-2v3M4 9h3M4 13h2m-2 4h3"/>',
  heart: '<path d="M20.8 8.7c0 4.2-8.8 10-8.8 10S3.2 12.9 3.2 8.7A4.7 4.7 0 0 1 12 6.2a4.7 4.7 0 0 1 8.8 2.5Z"/>',
  arrow: '<path d="M5 12h14m-6-6 6 6-6 6"/>',
  search: '<circle cx="10.8" cy="10.8" r="6.8"/><path d="m16 16 4 4"/>',
  close: '<path d="m6 6 12 12M18 6 6 18"/>',
  chevron: '<path d="m7 10 5 5 5-5"/>',
  check: '<path d="m5 12 4 4L19 6"/>',
  camera: '<path d="M4 7h3l1.5-2h7L17 7h3v12H4z"/><circle cx="12" cy="13" r="3.5"/>',
  spark: '<path d="m12 3 1.7 5.3L19 10l-5.3 1.7L12 17l-1.7-5.3L5 10l5.3-1.7L12 3ZM19 16l.8 2.2L22 19l-2.2.8L19 22l-.8-2.2L16 19l2.2-.8L19 16Z"/>',
  menu: '<path d="M4 7h16M4 12h16M4 17h16"/>',
  trash: '<path d="M4 7h16m-10 4v6m4-6v6M6 7l1 13h10l1-13M9 7V4h6v3"/>',
  edit: '<path d="m4 16.5-.8 4.3 4.3-.8L20 7.5 16.5 4 4 16.5Z"/><path d="m14.8 5.7 3.5 3.5"/>',
  mail: '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="m4 7 8 6 8-6"/>',
  trend: '<path d="m4 16 5-5 4 3 7-8M15 6h5v5"/>',
  shield: '<path d="M12 3 20 6v5c0 5-3.4 8.6-8 10-4.6-1.4-8-5-8-10V6l8-3Z"/><path d="m9 12 2 2 4-4"/>',
};

function icon(name, size = 18) {
  return `<svg aria-hidden="true" width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">${iconPaths[name] || iconPaths.spark}</svg>`;
}

function escapeHtml(value = '') {
  return String(value).replace(/[&<>"']/g, character => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[character]);
}

function money(value, compact = false) {
  if (value === null || value === undefined || value === '') return 'Not provided';
  const amount = Number(value);
  if (!Number.isFinite(amount)) return 'Not provided';
  return new Intl.NumberFormat('en-US', {
    style: 'currency', currency: 'USD', maximumFractionDigits: 0,
    notation: compact ? 'compact' : 'standard',
  }).format(amount);
}

function imageUrl(image) {
  const source = typeof image === 'string' ? image : image?.image_url;
  if (!source) return PLACEHOLDER_IMAGE;
  return source.startsWith('/') ? `${getApiBase()}${source}` : source;
}

function primaryImage(property) {
  const images = property?.images || [];
  return imageUrl(images.find(image => image.is_primary) || images[0]);
}

function propertyTypeLabel(type = '') {
  return String(type).toLowerCase().replaceAll('_', ' ').replace(/\b\w/g, letter => letter.toUpperCase());
}

function statusLabel(status = '') {
  const label = String(status).toLowerCase();
  return `<span class="status-pill ${escapeHtml(label)}">${escapeHtml(propertyTypeLabel(status))}</span>`;
}

function toast(message, type = 'success') {
  const node = document.createElement('div');
  node.className = `toast ${type}`;
  node.textContent = message;
  toastRegion.append(node);
  window.setTimeout(() => node.remove(), 4200);
}

function errorText(error) {
  if (error instanceof ApiError) return error.message;
  return error?.message || 'Something went wrong. Please try again.';
}

function loadingState(label = 'Loading live listings…') {
  return `<div class="loading-state"><span class="spinner" aria-hidden="true"></span><p>${escapeHtml(label)}</p></div>`;
}

function errorState(message, retry = '') {
  return `<div class="error-state"><div class="state-icon">!</div><h3>We couldn’t load this section</h3><p>${escapeHtml(message)}</p>${retry ? `<button class="button secondary small" type="button" data-action="${escapeHtml(retry)}">Try again</button>` : ''}</div>`;
}

function emptyState(title, message, buttonLabel = '', href = '') {
  return `<div class="empty-state"><div class="state-icon">⌂</div><h3>${escapeHtml(title)}</h3><p>${escapeHtml(message)}</p>${buttonLabel ? `<a class="button secondary small" href="${escapeHtml(href)}">${escapeHtml(buttonLabel)}</a>` : ''}</div>`;
}

function currentRoute() {
  const hash = location.hash.replace(/^#/, '') || '/home';
  const [pathAndAnchor, query = ''] = hash.split('?');
  const [path, anchor = ''] = pathAndAnchor.split('#');
  return { path: path || '/home', anchor, params: new URLSearchParams(query) };
}

function navigate(path) {
  const normalized = path.startsWith('#') ? path : `#${path.startsWith('/') ? path : `/${path}`}`;
  if (location.hash === normalized) renderRoute();
  else location.hash = normalized;
  state.mobileMenu = false;
  document.body.classList.remove('mobile-menu-open');
}

function renderHeader(path) {
  document.querySelectorAll('.main-nav a').forEach(link => {
    const key = link.dataset.nav;
    const active = (key === 'home' && path === '/home')
      || (key === 'properties' && path.startsWith('/properties'))
      || (key === 'sell' && path.startsWith('/sell'));
    link.classList.toggle('active', active);
  });
  const target = document.querySelector('#header-actions');
  if (state.user) {
    const first = state.user.full_name || state.user.username || state.user.email || 'Account';
    target.innerHTML = `<a class="button secondary small" href="#/dashboard">My dashboard</a><div class="user-chip"><span class="avatar">${escapeHtml(first.slice(0, 1).toUpperCase())}</span><span>${escapeHtml(first)}</span></div><button class="text-button" type="button" data-action="logout">Sign out</button>`;
  } else {
    target.innerHTML = '<a class="button secondary small" href="#/login">Log in</a><a class="button small" href="#/register">Get started</a>';
  }
}

async function loadFavorites() {
  if (!state.user) {
    state.favorites = new Set();
    return;
  }
  const favorites = await api('/api/v1/favorites/my');
  state.favorites = new Set(favorites.map(item => Number(item.property_id)));
}

async function loadAllProperties() {
  const first = await api('/api/v1/properties?page=1&page_size=100');
  const all = [...(first.items || [])];
  for (let page = 2; page <= first.total_pages; page += 1) {
    const next = await api(`/api/v1/properties?page=${page}&page_size=100`);
    all.push(...(next.items || []));
  }
  return all;
}

function propertyCard(property, compact = false) {
  const id = Number(property.id);
  const isSaved = state.favorites.has(id);
  return `<article class="property-card">
    <div class="card-photo"><a href="#/property/${id}" aria-label="View ${escapeHtml(property.title)}"><img src="${escapeHtml(primaryImage(property))}" alt="${escapeHtml(property.title)}" loading="lazy" data-fallback="${escapeHtml(PLACEHOLDER_IMAGE)}"></a>
      <span class="photo-tag">${escapeHtml(propertyTypeLabel(property.property_type))}</span>
      <button class="favorite-button ${isSaved ? 'saved' : ''}" type="button" data-action="favorite" data-id="${id}" aria-label="${isSaved ? 'Remove from' : 'Add to'} favorites">${icon('heart', 19)}</button>
    </div>
    <div class="card-body">
      <div class="card-topline"><span>${escapeHtml(property.location || 'Location unavailable')}</span><span class="type-pill">${escapeHtml(property.status || 'AVAILABLE')}</span></div>
      <h3 title="${escapeHtml(property.title)}">${escapeHtml(property.title)}</h3>
      <div class="card-location">${icon('pin', 14)} ${escapeHtml(property.address || property.location || 'Location unavailable')}</div>
      <div class="card-price">${money(property.asking_price, compact)}</div>
      <div class="card-specs"><span>${icon('area', 15)} ${Number(property.surface || 0).toLocaleString()} sq ft</span><span>${icon('bed', 15)} ${Number(property.bedrooms || 0)} beds</span><span>${icon('bath', 15)} ${Number(property.bathrooms || 0)} baths</span></div>
      <div class="card-actions"><a class="button small" href="#/property/${id}">View details</a></div>
    </div>
  </article>`;
}

function heroSearchForm() {
  return `<form id="hero-search" class="hero-search">
    <div class="search-field"><label for="hero-location">Where</label><input id="hero-location" name="location" placeholder="Neighborhood or city" autocomplete="address-level2" /></div>
    <div class="search-field"><label for="hero-type">Property type</label><select id="hero-type" name="property_type"><option value="">Any type</option><option>HOUSE</option><option>APARTMENT</option><option>VILLA</option><option>STUDIO</option><option>PENTHOUSE</option></select></div>
    <div class="search-field"><label for="hero-max-price">Max price</label><select id="hero-max-price" name="max_price"><option value="">Any price</option><option value="200000">$200,000</option><option value="300000">$300,000</option><option value="450000">$450,000</option><option value="650000">$650,000</option></select></div>
    <button class="button" type="submit">${icon('search', 17)} Find a home</button>
  </form>`;
}

async function renderHome() {
  appRoot.innerHTML = `<section class="hero page-wrap"><div class="hero-panel">
    <div class="hero-copy"><p class="eyebrow">A better move starts here</p><h1>Find a place to <em>call yours.</em></h1><p>Explore real homes, compare the details that matter, and make your next move with more clarity.</p>${heroSearchForm()}<div class="hero-trust"><div class="trust-dots"><i></i><i></i><i></i></div><span>Thoughtful tools for your next chapter</span><span class="trust-stars">★★★★★</span></div></div>
    <div class="hero-visual"><img src="https://images.unsplash.com/photo-1600585154340-be6161a56a0c?auto=format&fit=crop&w=1400&q=88" alt="Sunlit modern home framed by a green garden" /><div class="hero-note"><span class="hero-note-mark">${icon('spark', 20)}</span><span><strong>AI price insights</strong><small>A helpful guide for your next move</small></span></div></div>
  </div><div class="stats-strip" id="home-stats"><div class="stat-block"><strong>Checking</strong><span>property listings</span></div><div class="stat-block"><strong>Clear</strong><span>property details</span></div><div class="stat-block"><strong>Informed</strong><span>price decisions</span></div></div></section>
  <section class="section page-wrap"><div class="section-heading"><div><p class="eyebrow">Find your fit</p><h2>Homes to explore</h2><p>Browse current listings and discover the details that make a place feel right.</p></div><a class="link-arrow" href="#/properties">Explore all homes <span>→</span></a></div><div id="home-featured">${loadingState('Loading homes from the HomiQ catalogue…')}</div></section>
  <section class="section page-wrap section-tight"><div class="section-heading"><div><p class="eyebrow">The HomiQ way</p><h2>A clearer path from search to move-in.</h2></div></div><div class="steps-row"><article class="step-card"><div class="step-number">01</div><h3>Explore real listings</h3><p>Browse the live catalogue with useful details, photography, and filters that help narrow your search.</p></article><article class="step-card"><div class="step-number">02</div><h3>Get a price perspective</h3><p>See an indicative model estimate alongside seller pricing and comparable homes when the data is available.</p></article><article class="step-card"><div class="step-number">03</div><h3>Make your next move</h3><p>Save the homes you like, contact a seller, or publish a listing as a HomiQ seller.</p></article></div></section>
  <section class="section page-wrap"><div class="advisor-banner"><div><p class="eyebrow">A little more perspective</p><h2>Make your next move with more confidence.</h2><p>HomiQ’s price advisor compares a listing with its model estimate and similar properties. It’s a useful starting point, not a replacement for a local appraisal.</p><a href="#/properties" class="button">Explore homes</a></div><div class="advisor-art" aria-hidden="true"><div class="advisor-card-mini"><small>PRICE ADVISOR</small><strong>Clearer context</strong><div class="advisor-meter"><i></i></div><small>Model estimate · Comparable listings</small></div></div></div></section>
  <section id="about" class="section page-wrap section-tight"><div class="quote-panel"><span class="avatar">H</span><div><p>HomiQ brings property discovery and indicative pricing into one simple experience. All marketplace listings come from the connected HomiQ backend.</p><small>HomiQ · Real homes, clearer decisions</small></div></div></section>`;

  const featured = document.querySelector('#home-featured');
  try {
    const [latest, countResult] = await Promise.all([
      api(`/api/v1/properties?${queryString({ page: 1, page_size: 6, status: 'AVAILABLE', sort_by: 'created_at', sort_order: 'desc' })}`),
      api(`/api/v1/properties?${queryString({ page: 1, page_size: 1, status: 'AVAILABLE' })}`),
    ]);
    const items = latest.items || [];
    document.querySelector('#home-stats .stat-block:first-child strong').textContent = Number(countResult.total || 0).toLocaleString();
    featured.innerHTML = items.length
      ? `<div class="property-grid">${items.map(item => propertyCard(item, true)).join('')}</div>`
      : emptyState('No homes listed yet', 'When properties are added to the database, they will appear here.', 'Browse the catalogue', '#/properties');
  } catch (error) {
    const count = document.querySelector('#home-stats .stat-block:first-child strong');
    if (count) count.textContent = 'Unavailable';
    featured.innerHTML = errorState(errorText(error), 'retry-home');
  }
}

function catalogueFilterValues(form) {
  const data = new FormData(form);
  return {
    search: String(data.get('search') || '').trim(),
    location: String(data.get('location') || '').trim(),
    min_price: data.get('min_price'),
    max_price: data.get('max_price'),
    property_type: data.get('property_type'),
    min_bedrooms: data.get('min_bedrooms'),
    min_bathrooms: data.get('min_bathrooms'),
    min_surface: data.get('min_surface'),
    max_surface: data.get('max_surface'),
    sort_by: data.get('sort') === 'price-low' || data.get('sort') === 'price-high' ? 'asking_price' : 'created_at',
    sort_order: data.get('sort') === 'price-low' ? 'asc' : 'desc',
    sort: data.get('sort') || 'newest',
  };
}

function filtersToHash(filters, page = 1) {
  return `#/properties?${queryString({ ...filters, page })}`;
}

function filterForm(filters) {
  const mobileCollapsed = window.matchMedia('(max-width: 720px)').matches;
  return `<form id="catalogue-filter-form" class="filter-panel ${mobileCollapsed ? 'collapsed' : ''}">
    <h3>Filter homes <button class="mobile-filter-toggle" type="button" data-action="toggle-filters" aria-label="Toggle filters" aria-expanded="${!mobileCollapsed}">${icon('chevron', 15)}</button></h3>
    <div class="filter-content">
      <div class="filter-group"><label for="filter-search">Search listings</label><input class="filter-control" id="filter-search" name="search" placeholder="Title or description" value="${escapeHtml(filters.search || '')}" /></div>
      <div class="filter-group"><label for="filter-location">Location</label><input class="filter-control" id="filter-location" name="location" placeholder="City or neighborhood" value="${escapeHtml(filters.location || '')}" /></div>
      <div class="filter-group"><label>Price range</label><div class="range-row"><input class="filter-control" name="min_price" type="number" min="0" placeholder="Min" value="${escapeHtml(filters.min_price || '')}" /><input class="filter-control" name="max_price" type="number" min="0" placeholder="Max" value="${escapeHtml(filters.max_price || '')}" /></div></div>
      <div class="filter-group"><label for="filter-type">Property type</label><select class="filter-control" id="filter-type" name="property_type"><option value="">Any type</option>${['HOUSE','APARTMENT','VILLA','STUDIO','PENTHOUSE'].map(type => `<option value="${type}" ${filters.property_type === type ? 'selected' : ''}>${propertyTypeLabel(type)}</option>`).join('')}</select></div>
      <div class="filter-group"><label for="filter-beds">Bedrooms</label><select class="filter-control" id="filter-beds" name="min_bedrooms"><option value="">Any</option>${[1,2,3,4,5].map(number => `<option value="${number}" ${String(filters.min_bedrooms) === String(number) ? 'selected' : ''}>${number}+ bedrooms</option>`).join('')}</select></div>
      <div class="filter-group"><label for="filter-baths">Bathrooms</label><select class="filter-control" id="filter-baths" name="min_bathrooms"><option value="">Any</option>${[1,2,3,4].map(number => `<option value="${number}" ${String(filters.min_bathrooms) === String(number) ? 'selected' : ''}>${number}+ bathrooms</option>`).join('')}</select><span class="fine-print">Bathroom filtering is applied to live catalogue results in this browser.</span></div>
      <div class="filter-group"><label>Living area (sq ft)</label><div class="range-row"><input class="filter-control" name="min_surface" type="number" min="0" placeholder="Min" value="${escapeHtml(filters.min_surface || '')}" /><input class="filter-control" name="max_surface" type="number" min="0" placeholder="Max" value="${escapeHtml(filters.max_surface || '')}" /></div></div>
      <input type="hidden" name="sort" value="${escapeHtml(filters.sort || 'newest')}" />
      <div class="filter-footer"><button class="button small" type="submit">Apply</button><button class="button secondary small" type="button" data-action="reset-filters">Reset</button></div>
    </div>
  </form>`;
}

function catalogueSort(filters) {
  return `<select id="catalogue-sort" class="sort-control" aria-label="Sort listings"><option value="newest" ${filters.sort === 'newest' ? 'selected' : ''}>Newest first</option><option value="price-low" ${filters.sort === 'price-low' ? 'selected' : ''}>Lowest price</option><option value="price-high" ${filters.sort === 'price-high' ? 'selected' : ''}>Highest price</option></select>`;
}

async function queryCatalogue(filters, page) {
  const pageSize = filters.min_bathrooms ? 100 : 9;
  const params = {
    page: filters.min_bathrooms ? 1 : page,
    page_size: pageSize,
    status: 'AVAILABLE',
    search: filters.search,
    location: filters.location,
    min_price: filters.min_price,
    max_price: filters.max_price,
    property_type: filters.property_type,
    min_bedrooms: filters.min_bedrooms,
    min_surface: filters.min_surface,
    max_surface: filters.max_surface,
    sort_by: filters.sort_by,
    sort_order: filters.sort_order,
  };
  const first = await api(`/api/v1/properties?${queryString(params)}`);
  if (!filters.min_bathrooms) return first;
  let items = [...(first.items || [])];
  for (let current = 2; current <= first.total_pages; current += 1) {
    const next = await api(`/api/v1/properties?${queryString({ ...params, page: current })}`);
    items.push(...(next.items || []));
  }
  items = items.filter(property => Number(property.bathrooms || 0) >= Number(filters.min_bathrooms));
  const pages = Math.max(1, Math.ceil(items.length / 9));
  return { items: items.slice((page - 1) * 9, page * 9), total: items.length, page, page_size: 9, total_pages: pages };
}

function pagination(result, filters) {
  if (result.total_pages <= 1) return '';
  const buttons = [];
  for (let page = 1; page <= result.total_pages; page += 1) {
    if (result.total_pages > 7 && page > 2 && page < result.total_pages - 1 && Math.abs(page - result.page) > 1) {
      if (page === 3 || page === result.total_pages - 2) buttons.push('<span class="muted">…</span>');
      continue;
    }
    buttons.push(`<button type="button" class="page-button ${page === result.page ? 'current' : ''}" data-action="catalogue-page" data-page="${page}" aria-label="Page ${page}" ${page === result.page ? 'aria-current="page"' : ''}>${page}</button>`);
  }
  return `<nav class="pagination" aria-label="Property pages"><button type="button" class="page-button" data-action="catalogue-page" data-page="${Math.max(1, result.page - 1)}" ${result.page <= 1 ? 'disabled' : ''} aria-label="Previous page">‹</button>${buttons.join('')}<button type="button" class="page-button" data-action="catalogue-page" data-page="${Math.min(result.total_pages, result.page + 1)}" ${result.page >= result.total_pages ? 'disabled' : ''} aria-label="Next page">›</button></nav>`;
}

async function renderCatalogue(route) {
  const f = Object.fromEntries(route.params.entries());
  const filters = {
    ...f,
    page: Math.max(1, Number(f.page || 1)),
    sort: f.sort || 'newest',
    sort_by: f.sort === 'price-low' || f.sort === 'price-high' ? 'asking_price' : 'created_at',
    sort_order: f.sort === 'price-low' ? 'asc' : 'desc',
  };
  appRoot.innerHTML = `<section class="page-wrap"><div class="page-header"><p class="eyebrow">The HomiQ collection</p><h1>Find your next home</h1><p>Browse live listings from the connected property database.</p></div><div class="catalogue-layout">${filterForm(filters)}<section aria-label="Property results"><div class="catalogue-toolbar"><span class="result-count" id="catalogue-count">Loading listings…</span>${catalogueSort(filters)}</div><div id="catalogue-results">${loadingState()}</div><div id="catalogue-pages"></div></section></div></section>`;
  try {
    const result = await queryCatalogue(filters, filters.page);
    const results = document.querySelector('#catalogue-results');
    const count = document.querySelector('#catalogue-count');
    if (!results || !count) return;
    count.textContent = `${Number(result.total || 0).toLocaleString()} ${Number(result.total) === 1 ? 'home' : 'homes'} found`;
    results.innerHTML = result.items?.length
      ? `<div class="property-grid">${result.items.map(item => propertyCard(item)).join('')}</div>`
      : emptyState('No homes match those filters', 'Try a wider price range or remove a filter to see more listings.', 'Clear filters', '#/properties');
    document.querySelector('#catalogue-pages').innerHTML = pagination(result, filters);
  } catch (error) {
    const results = document.querySelector('#catalogue-results');
    if (results) results.innerHTML = errorState(errorText(error), 'retry-catalogue');
    const count = document.querySelector('#catalogue-count');
    if (count) count.textContent = 'Listings unavailable';
  }
}

function featureDescription(property) {
  const details = [];
  if (property.year_built) details.push(`Built in ${property.year_built}`);
  if (property.garage_cars !== null && property.garage_cars !== undefined) details.push(`${property.garage_cars} car garage`);
  if (property.has_central_air !== null && property.has_central_air !== undefined) details.push(property.has_central_air ? 'Central air' : 'No central air');
  if (property.total_basement_sf) details.push(`${Number(property.total_basement_sf).toLocaleString()} sq ft basement`);
  if (property.overall_qual) details.push(`Quality ${property.overall_qual}/10`);
  return details.length ? details : ['Property details supplied by the seller'];
}

function galleryMarkup(property) {
  const images = property.images || [];
  if (!images.length) return `<div class="gallery gallery-empty"><figure><img src="${PLACEHOLDER_IMAGE}" alt="No property photos available" /></figure></div>`;
  const shown = images.slice(0, 3);
  return `<div class="gallery">${shown.map((image, index) => `<figure data-action="gallery-open" data-index="${index}"><img src="${escapeHtml(imageUrl(image))}" alt="${escapeHtml(image.caption || `${property.title} photo ${index + 1}`)}" data-fallback="${escapeHtml(PLACEHOLDER_IMAGE)}" /><span class="gallery-count">${index === shown.length - 1 ? `${images.length} photos` : ''}</span></figure>`).join('')}</div>`;
}

function advisorLoading() {
  return `<div class="advisor-box" id="advisor-box"><p class="eyebrow">HomiQ price advisor</p><h3>Checking the listing</h3><p class="fine-print">Comparing the model estimate with available comparable properties…</p><span class="spinner" aria-label="Loading price advisor"></span></div>`;
}

async function renderPropertyDetail(id) {
  appRoot.innerHTML = `<section class="page-wrap property-detail">${loadingState('Loading property details…')}</section>`;
  try {
    const property = await api(`/api/v1/properties/${encodeURIComponent(id)}`);
    state.currentProperty = property;
    rememberRecent(property.id);
    const ownListing = state.user && (Number(state.user.id) === Number(property.owner_id) || state.user.role === 'ADMIN');
    const images = property.images || [];
    appRoot.innerHTML = `<section class="page-wrap property-detail"><div class="breadcrumbs"><a href="#/properties">Homes</a> &nbsp; / &nbsp; ${escapeHtml(propertyTypeLabel(property.property_type))} &nbsp; / &nbsp; ${escapeHtml(property.location)}</div>${galleryMarkup(property)}<div class="detail-layout"><article class="detail-main"><div class="card-topline"><span class="type-pill">${escapeHtml(propertyTypeLabel(property.property_type))}</span>${statusLabel(property.status)}</div><h1>${escapeHtml(property.title)}</h1><div class="detail-location">${icon('pin', 16)} ${escapeHtml(property.address || property.location || 'Location unavailable')}</div><div class="detail-stats"><div class="detail-stat"><strong>${Number(property.bedrooms || 0)}</strong>Bedrooms</div><div class="detail-stat"><strong>${Number(property.bathrooms || 0)}</strong>Bathrooms</div><div class="detail-stat"><strong>${Number(property.surface || 0).toLocaleString()}</strong>Sq ft</div><div class="detail-stat"><strong>${escapeHtml(propertyTypeLabel(property.property_type))}</strong>Home type</div></div><h2>About this home</h2><p class="detail-description">${escapeHtml(property.description || 'The seller has not added a description yet.')}</p><h2>Home features</h2><div class="feature-chips">${featureDescription(property).map(feature => `<span class="feature-chip">${escapeHtml(feature)}</span>`).join('')}</div><h2>Photos</h2><p class="fine-print">${images.length ? `${images.length} photo${images.length === 1 ? '' : 's'} provided for this listing.` : 'No listing photos are available yet.'}</p></article><aside class="detail-aside"><div class="price-box"><span class="detail-price-label">Asking price</span><div class="detail-price">${money(property.asking_price)}</div><div class="ai-price-row"><span>AI estimated price</span><strong>${property.predicted_price ? money(property.predicted_price) : 'Not available'}</strong></div>${ownListing ? '<a class="button secondary" href="#/dashboard">Manage your listing</a>' : `<button class="button" type="button" data-action="contact-seller" data-id="${Number(property.id)}">${icon('mail', 17)} Contact seller</button>`}<p class="fine-print">Seller contact details are shared through a listing enquiry. An AI estimate is indicative only.</p></div><div id="advisor-slot">${advisorLoading()}</div><div class="seller-box"><p class="eyebrow">Listed by</p><strong>HomiQ seller</strong><p class="seller-id">Seller account #${Number(property.owner_id)}</p>${ownListing ? '<span class="fine-print">This is your listing.</span>' : '<span class="fine-print">The API does not currently expose a public seller profile or phone number.</span>'}</div></aside></div></section>`;
    loadAdvisor(property).catch(error => {
      const slot = document.querySelector('#advisor-slot');
      if (slot) slot.innerHTML = `<div class="advisor-box"><p class="eyebrow">HomiQ price advisor</p><h3>Estimate unavailable</h3><p class="fine-print">${escapeHtml(errorText(error))}</p></div>`;
    });
  } catch (error) {
    appRoot.innerHTML = `<section class="page-wrap section">${errorState(errorText(error), 'retry-detail')}</section>`;
    state.lastPropertyId = id;
  }
}

function recentPropertyIds() {
  try {
    const stored = JSON.parse(localStorage.getItem(RECENT_KEY) || '[]');
    return Array.isArray(stored) ? stored.slice(0, 8) : [];
  } catch { return []; }
}

function rememberRecent(id) {
  const recent = recentPropertyIds().filter(value => Number(value) !== Number(id));
  recent.unshift(Number(id));
  localStorage.setItem(RECENT_KEY, JSON.stringify(recent.slice(0, 8)));
}

async function loadAdvisor(property) {
  const result = await api('/api/v1/advisor/evaluate', {
    method: 'POST',
    body: { property_id: property.id, asking_price: property.asking_price, FullBath: Number(property.bathrooms ?? 2) },
  });
  const slot = document.querySelector('#advisor-slot');
  if (!slot) return;
  const evaluationClass = result.evaluation === 'ABOVE_MARKET' ? 'above-market' : result.evaluation === 'BELOW_MARKET' ? 'below-market' : '';
  const features = (result.feature_importance || []).slice(0, 5);
  const maxImportance = Math.max(1, ...features.map(feature => Number(feature.importance || 0)));
  slot.innerHTML = `<div class="advisor-box"><p class="eyebrow">HomiQ price advisor</p><span class="evaluation-badge ${evaluationClass}">${escapeHtml((result.evaluation_label || result.evaluation).toUpperCase())}</span><div class="advisor-stats"><div class="advisor-stat"><small>AI estimate</small><strong>${money(result.predicted_price)}</strong></div><div class="advisor-stat"><small>Similar homes average</small><strong>${result.similar_properties_avg === null ? 'Not available' : money(result.similar_properties_avg)}</strong></div></div><p class="fine-print" style="margin:12px 0 0">Asking price is ${Number(result.price_difference_pct) >= 0 ? '+' : ''}${Number(result.price_difference_pct).toFixed(1)}% vs. the model estimate.</p>${result.recommendation ? `<p class="fine-print">${escapeHtml(result.recommendation)}</p>` : ''}${features.length ? `<div class="divider"></div><strong style="font-size:12px">Factors the model highlighted</strong>${features.map(feature => `<div class="feature-bar"><span title="${escapeHtml(feature.feature)}">${escapeHtml(String(feature.feature).replaceAll('_', ' '))}</span><span class="feature-bar-track"><i style="width:${Math.max(3, Math.min(100, Number(feature.importance || 0) / maxImportance * 100))}%"></i></span><span>${Number(feature.importance || 0).toLocaleString(undefined, { maximumFractionDigits: 0 })}</span></div>`).join('')}<p class="fine-print">SHAP feature importance; values explain this model output, not causation.</p>` : `<p class="fine-print">${result.shap_available ? 'Feature importance is not available for this model output.' : 'Feature importance was not returned by the backend.'}</p>`}<p class="fine-print">${escapeHtml(result.disclaimer || 'Estimate based on the Ames, Iowa housing dataset. Indicative only.')}</p></div>`;
}

function renderAuth(mode = 'login', initialRole = 'BUYER') {
  const registering = mode === 'register';
  appRoot.innerHTML = `<section class="page-wrap form-page"><div class="form-card auth-card"><p class="eyebrow">Welcome to HomiQ</p><h1 style="font-size:34px">${registering ? 'Create your account' : 'Welcome back'}</h1><p>${registering ? 'Save homes, contact sellers, or start sharing a listing.' : 'Sign in to pick up where you left off.'}</p>
    <form id="auth-form" data-mode="${mode}"><div class="form-grid">
      ${registering ? '<div class="form-field full"><label for="auth-name">Full name</label><input class="control" id="auth-name" name="full_name" autocomplete="name" /></div><div class="form-field full"><label for="auth-username">Username <span class="required">*</span></label><input class="control" id="auth-username" name="username" required minlength="3" maxlength="100" autocomplete="username" /></div>' : ''}
      <div class="form-field full"><label for="auth-email">Email address <span class="required">*</span></label><input class="control" id="auth-email" name="email" type="email" required autocomplete="email" /></div>
      <div class="form-field full"><label for="auth-password">Password <span class="required">*</span></label><input class="control" id="auth-password" name="password" type="password" required minlength="${registering ? '6' : '1'}" maxlength="72" autocomplete="${registering ? 'new-password' : 'current-password'}" /></div>
      ${registering ? `<div class="form-field full"><span class="field-label">I’m here as</span><div class="role-select"><label class="role-option"><input type="radio" name="role" value="BUYER" ${initialRole === 'BUYER' ? 'checked' : ''} /> Buyer</label><label class="role-option"><input type="radio" name="role" value="SELLER" ${initialRole === 'SELLER' ? 'checked' : ''} /> Seller</label></div><span class="hint">Administrator access is provisioned separately.</span></div>` : ''}
      <div class="form-field full"><div class="field-error" id="auth-error" role="alert"></div></div>
    </div><div class="form-footer"><button class="button" type="submit">${registering ? 'Create account' : 'Log in'} ${icon('arrow', 16)}</button><span class="fine-print">By continuing, you agree to use estimates as informational only.</span></div></form>
    <div class="auth-links"><a class="link-arrow" href="#/${registering ? 'login' : 'register'}">${registering ? 'Already have an account? Log in' : 'New to HomiQ? Create an account'}</a><a href="#/home" class="text-button">Back to home</a></div>
    ${!registering ? `<details class="demo-account"><summary>Demo sign-in accounts</summary><p>Seller: seller@smarthome.ai · SellerPassword123!</p><p>Buyer: buyer@smarthome.ai · BuyerPassword123!</p><p>Admin: admin@smarthome.ai · AdminPassword123!</p></details>` : ''}
  </div></section>`;
}

function wizardData() {
  if (!state.wizard) state.wizard = { step: 1, data: { property_type: 'HOUSE' }, images: [], estimate: null, predictionInput: null, error: '' };
  return state.wizard;
}

function wizardProgress(step) {
  const labels = ['Basics', 'Features', 'Photos', 'Price insight', 'Publish'];
  return `<div class="wizard-progress">${labels.map((label, index) => `${index ? '<span class="wizard-line"></span>' : ''}<div class="wizard-node ${step === index + 1 ? 'active' : ''} ${step > index + 1 ? 'done' : ''}"><b>${step > index + 1 ? '✓' : index + 1}</b><span>${label}</span></div>`).join('')}</div>`;
}

function wizardField(name, label, type = 'text', options = {}) {
  const data = wizardData().data;
  const value = data[name] ?? options.value ?? '';
  const required = options.required ? 'required' : '';
  const min = options.min !== undefined ? `min="${options.min}"` : '';
  const max = options.max !== undefined ? `max="${options.max}"` : '';
  const step = options.step ? `step="${options.step}"` : '';
  const placeholder = options.placeholder ? `placeholder="${escapeHtml(options.placeholder)}"` : '';
  if (type === 'select') {
    const choices = options.required ? [{ value: '', label: options.prompt || 'Choose an option' }, ...(options.options || [])] : (options.options || []);
    return `<div class="form-field ${options.full ? 'full' : ''}"><label for="sell-${name}">${escapeHtml(label)}${options.required ? ' <span class="required">*</span>' : ''}</label><select class="control" id="sell-${name}" name="${escapeHtml(name)}" ${required}>${choices.map(item => `<option value="${escapeHtml(item.value)}" ${String(value) === String(item.value) ? 'selected' : ''}>${escapeHtml(item.label)}</option>`).join('')}</select>${options.hint ? `<span class="hint">${escapeHtml(options.hint)}</span>` : ''}</div>`;
  }
  if (type === 'textarea') {
    return `<div class="form-field ${options.full ? 'full' : ''}"><label for="sell-${name}">${escapeHtml(label)}${options.required ? ' <span class="required">*</span>' : ''}</label><textarea class="control" id="sell-${name}" name="${escapeHtml(name)}" ${required} maxlength="${options.maxlength || 5000}" ${placeholder}>${escapeHtml(value)}</textarea></div>`;
  }
  return `<div class="form-field ${options.full ? 'full' : ''}"><label for="sell-${name}">${escapeHtml(label)}${options.required ? ' <span class="required">*</span>' : ''}</label><input class="control" id="sell-${name}" name="${escapeHtml(name)}" type="${type}" value="${escapeHtml(value)}" ${required} ${min} ${max} ${step} ${placeholder} /></div>`;
}

function wizardStepMarkup(wizard) {
  if (wizard.step === 1) return `<h2>Tell us about your home</h2><p>Start with the basics. You can refine everything before publishing.</p><div class="form-grid">${wizardField('title', 'Listing title', 'text', { required: true, full: true, placeholder: 'A bright family home near the park' })}${wizardField('property_type', 'Property type', 'select', { required: true, options: ['HOUSE','APARTMENT','VILLA','STUDIO','PENTHOUSE'].map(value => ({ value, label: propertyTypeLabel(value) })) })}${wizardField('asking_price', 'Your asking price (optional for now)', 'number', { min: 1, step: 1000, placeholder: 'Enter your price in USD' })}${wizardField('location', 'Neighborhood / location', 'text', { required: true, placeholder: 'For model insights, use an Ames neighborhood code' })}${wizardField('address', 'Street address (optional)', 'text', { placeholder: 'Street or area' })}${wizardField('description', 'Description', 'textarea', { full: true, maxlength: 5000, placeholder: 'Tell buyers what makes this home special…' })}</div>`;
  if (wizard.step === 2) return `<h2>Home features</h2><p>These details shape the listing and the price estimate. The model was trained on Ames, Iowa homes.</p><div class="form-grid">${wizardField('surface', 'Living area (sq ft)', 'number', { required: true, min: 200, step: 1 })}${wizardField('bedrooms', 'Bedrooms', 'number', { required: true, min: 0, max: 20, step: 1 })}${wizardField('bathrooms', 'Bathrooms', 'number', { required: true, min: 0, max: 20, step: 1 })}${wizardField('overall_qual', 'Overall quality (1–10)', 'number', { required: true, min: 1, max: 10, step: 1 })}${wizardField('year_built', 'Year built', 'number', { required: true, min: 1872, max: 2026, step: 1 })}${wizardField('garage_cars', 'Garage capacity (cars)', 'number', { required: true, min: 0, max: 5, step: 1 })}${wizardField('lot_area', 'Lot area (sq ft)', 'number', { required: true, min: 1000, step: 1 })}${wizardField('total_basement_sf', 'Basement area (sq ft)', 'number', { required: true, min: 0, step: 1 })}${wizardField('has_central_air', 'Central air', 'select', { required: true, options: [{ value: 'true', label: 'Yes' }, { value: 'false', label: 'No' }] })}${wizardField('kitchen_qual', 'Kitchen quality', 'select', { required: true, options: [{ value: 'TA', label: 'Average' }, { value: 'Gd', label: 'Good' }, { value: 'Ex', label: 'Excellent' }, { value: 'Fa', label: 'Fair' }] })}</div><p class="fine-print" style="margin-top:18px">The listing catalogue uses sq ft and USD because the connected price model is trained on the Ames, Iowa dataset.</p>`;
  if (wizard.step === 3) return `<h2>Add property photos</h2><p>Choose a few clear photos. You can remove any image before publishing.</p><label class="photo-drop" for="sell-photos"><span class="state-icon">${icon('camera', 21)}</span><strong>Choose photos to upload</strong><span>JPEG, PNG, WebP, or GIF · up to 10 MiB per photo</span><input id="sell-photos" type="file" accept="image/jpeg,image/png,image/webp,image/gif" multiple hidden /></label><div class="preview-grid">${wizard.images.map((file, index) => `<div class="preview-item"><img src="${escapeHtml(file.preview)}" alt="Selected property photo ${index + 1}" /><button type="button" data-action="remove-photo" data-index="${index}" aria-label="Remove image">×</button></div>`).join('')}</div><p class="fine-print">Photos upload after the listing is saved. Your files are sent to the HomiQ backend.</p>`;
  if (wizard.step === 4) return `<h2>Get an AI price estimate</h2><p>Request an estimate from the connected Ames housing model. It will not set or change your asking price.</p><div class="notice">The model was trained on Kaggle Ames, Iowa sales. Estimates may not be meaningful for homes in other markets. The endpoint fills model fields not collected here with its built-in Ames baseline values.</div><div class="form-footer"><button class="button" type="button" data-action="estimate-price" ${wizard.estimate ? '' : ''}>${icon('spark', 17)} ${wizard.estimate ? 'Refresh estimate' : 'Estimate my home price'}</button><span class="fine-print">No estimate is shown until the backend returns one.</span></div>${wizard.error ? `<div class="field-error" role="alert">${escapeHtml(wizard.error)}</div>` : ''}${wizard.estimate ? `<div class="estimate-panel"><span class="detail-price-label">Backend model estimate</span><div class="estimate-price">${money(wizard.estimate.predicted_price)}</div><p class="fine-print">The seller controls the asking price. The estimate is a reference only.</p><div class="price-adjust"><button class="button secondary small" type="button" data-action="use-estimate">Use estimate as asking price</button><button class="button secondary small" type="button" data-action="adjust-price" data-delta="5000">+ $5,000</button><button class="button secondary small" type="button" data-action="adjust-price" data-delta="-5000">− $5,000</button></div><div class="form-field" style="margin-top:14px"><label for="wizard-price">Your final asking price</label><input class="control" id="wizard-price" type="number" min="1" step="1000" value="${escapeHtml(wizard.data.asking_price || '')}" placeholder="Set a price independently" /></div></div>` : ''}`;
  return `<h2>Review and publish</h2><p>One last look before your home goes live.</p><div class="profile-card"><div class="profile-meta"><span>Listing</span><strong>${escapeHtml(wizard.data.title || 'Untitled home')}</strong></div><div class="profile-meta"><span>Location</span><strong>${escapeHtml(wizard.data.location || 'Not provided')}</strong></div><div class="profile-meta"><span>Property type</span><strong>${escapeHtml(propertyTypeLabel(wizard.data.property_type))}</strong></div><div class="profile-meta"><span>Asking price</span><strong>${money(wizard.data.asking_price)}</strong></div><div class="profile-meta"><span>Home size</span><strong>${Number(wizard.data.surface || 0).toLocaleString()} sq ft</strong></div><div class="profile-meta"><span>Photos selected</span><strong>${wizard.images.length}</strong></div></div><div class="notice" style="margin-top:18px">Your asking price remains yours. The model estimate is displayed separately and does not set your final price.</div>${wizard.error ? `<div class="field-error" role="alert">${escapeHtml(wizard.error)}</div>` : ''}<div class="form-field" style="max-width:340px;margin-top:18px"><label for="publish-price">Final asking price (USD) <span class="required">*</span></label><input class="control" id="publish-price" name="asking_price" form="sell-step-form" type="number" required min="1" step="1000" value="${escapeHtml(wizard.data.asking_price || '')}" placeholder="Set your asking price" /></div>`;
}

function renderSell() {
  if (!state.user || !['SELLER', 'ADMIN'].includes(state.user.role)) {
    appRoot.innerHTML = `<section class="page-wrap form-page"><div class="form-card"><p class="eyebrow">List with HomiQ</p><h1 style="font-size:36px">${state.user ? 'A seller account is needed' : 'Sign in to publish a home'}</h1><p>${state.user ? 'Your current account is a buyer. Create a seller account to publish property listings.' : 'Log in with a seller account, or create one to start a listing.'}</p><div class="form-actions"><a class="button" href="#/${state.user ? 'register?role=SELLER' : 'login'}">${state.user ? 'Create seller account' : 'Log in'}</a><a class="button secondary" href="#/properties">Browse homes</a></div></div></section>`;
    return;
  }
  const wizard = wizardData();
  appRoot.innerHTML = `<section class="page-wrap form-page"><div class="page-header"><p class="eyebrow">For sellers</p><h1>Share your home with the right buyer.</h1><p>Create a listing in a few simple steps. You choose the price; the AI estimate stays informational.</p></div><div class="form-card">${wizardProgress(wizard.step)}<form id="sell-step-form" novalidate>${wizardStepMarkup(wizard)}<div class="form-footer"><button class="button secondary" type="button" data-action="wizard-back" ${wizard.step === 1 ? 'disabled' : ''}>${wizard.step === 1 ? 'Save draft' : 'Back'}</button><div class="form-actions">${wizard.step < 5 ? `<button class="button" type="submit">${wizard.step === 4 ? 'Continue to publish' : 'Continue'} ${icon('arrow', 16)}</button>` : '<button class="button" type="submit" data-action="publish-listing">Publish listing</button>'}</div></div></form></div></section>`;
  updateWizardPhotoPreviews();
}

function updateWizardPhotoPreviews() {
  const input = document.querySelector('#sell-photos');
  if (!input) return;
  input.addEventListener('change', () => {
    const wizard = wizardData();
    const accepted = Array.from(input.files || []);
    const invalid = accepted.find(file => !['image/jpeg','image/png','image/webp','image/gif'].includes(file.type));
    if (invalid) { toast(`Unsupported photo type: ${invalid.name}`, 'error'); return; }
    const tooLarge = accepted.find(file => file.size > 10 * 1024 * 1024);
    if (tooLarge) { toast(`${tooLarge.name} exceeds 10 MiB.`, 'error'); return; }
    accepted.forEach(file => wizard.images.push({ file, preview: URL.createObjectURL(file) }));
    renderSell();
  }, { once: true });
}

function numberOrNull(value) {
  if (value === '' || value === null || value === undefined) return null;
  const number = Number(value);
  return Number.isFinite(number) ? number : null;
}

function predictionPayload(data) {
  return {
    OverallQual: numberOrNull(data.overall_qual),
    GrLivArea: numberOrNull(data.surface),
    TotalBsmtSF: numberOrNull(data.total_basement_sf),
    YearBuilt: numberOrNull(data.year_built),
    GarageCars: numberOrNull(data.garage_cars),
    FullBath: numberOrNull(data.bathrooms),
    LotArea: numberOrNull(data.lot_area),
    Neighborhood: data.location,
    KitchenQual: data.kitchen_qual,
    CentralAir: data.has_central_air === false || data.has_central_air === 'false' ? 'N' : 'Y',
  };
}

function saveWizardForm(form) {
  const wizard = wizardData();
  for (const [name, value] of new FormData(form).entries()) {
    if (name === 'asking_price' || ['surface','bedrooms','bathrooms','overall_qual','year_built','garage_cars','lot_area','total_basement_sf'].includes(name)) {
      wizard.data[name] = value === '' ? '' : Number(value);
    } else if (name === 'has_central_air') wizard.data[name] = value === 'true';
    else wizard.data[name] = value;
  }
}

async function nextWizardStep(form) {
  const wizard = wizardData();
  if (!form.reportValidity()) return;
  saveWizardForm(form);
  if (wizard.step === 1 && (wizard.data.title?.trim().length < 5 || !wizard.data.location?.trim())) {
    toast('Add a listing title of at least 5 characters and a location to continue.', 'error'); return;
  }
  if (wizard.step === 4) {
    const input = document.querySelector('#wizard-price');
    if (input && input.value !== '') wizard.data.asking_price = Number(input.value);
  }
  wizard.error = '';
  wizard.step = Math.min(5, wizard.step + 1);
  renderSell();
}

async function estimateWizardPrice() {
  const wizard = wizardData();
  wizard.error = '';
  if (wizard.step === 4) {
    const input = document.querySelector('#wizard-price');
    if (input && input.value !== '') wizard.data.asking_price = Number(input.value);
  }
  try {
    const payload = predictionPayload(wizard.data);
    wizard.estimate = await api('/api/v1/predictions/predict', { method: 'POST', body: payload });
    wizard.predictionInput = payload;
    renderSell();
  } catch (error) {
    wizard.error = errorText(error);
    renderSell();
  }
}

async function publishWizardListing() {
  const wizard = wizardData();
  const priceInput = document.querySelector('#publish-price');
  const askingPrice = Number(priceInput?.value || wizard.data.asking_price);
  if (!Number.isFinite(askingPrice) || askingPrice <= 0) {
    wizard.error = 'Enter a final asking price before publishing.';
    renderSell();
    return;
  }
  wizard.data.asking_price = askingPrice;
  wizard.error = '';
  const payload = {
    title: String(wizard.data.title || '').trim(),
    description: wizard.data.description || null,
    property_type: wizard.data.property_type,
    location: String(wizard.data.location || '').trim(),
    address: wizard.data.address || null,
    surface: Number(wizard.data.surface),
    bedrooms: Number(wizard.data.bedrooms),
    bathrooms: Number(wizard.data.bathrooms),
    asking_price: askingPrice,
    overall_qual: numberOrNull(wizard.data.overall_qual),
    year_built: numberOrNull(wizard.data.year_built),
    garage_cars: numberOrNull(wizard.data.garage_cars),
    lot_area: numberOrNull(wizard.data.lot_area),
    has_central_air: wizard.data.has_central_air !== false,
    total_basement_sf: numberOrNull(wizard.data.total_basement_sf) ?? 0,
  };
  try {
    const property = await api('/api/v1/properties', { method: 'POST', body: payload });
    const failedPhotos = [];
    for (let index = 0; index < wizard.images.length; index += 1) {
      const image = wizard.images[index];
      try {
        const form = new FormData();
        form.append('file', image.file);
        await api(`/api/v1/properties/${property.id}/images/upload?${queryString({ caption: `${property.title} · Photo ${index + 1}`, is_primary: index === 0 })}`, { method: 'POST', body: form });
      } catch { failedPhotos.push(image.file.name); }
    }
    if (wizard.predictionInput) {
      try {
        await api('/api/v1/predictions/predict', { method: 'POST', body: { ...wizard.predictionInput, property_id: property.id } });
      } catch { toast('Your home is live. The linked price history could not be saved.', 'error'); }
    }
    wizard.images.forEach(image => URL.revokeObjectURL(image.preview));
    state.wizard = null;
    if (failedPhotos.length) toast(`Your listing is live, but ${failedPhotos.length} photo${failedPhotos.length === 1 ? '' : 's'} could not be uploaded.`, 'error');
    else toast('Your property is now published.', 'success');
    navigate(`/property/${property.id}`);
  } catch (error) {
    wizard.error = errorText(error);
    renderSell();
  }
}

function dashboardTabs(role, current) {
  const links = role === 'SELLER'
    ? [['overview','Overview'],['properties','My properties'],['enquiries','Enquiries'],['profile','Profile']]
    : role === 'ADMIN'
      ? [['overview','Overview'],['properties','Manage properties'],['enquiries','Enquiries'],['profile','Profile']]
      : [['overview','Overview'],['favorites','Saved homes'],['enquiries','My enquiries'],['profile','Profile']];
  return `<nav class="dashboard-tabs" aria-label="Dashboard sections">${links.map(([key,label]) => `<a href="#/dashboard/${key}" class="${current === key ? 'active' : ''}">${escapeHtml(label)}</a>`).join('')}</nav>`;
}

function dashboardMetric(label, value, unavailable = false) {
  return `<div class="metric-card ${unavailable ? 'unavailable' : ''}"><span>${escapeHtml(label)}</span><strong>${unavailable ? 'Unavailable' : escapeHtml(value)}</strong>${unavailable ? '<small class="fine-print">No matching backend endpoint</small>' : ''}</div>`;
}

function propertyTable(properties, admin = false) {
  if (!properties.length) return emptyState('No properties yet', 'Listings you publish will show up here.', 'Create a listing', '#/sell');
  return `<div class="table-wrap"><table class="data-table"><thead><tr><th>Property</th><th>Asking price</th><th>Status</th><th>AI estimate</th><th>Actions</th></tr></thead><tbody>${properties.map(property => `<tr><td><div class="table-property"><img class="table-thumb" src="${escapeHtml(primaryImage(property))}" alt="" data-fallback="${escapeHtml(PLACEHOLDER_IMAGE)}"><div><strong>${escapeHtml(property.title)}</strong><small>${escapeHtml(property.location)}</small></div></div></td><td>${money(property.asking_price)}</td><td>${statusLabel(property.status)}</td><td>${property.predicted_price ? money(property.predicted_price) : '<span class="muted">Unavailable</span>'}</td><td><div class="table-actions"><a class="table-action" href="#/property/${Number(property.id)}" title="View listing">${icon('arrow', 15)}</a><button class="table-action" type="button" data-action="edit-property" data-id="${Number(property.id)}" title="Edit listing">${icon('edit', 15)}</button><button class="table-action" type="button" data-action="prediction-history" data-id="${Number(property.id)}" title="View prediction history">${icon('trend', 15)}</button><button class="table-action" type="button" data-action="delete-property" data-id="${Number(property.id)}" title="Delete listing">${icon('trash', 15)}</button></div></td></tr>`).join('')}</tbody></table></div>`;
}

function enquiryList(items, received = false) {
  if (!items?.length) return emptyState(received ? 'No enquiries received yet' : 'No enquiries yet', received ? 'Buyer messages about your listings will appear here.' : 'Messages you send to sellers will appear here.', received ? '' : 'Browse homes', received ? '' : '#/properties');
  return `<div class="table-wrap"><table class="data-table"><thead><tr><th>Property</th><th>${received ? 'From' : 'To'}</th><th>Message</th><th>Date</th><th>Status</th>${received ? '<th>Action</th>' : ''}</tr></thead><tbody>${items.map(item => `<tr><td><a class="link-arrow" href="#/property/${Number(item.property_id)}">${escapeHtml(item.property_title || `Property #${item.property_id}`)}</a></td><td>${escapeHtml(received ? item.sender_name || `Account #${item.sender_id}` : 'Seller')}</td><td>${escapeHtml(item.message)}</td><td>${new Date(item.created_at).toLocaleDateString()}</td><td>${item.is_read ? '<span class="status-pill">Read</span>' : '<span class="status-pill pending">New</span>'}</td>${received ? `<td><button class="button secondary small" type="button" data-action="toggle-enquiry-read" data-id="${Number(item.id)}" data-read="${Boolean(item.is_read)}">Mark ${item.is_read ? 'unread' : 'read'}</button></td>` : ''}</tr>`).join('')}</tbody></table></div>`;
}

async function resolveProperties(ids) {
  const results = await Promise.allSettled(ids.map(id => api(`/api/v1/properties/${encodeURIComponent(id)}`)));
  return results.filter(result => result.status === 'fulfilled').map(result => result.value);
}

async function renderDashboard(section = 'overview') {
  if (!state.user) {
    state.afterLogin = '/dashboard';
    navigate('/login');
    return;
  }
  const role = state.user.role;
  const pageTitle = role === 'SELLER' ? 'Seller dashboard' : role === 'ADMIN' ? 'Admin workspace' : 'Your HomiQ';
  appRoot.innerHTML = `<section class="page-wrap dashboard"><div class="dashboard-head"><div><p class="eyebrow">Your account</p><h1>${pageTitle}</h1><p>Welcome, ${escapeHtml(state.user.full_name || state.user.username)}.</p></div>${role === 'SELLER' || role === 'ADMIN' ? '<a class="button" href="#/sell">+ New listing</a>' : ''}</div>${dashboardTabs(role, section)}<div id="dashboard-content">${loadingState('Loading your dashboard…')}</div></section>`;
  const content = document.querySelector('#dashboard-content');
  try {
    if (section === 'profile') {
      content.innerHTML = `<div class="form-card"><div class="section-heading"><div><p class="eyebrow">Personal information</p><h2>Your profile</h2></div></div><form id="profile-form"><div class="form-grid">${wizardFieldForProfile('username','Username',state.user.username)}${wizardFieldForProfile('full_name','Full name',state.user.full_name || '')}${wizardFieldForProfile('phone','Phone',state.user.phone || '')}<div class="form-field"><label>Email address</label><input class="control" value="${escapeHtml(state.user.email)}" disabled /><span class="hint">Email cannot be changed here.</span></div></div><div class="form-footer"><span></span><button class="button" type="submit">Save profile</button></div></form></div>`;
      return;
    }
    if (role === 'SELLER') {
      const [all, enquiries] = await Promise.all([loadAllProperties(), api('/api/v1/enquiries/received')]);
      const own = all.filter(property => Number(property.owner_id) === Number(state.user.id));
      const available = own.filter(property => property.status === 'AVAILABLE').length;
      const sold = own.filter(property => property.status === 'SOLD').length;
      const sectionBody = section === 'enquiries' ? enquiryList(enquiries, true) : propertyTable(own);
      content.innerHTML = `${section === 'overview' ? `<div class="metric-grid">${dashboardMetric('Total properties', own.length)}${dashboardMetric('Published listings', available)}${dashboardMetric('Sold homes', sold)}${dashboardMetric('Enquiries received', enquiries.length)}</div>` : ''}<div class="dash-section"><div class="dash-section-head"><h2>${section === 'enquiries' ? 'Buyer enquiries' : 'Your listings'}</h2>${section !== 'enquiries' ? '<a href="#/sell" class="link-arrow">Publish a home →</a>' : ''}</div>${sectionBody}</div>`;
      return;
    }
    if (role === 'ADMIN') {
      const [all, history, enquiries] = await Promise.all([loadAllProperties(), api('/api/v1/predictions/history?limit=1'), api('/api/v1/enquiries/received')]);
      const available = all.filter(property => property.status === 'AVAILABLE').length;
      const sold = all.filter(property => property.status === 'SOLD').length;
      content.innerHTML = `${section === 'overview' ? `<div class="metric-grid">${dashboardMetric('Total properties', all.length)}${dashboardMetric('Published listings', available)}${dashboardMetric('Sold homes', sold)}${dashboardMetric('Total predictions', Number(history.total || 0))}${dashboardMetric('Total users', '', true)}</div><div class="notice">User totals and user management are not exposed by the current backend API. The metrics above use live property and prediction endpoints.</div>` : ''}${section === 'enquiries' ? `<div class="dash-section"><div class="dash-section-head"><h2>All listing enquiries</h2></div>${enquiryList(enquiries, true)}</div>` : `<div class="dash-section"><div class="dash-section-head"><h2>Manage property listings</h2><span class="result-count">${all.length} listings</span></div>${propertyTable(all, true)}</div>`}`;
      return;
    }
    if (section === 'favorites') {
      const favorites = await api('/api/v1/favorites/my');
      const properties = await resolveProperties(favorites.map(item => item.property_id));
      content.innerHTML = `<div class="dash-section"><div class="dash-section-head"><h2>Saved homes</h2><span class="result-count">${properties.length} saved</span></div>${properties.length ? `<div class="property-grid">${properties.map(item => propertyCard(item)).join('')}</div>` : emptyState('No saved homes yet', 'Tap the heart on any listing to keep it close.', 'Browse homes', '#/properties')}</div>`;
      return;
    }
    if (section === 'enquiries') {
      const enquiries = await api('/api/v1/enquiries/sent');
      content.innerHTML = `<div class="dash-section"><div class="dash-section-head"><h2>Messages you’ve sent</h2></div>${enquiryList(enquiries)}</div>`;
      return;
    }
    const [favorites, enquiries] = await Promise.allSettled([api('/api/v1/favorites/my'), api('/api/v1/enquiries/sent')]);
    const favoriteItems = favorites.status === 'fulfilled' ? favorites.value : [];
    const enquiryItems = enquiries.status === 'fulfilled' ? enquiries.value : [];
    const recentIds = recentPropertyIds().slice(0, 3);
    const recent = await resolveProperties(recentIds);
    const savedHomes = await resolveProperties(favoriteItems.slice(0, 3).map(item => item.property_id));
    content.innerHTML = `<div class="metric-grid">${dashboardMetric('Saved homes', favoriteItems.length)}${dashboardMetric('Recent views', recent.length)}${dashboardMetric('Enquiries sent', enquiryItems.length)}${dashboardMetric('Account role', propertyTypeLabel(role))}</div><div class="dash-section"><div class="dash-section-head"><h2>Recently viewed</h2></div>${recent.length ? `<div class="recent-grid">${recent.map(item => propertyCard(item, true)).join('')}</div>` : emptyState('Your recent views will show here', 'Open a listing and we’ll keep it handy on this device.', 'Browse homes', '#/properties')}</div><div class="dash-section"><div class="dash-section-head"><h2>Saved for later</h2><a class="link-arrow" href="#/dashboard/favorites">View all →</a></div>${savedHomes.length ? `<div class="recent-grid">${savedHomes.map(item => propertyCard(item, true)).join('')}</div>` : emptyState('No saved homes yet', 'Save a property when one catches your eye.', 'Browse homes', '#/properties')}</div>`;
  } catch (error) {
    content.innerHTML = errorState(errorText(error), 'retry-dashboard');
  }
}

function wizardFieldForProfile(name, label, value) {
  return `<div class="form-field"><label for="profile-${name}">${escapeHtml(label)}</label><input class="control" id="profile-${name}" name="${escapeHtml(name)}" value="${escapeHtml(value || '')}" ${name === 'username' ? 'minlength="3" maxlength="100"' : ''} /></div>`;
}

function openEnquiry(property) {
  if (!state.user) {
    state.afterLogin = `/property/${property.id}`;
    toast('Log in to send an enquiry to this seller.', 'error');
    navigate('/login');
    return;
  }
  modalRoot.innerHTML = `<div class="modal-backdrop" data-action="modal-backdrop"><section class="modal" role="dialog" aria-modal="true" aria-labelledby="enquiry-title"><div class="modal-head"><div><p class="eyebrow">Contact the seller</p><h2 id="enquiry-title">Ask about this home</h2><p class="fine-print" style="margin:7px 0 0">${escapeHtml(property.title)}</p></div><button class="modal-close" type="button" data-action="close-modal" aria-label="Close">×</button></div><form id="enquiry-form" data-property-id="${Number(property.id)}"><div class="form-grid"><div class="form-field full"><label for="enquiry-subject">Subject</label><input class="control" id="enquiry-subject" name="subject" maxlength="300" value="Viewing request" /></div><div class="form-field full"><label for="enquiry-message">Your message <span class="required">*</span></label><textarea class="control" id="enquiry-message" name="message" required minlength="10" maxlength="5000" placeholder="Tell the seller what you’d like to know…"></textarea></div></div><p class="fine-print">Your message is sent through HomiQ. The current API does not return a seller email or phone number.</p><div class="form-footer"><button class="button secondary" type="button" data-action="close-modal">Cancel</button><button class="button" type="submit">Send enquiry</button></div></form></section></div>`;
}

async function openEditProperty(id) {
  try {
    const property = await api(`/api/v1/properties/${encodeURIComponent(id)}`);
    modalRoot.innerHTML = `<div class="modal-backdrop" data-action="modal-backdrop"><section class="modal" role="dialog" aria-modal="true" aria-labelledby="edit-title"><div class="modal-head"><div><p class="eyebrow">Listing management</p><h2 id="edit-title">Edit property</h2></div><button class="modal-close" type="button" data-action="close-modal" aria-label="Close">×</button></div><form id="edit-property-form" data-property-id="${Number(property.id)}"><div class="form-grid"><div class="form-field full"><label>Title</label><input class="control" name="title" required minlength="5" maxlength="300" value="${escapeHtml(property.title)}" /></div><div class="form-field"><label>Location</label><input class="control" name="location" required value="${escapeHtml(property.location)}" /></div><div class="form-field"><label>Asking price (USD)</label><input class="control" name="asking_price" type="number" min="1" required value="${Number(property.asking_price)}" /></div><div class="form-field"><label>Status</label><select class="control" name="status">${['AVAILABLE','PENDING','SOLD','WITHDRAWN'].map(status => `<option value="${status}" ${property.status === status ? 'selected' : ''}>${propertyTypeLabel(status)}</option>`).join('')}</select></div><div class="form-field full"><label>Description</label><textarea class="control" name="description" maxlength="5000">${escapeHtml(property.description || '')}</textarea></div></div><div class="form-footer"><button class="button secondary" type="button" data-action="close-modal">Cancel</button><button class="button" type="submit">Save changes</button></div></form></section></div>`;
  } catch (error) { toast(errorText(error), 'error'); }
}

async function openPredictionHistory(id) {
  modalRoot.innerHTML = `<div class="modal-backdrop" data-action="modal-backdrop"><section class="modal" role="dialog" aria-modal="true" aria-labelledby="history-title"><div class="modal-head"><div><p class="eyebrow">Model records</p><h2 id="history-title">Prediction history</h2></div><button class="modal-close" type="button" data-action="close-modal" aria-label="Close">×</button></div>${loadingState('Loading linked predictions…')}</section></div>`;
  try {
    const history = await api(`/api/v1/predictions/history?property_id=${encodeURIComponent(id)}&limit=50`);
    const modal = modalRoot.querySelector('.modal');
    if (!modal) return;
    const rows = history.items || [];
    modal.innerHTML = `<div class="modal-head"><div><p class="eyebrow">Model records</p><h2 id="history-title">Prediction history</h2><p class="fine-print">${Number(history.total || 0)} recorded estimate(s)</p></div><button class="modal-close" type="button" data-action="close-modal" aria-label="Close">×</button></div>${rows.length ? `<div class="table-wrap"><table class="data-table"><thead><tr><th>Estimate</th><th>Model</th><th>Recorded</th></tr></thead><tbody>${rows.map(item => `<tr><td>${money(item.predicted_price)}</td><td>${escapeHtml(item.model_name)}<br /><small>${escapeHtml(item.model_version)}</small></td><td>${new Date(item.created_at).toLocaleString()}</td></tr>`).join('')}</tbody></table></div>` : emptyState('No linked prediction history', 'This listing does not have any prediction records in the backend yet.')}`;
  } catch (error) {
    const modal = modalRoot.querySelector('.modal');
    if (modal) modal.innerHTML = `<div class="modal-head"><h2>Prediction history</h2><button class="modal-close" type="button" data-action="close-modal">×</button></div>${errorState(errorText(error))}`;
  }
}

function openApiSettings() {
  modalRoot.innerHTML = `<div class="modal-backdrop" data-action="modal-backdrop"><section class="modal" role="dialog" aria-modal="true" aria-labelledby="api-settings-title"><div class="modal-head"><div><p class="eyebrow">Connection</p><h2 id="api-settings-title">HomiQ API</h2></div><button class="modal-close" type="button" data-action="close-modal" aria-label="Close">×</button></div><form id="api-settings-form"><div class="form-field"><label for="api-base-url">Backend base URL</label><input id="api-base-url" class="control" name="base_url" type="url" value="${escapeHtml(getApiBase())}" required /><span class="hint">Default for local development: http://localhost:8001</span></div><div class="form-footer"><span></span><button class="button" type="submit">Save connection</button></div></form></section></div>`;
}

function openGallery(index = 0) {
  const property = state.currentProperty;
  if (!property?.images?.length) return;
  const images = property.images.map(imageUrl);
  state.gallery = { images, index: Math.min(Math.max(0, index), images.length - 1) };
  renderGalleryModal();
}

function renderGalleryModal() {
  const gallery = state.gallery;
  if (!gallery) return;
  modalRoot.innerHTML = `<div class="modal-backdrop" data-action="gallery-backdrop"><div class="gallery-lightbox" role="dialog" aria-modal="true" aria-label="Property photo gallery"><img src="${escapeHtml(gallery.images[gallery.index])}" alt="Property photo ${gallery.index + 1} of ${gallery.images.length}" /><button type="button" data-action="close-modal" aria-label="Close gallery">×</button>${gallery.images.length > 1 ? `<button type="button" class="gallery-prev" data-action="gallery-step" data-delta="-1" aria-label="Previous photo" style="position:absolute;left:18px;top:50%;right:auto">‹</button><button type="button" class="gallery-next" data-action="gallery-step" data-delta="1" aria-label="Next photo" style="position:absolute;right:18px;top:50%" >›</button><span style="position:absolute;left:50%;bottom:17px;transform:translateX(-50%);color:white;background:rgba(0,0,0,.45);padding:5px 10px;border-radius:20px;font-size:12px">${gallery.index + 1} / ${gallery.images.length}</span>` : ''}</div></div>`;
}

async function favoriteAction(id) {
  if (!state.user) {
    toast('Log in to save homes to your favorites.', 'error');
    state.afterLogin = currentRoute().path;
    navigate('/login');
    return;
  }
  const saved = state.favorites.has(Number(id));
  try {
    if (saved) await api(`/api/v1/favorites/${encodeURIComponent(id)}`, { method: 'DELETE' });
    else await api('/api/v1/favorites', { method: 'POST', body: { property_id: Number(id) } });
    if (saved) state.favorites.delete(Number(id)); else state.favorites.add(Number(id));
    toast(saved ? 'Removed from saved homes.' : 'Saved to your favorites.');
    renderRoute();
  } catch (error) { toast(errorText(error), 'error'); }
}

async function submitLogin(form) {
  const values = Object.fromEntries(new FormData(form).entries());
  const errorSlot = document.querySelector('#auth-error');
  const button = form.querySelector('button[type="submit"]');
  button.disabled = true;
  button.textContent = 'Signing in…';
  try {
    const tokens = await api('/api/v1/auth/login', { method: 'POST', body: { email: values.email, password: values.password } });
    saveTokens(tokens);
    state.user = await api('/api/v1/auth/me');
    try { await loadFavorites(); } catch { state.favorites = new Set(); }
    toast(`Welcome back, ${state.user.full_name || state.user.username}.`);
    const destination = state.afterLogin || (['SELLER','ADMIN'].includes(state.user.role) ? '/dashboard' : '/dashboard');
    state.afterLogin = null;
    navigate(destination);
  } catch (error) {
    if (errorSlot) errorSlot.textContent = errorText(error);
    button.disabled = false;
    button.textContent = 'Log in';
  }
}

async function submitRegistration(form) {
  const values = Object.fromEntries(new FormData(form).entries());
  const errorSlot = document.querySelector('#auth-error');
  const button = form.querySelector('button[type="submit"]');
  button.disabled = true;
  button.textContent = 'Creating account…';
  try {
    await api('/api/v1/auth/register', {
      method: 'POST',
      body: { email: values.email, username: values.username, password: values.password, full_name: values.full_name || null, role: values.role || 'BUYER' },
    });
    const tokens = await api('/api/v1/auth/login', { method: 'POST', body: { email: values.email, password: values.password } });
    saveTokens(tokens);
    state.user = await api('/api/v1/auth/me');
    try { await loadFavorites(); } catch { state.favorites = new Set(); }
    toast('Your HomiQ account is ready.');
    const destination = state.user.role === 'SELLER' ? '/sell' : '/dashboard';
    navigate(destination);
  } catch (error) {
    if (errorSlot) errorSlot.textContent = errorText(error);
    button.disabled = false;
    button.textContent = 'Create account';
  }
}

async function submitEnquiry(form) {
  const data = Object.fromEntries(new FormData(form).entries());
  const button = form.querySelector('button[type="submit"]');
  button.disabled = true;
  button.textContent = 'Sending…';
  try {
    await api('/api/v1/enquiries', { method: 'POST', body: { property_id: Number(form.dataset.propertyId), subject: data.subject || null, message: data.message } });
    modalRoot.innerHTML = '';
    toast('Your enquiry was sent to the seller.');
  } catch (error) {
    toast(errorText(error), 'error');
    button.disabled = false;
    button.textContent = 'Send enquiry';
  }
}

async function toggleEnquiryRead(id, isRead) {
  await api(`/api/v1/enquiries/${encodeURIComponent(id)}/read`, { method: 'PATCH', body: { is_read: !isRead } });
  toast(isRead ? 'Enquiry marked unread.' : 'Enquiry marked as read.');
  await renderDashboard('enquiries');
}

async function submitProfile(form) {
  const values = Object.fromEntries(new FormData(form).entries());
  try {
    state.user = await api('/api/v1/auth/me', { method: 'PUT', body: { username: values.username || null, full_name: values.full_name || null, phone: values.phone || null } });
    toast('Profile updated.');
    renderDashboard('profile');
    renderHeader('/dashboard');
  } catch (error) { toast(errorText(error), 'error'); }
}

async function submitEditProperty(form) {
  const values = Object.fromEntries(new FormData(form).entries());
  const payload = { ...values, asking_price: Number(values.asking_price) };
  try {
    await api(`/api/v1/properties/${encodeURIComponent(form.dataset.propertyId)}`, { method: 'PUT', body: payload });
    modalRoot.innerHTML = '';
    toast('Listing updated.');
    renderRoute();
  } catch (error) { toast(errorText(error), 'error'); }
}

async function deleteProperty(id) {
  if (!window.confirm('Delete this property listing? This action cannot be undone.')) return;
  try {
    await api(`/api/v1/properties/${encodeURIComponent(id)}`, { method: 'DELETE' });
    toast('Property listing deleted.');
    renderRoute();
  } catch (error) { toast(errorText(error), 'error'); }
}

function setWizardPrice(value) {
  const wizard = wizardData();
  wizard.data.asking_price = Math.max(1, Math.round(Number(value) || 0));
  renderSell();
}

async function handleAction(button, event) {
  const action = button.dataset.action;
  if (action === 'menu') {
    state.mobileMenu = !state.mobileMenu;
    document.body.classList.toggle('mobile-menu-open', state.mobileMenu);
    button.setAttribute('aria-expanded', String(state.mobileMenu));
  } else if (action === 'toggle-filters') {
    const panel = button.closest('.filter-panel');
    if (panel) {
      const collapsed = panel.classList.toggle('collapsed');
      button.setAttribute('aria-expanded', String(!collapsed));
    }
  } else if (action === 'toggle-enquiry-read') {
    await toggleEnquiryRead(button.dataset.id, button.dataset.read === 'true');
  } else if (action === 'logout') {
    clearTokens(); state.user = null; state.favorites.clear(); toast('You have signed out.'); navigate('/home');
  } else if (action === 'configure-api') openApiSettings();
  else if (action === 'reset-filters') navigate('/properties');
  else if (action === 'favorite') await favoriteAction(button.dataset.id);
  else if (action === 'contact-seller') {
    if (state.currentProperty && Number(state.currentProperty.id) === Number(button.dataset.id)) openEnquiry(state.currentProperty);
    else {
      try { const property = await api(`/api/v1/properties/${encodeURIComponent(button.dataset.id)}`); state.currentProperty = property; openEnquiry(property); }
      catch (error) { toast(errorText(error), 'error'); }
    }
  } else if (action === 'gallery-open') openGallery(Number(button.dataset.index || 0));
  else if (action === 'gallery-step') {
    if (state.gallery) {
      const length = state.gallery.images.length;
      state.gallery.index = (state.gallery.index + Number(button.dataset.delta) + length) % length;
      renderGalleryModal();
    }
  } else if (action === 'close-modal') { modalRoot.innerHTML = ''; state.gallery = null; }
  else if (action === 'modal-backdrop' && event.target === button) { modalRoot.innerHTML = ''; }
  else if (action === 'gallery-backdrop' && event.target === button) { modalRoot.innerHTML = ''; state.gallery = null; }
  else if (action === 'catalogue-page') {
    const route = currentRoute(); const filters = Object.fromEntries(route.params.entries());
    navigate(filtersToHash({ ...filters, sort: filters.sort || 'newest' }, Number(button.dataset.page)));
  } else if (action === 'retry-home') await renderHome();
  else if (action === 'retry-catalogue') await renderCatalogue(currentRoute());
  else if (action === 'retry-detail') await renderPropertyDetail(state.lastPropertyId);
  else if (action === 'retry-dashboard') await renderDashboard(currentRoute().path.split('/')[2] || 'overview');
  else if (action === 'wizard-back') {
    if (wizardData().step > 1) {
      const form = document.querySelector('#sell-step-form');
      if (form) saveWizardForm(form);
      const price = document.querySelector('#wizard-price');
      if (price && price.value !== '') wizardData().data.asking_price = Number(price.value);
      wizardData().step -= 1; wizardData().error = ''; renderSell();
    }
  } else if (action === 'estimate-price') await estimateWizardPrice();
  else if (action === 'use-estimate') setWizardPrice(wizardData().estimate?.predicted_price);
  else if (action === 'adjust-price') {
    const current = Number(wizardData().data.asking_price || wizardData().estimate?.predicted_price || 0);
    setWizardPrice(current + Number(button.dataset.delta));
  } else if (action === 'remove-photo') {
    const wizard = wizardData();
    const removed = wizard.images.splice(Number(button.dataset.index), 1)[0];
    if (removed) URL.revokeObjectURL(removed.preview);
    renderSell();
  } else if (action === 'edit-property') await openEditProperty(button.dataset.id);
  else if (action === 'delete-property') await deleteProperty(button.dataset.id);
  else if (action === 'prediction-history') await openPredictionHistory(button.dataset.id);
}

document.addEventListener('click', async event => {
  const routeLink = event.target.closest('a[href^="#/"]');
  if (routeLink) {
    state.mobileMenu = false;
    document.body.classList.remove('mobile-menu-open');
  }
  const button = event.target.closest('[data-action]');
  if (!button) return;
  event.preventDefault();
  try { await handleAction(button, event); }
  catch (error) { toast(errorText(error), 'error'); }
});

document.addEventListener('submit', async event => {
  const form = event.target;
  if (!(form instanceof HTMLFormElement)) return;
  const id = form.id;
  if (['hero-search','catalogue-filter-form','auth-form','sell-step-form','profile-form','enquiry-form','edit-property-form','api-settings-form'].includes(id)) event.preventDefault();
  try {
    if (id === 'hero-search') {
      const values = Object.fromEntries(new FormData(form).entries());
      navigate(`#/properties?${queryString({ location: values.location, property_type: values.property_type, max_price: values.max_price })}`);
    } else if (id === 'catalogue-filter-form') {
      const filters = catalogueFilterValues(form);
      navigate(filtersToHash(filters, 1));
    } else if (id === 'auth-form') {
      if (form.dataset.mode === 'register') await submitRegistration(form);
      else await submitLogin(form);
    } else if (id === 'sell-step-form') {
      if (wizardData().step === 5) await publishWizardListing();
      else await nextWizardStep(form);
    } else if (id === 'profile-form') await submitProfile(form);
    else if (id === 'enquiry-form') await submitEnquiry(form);
    else if (id === 'edit-property-form') await submitEditProperty(form);
    else if (id === 'api-settings-form') {
      const values = Object.fromEntries(new FormData(form).entries());
      saveApiBase(values.base_url);
      modalRoot.innerHTML = '';
      toast('API connection saved.');
      renderRoute();
    }
  } catch (error) { toast(errorText(error), 'error'); }
});

document.addEventListener('change', event => {
  if (event.target.id === 'catalogue-sort') {
    const route = currentRoute();
    const values = Object.fromEntries(route.params.entries());
    const form = document.querySelector('#catalogue-filter-form');
    if (form) Object.assign(values, catalogueFilterValues(form));
    values.sort = event.target.value;
    navigate(filtersToHash(values, 1));
  }
});

document.addEventListener('error', event => {
  const image = event.target;
  if (!(image instanceof HTMLImageElement) || !image.dataset.fallback) return;
  if (image.src !== image.dataset.fallback) image.src = image.dataset.fallback;
}, true);

document.addEventListener('keydown', event => {
  if (event.key === 'Escape') { modalRoot.innerHTML = ''; state.gallery = null; }
  if (state.gallery && event.key === 'ArrowRight') {
    state.gallery.index = (state.gallery.index + 1) % state.gallery.images.length;
    renderGalleryModal();
  }
  if (state.gallery && event.key === 'ArrowLeft') {
    state.gallery.index = (state.gallery.index - 1 + state.gallery.images.length) % state.gallery.images.length;
    renderGalleryModal();
  }
});

async function renderRoute() {
  const route = currentRoute();
  renderHeader(route.path);
  document.title = route.path.startsWith('/properties') ? 'Browse homes — HomiQ'
    : route.path.startsWith('/property/') ? 'Property details — HomiQ'
      : route.path.startsWith('/sell') ? 'Sell a home — HomiQ'
        : route.path.startsWith('/dashboard') ? 'Your dashboard — HomiQ'
          : route.path === '/login' ? 'Log in — HomiQ'
            : route.path === '/register' ? 'Create account — HomiQ' : 'HomiQ — Find your place';
  if (route.path === '/home' || route.path.startsWith('/home#')) {
    await renderHome();
    if (route.anchor) window.setTimeout(() => document.getElementById(route.anchor)?.scrollIntoView({ behavior: 'smooth' }), 80);
  } else if (route.path === '/properties') await renderCatalogue(route);
  else if (route.path.startsWith('/property/')) await renderPropertyDetail(route.path.split('/')[2]);
  else if (route.path === '/sell') renderSell();
  else if (route.path === '/login') renderAuth('login');
else if (route.path === '/register') renderAuth('register', route.params.get('role') === 'SELLER' ? 'SELLER' : 'BUYER');
  else if (route.path === '/dashboard' || route.path.startsWith('/dashboard/')) await renderDashboard(route.path.split('/')[2] || 'overview');
  else navigate('/home');
}

async function initialize() {
  document.querySelector('#year').textContent = new Date().getFullYear();
  if (getTokens()?.access_token) {
    try {
      state.user = await api('/api/v1/auth/me');
      try { await loadFavorites(); } catch { state.favorites = new Set(); }
    } catch (error) {
      if (error.status === 401) clearTokens();
    }
  }
  await renderRoute();
}

window.addEventListener('hashchange', () => renderRoute());
initialize();
