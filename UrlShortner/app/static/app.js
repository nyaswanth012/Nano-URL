const state = {
  accessToken: localStorage.getItem('access_token') || '',
  refreshToken: localStorage.getItem('refresh_token') || '',
  email: localStorage.getItem('user_email') || '',
  roles: JSON.parse(localStorage.getItem('user_roles') || '[]'),
  theme: localStorage.getItem('url_shortener_theme') || 'dark',
  authMode: 'login',
  currentPage: 0,
  totalPages: 1,
  searchQuery: '',
  editingId: null,
};

const $ = (id) => document.getElementById(id);

function showToast(message, type = 'success') {
  const el = document.createElement('div');
  el.className = `toast ${type}`;
  el.textContent = message;
  $('toastContainer').appendChild(el);
  setTimeout(() => el.remove(), 4000);
}

function applyTheme() {
  document.body.className = state.theme === 'light' ? 'theme-light' : '';
  $('themeToggle').textContent = state.theme === 'light' ? '🌙' : '☀';
  localStorage.setItem('url_shortener_theme', state.theme);
}

function isAdmin() {
  return Array.isArray(state.roles) && state.roles.includes('ROLE_ADMIN');
}

function setView(viewName) {
  ['landingView', 'dashboardView', 'adminView'].forEach((id) => $(id).classList.add('hidden'));
  if (viewName === 'dashboard' && state.accessToken) {
    $('dashboardView').classList.remove('hidden');
    $('userEmailDisplay').textContent = state.email;
    fetchUrls();
  } else if (viewName === 'admin' && state.accessToken && isAdmin()) {
    $('adminView').classList.remove('hidden');
    fetchAdminData();
  } else {
    $('landingView').classList.remove('hidden');
  }
}

function syncAuthUI() {
  const loggedIn = Boolean(state.accessToken);
  $('signInBtn').classList.toggle('hidden', loggedIn);
  $('signOutBtn').classList.toggle('hidden', !loggedIn);
  $('navDashboardBtn').classList.toggle('hidden', !loggedIn);
  $('navAdminBtn').classList.toggle('hidden', !(loggedIn && isAdmin()));
}

function saveAuth(data) {
  state.accessToken = data.accessToken;
  state.refreshToken = data.refreshToken;
  state.email = data.email;
  state.roles = data.roles || [];
  localStorage.setItem('access_token', state.accessToken);
  localStorage.setItem('refresh_token', state.refreshToken);
  localStorage.setItem('user_email', state.email);
  localStorage.setItem('user_roles', JSON.stringify(state.roles));
  syncAuthUI();
}

function logout(silent = false) {
  state.accessToken = '';
  state.refreshToken = '';
  state.email = '';
  state.roles = [];
  localStorage.removeItem('access_token');
  localStorage.removeItem('refresh_token');
  localStorage.removeItem('user_email');
  localStorage.removeItem('user_roles');
  syncAuthUI();
  setView('landing');
  if (!silent) showToast('Logged out successfully.');
}

async function apiCall(endpoint, options = {}) {
  const headers = { 'Content-Type': 'application/json', ...(options.headers || {}) };
  if (state.accessToken) headers.Authorization = `Bearer ${state.accessToken}`;

  let res = await fetch(endpoint, { ...options, headers });

  if (res.status === 401 && state.refreshToken) {
    const refreshRes = await fetch('/api/v1/auth/refresh', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ refreshToken: state.refreshToken }),
    });
    if (refreshRes.ok) {
      const refreshBody = await refreshRes.json();
      saveAuth(refreshBody.data);
      headers.Authorization = `Bearer ${state.accessToken}`;
      res = await fetch(endpoint, { ...options, headers });
    } else {
      logout(true);
      showToast('Session expired. Please log in again.', 'error');
    }
  }
  return res;
}

function validateUrlInput(url) {
  try {
    const parsed = new URL(url);
    return ['http:', 'https:', 'ftp:'].includes(parsed.protocol);
  } catch {
    return false;
  }
}

function escapeHtml(text) {
  const div = document.createElement('div');
  div.textContent = text == null ? '' : String(text);
  return div.innerHTML;
}

async function createShortUrl(longUrl, customAlias, expirationDate, isAuthenticated) {
  if (!validateUrlInput(longUrl)) {
    throw new Error('Invalid URL format. Include http:// or https://');
  }
  const payload = {
    longUrl,
    customAlias: customAlias.trim() || null,
    expirationDate: expirationDate ? new Date(expirationDate).toISOString() : null,
  };
  const endpoint = isAuthenticated ? '/api/v1/urls' : '/api/v1/urls/public';
  const res = await apiCall(endpoint, { method: 'POST', body: JSON.stringify(payload) });
  const body = await res.json();
  if (!res.ok) {
    const detail = body.errors && body.errors.length ? body.errors[0].message : body.message;
    throw new Error(detail || 'Error creating short URL');
  }
  return body.data;
}

async function fetchUrls() {
  const listEl = $('urlList');
  listEl.innerHTML = '<div class="empty-placeholder">Loading links...</div>';

  let endpoint = `/api/v1/urls?page=${state.currentPage}&size=6`;
  if (state.searchQuery.trim()) {
    endpoint = `/api/v1/urls/search?keyword=${encodeURIComponent(state.searchQuery.trim())}&page=${state.currentPage}&size=6`;
  }

  try {
    const res = await apiCall(endpoint);
    if (!res.ok) throw new Error('Failed to load URLs');
    const body = await res.json();
    const pageData = body.data;
    const urls = pageData.content || [];

    $('urlCountLabel').textContent = pageData.totalElements;
    $('statTotalUrls').textContent = pageData.totalElements;
    const totalClicks = urls.reduce((sum, u) => sum + (u.clicks || 0), 0);
    $('statTotalClicks').textContent = totalClicks;
    $('statAvgClicks').textContent = pageData.totalElements > 0 ? (totalClicks / urls.length || 0).toFixed(1) : '0';

    state.totalPages = pageData.totalPages || 1;
    $('pagination').classList.toggle('hidden', state.totalPages <= 1);
    $('pageIndicator').textContent = `Page ${state.currentPage + 1} of ${state.totalPages}`;
    $('prevPageBtn').disabled = state.currentPage === 0;
    $('nextPageBtn').disabled = state.currentPage >= state.totalPages - 1;

    if (!urls.length) {
      listEl.innerHTML = '<div class="empty-placeholder">No URLs found. Create your first shortened link above!</div>';
      return;
    }

    listEl.innerHTML = urls.map((u) => {
      const created = new Date(u.createdAt).toLocaleDateString();
      const expiryHtml = u.expirationDate
        ? `<span style="color: var(--warning)">Expires: ${new Date(u.expirationDate).toLocaleDateString()}</span>`
        : '';
      const editHtml = state.editingId === u.id
        ? `<div class="inline-edit-row">
             <input class="config-input" id="editInput-${u.id}" value="${escapeHtml(u.longUrl)}" style="flex:1" />
             <button class="btn btn-primary" data-action="save" data-id="${u.id}">Save</button>
             <button class="btn btn-secondary" data-action="cancel">Cancel</button>
           </div>`
        : `<span class="long-url" title="${escapeHtml(u.longUrl)}">${escapeHtml(u.longUrl)}</span>`;

      return `
        <div class="url-item">
          <div class="url-item-details">
            <div class="url-item-title">
              <a class="short-link" href="${escapeHtml(u.shortUrl)}" target="_blank" rel="noopener noreferrer">${escapeHtml(u.shortUrl)}</a>
              <span class="alias-badge">${escapeHtml(u.shortCode)}</span>
            </div>
            ${editHtml}
            <div class="url-meta">
              <span>Created: ${created}</span>
              ${expiryHtml}
            </div>
          </div>
          <div class="url-actions">
            <span class="click-badge">${u.clicks} clicks</span>
            <button class="btn-icon" title="Copy" data-action="copy" data-url="${escapeHtml(u.shortUrl)}">Copy</button>
            <button class="btn-icon" title="Edit" data-action="edit" data-id="${u.id}">Edit</button>
            <button class="btn-icon btn-danger" title="Delete" data-action="delete" data-id="${u.id}">Delete</button>
          </div>
        </div>
      `;
    }).join('');
  } catch (err) {
    listEl.innerHTML = `<div class="empty-placeholder">${escapeHtml(err.message)}</div>`;
    showToast(err.message, 'error');
  }
}

async function fetchAdminData() {
  try {
    const [analyticsRes, usersRes] = await Promise.all([
      apiCall('/api/v1/admin/analytics'),
      apiCall('/api/v1/admin/users?page=0&size=50'),
    ]);
    if (!analyticsRes.ok || !usersRes.ok) throw new Error('Admin access failed');

    const analytics = (await analyticsRes.json()).data;
    const users = (await usersRes.json()).data.content || [];

    $('adminTotalUsers').textContent = analytics.totalUsers;
    $('adminTotalUrls').textContent = analytics.totalUrls;
    $('adminTotalClicks').textContent = analytics.totalClicks;

    const renderDist = (elId, mapObj) => {
      const entries = Object.entries(mapObj || {});
      $(elId).innerHTML = entries.length
        ? entries.map(([k, v]) => `<div class="dist-row"><span>${escapeHtml(k)}</span><strong>${v}</strong></div>`).join('')
        : '<div class="result-sub">No click data yet.</div>';
    };
    renderDist('distBrowsers', analytics.browserDistribution);
    renderDist('distOs', analytics.osDistribution);
    renderDist('distDevices', analytics.deviceDistribution);

    $('adminUsersList').innerHTML = users.map((u) => {
      const isUserAdmin = (u.roles || []).includes('ROLE_ADMIN');
      const statusBadge = u.isBlocked
        ? '<span class="alias-badge status-blocked">BLOCKED</span>'
        : '<span class="alias-badge">ACTIVE</span>';
      const actionBtn = isUserAdmin
        ? ''
        : u.isBlocked
          ? `<button class="btn btn-secondary" data-admin="unblock" data-id="${u.id}">Unblock</button>`
          : `<button class="btn btn-danger" data-admin="block" data-id="${u.id}">Block</button>`;
      return `
        <div class="url-item">
          <div class="url-item-details">
            <div class="url-item-title">
              <strong>${escapeHtml(u.email)}</strong>
              ${statusBadge}
              <span class="alias-badge">${escapeHtml((u.roles || []).join(', '))}</span>
            </div>
            <div class="url-meta"><span>Joined: ${new Date(u.createdAt).toLocaleDateString()}</span></div>
          </div>
          <div class="url-actions">${actionBtn}</div>
        </div>
      `;
    }).join('');
  } catch (err) {
    showToast(err.message, 'error');
  }
}

function openAuthModal(mode = 'login') {
  state.authMode = mode;
  $('authTitle').textContent = mode === 'login' ? 'Welcome Back' : 'Get Started';
  $('authDesc').textContent =
    mode === 'login'
      ? 'Access your shortener dashboard console'
      : 'Register a new account to track links and custom aliases';
  $('authSubmitBtn').textContent = mode === 'login' ? 'Sign In' : 'Sign Up';
  $('authSwitchText').textContent = mode === 'login' ? "Don't have an account?" : 'Already registered?';
  $('authSwitchBtn').textContent = mode === 'login' ? 'Create one now' : 'Sign in here';
  $('authOverlay').classList.remove('hidden');
}

// Event Wiring
applyTheme();
syncAuthUI();
setView(state.accessToken ? 'dashboard' : 'landing');

$('themeToggle').addEventListener('click', () => {
  state.theme = state.theme === 'dark' ? 'light' : 'dark';
  applyTheme();
});

$('logoBtn').addEventListener('click', (e) => {
  e.preventDefault();
  setView(state.accessToken ? 'dashboard' : 'landing');
});
$('navDashboardBtn').addEventListener('click', () => setView('dashboard'));
$('navAdminBtn').addEventListener('click', () => setView('admin'));
$('backHomeBtn').addEventListener('click', () => setView('landing'));
$('adminBackBtn').addEventListener('click', () => setView('dashboard'));

$('signInBtn').addEventListener('click', () => openAuthModal('login'));
$('signOutBtn').addEventListener('click', () => logout(false));
$('authCloseBtn').addEventListener('click', () => $('authOverlay').classList.add('hidden'));
$('authSwitchBtn').addEventListener('click', () =>
  openAuthModal(state.authMode === 'login' ? 'signup' : 'login')
);

$('togglePublicOptions').addEventListener('click', () => {
  $('publicOptions').classList.toggle('hidden');
});

$('publicShortenForm').addEventListener('submit', async (e) => {
  e.preventDefault();
  try {
    const data = await createShortUrl(
      $('publicLongUrl').value,
      $('publicAlias').value,
      $('publicExpiry').value,
      Boolean(state.accessToken)
    );
    $('publicResultLink').href = data.shortUrl;
    $('publicResultLink').textContent = data.shortUrl;
    $('publicResultTarget').textContent = data.longUrl;
    $('publicResult').classList.remove('hidden');
    showToast('Short URL created!');
  } catch (err) {
    showToast(err.message, 'error');
  }
});

$('publicCopyBtn').addEventListener('click', () => {
  navigator.clipboard.writeText($('publicResultLink').textContent);
  showToast('Short link copied!');
});

$('dashShortenForm').addEventListener('submit', async (e) => {
  e.preventDefault();
  try {
    await createShortUrl($('dashLongUrl').value, $('dashAlias').value, $('dashExpiry').value, true);
    $('dashLongUrl').value = '';
    $('dashAlias').value = '';
    $('dashExpiry').value = '';
    state.currentPage = 0;
    showToast('URL shortened successfully!');
    fetchUrls();
  } catch (err) {
    showToast(err.message, 'error');
  }
});

$('authForm').addEventListener('submit', async (e) => {
  e.preventDefault();
  const endpoint = state.authMode === 'login' ? '/api/v1/auth/login' : '/api/v1/auth/signup';
  try {
    const res = await fetch(endpoint, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        email: $('authEmail').value.trim(),
        password: $('authPassword').value,
      }),
    });
    const body = await res.json();
    if (!res.ok) {
      const detail = body.errors && body.errors.length ? body.errors[0].message : body.message;
      throw new Error(detail || 'Authentication failed');
    }
    saveAuth(body.data);
    $('authOverlay').classList.add('hidden');
    $('authEmail').value = '';
    $('authPassword').value = '';
    showToast(state.authMode === 'login' ? 'Welcome back!' : 'Account created!');
    setView('dashboard');
  } catch (err) {
    showToast(err.message, 'error');
  }
});

let searchTimer = null;
$('searchInput').addEventListener('input', (e) => {
  clearTimeout(searchTimer);
  searchTimer = setTimeout(() => {
    state.searchQuery = e.target.value;
    state.currentPage = 0;
    fetchUrls();
  }, 350);
});

$('prevPageBtn').addEventListener('click', () => {
  if (state.currentPage > 0) {
    state.currentPage--;
    fetchUrls();
  }
});
$('nextPageBtn').addEventListener('click', () => {
  if (state.currentPage < state.totalPages - 1) {
    state.currentPage++;
    fetchUrls();
  }
});

$('urlList').addEventListener('click', async (e) => {
  const btn = e.target.closest('button');
  if (!btn) return;
  const action = btn.dataset.action;
  const id = Number(btn.dataset.id);

  if (action === 'copy') {
    navigator.clipboard.writeText(btn.dataset.url);
    showToast('Short link copied!');
  } else if (action === 'edit') {
    state.editingId = id;
    fetchUrls();
  } else if (action === 'cancel') {
    state.editingId = null;
    fetchUrls();
  } else if (action === 'save') {
    const input = $(`editInput-${id}`);
    const newUrl = input ? input.value.trim() : '';
    if (!validateUrlInput(newUrl)) {
      showToast('Invalid URL format.', 'error');
      return;
    }
    const res = await apiCall(`/api/v1/urls/${id}`, {
      method: 'PUT',
      body: JSON.stringify({ longUrl: newUrl }),
    });
    const body = await res.json();
    if (res.ok) {
      showToast('Destination URL updated.');
      state.editingId = null;
      fetchUrls();
    } else {
      showToast(body.message || 'Update failed', 'error');
    }
  } else if (action === 'delete') {
    if (!confirm('Are you sure you want to delete this short URL?')) return;
    const res = await apiCall(`/api/v1/urls/${id}`, { method: 'DELETE' });
    if (res.ok) {
      showToast('Short URL deleted.');
      fetchUrls();
    } else {
      const body = await res.json();
      showToast(body.message || 'Delete failed', 'error');
    }
  }
});

$('adminUsersList').addEventListener('click', async (e) => {
  const btn = e.target.closest('button');
  if (!btn) return;
  const action = btn.dataset.admin;
  const id = btn.dataset.id;
  if (!action || !id) return;

  const res = await apiCall(`/api/v1/admin/users/${id}/${action}`, { method: 'PUT' });
  const body = await res.json();
  if (res.ok) {
    showToast(body.message || `User ${action}ed.`);
    fetchAdminData();
  } else {
    showToast(body.message || 'Action failed', 'error');
  }
});
