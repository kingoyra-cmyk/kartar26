// ─────────────────────────────────────────────
//  Kartar2026 · Frontend Logic (Vanilla JS)
// ─────────────────────────────────────────────

// ── Global State ──────────────────────────────
const state = {
    members: [],
    events: [],
    users: [],
    settings: {},
    searchQuery: '',
    selectedDivision: 'Semua',
    isAdmin: false,
    role: 'moderator',
    username: '',
    currentEditMemberId: null,
    currentDeleteTarget: null,
};

const DIVISIONS = [
    'Semua',
    'Pengurus Harian',
    'Divisi Humas & Kemitraan',
    'Divisi Kesenian & Olahraga',
    'Divisi Pengabdian Masyarakat',
    'Divisi Keagamaan',
    'Divisi Kewirausahaan',
    'Divisi Pendidikan & Iptek',
];

// ── Boot ─────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
    setupEventListeners();
    renderDivisionFilters();
    populateDivisionDropdowns();
    checkAuthStatus();
    fetchMembers();
    fetchEvents();
    fetchSettings();
    loadRememberedCredentials();
});

// ── Event Listeners ───────────────────────────
function setupEventListeners() {
    // Real-time search (debounced)
    let searchTimer;
    document.getElementById('search-input')?.addEventListener('input', e => {
        clearTimeout(searchTimer);
        state.searchQuery = e.target.value;
        searchTimer = setTimeout(fetchMembers, 280);
    });

    // Image previews
    setupImagePreview('member-foto-input',      'member-foto-preview',      'member-foto-placeholder');
    setupImagePreview('edit-member-foto-input', 'edit-member-foto-preview', 'edit-member-foto-placeholder');
    setupImagePreview('event-poster-input',     'event-poster-preview',     'event-poster-placeholder');

    setupFormSubmit('login-form', async fd => {
        const data = Object.fromEntries(fd);
        const res = await apiRequest('/api/login', 'POST', data, true);
        if (res.status === 'success') {
            // Simpan sandi jika centang "Ingat Sandi"
            const rememberChecked = document.getElementById('remember-me-checkbox')?.checked;
            if (rememberChecked) {
                localStorage.setItem('kartar_remember', JSON.stringify({ username: data.username, password: data.password }));
            } else {
                localStorage.removeItem('kartar_remember');
            }
            state.isAdmin = true;
            state.role = res.role;
            state.username = res.username;
            hideModal('login-modal');
            updateUIForRole();
            showToast(`Selamat datang, ${res.username}! 👋`, 'success');
            fetchMembers(); fetchEvents();
            if (state.role === 'admin') fetchUsers();
        } else {
            showToast(res.message || 'Login gagal!', 'error');
        }
    });

    setupFormSubmit('settings-form', async () => {
        const payload = {
            org_name:            document.getElementById('setting-org-name')?.value.trim() || '',
            org_description:     document.getElementById('setting-org-description')?.value.trim() || '',
            org_visi:            document.getElementById('setting-org-visi')?.value.trim() || '',
            org_misi:            document.getElementById('setting-org-misi')?.value.trim() || '',
            org_address:         document.getElementById('setting-org-address')?.value.trim() || '',
            instagram_url:       document.getElementById('setting-instagram-url')?.value.trim() || '',
            instagram_username:  document.getElementById('setting-instagram-username')?.value.trim() || '',
            tiktok_url:          document.getElementById('setting-tiktok-url')?.value.trim() || '',
            tiktok_username:     document.getElementById('setting-tiktok-username')?.value.trim() || '',
            whatsapp_number:     document.getElementById('setting-whatsapp-number')?.value.trim() || '',
            youtube_url:         document.getElementById('setting-youtube-url')?.value.trim() || '',
            facebook_url:        document.getElementById('setting-facebook-url')?.value.trim() || '',
        };
        const res = await apiRequest('/api/settings', 'PUT', payload, true);
        if (res.status === 'success') {
            showToast(res.message, 'success');
            await fetchSettings();
        } else showToast(res.message, 'error');
    });

    setupFormSubmit('add-member-form', async fd => {
        const res = await apiRequest('/api/members', 'POST', fd);
        if (res.status === 'success') {
            showToast(res.message, 'success');
            hideModal('add-member-modal');
            resetForm('add-member-form');
            resetImagePreview('member-foto-preview', 'member-foto-placeholder');
            fetchMembers();
        } else showToast(res.message, 'error');
    });

    setupFormSubmit('edit-member-form', async fd => {
        const res = await apiRequest(`/api/members/${state.currentEditMemberId}`, 'PUT', fd);
        if (res.status === 'success') {
            showToast(res.message, 'success');
            hideModal('edit-member-modal');
            fetchMembers();
        } else showToast(res.message, 'error');
    });

    setupFormSubmit('add-event-form', async fd => {
        const res = await apiRequest('/api/events', 'POST', fd);
        if (res.status === 'success') {
            showToast(res.message, 'success');
            hideModal('add-event-modal');
            resetForm('add-event-form');
            resetImagePreview('event-poster-preview', 'event-poster-placeholder');
            fetchEvents();
        } else showToast(res.message, 'error');
    });

    setupFormSubmit('add-user-form', async fd => {
        const res = await apiRequest('/api/users', 'POST', Object.fromEntries(fd), true);
        if (res.status === 'success') {
            showToast(res.message, 'success');
            hideModal('add-user-modal');
            resetForm('add-user-form');
            fetchUsers();
        } else showToast(res.message, 'error');
    });

    document.getElementById('confirm-delete-btn')?.addEventListener('click', executeDelete);
}

// ── Auth ──────────────────────────────────────
async function checkAuthStatus() {
    const res = await apiRequest('/api/auth-check', 'GET');
    state.isAdmin   = res.status === 'authenticated';
    state.role      = res.role || 'moderator';
    state.username  = res.username || '';
    updateUIForRole();
    if (state.isAdmin && state.role === 'admin') fetchUsers();
}

function updateUIForRole() {
    const isAdmin = state.isAdmin;
    document.querySelectorAll('.admin-only').forEach(el => {
        el.classList.toggle('hidden', !isAdmin);
        if (!isAdmin) el.classList.remove('flex');
        else el.classList.add('flex');
    });

    const isSuperAdmin = isAdmin && state.role === 'admin';
    document.querySelectorAll('.admin-only-feature').forEach(el => {
        el.classList.toggle('hidden', !isSuperAdmin);
    });

    document.querySelectorAll('.guest-only').forEach(el =>
        el.classList.toggle('hidden', isAdmin)
    );
    const el = document.getElementById('admin-username');
    if (el) el.textContent = state.username;
}

async function handleLogout() {
    await apiRequest('/api/logout', 'POST', null, true);
    state.isAdmin = false;
    state.role = 'moderator';
    state.username = '';
    updateUIForRole();
    showToast('Anda telah keluar dari dashboard admin.', 'info');
    switchTab('public-tab');
    fetchMembers(); fetchEvents();
}
window.handleLogout = handleLogout;

// ── Data Fetching ─────────────────────────────
async function fetchMembers() {
    const container = document.getElementById('member-list-container');
    // Skeleton loader
    if (container) {
        container.innerHTML = Array.from({length: 3}).map(() => `
            <div class="glass-card rounded-2xl p-6 flex flex-col items-center gap-3 animate-pulse">
                <div class="w-20 h-20 rounded-full bg-slate-200"></div>
                <div class="h-3 w-24 bg-slate-200 rounded-full"></div>
                <div class="h-2.5 w-16 bg-slate-100 rounded-full"></div>
            </div>`).join('');
    }

    const params = new URLSearchParams({ search: state.searchQuery, divisi: state.selectedDivision });
    const res = await apiRequest(`/api/members?${params}`, 'GET');
    if (res.status === 'success') {
        state.members = res.data;
        renderMembers();
        renderAdminMembersTable();
        // Update hero stat
        const statEl = document.getElementById('stat-member-count');
        if (statEl) statEl.textContent = res.data.length;
    }
}

async function fetchEvents() {
    const res = await apiRequest('/api/events', 'GET');
    if (res.status === 'success') {
        state.events = res.data;
        renderEvents();
        renderAdminEventsTable();
        // Update hero stat & badge
        const statEl = document.getElementById('stat-event-count');
        const badge = document.getElementById('event-count-badge');
        if (statEl) statEl.textContent = res.data.length;
        if (badge) badge.textContent = `${res.data.length} Agenda`;
    }
}

// ── Render: Member Cards ──────────────────────
function renderMembers() {
    const container = document.getElementById('member-list-container');
    if (!container) return;

    if (!state.members.length) {
        container.innerHTML = `
            <div class="col-span-full glass-card rounded-2xl py-16 flex flex-col items-center justify-center text-center gap-3">
                <div class="w-16 h-16 rounded-2xl bg-slate-100 flex items-center justify-center">
                    <svg class="w-8 h-8 text-slate-300" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5" d="M17 20h5v-2a3 3 0 00-5.356-1.857M17 20H7m10 0v-2c0-.656-.126-1.283-.356-1.857M7 20H2v-2a3 3 0 015.356-1.857M7 20v-2c0-.656.126-1.283.356-1.857m0 0a5.002 5.002 0 019.288 0M15 7a3 3 0 11-6 0 3 3 0 016 0z"/>
                    </svg>
                </div>
                <div>
                    <p class="font-heading font-bold text-slate-700">Anggota Tidak Ditemukan</p>
                    <p class="text-xs text-slate-400 mt-1">Coba ubah kata kunci atau pilih divisi lain.</p>
                </div>
            </div>`;
        return;
    }

    container.innerHTML = '';
    state.members.forEach((m, i) => {
        const card = document.createElement('div');
        card.className = 'member-card glass-card rounded-2xl p-6 flex flex-col items-center text-center relative overflow-hidden animate-fade-in';
        card.style.animationDelay = `${i * 55}ms`;

        const fotoUrl  = `/static/uploads/members/${m.foto_path}`;
        const badge    = getDivisionBadgeClass(m.divisi);

        card.innerHTML = `
            <!-- Photo Ring -->
            <div class="photo-ring mb-4">
                <img src="${fotoUrl}" alt="${m.nama}"
                     class="w-20 h-20 rounded-full object-cover bg-slate-100 block"
                     onerror="this.src='https://ui-avatars.com/api/?name=${encodeURIComponent(m.nama)}&background=8EACCD&color=fff&size=128'">
            </div>

            <!-- Info -->
            <h3 class="font-heading font-extrabold text-charcoal text-lg leading-tight mb-0.5 line-clamp-1 w-full" title="${m.nama}">${m.nama}</h3>
            <p class="text-sm font-bold text-primary mb-3">${m.jabatan}</p>

            <!-- Division Badge -->
            <span class="badge-divisi ${badge} mb-2">${m.divisi}</span>

            <!-- NIM/NIK -->
            <p class="text-[10px] text-slate-400 font-medium mt-auto pt-3 border-t border-black/5 w-full">NIM/NIK: ${m.nik_nim}</p>
        `;
        container.appendChild(card);
    });
}

// ── Render: Event Sidebar Cards ───────────────
function renderEvents() {
    const container = document.getElementById('event-list-container');
    if (!container) return;

    if (!state.events.length) {
        container.innerHTML = `
            <div class="flex flex-col items-center justify-center py-10 text-center gap-3 rounded-2xl bg-black/[0.02] border border-dashed border-black/10">
                <div class="w-12 h-12 rounded-xl bg-secondary/15 flex items-center justify-center">
                    <svg class="w-6 h-6 text-green-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5" d="M8 7V3m8 4V3m-9 8h10M5 21h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v12a2 2 0 002 2z"/>
                    </svg>
                </div>
                <div>
                    <p class="text-sm font-bold text-slate-600">Belum Ada Agenda</p>
                    <p class="text-xs text-slate-400 mt-0.5">Pantau terus untuk info kegiatan terbaru!</p>
                </div>
            </div>`;
        return;
    }

    container.innerHTML = '';
    state.events.forEach((ev, i) => {
        const card = document.createElement('div');
        card.className = 'event-card glass-card rounded-2xl overflow-hidden border border-white/60 animate-fade-in';
        card.style.animationDelay = `${i * 80}ms`;

        const posterUrl = ev.poster_path
            ? `/static/uploads/events/${ev.poster_path}`
            : null;

        // Format date
        const d = new Date(ev.tanggal);
        const day   = d.toLocaleDateString('id-ID', { day: '2-digit' });
        const month = d.toLocaleDateString('id-ID', { month: 'short' });
        const year  = d.getFullYear();

        // Unique ID for read-more toggle
        const uid   = `ev-desc-${ev.id}`;
        const btnId = `ev-readmore-${ev.id}`;

        // Truncate description at 120 chars
        const shortLimit = 120;
        const isLong     = ev.deskripsi.length > shortLimit;
        const shortDesc  = isLong ? ev.deskripsi.slice(0, shortLimit).trimEnd() + '…' : ev.deskripsi;

        // Escape backticks for inline onclick
        const fullEsc  = ev.deskripsi.replace(/\\/g,'\\\\').replace(/`/g,'\\`');
        const shortEsc = shortDesc.replace(/\\/g,'\\\\').replace(/`/g,'\\`');

        card.innerHTML = `
            <!-- Poster Banner -->
            ${posterUrl ? `
            <div class="w-full h-36 overflow-hidden">
                <img src="${posterUrl}" alt="${ev.nama_event}"
                     class="w-full h-full object-cover hover:scale-105 transition-transform duration-700">
            </div>` : `
            <div class="w-full h-16 bg-gradient-to-r from-secondary/20 via-primary/15 to-accent/20 flex items-center justify-center gap-2">
                <svg class="w-5 h-5 text-primary/40" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5" d="M8 7V3m8 4V3m-9 8h10M5 21h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v12a2 2 0 002 2z"/></svg>
                <span class="text-xs font-semibold text-primary/40">Tidak ada poster</span>
            </div>`}

            <!-- Content -->
            <div class="p-4">
                <!-- Date + Title -->
                <div class="flex items-start gap-3">
                    <!-- Date badge -->
                    <div class="flex-shrink-0 w-12 text-center bg-primary/10 rounded-xl p-2 border border-primary/15">
                        <div class="font-heading text-xl font-extrabold text-primary leading-none">${day}</div>
                        <div class="text-[11px] font-bold text-primary/70 uppercase tracking-wide">${month}</div>
                        <div class="text-[10px] text-slate-400">${year}</div>
                    </div>
                    <div class="flex-1 min-w-0">
                        <h4 class="font-heading font-extrabold text-charcoal text-base leading-snug mb-1.5 break-words">${ev.nama_event}</h4>
                        <div class="flex items-start gap-1.5 text-[13px] text-slate-500 font-medium">
                            <svg class="w-3.5 h-3.5 flex-shrink-0 text-secondary mt-0.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2.5" d="M17.657 16.657L13.414 20.9a1.998 1.998 0 01-2.827 0l-4.244-4.243a8 8 0 1111.314 0z"/>
                                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2.5" d="M15 11a3 3 0 11-6 0 3 3 0 016 0z"/>
                            </svg>
                            <span class="break-words">${ev.lokasi}</span>
                        </div>
                    </div>
                </div>

                <!-- Description with Read More toggle -->
                <div class="mt-3 pt-3 border-t border-black/5">
                    <p id="${uid}" class="text-sm text-slate-600 leading-relaxed break-words">${shortDesc}</p>
                    ${isLong ? `
                    <button id="${btnId}"
                        onclick="toggleReadMore('${uid}','${btnId}',\`${fullEsc}\`,\`${shortEsc}\`)"
                        class="mt-2 text-xs font-bold text-primary hover:text-primary-dark transition-colors flex items-center gap-1">
                        Baca Selengkapnya
                        <svg class="w-3 h-3 transition-transform duration-300" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2.5" d="M19 9l-7 7-7-7"/>
                        </svg>
                    </button>` : ''}
                </div>
            </div>
        `;
        container.appendChild(card);
    });
}

window.toggleReadMore = function (textId, btnId, fullText, shortText) {
    const p = document.getElementById(textId);
    const btn = document.getElementById(btnId);
    if (!p || !btn) return;

    const isCollapsed = btn.getAttribute('data-collapsed') !== 'false';

    if (isCollapsed) {
        p.textContent = fullText;
        btn.innerHTML = `
            Sembunyikan
            <svg class="w-3 h-3 rotate-180 transition-transform duration-300" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2.5" d="M19 9l-7 7-7-7"/>
            </svg>
        `;
        btn.setAttribute('data-collapsed', 'false');
    } else {
        p.textContent = shortText;
        btn.innerHTML = `
            Baca Selengkapnya
            <svg class="w-3 h-3 transition-transform duration-300" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2.5" d="M19 9l-7 7-7-7"/>
            </svg>
        `;
        btn.setAttribute('data-collapsed', 'true');
    }
};

// ── Render: Admin Member Table ────────────────
function renderAdminMembersTable() {
    const tbody = document.getElementById('admin-members-table-body');
    if (!tbody) return;

    if (!state.members.length) {
        tbody.innerHTML = `<tr><td colspan="5" class="px-5 py-12 text-center text-sm text-slate-400">Belum ada data anggota.</td></tr>`;
        return;
    }
    tbody.innerHTML = '';
    state.members.forEach(m => {
        const tr = document.createElement('tr');
        tr.className = 'table-row bg-white/30';
        const badge = getDivisionBadgeClass(m.divisi);
        const fotoUrl = `/static/uploads/members/${m.foto_path}`;
        
        const deleteBtn = state.role === 'admin'
            ? `<button onclick="confirmDelete('member',${m.id},'${m.nama.replace(/'/g,"&apos;")}')" class="text-xs font-bold text-red-400 hover:text-red-600 transition-colors">Hapus</button>`
            : '';

        tr.innerHTML = `
            <td class="px-5 py-3.5">
                <div class="flex items-center gap-3">
                    <img src="${fotoUrl}" alt="${m.nama}"
                         class="w-9 h-9 rounded-xl object-cover bg-slate-100 border border-white shadow-sm flex-shrink-0"
                         onerror="this.src='https://ui-avatars.com/api/?name=${encodeURIComponent(m.nama)}&background=8EACCD&color=fff&size=80'">
                    <span class="text-sm font-bold text-charcoal">${m.nama}</span>
                </div>
            </td>
            <td class="px-5 py-3.5 text-xs text-slate-500 font-mono">${m.nik_nim}</td>
            <td class="px-5 py-3.5"><span class="badge-divisi ${badge}">${m.divisi}</span></td>
            <td class="px-5 py-3.5 text-sm text-slate-600 font-semibold">${m.jabatan}</td>
            <td class="px-5 py-3.5 text-right whitespace-nowrap">
                <button onclick='openEditMemberModal(${JSON.stringify(m).replace(/'/g,"&apos;")})' class="text-xs font-bold text-primary hover:text-primary-dark mr-3 transition-colors">Edit</button>
                ${deleteBtn}
            </td>`;
        tbody.appendChild(tr);
    });
}

// ── Render: Admin Event Table ─────────────────
function renderAdminEventsTable() {
    const tbody = document.getElementById('admin-events-table-body');
    if (!tbody) return;

    if (!state.events.length) {
        tbody.innerHTML = `<tr><td colspan="5" class="px-5 py-12 text-center text-sm text-slate-400">Belum ada data event.</td></tr>`;
        return;
    }
    tbody.innerHTML = '';
    state.events.forEach(ev => {
        const tr = document.createElement('tr');
        tr.className = 'table-row bg-white/30';
        const posterUrl = ev.poster_path
            ? `/static/uploads/events/${ev.poster_path}`
            : 'https://images.unsplash.com/photo-1511578314322-379afb476865?q=80&w=80&auto=format&fit=crop';
        const d = new Date(ev.tanggal);
        const tgl = d.toLocaleDateString('id-ID', { day:'numeric', month:'long', year:'numeric' });
        tr.innerHTML = `
            <td class="px-5 py-3.5">
                <div class="flex items-center gap-3">
                    <img src="${posterUrl}" alt="${ev.nama_event}" class="w-9 h-9 rounded-xl object-cover bg-slate-100 border border-white shadow-sm flex-shrink-0">
                    <span class="text-sm font-bold text-charcoal">${ev.nama_event}</span>
                </div>
            </td>
            <td class="px-5 py-3.5 text-xs text-slate-500">${tgl}</td>
            <td class="px-5 py-3.5 text-xs text-slate-500">${ev.lokasi}</td>
            <td class="px-5 py-3.5 text-xs text-slate-400 max-w-xs truncate">${ev.deskripsi}</td>
            <td class="px-5 py-3.5 text-right">
                <button onclick="confirmDelete('event',${ev.id},'${ev.nama_event.replace(/'/g,"&apos;")}')" class="text-xs font-bold text-red-400 hover:text-red-600 transition-colors">Hapus</button>
            </td>`;
        tbody.appendChild(tr);
    });
}

// ── Division Filters ─────────────────────────
function renderDivisionFilters() {
    const container = document.getElementById('division-filters');
    if (!container) return;
    container.innerHTML = '';
    DIVISIONS.forEach(div => {
        const btn = document.createElement('button');
        const active = state.selectedDivision === div;
        btn.textContent = div;
        btn.className = [
            'px-3.5 py-1.5 rounded-full text-xs font-bold whitespace-nowrap transition-all duration-300',
            active
                ? 'bg-gradient-to-r from-primary to-primary-dark text-white shadow-md shadow-primary/30'
                : 'bg-white/80 hover:bg-white text-slate-600 border border-black/8 hover:border-primary/30',
        ].join(' ');
        btn.addEventListener('click', () => {
            state.selectedDivision = div;
            renderDivisionFilters();
            fetchMembers();
        });
        container.appendChild(btn);
    });
}

function populateDivisionDropdowns() {
    ['member-divisi-select', 'edit-member-divisi-select'].forEach(id => {
        const sel = document.getElementById(id);
        if (!sel) return;
        sel.innerHTML = '';
        DIVISIONS.slice(1).forEach(div => {
            const opt = document.createElement('option');
            opt.value = div; opt.textContent = div;
            sel.appendChild(opt);
        });
    });
}

// ── Tab Routing ───────────────────────────────
window.switchTab = function (tabId) {
    const pub    = document.getElementById('public-section');
    const abt    = document.getElementById('about-section');
    const adm    = document.getElementById('admin-section');
    const nhome  = document.getElementById('nav-home');
    const nabout = document.getElementById('nav-about');
    const nadm   = document.getElementById('nav-admin');

    // Hide all sections
    pub?.classList.add('hidden');
    abt?.classList.add('hidden');
    adm?.classList.add('hidden');
    nhome?.classList.remove('active');
    nabout?.classList.remove('active');
    nadm?.classList.remove('active');

    if (tabId === 'admin-tab') {
        if (!state.isAdmin) {
            pub?.classList.remove('hidden');
            nhome?.classList.add('active');
            showModal('login-modal');
            return;
        }
        adm?.classList.remove('hidden');
        nadm?.classList.add('active');
        fetchMembers(); fetchEvents();
    } else if (tabId === 'about-tab') {
        abt?.classList.remove('hidden');
        nabout?.classList.add('active');
        fetchSettings();
    } else {
        pub?.classList.remove('hidden');
        nhome?.classList.add('active');
    }
};

window.switchAdminSubTab = function (sub) {
    const mSec = document.getElementById('admin-members-subsection');
    const eSec = document.getElementById('admin-events-subsection');
    const uSec = document.getElementById('admin-users-subsection');
    const sSec = document.getElementById('admin-settings-subsection');
    const mBtn = document.getElementById('btn-admin-subtab-members');
    const eBtn = document.getElementById('btn-admin-subtab-events');
    const uBtn = document.getElementById('btn-admin-subtab-users');
    const sBtn = document.getElementById('btn-admin-subtab-settings');

    mSec?.classList.add('hidden');
    eSec?.classList.add('hidden');
    uSec?.classList.add('hidden');
    sSec?.classList.add('hidden');
    mBtn?.classList.remove('active');
    eBtn?.classList.remove('active');
    uBtn?.classList.remove('active');
    sBtn?.classList.remove('active');

    if (sub === 'events') {
        eSec?.classList.remove('hidden');
        eBtn?.classList.add('active');
    } else if (sub === 'users') {
        uSec?.classList.remove('hidden');
        uBtn?.classList.add('active');
        fetchUsers();
    } else if (sub === 'settings') {
        sSec?.classList.remove('hidden');
        sBtn?.classList.add('active');
        fetchSettings();
    } else {
        mSec?.classList.remove('hidden');
        mBtn?.classList.add('active');
    }
};

// ── Settings & About Section ────────────────
async function fetchSettings() {
    const res = await apiRequest('/api/settings', 'GET');
    if (res.status === 'success') {
        state.settings = res.data;
        renderAboutSection(res.data);
        populateSettingsForm(res.data);
    }
}

function renderAboutSection(s) {
    // Hero text
    const orgName = s.org_name || 'Karang Taruna RW 07';
    const orgDesc = s.org_description || 'Organisasi kepemudaan yang aktif dalam kegiatan sosial, budaya, dan pemberdayaan masyarakat.';
    const nameEl = document.getElementById('about-org-name');
    const descEl = document.getElementById('about-org-desc');
    if (nameEl) nameEl.textContent = orgName;
    if (descEl) descEl.textContent = orgDesc;

    // Visi
    const orgVisi = s.org_visi || 'Mewujudkan pemuda-pemudi RW 07 yang bertakwa, berkarakter, kreatif, mandiri, dan aktif berkontribusi dalam pembangunan masyarakat secara inklusif.';
    const visiEl = document.getElementById('about-org-visi');
    if (visiEl) visiEl.textContent = orgVisi;

    // Misi
    const orgMisi = s.org_misi || "Meningkatkan iman dan takwa kepada Tuhan Yang Maha Esa di kalangan pemuda.\nMenyelenggarakan pelatihan kewirausahaan dan iptek untuk kemandirian ekonomi pemuda.\nMengaktifkan peran pemuda dalam pelestarian seni budaya, olahraga, dan kepedulian lingkungan.\nMenjadi mitra strategis pengurus RW dan RT dalam menyukseskan program pembangunan sosial.";
    const misiEl = document.getElementById('about-org-misi');
    if (misiEl) {
        const lines = orgMisi.split('\n').map(l => l.trim()).filter(l => l.length > 0);
        misiEl.innerHTML = lines.map(line => `
            <li class="flex items-start gap-2.5">
                <span class="w-1.5 h-1.5 rounded-full bg-secondary mt-2 flex-shrink-0"></span>
                <span>${line}</span>
            </li>
        `).join('');
    }

    // Alamat
    const orgAddress = s.org_address || 'Sekretariat Bersama RW 07, Jl. Pemuda Lestari No. 12, Kota Surabaya';
    const addressEl = document.getElementById('about-org-address');
    if (addressEl) addressEl.textContent = orgAddress;

    // Instagram
    const igCard = document.getElementById('card-instagram');
    const igUser = document.getElementById('about-instagram-username');
    if (igCard) {
        igCard.href = s.instagram_url || '#';
        igCard.style.pointerEvents = s.instagram_url ? 'auto' : 'none';
        igCard.style.opacity = s.instagram_url ? '1' : '0.5';
    }
    if (igUser) igUser.textContent = s.instagram_username || '@karangtaruna_rw07';

    // TikTok
    const ttCard = document.getElementById('card-tiktok');
    const ttUser = document.getElementById('about-tiktok-username');
    if (ttCard) {
        ttCard.href = s.tiktok_url || '#';
        ttCard.style.pointerEvents = s.tiktok_url ? 'auto' : 'none';
        ttCard.style.opacity = s.tiktok_url ? '1' : '0.5';
    }
    if (ttUser) ttUser.textContent = s.tiktok_username || '@karangtaruna.rw07';

    // WhatsApp
    const waCard = document.getElementById('card-whatsapp');
    const waNum  = document.getElementById('about-whatsapp-number');
    if (waCard) {
        const waUrl = s.whatsapp_number ? `https://wa.me/${s.whatsapp_number}` : '#';
        waCard.href = waUrl;
        waCard.style.pointerEvents = s.whatsapp_number ? 'auto' : 'none';
        waCard.style.opacity = s.whatsapp_number ? '1' : '0.5';
    }
    if (waNum) waNum.textContent = s.whatsapp_number ? `+${s.whatsapp_number}` : 'Belum dikonfigurasi';

    // YouTube
    const ytCard = document.getElementById('card-youtube');
    if (ytCard) {
        ytCard.href = s.youtube_url || '#';
        ytCard.style.pointerEvents = s.youtube_url ? 'auto' : 'none';
        ytCard.style.opacity = s.youtube_url ? '1' : '0.5';
    }
}

function populateSettingsForm(s) {
    const fields = {
        'setting-org-name':          s.org_name || '',
        'setting-org-description':   s.org_description || '',
        'setting-org-visi':          s.org_visi || '',
        'setting-org-misi':          s.org_misi || '',
        'setting-org-address':       s.org_address || '',
        'setting-instagram-url':     s.instagram_url || '',
        'setting-instagram-username':s.instagram_username || '',
        'setting-tiktok-url':        s.tiktok_url || '',
        'setting-tiktok-username':   s.tiktok_username || '',
        'setting-whatsapp-number':   s.whatsapp_number || '',
        'setting-youtube-url':       s.youtube_url || '',
        'setting-facebook-url':      s.facebook_url || '',
    };
    for (const [id, val] of Object.entries(fields)) {
        const el = document.getElementById(id);
        if (el) el.value = val;
    }
}

// ── Remember Me (localStorage) ────────────────
function loadRememberedCredentials() {
    try {
        const saved = localStorage.getItem('kartar_remember');
        if (!saved) return;
        const { username, password } = JSON.parse(saved);
        const uInput = document.getElementById('login-username-input');
        const pInput = document.getElementById('login-password-input');
        const cb     = document.getElementById('remember-me-checkbox');
        if (uInput) uInput.value = username || '';
        if (pInput) pInput.value = password || '';
        if (cb)     cb.checked = true;
    } catch (_) { /* abaikan */ }
}

// ── Render: Admin Users Table ─────────────────
async function fetchUsers() {
    if (!state.isAdmin || state.role !== 'admin') return;
    const res = await apiRequest('/api/users', 'GET');
    if (res.status === 'success') {
        state.users = res.data;
        renderAdminUsersTable();
    }
}

function renderAdminUsersTable() {
    const tbody = document.getElementById('admin-users-table-body');
    if (!tbody) return;

    if (!state.users.length) {
        tbody.innerHTML = `<tr><td colspan="3" class="px-5 py-12 text-center text-sm text-slate-400">Belum ada data user.</td></tr>`;
        return;
    }
    tbody.innerHTML = '';
    state.users.forEach(u => {
        const tr = document.createElement('tr');
        tr.className = 'table-row bg-white/30';
        
        const isSelf = state.username === u.username;
        const deleteBtn = isSelf 
            ? `<span class="text-xs text-slate-400 font-medium italic">Sedang Login</span>`
            : `<button onclick="confirmDelete('user',${u.id},'${u.username}')" class="text-xs font-bold text-red-400 hover:text-red-600 transition-colors">Hapus</button>`;

        const roleBadge = u.role === 'admin' 
            ? '<span class="px-2.5 py-0.5 rounded-full text-[10px] font-bold bg-purple-100 text-purple-700 border border-purple-200">Admin</span>' 
            : '<span class="px-2.5 py-0.5 rounded-full text-[10px] font-bold bg-blue-100 text-blue-700 border border-blue-200">Moderator</span>';

        tr.innerHTML = `
            <td class="px-5 py-3.5">
                <span class="text-sm font-bold text-charcoal">${u.username}</span>
            </td>
            <td class="px-5 py-3.5">${roleBadge}</td>
            <td class="px-5 py-3.5 text-right whitespace-nowrap">${deleteBtn}</td>`;
        tbody.appendChild(tr);
    });
}

// ── Modals ────────────────────────────────────
window.showModal = function (id) {
    const modal = document.getElementById(id);
    if (!modal) return;
    modal.classList.remove('hidden');
    modal.classList.add('flex');
    requestAnimationFrame(() => {
        const card = modal.querySelector('.glass-card');
        if (card) { card.classList.remove('modal-enter'); void card.offsetWidth; card.classList.add('modal-enter'); }
    });
};

window.hideModal = function (id) {
    const modal = document.getElementById(id);
    if (!modal) return;
    modal.classList.add('hidden');
    modal.classList.remove('flex');
};

window.openEditMemberModal = function (m) {
    state.currentEditMemberId = m.id;
    document.getElementById('edit-member-nama').value      = m.nama;
    document.getElementById('edit-member-nik_nim').value   = m.nik_nim;
    document.getElementById('edit-member-divisi-select').value = m.divisi;
    document.getElementById('edit-member-jabatan').value   = m.jabatan;

    const img = document.getElementById('edit-member-foto-preview');
    const ph  = document.getElementById('edit-member-foto-placeholder');
    if (img) {
        img.src = `/static/uploads/members/${m.foto_path}`;
        img.classList.remove('hidden');
        if (ph) ph.classList.add('hidden');
    }
    showModal('edit-member-modal');
};

window.confirmDelete = function (type, id, name) {
    state.currentDeleteTarget = { type, id, name };
    const titleEl = document.getElementById('delete-confirm-title');
    const descEl  = document.getElementById('delete-confirm-desc');
    
    let typeName = 'Event';
    if (type === 'member') typeName = 'Anggota';
    else if (type === 'user') typeName = 'User';

    if (titleEl) titleEl.textContent = `Hapus ${typeName}?`;
    if (descEl)  descEl.innerHTML = `Anda akan menghapus <strong>"${name}"</strong> secara permanen. Tindakan ini tidak bisa dibatalkan.`;
    showModal('delete-confirm-modal');
};

async function executeDelete() {
    if (!state.currentDeleteTarget) return;
    const { type, id } = state.currentDeleteTarget;
    
    let url = '';
    if (type === 'member') url = `/api/members/${id}`;
    else if (type === 'event') url = `/api/events/${id}`;
    else if (type === 'user') url = `/api/users/${id}`;

    const res = await apiRequest(url, 'DELETE');
    hideModal('delete-confirm-modal');
    if (res.status === 'success') {
        showToast(res.message, 'success');
        if (type === 'member') fetchMembers();
        else if (type === 'event') fetchEvents();
        else if (type === 'user') fetchUsers();
    } else showToast(res.message, 'error');
    state.currentDeleteTarget = null;
}

// ── Toast Notifications ───────────────────────
window.showToast = function (message, type = 'info') {
    const container = document.getElementById('toast-container');
    if (!container) return;

    const colors = {
        success: { border: '#86EFAC', icon: '#22C55E', bg: 'rgba(240,253,244,0.95)' },
        error:   { border: '#FCA5A5', icon: '#EF4444', bg: 'rgba(254,242,242,0.95)' },
        info:    { border: '#93C5FD', icon: '#3B82F6', bg: 'rgba(239,246,255,0.95)' },
    };
    const c = colors[type] || colors.info;

    const icons = {
        success: `<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2.5" d="M5 13l4 4L19 7"/>`,
        error:   `<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2.5" d="M6 18L18 6M6 6l12 12"/>`,
        info:    `<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"/>`,
    };

    const toast = document.createElement('div');
    toast.className = 'toast-box flex items-center gap-3 px-4 py-3 rounded-2xl border-l-4';
    toast.style.cssText = `background:${c.bg}; border-left-color:${c.border};`;
    toast.innerHTML = `
        <svg class="w-5 h-5 flex-shrink-0" fill="none" stroke="${c.icon}" viewBox="0 0 24 24">${icons[type] || icons.info}</svg>
        <span class="text-sm font-semibold text-slate-700 flex-1">${message}</span>
        <button onclick="this.parentElement.remove()" class="text-slate-300 hover:text-slate-500 ml-1 flex-shrink-0 transition-colors">
            <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2.5" d="M6 18L18 6M6 6l12 12"/></svg>
        </button>`;

    container.appendChild(toast);
    setTimeout(() => {
        toast.style.transition = 'opacity 0.4s, transform 0.4s';
        toast.style.opacity    = '0';
        toast.style.transform  = 'translateY(10px)';
        setTimeout(() => toast.remove(), 400);
    }, 4000);
};

// ── Helpers ───────────────────────────────────
async function apiRequest(url, method = 'GET', body = null, isJson = false) {
    const config = { method };
    if (body) {
        if (isJson) {
            config.headers = { 'Content-Type': 'application/json' };
            config.body = JSON.stringify(body);
        } else {
            config.body = body; // FormData
        }
    }
    try {
        const r = await fetch(url, config);
        return await r.json();
    } catch (e) {
        console.error('API Error:', e);
        return { status: 'error', message: 'Koneksi ke server gagal!' };
    }
}

function setupFormSubmit(formId, callback) {
    const form = document.getElementById(formId);
    if (!form) return;
    form.addEventListener('submit', e => { e.preventDefault(); callback(new FormData(form)); });
}

function setupImagePreview(inputId, imgId, placeholderId) {
    const input = document.getElementById(inputId);
    const img   = document.getElementById(imgId);
    const ph    = document.getElementById(placeholderId);
    if (!input || !img) return;

    input.addEventListener('change', e => {
        const file = e.target.files[0];
        if (!file) return;
        if (file.size > 2 * 1024 * 1024) {
            showToast('Ukuran file terlalu besar! Maksimal 2MB.', 'error');
            input.value = '';
            return;
        }
        const reader = new FileReader();
        reader.onload = ev => {
            img.src = ev.target.result;
            img.classList.remove('hidden');
            if (ph) ph.classList.add('hidden');
        };
        reader.readAsDataURL(file);
    });
}

function resetImagePreview(imgId, placeholderId) {
    const img = document.getElementById(imgId);
    const ph  = document.getElementById(placeholderId);
    if (img) { img.src = ''; img.classList.add('hidden'); }
    if (ph)  ph.classList.remove('hidden');
}

function resetForm(formId) {
    const form = document.getElementById(formId);
    if (form) form.reset();
}

function getDivisionBadgeClass(division) {
    if (division.includes('Pengurus') || division.includes('Harian'))  return 'bg-badge-pimpinan';
    if (division.includes('Humas'))      return 'bg-badge-humas';
    if (division.includes('Olahraga') || division.includes('Kesenian')) return 'bg-badge-olahraga';
    if (division.includes('Pengabdian') || division.includes('Sosial')) return 'bg-badge-sosial';
    if (division.includes('Keagamaan')) return 'bg-badge-sekretariat';
    if (division.includes('Kewirausahaan')) return 'bg-badge-keuangan';
    return 'bg-badge-default';
}
