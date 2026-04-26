# LoyalChain — Blockchain Loyalty Points System

A professional, decentralized loyalty point tokenization platform built on **Hyperledger Iroha**. Replaces centralized loyalty programs with a transparent, immutable, and auditable blockchain-based solution featuring role-based access, analytics dashboards, and a modern UI.

## Architecture

```
┌──────────────────────────────────────────────────────────────┐
│                        Flask Web App                         │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐    │
│  │   Auth   │  │  Admin   │  │ Merchant │  │ Customer │    │
│  │ Blueprint│  │ Blueprint│  │ Blueprint│  │ Blueprint│    │
│  └────┬─────┘  └────┬─────┘  └────┬─────┘  └────┬─────┘    │
│       └──────────────┼──────────────┼──────────────┘         │
│                ┌─────▼─────┐  ┌─────▼─────┐                 │
│                │  SQLite   │  │   Iroha   │                 │
│                │ (Users,   │  │  Client   │                 │
│                │  Tx Log)  │  │  (gRPC)   │                 │
│                └───────────┘  └─────┬─────┘                 │
└──────────────────────────────────────┼───────────────────────┘
                                       │
                         ┌─────────────▼──────────────┐
                         │    Hyperledger Iroha        │
                         │    (Docker Container)       │
                         │         │                   │
                         │    ┌────▼────┐              │
                         │    │PostgreSQL│              │
                         │    └─────────┘              │
                         └────────────────────────────┘
```

## Features

- **Role-Based Access Control** — Admin, Merchant, and Customer portals with distinct capabilities
- **Blockchain-Backed Transactions** — All point operations (mint, transfer) recorded on Hyperledger Iroha
- **Modern Dashboard UI** — Dark sidebar, animated counters, Chart.js analytics, dark/light theme toggle
- **Loyalty Tiers** — Bronze / Silver / Gold / Platinum with progress tracking
- **Transaction Categories** — Purchase, Reward, Transfer, Redemption with colored badges
- **Analytics Charts** — Transaction volume, balance history, category breakdowns, top users
- **QR Code Generation** — Each user gets a QR code for receiving points
- **CSV Export** — Admin can export all transactions
- **User Management** — Admin can change roles, activate/deactivate accounts
- **CSRF Protection** — All forms protected via Flask-WTF
- **Responsive Design** — Mobile-friendly with collapsible sidebar

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Blockchain | Hyperledger Iroha |
| Backend | Python 3 / Flask |
| Database | SQLite (users, tx log) + PostgreSQL (Iroha state) |
| Frontend | Bootstrap 5, Chart.js, Bootstrap Icons |
| Auth | Flask-Login + Werkzeug password hashing |
| Infrastructure | Docker & Docker Compose |
| SDK | iroha-python (gRPC) |

## Prerequisites

- **Docker** & **Docker Compose**
- **Python 3.10+**
- **pip**

## Quick Start

### 1. Clone the repository

```bash
git clone https://github.com/ChiefYasser/LoyalChain-Iroha.git
cd LoyalChain
```

### 2. Start the blockchain network

```bash
docker-compose up -d
```

This launches Hyperledger Iroha (port 50051) and PostgreSQL. Wait ~10 seconds for initialization.

### 3. Install Python dependencies

```bash
pip install setuptools
pip install -r requirements.txt
```

> If `iroha` has dependency conflicts, install with: `pip install --no-deps iroha`

### 4. Configure environment

Edit `.env` as needed:

```env
IROHA_HOST=localhost
IROHA_PORT=50051
ADMIN_ACCOUNT_ID=admin@test
ADMIN_PRIVATE_KEY=f101537e319568c765b2cc89698325604991dca57b9716b58016b253506cab70
FLASK_SECRET_KEY=your-secret-key
```

### 5. Run the application

```bash
python run.py
```

Open `http://localhost:5000`. A default admin account is created automatically:
- **Username:** `admin`
- **Password:** `admin123`

### 6. Run the integration test

```bash
python test_scenario.py
```

### 7. Run the unit test suite

```bash
pip install pytest
pytest tests/ -v
```

## Project Structure

```
LoyalChain/
├── run.py                          # Application entry point
├── config.py                       # Configuration classes (Dev/Prod/Test)
├── test_scenario.py                # Blockchain integration test
├── docker-compose.yml              # Docker services
├── requirements.txt                # Python dependencies
├── .env                            # Environment variables
│
├── app/
│   ├── __init__.py                 # App factory (create_app)
│   ├── extensions.py               # SQLAlchemy, LoginManager, CSRF
│   ├── models.py                   # User (roles, tiers), Transaction (categories)
│   ├── decorators.py               # @role_required, @admin_required
│   │
│   ├── blockchain/
│   │   ├── __init__.py
│   │   └── client.py              # IrohaClient class (gRPC integration)
│   │
│   ├── auth/                      # Authentication blueprint
│   │   ├── __init__.py
│   │   ├── routes.py              # Login, Register, Logout
│   │   └── forms.py               # WTForms validation
│   │
│   ├── admin/                     # Admin blueprint
│   │   ├── __init__.py
│   │   └── routes.py              # Dashboard, Users, Transactions, CSV export
│   │
│   ├── merchant/                  # Merchant blueprint
│   │   ├── __init__.py
│   │   └── routes.py              # Dashboard, Issue points, Customers
│   │
│   ├── customer/                  # Customer blueprint
│   │   ├── __init__.py
│   │   └── routes.py              # Dashboard, Transfer, History, QR code
│   │
│   ├── api/                       # REST API blueprint (JSON)
│   │   ├── __init__.py
│   │   └── routes.py              # Chart data, balance, stats endpoints
│   │
│   ├── static/
│   │   ├── css/style.css          # Full design system (~400 lines)
│   │   └── js/
│   │       ├── app.js             # Theme toggle, counters, sidebar
│   │       └── charts.js          # Chart.js initialization
│   │
│   └── templates/
│       ├── base.html              # Master layout (sidebar + topbar)
│       ├── auth/                  # Login, Register pages
│       ├── admin/                 # Admin dashboard, users, transactions, issue
│       ├── merchant/              # Merchant dashboard, issue, customers
│       ├── customer/              # Customer dashboard, transfer, history
│       └── components/            # Reusable: sidebar, topbar, flash, stats card
│
├── iroha-config/
│   ├── genesis.block              # Genesis: roles (admin, merchant, user), domain, asset
│   ├── config.docker              # Iroha daemon config
│   ├── node0.pub / node0.priv     # Node keypair
│
└── tests/
    ├── conftest.py                # Pytest fixtures
    ├── test_models.py             # User, Transaction, tier logic tests
    ├── test_auth.py               # Auth flow tests
    └── test_admin.py              # Admin access control tests
```

## API Endpoints

### Web Routes

| Method | Route | Auth | Description |
|--------|-------|------|-------------|
| GET | `/` | - | Redirect to login |
| GET/POST | `/auth/login` | - | Login page |
| GET/POST | `/auth/register` | - | Registration page |
| GET | `/auth/logout` | Yes | Logout |
| GET | `/dashboard` | Customer | Customer dashboard |
| GET/POST | `/transfer` | Customer | Send points |
| GET | `/history` | Customer | Transaction history |
| GET | `/merchant/` | Merchant | Merchant dashboard |
| GET/POST | `/merchant/issue` | Merchant | Issue points |
| GET | `/merchant/customers` | Merchant | Customer list |
| GET | `/admin/` | Admin | System dashboard |
| GET | `/admin/users` | Admin | User management |
| GET | `/admin/transactions` | Admin | Transaction explorer |
| GET/POST | `/admin/issue` | Admin | Issue points |
| GET | `/admin/export/transactions` | Admin | CSV download |

### JSON API

| Route | Description |
|-------|-------------|
| `/api/balance/<account_id>` | Account balance |
| `/api/chart/volume?days=30` | Transaction volume data |
| `/api/chart/categories` | Category breakdown |
| `/api/chart/top-users?limit=10` | Top users by points |
| `/api/chart/balance-history/<id>` | Balance over time |
| `/api/stats/system` | System-wide statistics |

## Loyalty Tiers

| Tier | Points Required | Badge Color |
|------|----------------|-------------|
| Bronze | 0 | #cd7f32 |
| Silver | 1,000 | #c0c0c0 |
| Gold | 5,000 | #ffd700 |
| Platinum | 10,000 | #b9f2ff |

## Blockchain Details

- **Network:** Hyperledger Iroha v1 (permissioned)
- **Domain:** `test`
- **Asset:** `points#test` (precision 0 — integer only)
- **Roles:** `admin` (full permissions), `merchant` (read all + transfer), `user` (basic transfer/receive)
- **Consensus:** Single node (YAC)
- **Point Issuance:** Atomic 2-command transaction (AddAssetQuantity + TransferAsset)
- **Transfers:** Signed with sender's ed25519 private key via gRPC

## Shutting Down

```bash
docker-compose down        # Stop containers
docker-compose down -v     # Stop and reset blockchain (wipe all data)
```

## Default Accounts

| Username | Password | Role |
|----------|----------|------|
| admin | admin123 | Admin |

New accounts are created via the registration page. Blockchain identity (keypair) is generated automatically during registration.
