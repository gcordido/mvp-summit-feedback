const API_BASE = '/api';

const api = {
  async get(path, auth = false) {
    const headers = {};
    if (auth) {
      const token = this.getToken();
      if (!token) {
        window.location.href = '/admin/login.html';
        return;
      }
      headers['Authorization'] = 'Bearer ' + token;
      headers['X-Auth-Token'] = token;
    }

    const res = await fetch(API_BASE + path, { headers });

    if (res.status === 401) {
      this.clearToken();
      window.location.href = '/admin/login.html';
      return;
    }

    if (!res.ok) {
      const err = await res.json().catch(function () { return {}; });
      throw new Error(err.error || err.detail || 'Request failed: ' + res.status);
    }

    return res.json();
  },

  async post(path, data, auth = false) {
    const headers = { 'Content-Type': 'application/json' };
    if (auth) {
      const token = this.getToken();
      if (!token) {
        window.location.href = '/admin/login.html';
        return;
      }
      headers['Authorization'] = 'Bearer ' + token;
      headers['X-Auth-Token'] = token;
    }

    const res = await fetch(API_BASE + path, {
      method: 'POST',
      headers: headers,
      body: JSON.stringify(data),
    });

    if (res.status === 401) {
      this.clearToken();
      window.location.href = '/admin/login.html';
      return;
    }

    if (!res.ok) {
      const err = await res.json().catch(function () { return {}; });
      throw new Error(err.error || err.detail || 'Request failed: ' + res.status);
    }

    return res.json();
  },

  getToken() {
    return localStorage.getItem('admin_token');
  },

  setToken(token) {
    localStorage.setItem('admin_token', token);
  },

  clearToken() {
    localStorage.removeItem('admin_token');
  },

  isAuthenticated() {
    return !!this.getToken();
  },
};
