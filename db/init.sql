CREATE EXTENSION IF NOT EXISTS timescaledb;

CREATE TABLE IF NOT EXISTS admins (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    username TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    role TEXT DEFAULT 'admin' NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW() NOT NULL
);

CREATE TABLE IF NOT EXISTS sites (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    name TEXT NOT NULL,
    target_ip TEXT NOT NULL,
    agent_api_key TEXT NOT NULL UNIQUE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW() NOT NULL
);

CREATE TABLE IF NOT EXISTS waf_logs (
    id UUID DEFAULT gen_random_uuid(),
    site_id UUID REFERENCES sites(id) ON DELETE CASCADE NOT NULL,
    time TIMESTAMP WITH TIME ZONE DEFAULT NOW() NOT NULL,
    src_ip TEXT NOT NULL,
    dst_ip TEXT,
    method TEXT NOT NULL,
    uri TEXT NOT NULL,
    score DOUBLE PRECISION NOT NULL,
    action TEXT NOT NULL,
    user_agent TEXT,
    req_length INTEGER,
    location TEXT,
    rate_limited BOOLEAN DEFAULT FALSE,
    PRIMARY KEY (id, time)
);

SELECT create_hypertable('waf_logs', 'time', if_not_exists => TRUE);

CREATE TABLE IF NOT EXISTS history (
    id UUID DEFAULT gen_random_uuid(),
    site_id UUID REFERENCES sites(id) ON DELETE CASCADE NOT NULL,
    time TIMESTAMP WITH TIME ZONE DEFAULT NOW() NOT NULL,
    cpu DOUBLE PRECISION NOT NULL,
    ram DOUBLE PRECISION NOT NULL,
    mbps DOUBLE PRECISION NOT NULL,
    pps BIGINT DEFAULT 0,
    PRIMARY KEY (id, time)
);

SELECT create_hypertable('history', 'time', if_not_exists => TRUE);

-- Add role column to admins if missing (for existing deployments)
DO $$ BEGIN
    ALTER TABLE admins ADD COLUMN IF NOT EXISTS role TEXT DEFAULT 'admin' NOT NULL;
EXCEPTION WHEN OTHERS THEN NULL;
END $$;

-- Add extra columns to waf_logs if missing (for existing deployments)
DO $$ BEGIN
    ALTER TABLE waf_logs ADD COLUMN IF NOT EXISTS location TEXT;
EXCEPTION WHEN OTHERS THEN NULL;
END $$;
DO $$ BEGIN
    ALTER TABLE waf_logs ADD COLUMN IF NOT EXISTS rate_limited BOOLEAN DEFAULT FALSE;
EXCEPTION WHEN OTHERS THEN NULL;
END $$;
DO $$ BEGIN
    ALTER TABLE history ADD COLUMN IF NOT EXISTS pps BIGINT DEFAULT 0;
EXCEPTION WHEN OTHERS THEN NULL;
END $$;

-- Migrate existing FK constraints to CASCADE (for DBs created before this change)
DO $$ BEGIN
    ALTER TABLE waf_logs DROP CONSTRAINT waf_logs_site_id_fkey;
    ALTER TABLE waf_logs ADD CONSTRAINT waf_logs_site_id_fkey FOREIGN KEY (site_id) REFERENCES sites(id) ON DELETE CASCADE;
EXCEPTION WHEN OTHERS THEN NULL;
END $$;
DO $$ BEGIN
    ALTER TABLE history DROP CONSTRAINT history_site_id_fkey;
    ALTER TABLE history ADD CONSTRAINT history_site_id_fkey FOREIGN KEY (site_id) REFERENCES sites(id) ON DELETE CASCADE;
EXCEPTION WHEN OTHERS THEN NULL;
END $$;

-- Indexes for query performance
CREATE INDEX IF NOT EXISTS idx_waf_logs_time ON waf_logs (time DESC);
CREATE INDEX IF NOT EXISTS idx_waf_logs_action ON waf_logs (action);
CREATE INDEX IF NOT EXISTS idx_waf_logs_site_id ON waf_logs (site_id);
CREATE INDEX IF NOT EXISTS idx_waf_logs_src_ip ON waf_logs (src_ip);
CREATE INDEX IF NOT EXISTS idx_waf_logs_time_action ON waf_logs (time DESC, action);
CREATE INDEX IF NOT EXISTS idx_history_time ON history (time DESC);

CREATE TABLE IF NOT EXISTS ip_bans (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    ip TEXT NOT NULL UNIQUE,
    list TEXT NOT NULL CHECK (list IN ('blacklist', 'whitelist')),
    reason TEXT,
    created_by TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW() NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_ip_bans_ip ON ip_bans (ip);
CREATE INDEX IF NOT EXISTS idx_ip_bans_list ON ip_bans (list);

-- Alembic migration tracking
CREATE TABLE IF NOT EXISTS alembic_version (version_num VARCHAR(32) PRIMARY KEY);
INSERT INTO alembic_version (version_num) VALUES ('003') ON CONFLICT DO NOTHING;

-- Register Demo Site (dev convenience)
INSERT INTO sites (name, target_ip, agent_api_key)
SELECT 'Demo Edge Node', '10.0.0.5', 'sk_live_12345'
WHERE NOT EXISTS (SELECT 1 FROM sites WHERE agent_api_key = 'sk_live_12345');
