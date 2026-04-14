import React, { useEffect, useState } from 'react';
import { Link, Navigate, Route, Routes, useNavigate, useParams, useSearchParams } from 'react-router-dom';
import { api } from './api';

const demoCredentials = {
  user: { email: 'user@example.com', password: 'User123!' },
  admin: { email: 'admin@example.com', password: 'Admin123!' },
  tutor: { email: 'tutor@example.com', password: 'Tutor123!' },
  editor: { email: 'editor@example.com', password: 'Editor123!' },
};

function readStoredAuth() {
  try {
    const raw = localStorage.getItem('tmp_auth');
    return raw ? JSON.parse(raw) : null;
  } catch {
    return null;
  }
}

function storeAuth(auth) {
  localStorage.setItem('tmp_auth', JSON.stringify(auth));
}

function clearAuth() {
  localStorage.removeItem('tmp_auth');
}

function useAuth() {
  const [auth, setAuth] = useState(readStoredAuth());
  const [profile, setProfile] = useState(null);

  useEffect(() => {
    if (!auth?.access_token) {
      setProfile(null);
      return;
    }
    api
      .me(auth.access_token)
      .then(setProfile)
      .catch(() => {
        clearAuth();
        setAuth(null);
      });
  }, [auth]);

  const login = async (email, password) => {
    const response = await api.login({ email, password });
    const nextAuth = { access_token: response.access_token, refresh_token: response.refresh_token };
    storeAuth(nextAuth);
    setAuth(nextAuth);
    setProfile(response.user);
  };

  const register = async (payload) => {
    const response = await api.register(payload);
    const nextAuth = { access_token: response.access_token, refresh_token: response.refresh_token };
    storeAuth(nextAuth);
    setAuth(nextAuth);
    setProfile(response.user);
  };

  const logout = () => {
    clearAuth();
    setAuth(null);
    setProfile(null);
  };

  return { auth, profile, login, register, logout };
}

function AppShell({ children, profile, onLogout }) {
  return (
    <div className="app-bg">
      <header className="topbar">
        <Link to="/" className="brand">
          <span className="brand-mark">TM</span>
          <div>
            <strong>San gia su truc tuyen</strong>
            <small>Lop hoc, dat lich, thanh toan, danh gia</small>
          </div>
        </Link>
        <nav className="nav">
          <Link to="/search">Tim kiem</Link>
          <Link to="/wishlist">Yeu thich</Link>
          <Link to="/cart">Gio hang</Link>
          <Link to="/profile">Tai khoan</Link>
          <Link to="/tutor">Dashboard gia su</Link>
          <Link to="/admin">Dashboard admin</Link>
        </nav>
        <div className="auth-pill">
          {profile ? (
            <>
              <span>{profile.full_name}</span>
              <button onClick={onLogout}>Dang xuat</button>
            </>
          ) : (
            <span>Khach</span>
          )}
        </div>
      </header>
      <main className="page-shell">{children}</main>
    </div>
  );
}

function Stat({ label, value }) {
  return (
    <div className="stat-card">
      <strong>{value}</strong>
      <span>{label}</span>
    </div>
  );
}

function CourseCard({ course }) {
  const navigate = useNavigate();
  return (
    <article className="course-card">
      <div className="course-card__head">
        <span>{course.subject}</span>
        <span>Lop {course.grade_level}</span>
      </div>
      <h3>{course.title}</h3>
      <p>{course.description}</p>
      <div className="course-card__footer">
        <strong>{course.price.toLocaleString('vi-VN')} VND</strong>
        <button onClick={() => navigate(`/course/${course.id}`)}>Xem chi tiet</button>
      </div>
    </article>
  );
}

function HomePage() {
  const [courses, setCourses] = useState([]);
  const [reviews, setReviews] = useState([]);

  useEffect(() => {
    api.listCourses().then((data) => setCourses(data.items || [])).catch(() => setCourses([]));
    api.listReviews().then((data) => setReviews(data || [])).catch(() => setReviews([]));
  }, []);

  return (
    <section className="hero-grid">
      <div className="hero-panel hero-panel--primary">
        <p className="eyebrow">Nen tang dat lop backend-first</p>
        <h1>Tim gia su, dat lop hoc, thanh toan an toan, va mo rong catalog cho doi tac.</h1>
        <p className="hero-copy">
          He thong phuc vu phu huynh, hoc sinh, gia su, bien tap vien va admin tren cung mot bo API.
        </p>
        <div className="hero-actions">
          <Link to="/search" className="button button--primary">Tim lop hoc</Link>
          <Link to="/checkout" className="button button--ghost">Quy trinh thanh toan</Link>
        </div>
        <div className="stats-row">
          <Stat label="Khoa hoc" value={courses.length || 12} />
          <Stat label="Danh gia da duyet" value={reviews.length || 18} />
          <Stat label="Thanh toan mock" value="Stripe + vi dien tu" />
        </div>
      </div>
      <div className="hero-panel hero-panel--accent">
        <h2>Catalog noi bat</h2>
        <div className="course-stack">
          {courses.slice(0, 3).map((course) => (
            <CourseCard key={course.id} course={course} />
          ))}
        </div>
      </div>
    </section>
  );
}

function SearchPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const [courses, setCourses] = useState([]);
  const [total, setTotal] = useState(0);
  const [form, setForm] = useState({
    q: searchParams.get('q') || '',
    subject: searchParams.get('subject') || '',
    grade_level: searchParams.get('grade_level') || '',
    min_price: searchParams.get('min_price') || '',
    max_price: searchParams.get('max_price') || '',
  });

  useEffect(() => {
    api
      .listCourses(Object.fromEntries([...searchParams.entries()]))
      .then((data) => {
        setCourses(data.items || []);
        setTotal(data.meta?.total || 0);
      })
      .catch(() => {
        setCourses([]);
        setTotal(0);
      });
  }, [searchParams]);

  const submit = (event) => {
    event.preventDefault();
    const next = {};
    Object.entries(form).forEach(([key, value]) => {
      if (value) next[key] = value;
    });
    setSearchParams(next);
  };

  return (
    <section className="page-card">
      <div className="section-head">
        <div>
          <p className="eyebrow">Tim kiem va loc</p>
          <h1>Kham pha catalog</h1>
        </div>
        <span>{total} ket qua</span>
      </div>
      <form className="search-form" onSubmit={submit}>
        <input placeholder="Tu khoa" value={form.q} onChange={(event) => setForm({ ...form, q: event.target.value })} />
        <input placeholder="Mon hoc" value={form.subject} onChange={(event) => setForm({ ...form, subject: event.target.value })} />
        <input placeholder="Khoi lop" value={form.grade_level} onChange={(event) => setForm({ ...form, grade_level: event.target.value })} />
        <input placeholder="Gia tu" value={form.min_price} onChange={(event) => setForm({ ...form, min_price: event.target.value })} />
        <input placeholder="Gia den" value={form.max_price} onChange={(event) => setForm({ ...form, max_price: event.target.value })} />
        <button type="submit" className="button button--primary">Ap dung bo loc</button>
      </form>
      <div className="grid-courses">
        {courses.map((course) => (
          <CourseCard key={course.id} course={course} />
        ))}
      </div>
    </section>
  );
}

function CourseDetailPage({ token }) {
  const { id } = useParams();
  const navigate = useNavigate();
  const [course, setCourse] = useState(null);
  const [meeting, setMeeting] = useState(null);
  const [reviews, setReviews] = useState([]);
  const [expandedReview, setExpandedReview] = useState(null);

  useEffect(() => {
    api.getCourse(id).then(setCourse).catch(() => setCourse(null));
    api
      .listReviews()
      .then((data) => setReviews((data || []).filter((item) => item.course_id === id)))
      .catch(() => setReviews([]));
  }, [id]);

  const addToCart = async () => {
    if (!token) {
      navigate('/profile');
      return;
    }
    await api.addCartItem(token, { course_id: id, quantity: 1 });
    navigate('/cart');
  };

  const createMeeting = async () => {
    if (!token) return;
    const data = await api.meetingLink(token, id);
    setMeeting(data);
  };

  const addWishlist = async () => {
    if (!token) {
      navigate('/profile');
      return;
    }
    await api.addWishlistItem(token, { course_id: id });
  };

  if (!course) {
    return <section className="page-card">Dang tai thong tin khoa hoc...</section>;
  }

  return (
    <section className="page-card">
      <p className="eyebrow">Chi tiet khoa hoc</p>
      <h1>{course.title}</h1>
      <p>{course.description}</p>
      <div className="detail-grid">
        <div className="detail-panel">
          <strong>Hoc phi</strong>
          <span>{course.price.toLocaleString('vi-VN')} VND</span>
          <strong>Mon hoc</strong>
          <span>{course.subject}</span>
          <strong>Khoi lop</strong>
          <span>{course.grade_level}</span>
          <strong>Lich hoc</strong>
          <pre>{JSON.stringify(course.schedule, null, 2)}</pre>
          <div className="hero-actions">
            <button className="button button--primary" onClick={addToCart}>Them vao gio</button>
            <button className="button button--ghost" onClick={addWishlist}>Luu yeu thich</button>
            <button className="button button--ghost" onClick={createMeeting}>Tao link lop hoc</button>
          </div>
          {meeting && <div className="notice">Link lop hoc: {meeting.meeting_url}</div>}
        </div>
        <div className="detail-panel detail-panel--secondary">
          <h2>Danh gia</h2>
          {reviews.length === 0 && <p>Chua co danh gia da duyet.</p>}
          {reviews.map((review) => {
            const isExpanded = expandedReview === review.id;
            const shortText = review.comment.length > 120 ? `${review.comment.slice(0, 120)}...` : review.comment;
            return (
              <article className="review-card" key={review.id}>
                <div className="review-card__top">
                  <strong>{review.title}</strong>
                  <span>{'★'.repeat(review.rating)}</span>
                </div>
                <p>{isExpanded ? review.comment : shortText}</p>
                {review.comment.length > 120 && (
                  <button className="link-button" onClick={() => setExpandedReview(isExpanded ? null : review.id)}>
                    {isExpanded ? 'Thu gon' : 'Xem day du'}
                  </button>
                )}
              </article>
            );
          })}
        </div>
      </div>
    </section>
  );
}

function CartPage({ token }) {
  const [cart, setCart] = useState({ items: [], total: 0 });
  const navigate = useNavigate();

  useEffect(() => {
    if (!token) return;
    api.listCart(token).then(setCart).catch(() => setCart({ items: [], total: 0 }));
  }, [token]);

  if (!token) return <Navigate to="/profile" replace />;

  return (
    <section className="page-card">
      <div className="section-head">
        <h1>Gio hang</h1>
        <span>{cart.items.length} muc</span>
      </div>
      {cart.items.map((item) => (
        <div className="line-item" key={item.course_id}>
          <div>
            <strong>{item.title}</strong>
            <p>
              {item.quantity} x {item.unit_price.toLocaleString('vi-VN')} VND
            </p>
          </div>
          <button
            className="link-button"
            onClick={async () => {
              await api.removeCartItem(token, item.course_id);
              setCart(await api.listCart(token));
            }}
          >
            Xoa
          </button>
        </div>
      ))}
      <div className="summary-row">
        <strong>Tong cong</strong>
        <strong>{cart.total.toLocaleString('vi-VN')} VND</strong>
      </div>
      <button className="button button--primary" onClick={() => navigate('/checkout')}>
        Tien hanh thanh toan
      </button>
    </section>
  );
}

function CheckoutPage({ token }) {
  const [result, setResult] = useState(null);
  const [error, setError] = useState('');

  if (!token) return <Navigate to="/profile" replace />;

  const createDemoCheckout = async () => {
    setError('');
    const cart = await api.listCart(token);
    const order = await api.createOrder(token, {
      items: (cart.items || []).map((item) => ({ course_id: item.course_id, quantity: item.quantity })),
      currency: 'VND',
    });
    const payment = await api.createStripeIntent({
      order_id: order.id,
      provider: 'stripe',
      idempotency_key: `demo-${order.id}`,
    });
    setResult({ order, payment });
  };

  return (
    <section className="page-card">
      <h1>Thanh toan</h1>
      <p>Luong thanh toan mock tao don hang va payment intent trong mot lan.</p>
      <button className="button button--primary" onClick={createDemoCheckout}>
        Tao don hang + payment intent
      </button>
      {error && <div className="notice notice--error">{error}</div>}
      {result && (
        <div className="notice">
          <p>Don hang: {result.order.id}</p>
          <p>Trang thai thanh toan: {result.payment.status}</p>
          <p>Ma giao dich: {result.payment.provider_ref}</p>
        </div>
      )}
    </section>
  );
}

function ProfilePage({ profile, onLogin, onRegister }) {
  const [mode, setMode] = useState('login');
  const [authError, setAuthError] = useState('');
  const [authSuccess, setAuthSuccess] = useState('');
  const [form, setForm] = useState({
    email: '',
    password: '',
    full_name: '',
    role: 'user',
    account_type: 'student',
    grade_level: '10',
    preferred_subjects: 'Math,Physics',
  });

  const submit = async (event) => {
    event.preventDefault();
    setAuthError('');
    setAuthSuccess('');

    if (!form.email.trim() || !form.password.trim()) {
      setAuthError('Vui long nhap day du email va mat khau.');
      return;
    }

    if (mode === 'register' && !form.full_name.trim()) {
      setAuthError('Vui long nhap ho va ten khi dang ky.');
      return;
    }

    try {
      if (mode === 'login') {
        await onLogin(form.email, form.password);
        setAuthSuccess('Dang nhap thanh cong.');
        return;
      }

      await onRegister({
        email: form.email,
        password: form.password,
        full_name: form.full_name,
        role: form.role,
        account_type: form.account_type,
        grade_level: form.grade_level,
        preferred_subjects: form.preferred_subjects
          .split(',')
          .map((item) => item.trim())
          .filter(Boolean),
      });
      setAuthSuccess('Dang ky thanh cong va da tu dong dang nhap.');
    } catch (error) {
      setAuthError(error.message || 'Dang nhap/dang ky that bai.');
    }
  };

  return (
    <section className="page-card profile-grid">
      <div>
        <p className="eyebrow">Tai khoan</p>
        <h1>Dang nhap va quan ly ho so</h1>
        {profile ? (
          <div className="notice">
            <p>
              <strong>{profile.full_name}</strong>
            </p>
            <p>{profile.email}</p>
            <p>Vai tro: {profile.role}</p>
            <p>Mon quan tam: {(profile.preferred_subjects || []).join(', ')}</p>
          </div>
        ) : (
          <p>Ban co the dang nhap bang tai khoan seed ben duoi de test nhanh.</p>
        )}

        <div className="notice">
          <strong>Tai khoan test nhanh</strong>
          <p>user: user@example.com / User123!</p>
          <p>admin: admin@example.com / Admin123!</p>
          <p>tutor: tutor@example.com / Tutor123!</p>
          <p>editor: editor@example.com / Editor123!</p>
        </div>

        <div className="demo-row">
          {Object.entries(demoCredentials).map(([label, creds]) => (
            <button
              key={label}
              className="button button--ghost"
              onClick={() => setForm((current) => ({ ...current, ...creds }))}
            >
              Dien nhanh {label}
            </button>
          ))}
        </div>
      </div>
      <form className="auth-form" onSubmit={submit}>
        <div className="tabs">
          <button
            type="button"
            className={mode === 'login' ? 'tab active' : 'tab'}
            onClick={() => {
              setMode('login');
              setAuthError('');
              setAuthSuccess('');
            }}
          >
            Dang nhap
          </button>
          <button
            type="button"
            className={mode === 'register' ? 'tab active' : 'tab'}
            onClick={() => {
              setMode('register');
              setAuthError('');
              setAuthSuccess('');
            }}
          >
            Dang ky
          </button>
        </div>
        {authError && <div className="notice notice--error">{authError}</div>}
        {authSuccess && <div className="notice">{authSuccess}</div>}
        {mode === 'register' && (
          <input
            placeholder="Ho va ten"
            value={form.full_name}
            onChange={(event) => setForm({ ...form, full_name: event.target.value })}
          />
        )}
        <input
          placeholder="Email"
          value={form.email}
          onChange={(event) => setForm({ ...form, email: event.target.value })}
        />
        <input
          placeholder="Mat khau"
          type="password"
          value={form.password}
          onChange={(event) => setForm({ ...form, password: event.target.value })}
        />
        {authError && <div className="notice notice--error">{authError}</div>}
        {authSuccess && <div className="notice">{authSuccess}</div>}
        {mode === 'register' && (
          <>
            <select value={form.role} onChange={(event) => setForm({ ...form, role: event.target.value })}>
              <option value="user">user</option>
              <option value="tutor">tutor</option>
              <option value="editor">editor</option>
              <option value="admin">admin</option>
            </select>
            <select
              value={form.account_type}
              onChange={(event) => setForm({ ...form, account_type: event.target.value })}
            >
              <option value="student">student</option>
              <option value="parent">parent</option>
              <option value="teacher">teacher</option>
            </select>
            <input
              placeholder="Khoi lop"
              value={form.grade_level}
              onChange={(event) => setForm({ ...form, grade_level: event.target.value })}
            />
            <input
              placeholder="Mon quan tam (phan cach boi dau phay)"
              value={form.preferred_subjects}
              onChange={(event) => setForm({ ...form, preferred_subjects: event.target.value })}
            />
          </>
        )}
        <button className="button button--primary" type="submit">
          {mode === 'login' ? 'Dang nhap' : 'Tao tai khoan'}
        </button>
      </form>
    </section>
  );
}

function WishlistPage({ token }) {
  const [items, setItems] = useState([]);

  useEffect(() => {
    if (!token) return;
    api.listWishlist(token).then(setItems).catch(() => setItems([]));
  }, [token]);

  if (!token) return <Navigate to="/profile" replace />;

  return (
    <section className="page-card">
      <h1>Danh sach yeu thich</h1>
      <div className="grid-courses">
        {items.map((item) => (
          <article className="wishlist-card" key={item.id}>
            <strong>{item.course_id || item.tutor_id}</strong>
            <p>Luu ngay {new Date(item.created_at).toLocaleDateString('vi-VN')}</p>
          </article>
        ))}
      </div>
    </section>
  );
}

function TutorDashboard() {
  const [tutors, setTutors] = useState([]);
  useEffect(() => {
    api.listTutors().then(setTutors).catch(() => setTutors([]));
  }, []);
  return (
    <section className="page-card">
      <h1>Dashboard gia su</h1>
      <p>Tong quan profile gia su va khoa hoc da dang.</p>
      <div className="grid-courses">
        {tutors.map((tutor) => (
          <article className="wishlist-card" key={tutor.id}>
            <strong>{tutor.headline || tutor.user_id}</strong>
            <p>Hoc phi: {tutor.hourly_rate.toLocaleString('vi-VN')} VND/gio</p>
            <p>Diem trung binh: {tutor.rating_avg}</p>
          </article>
        ))}
      </div>
    </section>
  );
}

function AdminDashboard() {
  const [editorials, setEditorials] = useState([]);
  const [xml, setXml] = useState('');
  useEffect(() => {
    api.listEditorials().then(setEditorials).catch(() => setEditorials([]));
    api.catalogXml().then(setXml).catch(() => setXml(''));
  }, []);
  return (
    <section className="page-card">
      <h1>Dashboard admin</h1>
      <p>Kiem duyet noi dung, bai viet va XML catalog cho doi tac.</p>
      <div className="grid-courses">
        {editorials.map((editorial) => (
          <article className="wishlist-card" key={editorial.id}>
            <strong>{editorial.title}</strong>
            <p>Trang thai: {editorial.status}</p>
          </article>
        ))}
      </div>
      <pre className="xml-box">{xml}</pre>
    </section>
  );
}

function App() {
  const { auth, profile, login, register, logout } = useAuth();

  return (
    <AppShell profile={profile} onLogout={logout}>
      <Routes>
        <Route path="/" element={<HomePage />} />
        <Route path="/search" element={<SearchPage />} />
        <Route path="/course/:id" element={<CourseDetailPage token={auth?.access_token || null} />} />
        <Route path="/cart" element={<CartPage token={auth?.access_token || null} />} />
        <Route path="/checkout" element={<CheckoutPage token={auth?.access_token || null} />} />
        <Route path="/profile" element={<ProfilePage profile={profile} onLogin={login} onRegister={register} />} />
        <Route path="/wishlist" element={<WishlistPage token={auth?.access_token || null} />} />
        <Route path="/tutor" element={<TutorDashboard />} />
        <Route path="/admin" element={<AdminDashboard />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </AppShell>
  );
}

export default App;
