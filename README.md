<div align="center">
  <img src="frontend/public/logo.png" alt="AtlasASM Logo" width="120" />
  <h1>AtlasASM</h1>
  <p><b>Automated Attack Surface Management Platform</b></p>

  [![Deploy Frontend](https://img.shields.io/badge/frontend-vercel-black?style=flat-square&logo=vercel)](https://atlasasm.vercel.app)
  [![Deploy Backend](https://img.shields.io/badge/backend-render-46E3B7?style=flat-square&logo=render)](https://atlasasm-backend.onrender.com)
  [![License](https://img.shields.io/badge/license-MIT-blue?style=flat-square)]()
</div>

> A full-stack security intelligence platform that automates asset discovery, technology fingerprinting, risk scoring, change detection, and interactive attack surface visualization.

## 🎯 What It Does

AtlasASM discovers and monitors the external attack surface of any domain. It finds subdomains, checks which are alive, scans open ports, detects technologies, scores risk using a custom 10-rule engine, and visualizes relationships between assets in an interactive graph.

**This is not a scanner wrapper.** The discovery tools (subfinder, nmap, httpx) are data sources. AtlasASM is the **intelligence layer** — risk scoring, asset correlation, change detection, and visualization.

## 🏗 Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    Frontend (Vercel)                         │
│    React 18 + TypeScript + Vite + Tailwind CSS v4           │
│    React Flow (graph) · Recharts (charts) · Zustand         │
└───────────────────────────┬─────────────────────────────────┘
                            │ HTTPS / WebSocket
┌───────────────────────────▼─────────────────────────────────┐
│                  Backend (Render - Docker)                    │
│    FastAPI + APScheduler + BackgroundTasks                    │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐       │
│  │  Scanners    │  │  Risk Engine │  │  Monitoring   │       │
│  │  subfinder   │  │  10 rules    │  │  change detect│       │
│  │  pd-httpx    │  │  scorer      │  │  snapshotter  │       │
│  │  nmap        │  │              │  │  alerter      │       │
│  │  crt.sh API  │  │              │  │               │       │
│  └──────────────┘  └──────────────┘  └──────────────┘       │
└──────┬────────────────────┬─────────────────────────────────┘
       │                    │
┌──────▼──────┐   ┌────────▼────────┐   ┌──────────────┐
│ MongoDB     │   │  Upstash Redis  │   │  Telegram     │
│ Atlas M0    │   │  (free tier)    │   │  Bot API      │
│ (free)      │   │                 │   │  (alerts)     │
└─────────────┘   └─────────────────┘   └──────────────┘
```

## 🛡 Smart Risk Scoring Engine

AtlasASM uses a contextual, dynamic risk engine consisting of **27 explicit vulnerability rules** combined with **mathematical risk multipliers**.

### Core Static Rules (Highlight)

| Rule Category | Example Triggers | Severity |
|---------------|------------------|----------|
| **Remote Access** | RDP (3389), VNC (5900), Telnet (23) open | Critical |
| **Infra APIs** | Docker API (2375), Kubernetes (6443) open | Critical |
| **Databases** | MySQL, Postgres, MongoDB, Redis open | Critical |
| **Message Brokers**| RabbitMQ (5672), Kafka (9092) open | High |
| **Misconfigurations**| `.git` exposed, `.env` exposed, Directory Listing | Critical |
| **Sensitive Domains**| `vpn.*`, `sso.*`, `backup.*`, `corp.*` | High |
| **Admin Panels** | `admin.*`, Tomcat Manager, RouterOS/Mikrotik | High |

### Contextual Multipliers
The engine doesn't just sum points—it understands *context* and multiplies the risk score for dangerous combinations:

- **1.5x Multiplier (Unencrypted Admin/Auth):** If an admin panel or sensitive domain (VPN/SSO) is detected, and it's missing HTTPS, the score is multiplied by 1.5x to flag plaintext credential transmission.
- **1.2x Multiplier (Dev Database):** If a database port is exposed on a `dev` or `staging` subdomain, the score is penalized further (due to high likelihood of default credentials).

Score = (sum of triggered rule weights) × (context multiplier), capped at 100.

## 💻 Tech Stack

### Backend
- **Framework:** FastAPI (Python 3.11+)
- **Database:** MongoDB Atlas M0 (free) with Motor async driver
- **Cache:** Upstash Redis (free tier)
- **Task Scheduling:** APScheduler (embedded, no separate worker)
- **Background Tasks:** FastAPI BackgroundTasks
- **Container:** Docker with nmap + subfinder + httpx binaries

### Frontend
- **Framework:** React 18 + TypeScript + Vite
- **Styling:** Tailwind CSS v4 (CSS-first config)
- **Graph:** React Flow (@xyflow/react)
- **Charts:** Recharts
- **Data Fetching:** TanStack Query v5
- **State:** Zustand
- **Icons:** Lucide React
- **Fonts:** Geist (UI) + JetBrains Mono (code)

### External Tools
- **Subdomain Discovery:** subfinder + crt.sh API
- **Alive Detection:** ProjectDiscovery httpx
- **Port Scanning:** nmap
- **Tech Detection:** Custom header/HTML fingerprinting

## 📂 Project Structure

```
atlasasm/
├── backend/
│   ├── Dockerfile
│   ├── main.py              # FastAPI app entrypoint
│   ├── config.py             # Environment settings
│   ├── scheduler.py          # APScheduler setup
│   ├── websocket_manager.py  # WebSocket connection manager
│   ├── database/             # MongoDB connection & indexes
│   ├── models/               # Pydantic data models
│   ├── routers/              # API endpoint handlers
│   └── tasks/                # Background task functions
├── frontend/
│   ├── src/
│   │   ├── components/       # Reusable UI components
│   │   ├── pages/            # Route page components
│   │   ├── hooks/            # React Query + custom hooks
│   │   ├── store/            # Zustand state management
│   │   ├── lib/              # API client
│   │   └── types/            # TypeScript interfaces
│   └── vercel.json
├── scanners/                 # Subprocess wrappers
├── risk_engine/              # Scoring rules & engine
├── monitoring/               # Change detection & snapshots
├── scripts/                  # Seed data & export tools
├── docker-compose.yml        # Local development stack
└── render.yaml               # Production deployment config
```

## 🚀 Quick Start (Local Development)

### Prerequisites
- Docker & Docker Compose
- Node.js 20+
- Python 3.11+

### 1. Clone & Setup
```bash
git clone https://github.com/mrinal140420/AtlasASM.git
cd atlasasm
cp .env.example .env.local
```

### 2. Start with Docker Compose
```bash
docker-compose up --build
```

### 3. Access
- **Frontend:** http://localhost:3000
- **Backend API:** http://localhost:8000
- **API Docs:** http://localhost:8000/docs
- **Health Check:** http://localhost:8000/health

### 4. Seed Demo Data (optional)
```bash
python scripts/seed_demo_data.py
```

## 🌐 Deployment (Free Tier)

| Service | Platform | Cost |
|---------|----------|------|
| Frontend | Vercel (Hobby) | $0 |
| Backend | Render (Free Docker) | $0 |
| Database | MongoDB Atlas M0 | $0 |
| Cache | Upstash Redis | $0 |
| Alerts | Telegram Bot API | $0 |
| Uptime | UptimeRobot | $0 |
| **Total** | | **$0/month** |

## 📡 API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/health` | Health check |
| POST | `/api/v1/scans` | Trigger new scan |
| GET | `/api/v1/scans/{id}` | Scan status |
| GET | `/api/v1/assets` | Filterable asset list |
| GET | `/api/v1/assets/{id}` | Asset detail |
| GET | `/api/v1/assets/{id}/history` | Score history |
| GET | `/api/v1/graph` | Asset relationship graph |
| GET | `/api/v1/dashboard/stats` | Dashboard metrics |
| GET | `/api/v1/alerts` | Alert list |
| POST | `/api/v1/alerts/{id}/dismiss` | Dismiss alert |
| WS | `/ws/alerts` | Real-time alert stream |

## 📝 License

MIT
