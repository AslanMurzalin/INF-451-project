const API_BASE_URL = import.meta.env.VITE_API_URL || '/api/v1';

export async function request(endpoint, options = {}) {
  const headers = {
    'Content-Type': 'application/json',
    ...options.headers,
  };

  const config = {
    ...options,
    headers,
    credentials: 'include',
  };

  if (options.body && typeof options.body === 'object' && !(options.body instanceof FormData)) {
    config.body = JSON.stringify(options.body);
  }

  const url = endpoint.startsWith('http') ? endpoint : `${API_BASE_URL}${endpoint}`;
  
  try {
    let response = await fetch(url, config);

    // Refresh the HttpOnly access-token cookie once after expiry.
    const isAuthOperation = /^\/auth\/(login|token|refresh|logout)(\/|$)/.test(endpoint);
    if (response.status === 401 && !isAuthOperation) {
      const refreshToken = localStorage.getItem('refresh_token');
      if (refreshToken) {
        const refreshResponse = await fetch(`${API_BASE_URL}/auth/refresh`, {
          method: 'POST',
          credentials: 'include',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ refresh_token: refreshToken }),
        });
        const refreshed = await refreshResponse.json().catch(() => null);
        if (refreshResponse.ok && refreshed?.refresh_token) {
          localStorage.setItem('refresh_token', refreshed.refresh_token);
          localStorage.setItem('user_info', JSON.stringify({
            userId: refreshed.user_id,
            fullName: refreshed.full_name,
            email: refreshed.email,
            role: refreshed.role,
          }));
          response = await fetch(url, config);
        } else {
          localStorage.removeItem('refresh_token');
          localStorage.removeItem('user_info');
        }
      }
    }

    // If 401 Unauthorized, handle token expiration
    if (response.status === 401) {
      // Clear token and let state redirect to login if not already on login
      if (!window.location.pathname.includes('/login')) {
        localStorage.removeItem('refresh_token');
        localStorage.removeItem('user_info');
      }
    }

    const data = await response.json().catch(() => null);

    if (!response.ok) {
      let errorMsg = 'Request failed';
      if (typeof data?.detail === 'string') {
        errorMsg = data.detail;
      } else if (Array.isArray(data?.detail)) {
        errorMsg = data.detail.map(d => (typeof d === 'string' ? d : d.msg || JSON.stringify(d))).join(', ');
      } else if (data?.message) {
        errorMsg = data.message;
      } else if (data?.detail && typeof data.detail === 'object') {
        errorMsg = data.detail.msg || JSON.stringify(data.detail);
      } else {
        errorMsg = `Request failed with status ${response.status}`;
      }
      const error = new Error(errorMsg);
      error.status = response.status;
      error.data = data;
      throw error;
    }

    return data;
  } catch (err) {
    throw err;
  }
}

export default request;
