/* ═══════════════════════════════════════
   SwadAI v3.0 — app.js
   Features: 3D golgappa, Surprise Me, favourites,
   share, craving, confidence, thali loader, dark mode
   ═══════════════════════════════════════ */

// ── State ────────────────────────────────────────────
const state = {
    mood: null,
    time: null,
    region: null,
    diet: null,
    craving: null,
    spice: 0,
};
const SPICE_LEVELS = ["", "low", "medium", "high", "very-high"];
const SPICE_LABELS = ["Any", "Mild 🌿", "Medium 🌶", "Hot 🌶🌶", "Extra Hot 🔥🔥🔥"];

let acDebounce = null;

// ── Scroll Navbar Effect ─────────────────────────────
window.addEventListener('scroll', () => {
    document.getElementById('navbar').classList.toggle('scrolled', window.scrollY > 60);
});

// ── Dark Mode ────────────────────────────────────────
function toggleDarkMode() {
    const html = document.documentElement;
    const newTheme = html.getAttribute('data-theme') === 'dark' ? 'light' : 'dark';
    html.setAttribute('data-theme', newTheme);
    localStorage.setItem('swadai-theme', newTheme);
    document.getElementById('darkIcon').className =
        newTheme === 'dark' ? 'fa-solid fa-sun' : 'fa-solid fa-moon';
    showToast(newTheme === 'dark' ? '🌙 Dark mode on' : '☀️ Light mode on', 'default');
}

function initTheme() {
    const saved = localStorage.getItem('swadai-theme') || 'light';
    document.documentElement.setAttribute('data-theme', saved);
    document.getElementById('darkIcon').className =
        saved === 'dark' ? 'fa-solid fa-sun' : 'fa-solid fa-moon';
}

// ── Mobile Menu ──────────────────────────────────────
function toggleMobileMenu() {
    document.getElementById('navLinks').classList.toggle('open');
}

// ── Section Navigation ───────────────────────────────
function showHome() {
    ['history', 'favorites'].forEach(id => {
        const el = document.getElementById(id);
        if (el) el.style.display = 'none';
    });
    window.scrollTo({ top: 0, behavior: 'smooth' });
}

function showSection(id) {
    ['history', 'favorites'].forEach(sid => {
        const el = document.getElementById(sid);
        if (el) el.style.display = sid === id ? 'block' : 'none';
    });
    const section = document.getElementById(id);
    if (section) section.scrollIntoView({ behavior: 'smooth' });
    if (id === 'history') loadHistory();
    if (id === 'favorites') loadFavorites();
}

function scrollToFilters() {
    document.getElementById('discover').scrollIntoView({ behavior: 'smooth' });
}

// ── Toast Notifications ──────────────────────────────
function showToast(msg, type = 'default') {
    const c = document.getElementById('toastContainer');
    const toast = document.createElement('div');
    toast.className = `toast ${type}`;
    toast.textContent = msg;
    c.appendChild(toast);
    setTimeout(() => toast.remove(), 3200);
}

// ── Spice Slider ─────────────────────────────────────
function updateSpiceLabel(val) {
    document.getElementById('spiceLabel').textContent = SPICE_LABELS[val] || 'Any';
    state.spice = +val;
}

// ── Chip Selection ───────────────────────────────────
function selectChip(el) {
    const filter = el.dataset.filter;
    const value = el.dataset.value;

    const groupMap = { mood: 'moodChips', time: 'timeChips', region: 'regionChips', diet: 'dietChips', craving: 'cravingChips' };
    const group = groupMap[filter] || null;
    if (!group) return;

    if (state[filter] === value) {
        el.classList.remove('active');
        state[filter] = null;
        return;
    }
    document.querySelectorAll(`#${group} .chip`).forEach(c => c.classList.remove('active'));
    el.classList.add('active');
    state[filter] = value;
}

function clearFilters() {
    state.mood = state.time = state.region = state.diet = state.craving = null;
    state.spice = 0;
    document.querySelectorAll('.chip.active').forEach(c => c.classList.remove('active'));
    const slider = document.getElementById('spiceSlider');
    if (slider) { slider.value = 0; updateSpiceLabel(0); }
    document.getElementById('foodInput').value = '';
    hideAC();
    showToast('Filters cleared ✨');
}

// ── Autocomplete ──────────────────────────────────────
function onSearchInput(val) {
    clearTimeout(acDebounce);
    if (!val || val.length < 2) { hideAC(); return; }
    acDebounce = setTimeout(() => fetchAC(val), 280);
}

async function fetchAC(q) {
    try {
        const res = await fetch(`/api/search?q=${encodeURIComponent(q)}`);
        const data = await res.json();
        renderAC(data.suggestions || []);
    } catch { hideAC(); }
}

function renderAC(items) {
    const list = document.getElementById('autocompleteList');
    if (!items.length) { hideAC(); return; }
    list.innerHTML = items.map(n =>
        `<li onclick="pickAC('${esc(n)}')">
            <i class="fa-solid fa-bowl-food" style="color:var(--saffron);font-size:.78rem"></i> ${n}
         </li>`
    ).join('');
    list.classList.add('open');
}

function pickAC(name) {
    document.getElementById('foodInput').value = name;
    hideAC();
    getRecommendations();
}

function hideAC() {
    document.getElementById('autocompleteList').classList.remove('open');
}

function handleSearchKey(e) {
    if (e.key === 'Enter') { hideAC(); getRecommendations(); }
    if (e.key === 'Escape') hideAC();
}

document.addEventListener('click', e => {
    if (!e.target.closest('.search-wrapper')) hideAC();
});

// ── Classic Search ────────────────────────────────────
async function getRecommendations() {
    const q = document.getElementById('foodInput').value.trim();
    if (!q) { showToast('Enter a dish name first 🍽', 'red'); return; }

    const grid = document.getElementById('resultsGrid');
    const btn = document.getElementById('discoverBtn');
    btn.disabled = true;
    showThaliLoader(grid);
    showResultsHeader(`Results for "${q}"`, '🔍 Search', '');
    scrollToResults();

    try {
        const res = await fetch(`/api/recommend/${encodeURIComponent(q)}`);
        const data = await res.json();
        renderCards(grid, data.recommendations || []);
        document.getElementById('resultsMeta').textContent =
            `${data.recommendations?.length || 0} dishes found`;
    } catch {
        showError(grid, 'Could not connect. Please try again.');
    } finally {
        btn.disabled = false;
    }
}

// ── Smart Recommend ───────────────────────────────────
async function getSmartRecommendations() {
    const grid = document.getElementById('resultsGrid');
    const btn = document.getElementById('smartBtn');
    btn.disabled = true;

    const p = new URLSearchParams();
    if (state.mood) p.append('mood', state.mood);
    if (state.time) p.append('time_of_day', state.time);
    if (state.region) p.append('region', state.region);
    if (state.diet) p.append('diet', state.diet);
    if (state.craving) p.append('craving', state.craving);
    if (state.spice && state.spice > 0) {
        // Pass spice filter via craving if not already set
        if (!state.craving) p.append('craving', SPICE_LEVELS[state.spice]);
    }

    showThaliLoader(grid);
    const labels = [state.mood, state.time, state.region, state.diet, state.craving]
        .filter(Boolean);
    showResultsHeader(
        labels.length ? `AI picks for: ${labels.join(' · ')}` : 'All Recommendations',
        '🧠 Smart Picks',
        ''
    );
    scrollToResults();

    try {
        const res = await fetch(`/api/smart-recommend?${p}`);
        const data = await res.json();
        renderCards(grid, data.recommendations || []);
        document.getElementById('resultsMeta').textContent =
            `${data.recommendations?.length || 0} dishes matched · powered by SwadAI`;
    } catch {
        showError(grid, 'Could not load smart recommendations.');
    } finally {
        btn.disabled = false;
    }
}

// ── Surprise Me ───────────────────────────────────────
async function getSurprise() {
    const grid = document.getElementById('resultsGrid');
    const btns = document.querySelectorAll('.btn-surprise');
    btns.forEach(b => b.disabled = true);

    showThaliLoader(grid);
    showResultsHeader('🎲 Your Surprise Dish!', '🎲 Surprise', '');
    scrollToResults();

    try {
        const res = await fetch('/api/surprise');
        const item = await res.json();
        renderCards(grid, [item]);
        showToast(`🎲 Surprise! Try ${item.name} today!`, 'purple');
        document.getElementById('resultsMeta').textContent = item.explanation || '';
    } catch {
        showError(grid, 'Could not fetch a surprise dish.');
    } finally {
        btns.forEach(b => b.disabled = false);
    }
}

// ── Today's Special ────────────────────────────────────
async function loadTodaySpecial() {
    const card = document.getElementById('todaySpecialCard');
    try {
        const res = await fetch('/api/today-special');
        const item = await res.json();

        const dietClass = item.diet === 'veg' ? 'veg' : 'nonveg';
        const dietLabel = item.diet === 'veg' ? '🟢 Veg' : '🔴 Non-Veg';
        const spiceIcon = { low: '🌿 Mild', medium: '🌶 Medium', high: '🌶🌶 Hot', 'very-high': '🔥🔥🔥 Extra Hot', none: '🍬 Not Spicy' };

        card.innerHTML = `
            <img src="${item.image}" alt="${item.name}" loading="lazy" style="width:100%;height:100%;object-fit:cover;min-height:300px;display:block;transition:transform 0.5s;"
                 onerror="this.src='https://images.unsplash.com/photo-1585937421612-70a008356fbe?w=500&q=80'">
            <div class="special-body">
                <div class="special-eyebrow">✨ Today's AI Pick</div>
                <h3>${item.name}</h3>
                <p>${item.description || 'A beloved classic from the heart of Indian culinary tradition.'}</p>
                ${item.explanation ? `<div class="explanation-box">${item.explanation}</div>` : ''}
                <div class="confidence-row">
                    <div class="confidence-label">
                        <span>AI Confidence</span><span>${item.confidence || 85}%</span>
                    </div>
                    <div class="confidence-bar">
                        <div class="confidence-fill" style="width:0%" data-width="${item.confidence || 85}%"></div>
                    </div>
                </div>
                <div class="special-pills">
                    <span class="pill ${dietClass}">${dietLabel}</span>
                    <span class="pill">${spiceIcon[item.spice_level] || '🌶 Medium'}</span>
                    ${item.calories ? `<span class="pill">🔥 ${item.calories} kcal</span>` : ''}
                    ${item.region ? `<span class="pill">📍 ${formatRegion(item.region)}</span>` : ''}
                </div>
                <div style="display:flex;gap:10px;">
                    <button class="btn-like" style="flex:1;" onclick="likeFood('${esc(item.name)}','${esc((item.tags || []).join(','))}',this)">
                        <i class="fa-regular fa-heart"></i> Save dish
                    </button>
                    <button class="btn-share" onclick="shareItem('${esc(item.name)}')" title="Share">
                        <i class="fa-solid fa-share-nodes"></i>
                    </button>
                </div>
            </div>
        `;
        // Animate confidence bar
        requestAnimationFrame(() => {
            setTimeout(() => {
                card.querySelectorAll('.confidence-fill').forEach(el => {
                    el.style.width = el.dataset.width;
                });
            }, 300);
        });
    } catch (e) {
        console.error('Today Special error:', e);
        card.innerHTML = `<div style="grid-column:1/-1;display:flex;align-items:center;justify-content:center;padding:40px;flex-direction:column;gap:12px;">
            <span style="font-size:3rem">😕</span>
            <p style="color:var(--text-muted)">Could not load Today's Special. <button onclick="loadTodaySpecial()" style="color:var(--saffron);background:none;border:none;cursor:pointer;font-weight:700;">Try again</button></p>
        </div>`;
    }
}

// ── Render Cards ──────────────────────────────────────
function renderCards(grid, items) {
    if (!items || items.length === 0) {
        grid.innerHTML = `<div class="empty-state">
            <span class="empty-icon">🍽</span>
            <h3>No dishes found</h3>
            <p>Try different filters or search another dish.</p>
        </div>`;
        return;
    }

    const favs = getFavs();
    grid.innerHTML = items.map((item, i) => {
        const tags = (item.tags || []).slice(0, 3);
        const tagHTML = tags.map(t => `<span class="tag">${t}</span>`).join('');
        const spiceT = item.spice_level && item.spice_level !== 'none'
            ? `<span class="tag ${['high', 'very-high'].includes(item.spice_level) ? 'hot' : ''}">🌶 ${capitalize(item.spice_level)}</span>` : '';
        const calT = item.calories ? `<span class="tag kcal">🔥 ${item.calories} kcal</span>` : '';
        const dietCls = item.diet === 'veg' ? 'veg' : 'nonveg';
        const dietLbl = item.diet === 'veg' ? '🟢 Veg' : '🔴 Non-Veg';
        const conf = item.confidence || 70;
        const isFaved = favs.includes(item.name);
        const sName = esc(item.name);
        const sTags = esc((item.tags || []).join(','));

        return `
        <div class="food-card" style="animation-delay:${i * 0.07}s">
            <div class="card-img-wrap">
                <img class="card-img" src="${item.image}" alt="${item.name}" loading="lazy"
                     onerror="this.src='https://images.unsplash.com/photo-1585937421612-70a008356fbe?w=500&q=80'">
                <div class="card-badges">
                    <span class="diet-badge ${dietCls}">${dietLbl}</span>
                    <button class="fav-btn ${isFaved ? 'faved' : ''}" onclick="toggleFav('${sName}',this)" title="Save to favourites">
                        <i class="fa-${isFaved ? 'solid' : 'regular'} fa-heart"></i>
                    </button>
                </div>
            </div>
            <div class="card-body">
                ${item.region ? `<div class="card-eyebrow">📍 ${formatRegion(item.region)}</div>` : ''}
                <h3 class="card-title">${item.name}</h3>
                ${item.description ? `<p class="card-desc">${item.description}</p>` : ''}
                ${item.explanation ? `<div class="card-explanation">${item.explanation}</div>` : ''}
                <div class="card-tags">${tagHTML}${spiceT}${calT}</div>
                <div class="card-confidence">
                    <div class="conf-label"><span>AI Confidence</span><span>${conf}%</span></div>
                    <div class="conf-bar">
                        <div class="conf-fill" style="width:0%" data-width="${conf}%"></div>
                    </div>
                </div>
                <div class="card-footer">
                    <button class="btn-like" onclick="likeFood('${sName}','${sTags}',this)">
                        <i class="fa-regular fa-heart"></i> Like
                    </button>
                    <button class="btn-share" onclick="shareItem('${sName}')" title="Share">
                        <i class="fa-solid fa-share-nodes"></i>
                    </button>
                </div>
            </div>
        </div>`;
    }).join('');

    // Animate confidence fills after DOM update
    requestAnimationFrame(() => {
        setTimeout(() => {
            grid.querySelectorAll('.conf-fill').forEach(el => {
                el.style.width = el.dataset.width;
            });
        }, 200);
    });
}

// ── Like a Dish ────────────────────────────────────────
async function likeFood(name, tagsStr, btnEl) {
    const tags = tagsStr ? tagsStr.split(',').filter(Boolean) : [];
    try {
        const res = await fetch('/api/like', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ name, tags }),
        });
        const result = await res.json();
        if (result.status === 'success') {
            showToast(`❤️ Saved! AI noted your love for ${name}.`, 'green');
            if (btnEl) {
                btnEl.classList.add('liked');
                btnEl.innerHTML = `<i class="fa-solid fa-heart"></i> Liked!`;
            }
        }
    } catch {
        showToast('Network error while saving.', 'red');
    }
}

// ── Favourites (localStorage) ─────────────────────────
function getFavs() {
    try { return JSON.parse(localStorage.getItem('swadai-favs') || '[]'); }
    catch { return []; }
}
function setFavs(favs) {
    localStorage.setItem('swadai-favs', JSON.stringify(favs));
}

function toggleFav(name, btnEl) {
    const favs = getFavs();
    const idx = favs.indexOf(name);
    if (idx === -1) {
        favs.push(name);
        showToast(`❤️ Added ${name} to favourites!`, 'green');
        if (btnEl) { btnEl.classList.add('faved'); btnEl.innerHTML = '<i class="fa-solid fa-heart"></i>'; }
    } else {
        favs.splice(idx, 1);
        showToast(`Removed ${name} from favourites.`);
        if (btnEl) { btnEl.classList.remove('faved'); btnEl.innerHTML = '<i class="fa-regular fa-heart"></i>'; }
    }
    setFavs(favs);
}

function loadFavorites() {
    const favs = getFavs();
    const grid = document.getElementById('favGrid');
    if (!favs.length) {
        grid.innerHTML = `<div class="empty-state" style="grid-column:1/-1">
            <span class="empty-icon">💔</span>
            <h3>No favourites yet</h3>
            <p>Click the heart icon on any dish to save it here.</p>
        </div>`;
        return;
    }
    grid.innerHTML = favs.map(name => `
        <div class="mini-card" onclick="pickAC('${esc(name)}')">
            <i class="fa-solid fa-heart" style="color:var(--saffron);font-size:.9rem;flex-shrink:0;"></i>
            ${name}
        </div>`
    ).join('');
}

// ── Share ─────────────────────────────────────────────
function shareItem(name) {
    const url = `${window.location.origin}?search=${encodeURIComponent(name)}`;
    const msg = `Check out ${name} on SwadAI! 🍛 ${url}`;
    if (navigator.share) {
        navigator.share({ title: `SwadAI — ${name}`, text: msg, url });
    } else if (navigator.clipboard) {
        navigator.clipboard.writeText(msg).then(() =>
            showToast(`📋 Link copied! Share ${name} with friends 🎉`, 'green')
        );
    } else {
        showToast(`Share: ${url}`);
    }
}

// ── History ────────────────────────────────────────────
async function loadHistory() {
    const likedList = document.getElementById('likedList');
    const searchList = document.getElementById('searchList');
    likedList.innerHTML = '<li>Loading…</li>';
    searchList.innerHTML = '<li>Loading…</li>';
    try {
        const res = await fetch('/api/history');
        const data = await res.json();

        likedList.innerHTML = data.liked.length
            ? data.liked.map(l => `<li>❤️ <strong>${l.name}</strong></li>`).join('')
            : '<li style="color:var(--text-muted)">No liked dishes yet.</li>';

        searchList.innerHTML = data.searches.length
            ? data.searches.map(s => {
                const label = s.query.replace('search:', '').replace('smart:', '🧠 ').replace('surprise', '🎲 Surprise');
                return `<li>🔍 ${label}</li>`;
            }).join('')
            : '<li style="color:var(--text-muted)">No searches yet.</li>';
    } catch {
        likedList.innerHTML = searchList.innerHTML =
            '<li style="color:var(--text-muted)">Could not load history.</li>';
    }
}

// ── UI Helpers ─────────────────────────────────────────
function showThaliLoader(grid) {
    grid.innerHTML = `<div class="thali-loader">
        <span class="thali-icon">🍽</span>
        <p class="thali-text">Our AI is curating the finest dishes for you…</p>
    </div>`;
}

function showError(grid, msg) {
    grid.innerHTML = `<div class="empty-state">
        <span class="empty-icon">⚠️</span>
        <h3>Something went wrong</h3>
        <p>${msg}</p>
    </div>`;
}

function showResultsHeader(heading, tag, meta) {
    document.getElementById('resultsHeader').style.display = 'block';
    document.getElementById('resultHeading').textContent = heading;
    document.getElementById('resultsTag').textContent = tag;
    document.getElementById('resultsMeta').textContent = meta;
}

function scrollToResults() {
    setTimeout(() => document.getElementById('resultsSection').scrollIntoView({ behavior: 'smooth' }), 80);
}

function capitalize(s) {
    if (!s) return '';
    return s.charAt(0).toUpperCase() + s.slice(1).replace(/-/g, ' ');
}

function formatRegion(r) {
    if (!r) return '';
    return r.split('-').map(w => w.charAt(0).toUpperCase() + w.slice(1)).join(' ');
}

function esc(s) {
    return String(s).replace(/\\/g, '\\\\').replace(/'/g, "\\'");
}

// ── URL search param on load ───────────────────────────
function handleURLParams() {
    const p = new URLSearchParams(window.location.search);
    const q = p.get('search');
    if (q) {
        document.getElementById('foodInput').value = q;
        setTimeout(getRecommendations, 500);
    }
}

// ── Init ───────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
    initTheme();
    loadTodaySpecial();
    handleURLParams();
});