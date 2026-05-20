# nadash — Network Anomaly Detection & Application Security Hub

A self-hosted WAF (Web Application Firewall) with ML-based anomaly detection, real-time traffic analysis, and pull-based agent configuration.

## Architecture

```
Client ──> WAF Agent (:8080) ──> Backend ingestion ──> TimescaleDB
                │                       │
                └──> Upstream site ──────┘
                    (your app)

Admin Browser ──> Dashboard (:80) ──> Backend API
                                          │
                                     TimescaleDB
```

- **WAF Agent (public, port 8080)**: FastAPI proxy that intercepts every request, sends it to the backend for analysis, and either blocks (403) or forwards to the upstream site. This is the only port exposed to the internet.
- **Upstream site (internal, port 8090)**: Your real application. Never exposed publicly — only reachable from the agent's network.
- **Backend**: FastAPI server with ML-based anomaly detection (LSTM autoencoder + Isolation Forest), regex rules, bot detection, and rate limiting. All backed by TimescaleDB.
- **Frontend**: SvelteKit dashboard with Chart.js analytics. Login with bcrypt. Admin only.
- **Agent registration**: Agents discover their upstream URL from the backend at startup. No hardcoded upstream configuration needed.

## Prerequisites

- Docker & Docker Compose
- TimescaleDB image (pulled automatically)

## Quick Start (Single Machine)

```bash
git clone https://github.com/yourorg/nadash.git
cd nadash

cp .env.example .env
# Edit .env: set JWT_SECRET, ADMIN_PASSWORD, and optionally WAF_BOOTSTRAP_KEY

docker compose up -d --build
```

### First Login

1. Open http://localhost
2. Login with `admin` / `admin` (or whatever `ADMIN_PASSWORD` is set to)
3. The first login auto-creates the admin account

### Register Your First Site

1. Go to the Sites page
2. Click "Add Site"
3. Enter a name, target IP, and upstream URL (e.g. `http://192.168.1.50:8090`)
4. Copy the generated API key — you'll need it for the agent

## Deploying a WAF Agent

### On the same machine (development)

The single-machine compose file includes an agent. You just need a site registered in the backend.

```bash
cd ~/company_site
docker compose up -d
```

The agent auto-registers via `WAF_BOOTSTRAP_KEY` and sends its `UPSTREAM_URL` to the backend during registration.

### On a separate machine (production)

**Step 1: Create the site in the dashboard**

Enter the upstream URL (e.g. `http://192.168.1.50:8090`) when creating the site. Copy the generated API key.

**Step 2: Get the agent code on the agent machine**

```bash
# On the agent machine
mkdir -p ~/agent && rsync -avz user@nadash-server:~/nadash/agent/ ~/agent/
cd ~/agent
```

Or clone the full repository and build from `./agent`.

**Step 3: Run the agent**

```bash
docker run -d \
  --name waf_agent \
  -p 8080:8080 \
  -e WAF_BACKEND_URL=http://192.168.1.100:8000 \
  -e WAF_AGENT_KEY=sk_live_... # key from step 1
  --restart unless-stopped \
  nadash-agent
```

Or use the provided compose file:

```yaml
# compose.agent.yml
services:
  waf_agent:
    build: ../nadash/agent
    environment:
      - WAF_BACKEND_URL=http://192.168.1.100:8000
      - WAF_AGENT_KEY=sk_live_...
    ports:
      - "8080:8080"
    restart: unless-stopped
```

The agent polls `GET /api/sites/config` at startup to discover its upstream URL. You don't need to set `UPSTREAM_URL` in the agent's environment — it reads it from the backend.

**Step 4: Point traffic at the agent**

Configure your router, load balancer, or DNS to send traffic to `http://agent-machine:8080`. The agent inspects each request and forwards legitimate traffic to the upstream site.

## System Workflow

```
User Request
    │
    ▼
WAF Agent (port 8080)
    │
    ├── POST /api/v1/agent/ingest ──► Backend
    │                                   │
    │                                   ├── ML inference (LSTM + Isolation Forest)
    │                                   ├── Regex rules (SQLi, XSS, path traversal, etc.)
    │                                   ├── Bot detection (UA classification + rDNS)
    │                                   ├── Rate limiting (TimescaleDB sliding window)
    │                                   ├── GeoIP lookup
    │                                   └── Returns: action (allow/block), score (0-1)
    │
    ├── If blocked (score >= 0.80): return 403
    │
    └── If allowed: proxy request to upstream site
                          │
                          └── Response returned to client

Agent Startup:
    1. Read API key from env or config file
    2. If no key: auto-register via POST /api/sites/ (requires WAF_BOOTSTRAP_KEY)
    3. Fetch config via GET /api/sites/config (discovers upstream URL)
    4. Start proxying
```

## Agent Configuration

| Env Var | Required | Default | Description |
|---------|----------|---------|-------------|
| `WAF_BACKEND_URL` | Yes | `http://localhost:8000` | Backend API base URL |
| `WAF_AGENT_KEY` | No* | — | Site API key from dashboard |
| `WAF_BOOTSTRAP_KEY` | No* | — | Shared bootstrap key for auto-registration |
| `WAF_SITE_NAME` | No | hostname | Site name (used during auto-registration) |
| `UPSTREAM_URL` | No | — | Override upstream URL (if set, takes priority over backend config) |
| `WAF_CONFIG_FILE` | No | `/tmp/waf_agent_config.json` | Config file path for persisting key and upstream URL |

\* Either `WAF_AGENT_KEY` or `WAF_BOOTSTRAP_KEY` must be set.

## Backend Configuration

| Env Var | Required | Default | Description |
|---------|----------|---------|-------------|
| `DATABASE_URL` | Yes | — | Postgres/TimescaleDB connection string |
| `JWT_SECRET` | Yes | — | Secret for signing admin JWT tokens |
| `WAF_BOOTSTRAP_KEY` | No | — | Shared bootstrap key for agent registration |
| `WAF_AE_TYPE` | No | `lstm` | Autoencoder type: `lstm` or `gru` |
| `WAF_CLF_TYPE` | No | `iforest` | Classifier type: `iforest` or `ocsvm` |
| `ADMIN_PASSWORD` | No | `admin` | Default admin password on first login |

## API Endpoints

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| `GET` | `/api/health` | None | Health check |
| `POST` | `/api/login` | None | Admin login (returns JWT cookie) |
| `GET` | `/api/dashboard` | Admin | Dashboard stats, traffic volume, top endpoints, action breakdown |
| `GET` | `/api/history` | Admin | Paginated request history with filters |
| `GET` | `/api/export` | Admin | CSV export of request history |
| `GET` | `/api/sites/` | Admin | List all protected sites |
| `POST` | `/api/sites/` | Bootstrap key or Admin | Create a site (returns API key) |
| `DELETE` | `/api/sites/{id}` | Admin | Delete a site |
| `GET` | `/api/sites/config` | Agent key | Get site configuration (upstream URL, etc.) |
| `POST` | `/api/v1/agent/ingest` | Agent key | Submit a request for analysis |
| `POST` | `/api/v1/agent/metrics` | Agent key | Submit agent metrics (CPU, RAM, throughput) |
| `GET` | `/api/modules` | Admin | List detection modules with status |

## Development

### Setup

```bash
cp .env.example .env
docker compose up -d --build
```

The backend and frontend are volume-mounted, so code changes take effect immediately (uvicorn `--reload` and Vite HMR).

### Database Migrations

```bash
# Create a new migration
docker compose exec backend alembic revision --autogenerate -m "description"

# Run pending migrations
docker compose exec backend alembic upgrade head
```

Migrations run automatically on container startup.

### Tests

```bash
docker compose exec backend pytest
```

## Multi-Machine Deployment

For production, the system splits across machines:

| Machine | Services | Ports Exposed |
|---------|----------|---------------|
| Backend server | Backend, DB, Frontend, Nginx | 80 (dashboard) |
| Company site | Your app | 8090 |
| Agent machine | WAF Agent | 8080 (inbound traffic) |

**Network flow:**

```
Internet ──> Agent Machine (:8080) ──> Backend Server (WAF checking)
                                           │
                                           └──> Company Site (:8090, allowed traffic only)
```

**Only the agent port (:8080) is exposed to the public.** The upstream port (:8090) is internal-only — the company site must not have a public route. If the upstream were publicly accessible, attackers would bypass the WAF entirely.

Create the site via the dashboard with the upstream URL. Deploy the agent with just the API key — the agent pulls its upstream URL from the backend automatically.
