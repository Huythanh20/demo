create table if not exists users (
  id uuid primary key,
  email varchar(255) unique not null,
  password_hash text not null,
  full_name varchar(255) not null,
  role varchar(32) not null default 'user',
  account_type varchar(32) not null default 'student',
  grade_level varchar(32),
  preferred_subjects jsonb not null default '[]'::jsonb,
  is_active boolean not null default true,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table if not exists tutors (
  id uuid primary key,
  user_id uuid not null unique references users(id) on delete cascade,
  headline varchar(255),
  bio text,
  hourly_rate numeric(12,2) not null default 0,
  rating_avg numeric(3,2) not null default 0,
  verification_status varchar(32) not null default 'pending',
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table if not exists courses (
  id uuid primary key,
  tutor_id uuid references tutors(id) on delete set null,
  title varchar(255) not null,
  subject varchar(120) not null,
  grade_level varchar(32) not null,
  price numeric(12,2) not null,
  description text not null,
  schedule jsonb not null default '[]'::jsonb,
  syllabus text,
  prerequisites text,
  source_type varchar(32) not null default 'local',
  is_published boolean not null default true,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table if not exists sessions (
  id uuid primary key,
  course_id uuid not null references courses(id) on delete cascade,
  starts_at timestamptz not null,
  duration_minutes integer not null,
  meeting_provider varchar(32) not null default 'zoom',
  meeting_url text,
  status varchar(32) not null default 'scheduled',
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table if not exists orders (
  id uuid primary key,
  user_id uuid not null references users(id) on delete cascade,
  status varchar(32) not null default 'pending',
  subtotal numeric(12,2) not null default 0,
  discount numeric(12,2) not null default 0,
  total numeric(12,2) not null default 0,
  currency varchar(8) not null default 'VND',
  cancel_reason text,
  activated_at timestamptz,
  paid_at timestamptz,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table if not exists order_items (
  id uuid primary key,
  order_id uuid not null references orders(id) on delete cascade,
  course_id uuid not null references courses(id),
  quantity integer not null default 1,
  unit_price numeric(12,2) not null,
  created_at timestamptz not null default now()
);

create table if not exists payments (
  id uuid primary key,
  order_id uuid not null references orders(id) on delete cascade,
  provider varchar(32) not null,
  provider_ref varchar(255) not null,
  amount numeric(12,2) not null,
  currency varchar(8) not null default 'VND',
  status varchar(32) not null default 'pending',
  idempotency_key varchar(255) not null unique,
  raw_payload jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table if not exists reviews (
  id uuid primary key,
  user_id uuid not null references users(id) on delete cascade,
  course_id uuid references courses(id) on delete cascade,
  tutor_id uuid references tutors(id) on delete cascade,
  rating integer not null check (rating between 1 and 5),
  title varchar(255) not null,
  comment text not null,
  status varchar(32) not null default 'pending',
  approved_by uuid references users(id),
  approved_at timestamptz,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table if not exists wishlist (
  id uuid primary key,
  user_id uuid not null references users(id) on delete cascade,
  course_id uuid references courses(id) on delete cascade,
  tutor_id uuid references tutors(id) on delete cascade,
  created_at timestamptz not null default now(),
  unique (user_id, course_id, tutor_id)
);

create table if not exists editorials (
  id uuid primary key,
  author_id uuid not null references users(id) on delete cascade,
  title varchar(255) not null,
  slug varchar(255) unique not null,
  body text not null,
  content_type varchar(64) not null default 'analysis',
  status varchar(32) not null default 'draft',
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table if not exists refresh_tokens (
  id uuid primary key,
  user_id uuid not null references users(id) on delete cascade,
  jti varchar(255) not null unique,
  token_hash text not null,
  expires_at timestamptz not null,
  revoked_at timestamptz,
  created_at timestamptz not null default now()
);
