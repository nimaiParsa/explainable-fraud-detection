CREATE TABLE IF NOT EXISTS users (
  id SERIAL PRIMARY KEY,
  username TEXT UNIQUE NOT NULL,
  email TEXT UNIQUE NOT NULL,
  hashed_password TEXT NOT NULL,
  display_name TEXT,
  role TEXT DEFAULT 'user',
  is_active BOOLEAN DEFAULT true,
  created_at TIMESTAMP DEFAULT now()
);

CREATE TABLE IF NOT EXISTS transactions (
  id BIGSERIAL PRIMARY KEY,
  user_id INTEGER REFERENCES users(id),
  receiver_user_id INTEGER REFERENCES users(id),
  amount NUMERIC,
  merchant TEXT,
  timestamp TIMESTAMP DEFAULT now(),
  raw_payload JSONB
);

CREATE TABLE IF NOT EXISTS audit_logs (
  id BIGSERIAL PRIMARY KEY,
  txn_id BIGINT,
  actor TEXT,
  action TEXT,
  model_name TEXT,
  prompt TEXT,
  raw_response JSONB,
  created_at TIMESTAMP DEFAULT now()
);

CREATE TABLE IF NOT EXISTS consent_profiles (
  id SERIAL PRIMARY KEY,
  user_id INTEGER REFERENCES users(id),
  profile JSONB,
  updated_at TIMESTAMP DEFAULT now()
);

CREATE TABLE IF NOT EXISTS memories (
  id SERIAL PRIMARY KEY,
  user_id INTEGER REFERENCES users(id),
  key TEXT,
  value JSONB,
  created_at TIMESTAMP DEFAULT now()
);

CREATE TABLE IF NOT EXISTS policies (
  id SERIAL PRIMARY KEY,
  name TEXT,
  doc TEXT,
  created_at TIMESTAMP DEFAULT now()
);

CREATE TABLE IF NOT EXISTS fairness_metrics (
  id SERIAL PRIMARY KEY,
  metric_name TEXT,
  details JSONB,
  computed_at TIMESTAMP DEFAULT now()
);
