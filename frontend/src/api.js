const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api/v1';

async function request(path, options = {}, token = null) {
  const headers = {
    'Content-Type': 'application/json',
    ...(options.headers || {}),
  };
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }

  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...options,
    headers,
  });

  const contentType = response.headers.get('content-type') || '';
  const body = contentType.includes('application/json') ? await response.json() : await response.text();

  if (!response.ok) {
    const message = body?.detail || body?.message || 'Request failed';
    throw new Error(message);
  }

  return body;
}

export const api = {
  listCourses: (params = {}) => {
    const searchParams = new URLSearchParams();
    Object.entries(params).forEach(([key, value]) => {
      if (value !== undefined && value !== null && value !== '') searchParams.set(key, value);
    });
    return request(`/catalog/courses${searchParams.toString() ? `?${searchParams.toString()}` : ''}`);
  },
  getCourse: (courseId) => request(`/catalog/courses/${courseId}`),
  listTutors: () => request('/catalog/tutors'),
  listCart: (token) => request('/cart', {}, token),
  addCartItem: (token, payload) => request('/cart/items', { method: 'POST', body: JSON.stringify(payload) }, token),
  removeCartItem: (token, courseId) => request(`/cart/items/${courseId}`, { method: 'DELETE' }, token),
  listWishlist: (token) => request('/wishlist', {}, token),
  addWishlistItem: (token, payload) => request('/wishlist', { method: 'POST', body: JSON.stringify(payload) }, token),
  removeWishlistItem: (token, wishlistId) => request(`/wishlist/${wishlistId}`, { method: 'DELETE' }, token),
  login: (payload) => request('/auth/login', { method: 'POST', body: JSON.stringify(payload) }),
  register: (payload) => request('/auth/register', { method: 'POST', body: JSON.stringify(payload) }),
  me: (token) => request('/auth/me', {}, token),
  refresh: (payload) => request('/auth/refresh', { method: 'POST', body: JSON.stringify(payload) }),
  createOrder: (token, payload) => request('/orders', { method: 'POST', body: JSON.stringify(payload) }, token),
  listOrders: (token) => request('/orders', {}, token),
  cancelOrder: (token, orderId, payload) => request(`/orders/${orderId}/cancel`, { method: 'POST', body: JSON.stringify(payload) }, token),
  refundOrder: (token, orderId) => request(`/orders/${orderId}/refund`, { method: 'POST' }, token),
  createStripeIntent: (payload) => request('/payments/stripe/intent', { method: 'POST', body: JSON.stringify(payload) }),
  webhookStripe: (payload) => request('/payments/webhook/stripe', { method: 'POST', body: JSON.stringify(payload) }),
  listReviews: () => request('/reviews'),
  createReview: (token, payload) => request('/reviews', { method: 'POST', body: JSON.stringify(payload) }, token),
  listEditorials: () => request('/editorials'),
  catalogXml: () => request('/embed/catalog.xml'),
  meetingLink: (token, courseId) => request(`/delivery/meeting-link/${courseId}`, {}, token),
};

export { API_BASE_URL };
