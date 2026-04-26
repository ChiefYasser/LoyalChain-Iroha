# LoyalChain - Blockchain Loyalty Points System

A decentralized loyalty point tokenization system built on **Hyperledger Iroha**. It replaces centralized loyalty programs with a transparent, immutable, and auditable blockchain-based solution.

## Architecture

```
┌─────────────┐     ┌──────────────┐     ┌─────────────────┐
│  Flask Web   │────▶│  Iroha Python │────▶│ Hyperledger Iroha│
│  Interface   │     │  Client       │     │  (Docker)        │
└─────────────┘     └──────────────┘     └────────┬────────┘
                                                   │
                                            ┌──────▼──────┐
                                            │  PostgreSQL  │
                                            └─────────────┘
```

## Prerequisites

- **Docker** & **Docker Compose**
- **Python 3.x**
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

This launches:
- **Hyperledger Iroha** node on port `50051`
- **PostgreSQL** database for Iroha state storage
- A persistent block store volume

Wait ~10 seconds for Iroha to initialize before proceeding.

### 3. Install Python dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment

Copy or edit the `.env` file with your settings:

```env
IROHA_HOST=localhost
IROHA_PORT=50051
ADMIN_ACCOUNT_ID=admin@test
ADMIN_PRIVATE_KEY=f101537e319568c765b2cc89698325604991dca57b9716b58016b253506cab70
FLASK_SECRET_KEY=your-secret-key
```

### 5. Run the web application

```bash
python app.py
```

Open your browser at `http://localhost:5000`.

### 6. Run the automated test scenario

```bash
python test_scenario.py
```

This will:
1. Create two users: `alice@test` and `bob@test`
2. Issue 100 loyalty points to Alice
3. Transfer 30 points from Alice to Bob
4. Verify final balances: Alice = 70, Bob = 30

## Project Structure

```
LoyalChain/
├── app.py                  # Flask web application
├── iroha_client.py         # Blockchain client library
├── test_scenario.py        # Automated test script
├── docker-compose.yml      # Docker services configuration
├── requirements.txt        # Python dependencies
├── .env                    # Environment variables
├── iroha-config/
│   ├── config.docker       # Iroha node configuration
│   ├── genesis.block       # Genesis block (roles, domain, asset)
│   ├── node0.pub           # Node public key
│   └── node0.priv          # Node private key
└── templates/
    ├── index.html          # Home page (create users, issue/transfer)
    └── dashboard.html      # User dashboard (balance, history)
```

## API Endpoints

| Method | Route                    | Description                     |
|--------|--------------------------|---------------------------------|
| GET    | `/`                      | Home page                       |
| POST   | `/create_user`           | Create a new blockchain account |
| POST   | `/issue_points`          | Mint and assign loyalty points  |
| POST   | `/transfer_points`       | Transfer points between users   |
| GET    | `/balance/<account_id>`  | Get balance (JSON)              |
| GET    | `/history/<account_id>`  | Get transaction history (JSON)  |
| GET    | `/dashboard/<account_id>`| User dashboard page             |

## Shutting Down

```bash
docker-compose down        # Stop containers
docker-compose down -v     # Stop and remove volumes (reset blockchain)
```

## Technology Stack

- **Hyperledger Iroha** - Permissioned blockchain
- **Python / Flask** - Backend & web server
- **iroha-python** - Iroha SDK for Python
- **PostgreSQL** - Iroha state storage
- **Docker** - Container orchestration
- **Bootstrap 5** - Frontend UI framework
