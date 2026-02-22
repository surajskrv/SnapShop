# SnapShop – B2C Quick Commerce Application

A minimal but functional **Blinkit-like** quick-commerce application with **4 independent FastAPI microservices**, a **Flutter** mobile frontend, **MongoDB**, **Docker**, and **Kubernetes**.

![Architecture](https://img.shields.io/badge/Architecture-Microservices-blue)
![Backend](https://img.shields.io/badge/Backend-FastAPI-green)
![Frontend](https://img.shields.io/badge/Frontend-Flutter-blue)
![Database](https://img.shields.io/badge/Database-MongoDB-green)
![Container](https://img.shields.io/badge/Container-Docker-blue)

---

## 📐 Architecture Overview

```
┌──────────────────────────────────────────────────────────┐
│                    Flutter Mobile App                     │
│  (Login, Signup, Home, Product, Cart, Orders, Tracking)  │
└───────┬──────────┬──────────┬──────────┬─────────────────┘
        │          │          │          │
        ▼          ▼          ▼          ▼
  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐
  │  User    │ │ Product  │ │Cart/Order│ │ Delivery │
  │ Service  │ │ Service  │ │ Service  │ │ Service  │
  │ :8001    │ │ :8002    │ │ :8003    │ │ :8004    │
  └────┬─────┘ └────┬─────┘ └────┬─────┘ └────┬─────┘
       │             │            │             │
       ▼             ▼            ▼             ▼
  ┌──────────────────────────────────────────────────┐
  │                   MongoDB :27017                  │
  │  (users)  (products)  (carts/orders) (deliveries) │
  └──────────────────────────────────────────────────┘
```

Each microservice runs **independently**, has its own **Dockerfile**, **MongoDB collections**, and is **independently deployable**.

---

## 🧩 Service Responsibilities

| Service | Port | Database | Responsibility |
|---------|------|----------|----------------|
| **User Service** | 8001 | `snapshop_users` | Registration, login (JWT), profile |
| **Product Service** | 8002 | `snapshop_products` | Product catalog, categories, seed data |
| **Cart & Order Service** | 8003 | `snapshop_cart_orders` | Cart CRUD, order creation, order history |
| **Delivery Service** | 8004 | `snapshop_delivery` | Order status tracking & updates |

---

## 📡 API Reference

### User Service (`:8001`)

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| POST | `/register` | No | Create a new account (OTP: `1234`) |
| POST | `/login` | No | Login, returns JWT token |
| GET | `/profile` | Yes | Get current user profile |
| GET | `/health` | No | Health check |

### Product Catalog Service (`:8002`)

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| GET | `/products` | No | List products (optional `?category=` filter) |
| GET | `/products/{id}` | No | Get product details |
| GET | `/categories` | No | List all categories |
| GET | `/health` | No | Health check |

### Cart & Order Service (`:8003`)

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| POST | `/cart/add` | Yes | Add item to cart |
| POST | `/cart/remove` | Yes | Remove item from cart |
| GET | `/cart` | Yes | View cart contents |
| POST | `/order/create` | Yes | Place order from cart |
| GET | `/orders` | Yes | List order history |
| GET | `/health` | No | Health check |

### Delivery & Status Service (`:8004`)

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| POST | `/delivery/create` | No | Create delivery record (internal) |
| GET | `/order/{id}/status` | Yes | Get delivery status |
| POST | `/order/{id}/update-status` | No | Update status (manual trigger) |
| GET | `/health` | No | Health check |

**Status Flow:** `PLACED` → `PACKED` → `OUT_FOR_DELIVERY` → `DELIVERED`

---

## 🚀 How to Run

### Prerequisites

- Docker & Docker Compose
- Flutter SDK (for mobile app)

### 1. Start Backend Services

```bash
# From the project root
docker-compose up --build
```

This starts all 4 microservices + MongoDB. Services will be available at:
- User Service: `http://localhost:8001`
- Product Service: `http://localhost:8002`
- Cart/Order Service: `http://localhost:8003`
- Delivery Service: `http://localhost:8004`

Product catalog auto-seeds **20 products** across **5 categories** on first startup.

### 1b. Start Backend Services (Manually / No Docker)

If you prefer to run the services directly with Python without Docker:

1. Ensure MongoDB is running locally on `localhost:27017`.
2. Open **4 separate terminals** (one for each service).
3. In each terminal, navigate to the `backend/` directory, install requirements, and run the service via Uvicorn:

**Terminal 1 (User Service):**
```bash
cd backend
pip install -r user_service/requirements.txt
MONGO_URL=mongodb://localhost:27017 uvicorn user_service.main:app --port 8001 --reload
```

**Terminal 2 (Product Service):**
```bash
cd backend
pip install -r product_service/requirements.txt
MONGO_URL=mongodb://localhost:27017 uvicorn product_service.main:app --port 8002 --reload
```

**Terminal 3 (Cart & Order Service):**
```bash
cd backend
pip install -r cart_order_service/requirements.txt
MONGO_URL=mongodb://localhost:27017 PRODUCT_SERVICE_URL=http://localhost:8002 DELIVERY_SERVICE_URL=http://localhost:8004 uvicorn cart_order_service.main:app --port 8003 --reload
```

**Terminal 4 (Delivery Service):**
```bash
cd backend
pip install -r delivery_service/requirements.txt
MONGO_URL=mongodb://localhost:27017 uvicorn delivery_service.main:app --port 8004 --reload
```

### 2. Run Flutter App

```bash
cd frontend
flutter pub get
flutter run
```

> **Note:** For Android emulator, the app uses `10.0.2.2` to reach host. For physical devices or iOS, update `lib/config/api_config.dart` with your machine's IP.

### 3. Test the Flow

```bash
# Register
curl -X POST http://localhost:8001/register \
  -H "Content-Type: application/json" \
  -d '{"name":"Test User","email":"test@example.com","password":"password123","otp":"1234"}'

# Login (save the token)
TOKEN=$(curl -s -X POST http://localhost:8001/login \
  -H "Content-Type: application/json" \
  -d '{"email":"test@example.com","password":"password123"}' | jq -r '.access_token')

# Browse products
curl http://localhost:8002/products

# Add to cart (use a product ID from the previous response)
curl -X POST http://localhost:8003/cart/add \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{"product_id":"PRODUCT_ID_HERE","quantity":2}'

# Place order
curl -X POST http://localhost:8003/order/create \
  -H "Authorization: Bearer $TOKEN"

# Check delivery status
curl -H "Authorization: Bearer $TOKEN" \
  http://localhost:8004/order/ORDER_ID_HERE/status

# Advance status
curl -X POST http://localhost:8004/order/ORDER_ID_HERE/update-status \
  -H "Content-Type: application/json" \
  -d '{"status":"PACKED"}'
```

### 4. Kubernetes Deployment (Optional - Minikube)

If you want to run the provided Kubernetes manifests (`k8s/` folder) locally:

1. **Install Minikube** if you don't have it: [Minikube Installation](https://minikube.sigs.k8s.io/docs/start/)
2. **Start Minikube**:
   ```bash
   minikube start --driver=docker
   ```
3. **Build Images *Inside* Minikube**:
   Since the `k8s/*.yaml` files use `imagePullPolicy: Never`, Kubernetes expects the images to exist within its own Docker environment, not your host environment.
   ```bash
   eval $(minikube docker-env)
   docker compose build
   ```
4. **Deploy Manifests**:
   ```bash
   kubectl apply -f k8s/
   ```
5. **Monitor Status**:
   ```bash
   kubectl get pods
   ```
   Wait for all 5 pods (mongo + 4 microservices) to show as `Running`.
6. **Access Services**:
   The services expose NodePorts. Use Minikube to access them:
   ```bash
   minikube service product-service --url
   ```

---

## 📱 Flutter Screens

| Screen | Description |
|--------|-------------|
| **Login** | Email/password with form validation |
| **Signup** | Registration with OTP hint (1234) |
| **Home** | Category chips + product grid + cart badge |
| **Product Detail** | Image, description, price, quantity selector, add-to-cart |
| **Cart** | Item list with remove, total, place order |
| **Order Confirmation** | Success UI with order details |
| **Order Tracking** | Visual timeline (Placed → Packed → Delivering → Delivered) |
| **My Orders** | Order history with tracking navigation |

---

## 📁 Project Structure

```
SnapShop/
├── backend/
│   ├── shared/                 # Shared DB & auth utilities
│   │   ├── database.py         # MongoDB async connection (motor)
│   │   └── auth.py             # JWT, password hashing, auth dependency
│   ├── user_service/           # Port 8001
│   │   ├── main.py
│   │   ├── requirements.txt
│   │   └── Dockerfile
│   ├── product_service/        # Port 8002
│   │   ├── main.py
│   │   ├── requirements.txt
│   │   └── Dockerfile
│   ├── cart_order_service/     # Port 8003
│   │   ├── main.py
│   │   ├── requirements.txt
│   │   └── Dockerfile
│   └── delivery_service/      # Port 8004
│       ├── main.py
│       ├── requirements.txt
│       └── Dockerfile
├── frontend/                   # Flutter app
│   ├── lib/
│   │   ├── main.dart
│   │   ├── config/api_config.dart
│   │   ├── services/api_service.dart
│   │   ├── providers/          # State management
│   │   └── screens/            # All UI screens
│   └── pubspec.yaml
├── k8s/                        # Kubernetes manifests
│   ├── mongodb.yaml
│   ├── user-service.yaml
│   ├── product-service.yaml
│   ├── cart-order-service.yaml
│   └── delivery-service.yaml
├── docker-compose.yml
└── README.md
```

---

## 🧠 Assumptions & Design Decisions

1. **Simple Auth**: JWT-based with bcrypt password hashing. No OAuth/phone verification.
2. **Hardcoded OTP**: Uses `1234` for registration verification — no SMS/email service.
3. **Trusted Internal Communication**: Inter-service calls (e.g., Cart → Product, Cart → Delivery) are unauthenticated.
4. **Pre-paid Orders**: No payment gateway — orders are assumed paid on creation.
5. **Manual Status Updates**: Delivery status is advanced via API call (no automated simulation).
6. **Seed Data**: Product catalog auto-seeds 20 products across 5 categories on first boot.
7. **State Management**: Flutter uses `Provider` for simplicity.

---

## ⚠️ Known Limitations

- No payment integration
- No push notifications
- No admin dashboard
- No real-time WebSocket updates for order tracking
- No image upload — uses Unsplash placeholder URLs
- No rate limiting or production security hardening
- No automated delivery status progression (manual API trigger only)

---

## 🤖 Transparency — AI Tools Used

This project was built with the assistance of **Antigravity** (Google DeepMind's AI coding assistant):

| Component | AI Involvement |
|-----------|---------------|
| Architecture design | AI-assisted — planned microservice split and API contracts |
| Backend (FastAPI) | AI-generated — all 4 services, models, and route handlers |
| Shared utilities | AI-generated — database connection, JWT auth, password hashing |
| Docker & K8s | AI-generated — Dockerfiles, compose, and K8s manifests |
| Flutter app | AI-generated — all screens, providers, API service |
| Seed data | AI-generated — 20 products with descriptions and Unsplash images |
| README | AI-generated |

All code was generated in a single session. The developer reviewed and approved the architecture plan before code generation.

---

## 📄 License

This project is for educational/evaluation purposes only.
