# Payment Gateway

A full-featured payment gateway system similar to Razorpay/Stripe, built with Django REST Framework, featuring merchant onboarding, multi-method payment processing (UPI & Cards), and a hosted checkout page.

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────────────────┐
│                           Payment Gateway System                        │
├─────────────────────────────────────────────────────────────────────────┤
│                                                                         │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────────────────┐   │
│  │   Dashboard  │    │   Checkout   │    │      API Server          │   │
│  │   (Port 3000)│    │  (Port 3001) │    │      (Port 8000)         │   │
│  │              │    │              │    │                          │   │
│  │  - Login     │    │  - Payment   │    │  - REST API              │   │
│  │  - Stats     │    │    Forms     │    │  - Authentication        │   │
│  │  - Txn List  │    │  - UPI/Card  │    │  - Payment Processing    │   │
│  └──────┬───────┘    └──────┬───────┘    └────────────┬─────────────┘   │
│         │                   │                         │                 │
│         └───────────────────┴─────────────────────────┘                 │
│                             │                                           │
│                    ┌────────▼────────┐                                  │
│                    │   PostgreSQL    │                                  │
│                    │   (Port 5432)   │                                  │
│                    │                 │                                  │
│                    │  - Merchants    │                                  │
│                    │  - Orders       │                                  │
│                    │  - Payments     │                                  │
│                    └─────────────────┘                                  │
│                                                                         │
└─────────────────────────────────────────────────────────────────────────┘
```

## Quick Start

### Prerequisites

- Docker & Docker Compose installed
- Ports 3000, 3001, 5432, 8000 available

### Run the Application

```bash
# Clone the repository
git clone <repository-url>
cd payment-gateway

# Start all services
docker-compose up -d

# Verify services are running
docker-compose ps
```

### Access Points

| Service      | URL                          | Description          |
| ------------ | ---------------------------- | -------------------- |
| API          | http://localhost:8000        | Backend REST API     |
| Dashboard    | http://localhost:3000        | Merchant Dashboard   |
| Checkout     | http://localhost:3001        | Hosted Checkout Page |
| Health Check | http://localhost:8000/health | API Health Status    |

### Test Credentials

```
Email: test@example.com
API Key: key_test_abc123
API Secret: secret_test_xyz789
```

## Database Schema

### Merchants Table

| Field       | Type         | Description                       |
| ----------- | ------------ | --------------------------------- |
| id          | UUID         | Primary key, auto-generated       |
| name        | VARCHAR(255) | Merchant name                     |
| email       | VARCHAR(255) | Unique email address              |
| api_key     | VARCHAR(64)  | Unique API key for authentication |
| api_secret  | VARCHAR(64)  | API secret for authentication     |
| webhook_url | TEXT         | Optional webhook URL              |
| is_active   | BOOLEAN      | Active status (default: true)     |
| created_at  | TIMESTAMP    | Creation timestamp                |
| updated_at  | TIMESTAMP    | Last update timestamp             |

### Orders Table

| Field       | Type         | Description                                  |
| ----------- | ------------ | -------------------------------------------- |
| id          | VARCHAR(64)  | Primary key (format: order_XXXXXXXXXXXXXXXX) |
| merchant_id | UUID         | Foreign key to merchants                     |
| amount      | INTEGER      | Amount in paise (min: 100)                   |
| currency    | VARCHAR(3)   | Currency code (default: INR)                 |
| receipt     | VARCHAR(255) | Optional receipt identifier                  |
| notes       | JSON         | Optional metadata                            |
| status      | VARCHAR(20)  | Order status (default: created)              |
| created_at  | TIMESTAMP    | Creation timestamp                           |
| updated_at  | TIMESTAMP    | Last update timestamp                        |

### Payments Table

| Field             | Type         | Description                                |
| ----------------- | ------------ | ------------------------------------------ |
| id                | VARCHAR(64)  | Primary key (format: pay_XXXXXXXXXXXXXXXX) |
| order_id          | VARCHAR(64)  | Foreign key to orders                      |
| merchant_id       | UUID         | Foreign key to merchants                   |
| amount            | INTEGER      | Amount in paise                            |
| currency          | VARCHAR(3)   | Currency code                              |
| method            | VARCHAR(20)  | Payment method (upi/card)                  |
| status            | VARCHAR(20)  | Status (processing/success/failed)         |
| vpa               | VARCHAR(255) | UPI VPA (for UPI payments)                 |
| card_network      | VARCHAR(20)  | Card network (visa/mastercard/amex/rupay)  |
| card_last4        | VARCHAR(4)   | Last 4 digits of card                      |
| error_code        | VARCHAR(50)  | Error code if failed                       |
| error_description | TEXT         | Error description if failed                |
| created_at        | TIMESTAMP    | Creation timestamp                         |
| updated_at        | TIMESTAMP    | Last update timestamp                      |

## API Documentation

### Authentication

All protected endpoints require these headers:

```
X-Api-Key: <your_api_key>
X-Api-Secret: <your_api_secret>
```

### Endpoints

#### Health Check

```http
GET /health
```

**Response (200):**

```json
{
  "status": "healthy",
  "database": "connected",
  "timestamp": "2024-01-15T10:30:00Z"
}
```

#### Create Order

```http
POST /api/v1/orders
```

**Headers:** Authentication required

**Request Body:**

```json
{
  "amount": 50000,
  "currency": "INR",
  "receipt": "receipt_123",
  "notes": {
    "customer_name": "John Doe"
  }
}
```

**Response (201):**

```json
{
  "id": "order_NXhj67fGH2jk9mPq",
  "merchant_id": "550e8400-e29b-41d4-a716-446655440000",
  "amount": 50000,
  "currency": "INR",
  "receipt": "receipt_123",
  "notes": { "customer_name": "John Doe" },
  "status": "created",
  "created_at": "2024-01-15T10:30:00Z"
}
```

#### Get Order

```http
GET /api/v1/orders/{order_id}
```

**Headers:** Authentication required

**Response (200):**

```json
{
  "id": "order_NXhj67fGH2jk9mPq",
  "merchant_id": "550e8400-e29b-41d4-a716-446655440000",
  "amount": 50000,
  "currency": "INR",
  "receipt": "receipt_123",
  "notes": {},
  "status": "created",
  "created_at": "2024-01-15T10:30:00Z",
  "updated_at": "2024-01-15T10:30:00Z"
}
```

#### Create Payment (UPI)

```http
POST /api/v1/payments
```

**Headers:** Authentication required

**Request Body:**

```json
{
  "order_id": "order_NXhj67fGH2jk9mPq",
  "method": "upi",
  "vpa": "user@paytm"
}
```

**Response (201):**

```json
{
  "id": "pay_H8sK3jD9s2L1pQr",
  "order_id": "order_NXhj67fGH2jk9mPq",
  "amount": 50000,
  "currency": "INR",
  "method": "upi",
  "vpa": "user@paytm",
  "status": "processing",
  "created_at": "2024-01-15T10:31:00Z"
}
```

#### Create Payment (Card)

```http
POST /api/v1/payments
```

**Headers:** Authentication required

**Request Body:**

```json
{
  "order_id": "order_NXhj67fGH2jk9mPq",
  "method": "card",
  "card": {
    "number": "4111111111111111",
    "expiry_month": "12",
    "expiry_year": "2025",
    "cvv": "123",
    "holder_name": "John Doe"
  }
}
```

**Response (201):**

```json
{
  "id": "pay_H8sK3jD9s2L1pQr",
  "order_id": "order_NXhj67fGH2jk9mPq",
  "amount": 50000,
  "currency": "INR",
  "method": "card",
  "card_network": "visa",
  "card_last4": "1111",
  "status": "processing",
  "created_at": "2024-01-15T10:31:00Z"
}
```

#### Get Payment

```http
GET /api/v1/payments/{payment_id}
```

**Headers:** Authentication required

**Response (200):**

```json
{
  "id": "pay_H8sK3jD9s2L1pQr",
  "order_id": "order_NXhj67fGH2jk9mPq",
  "amount": 50000,
  "currency": "INR",
  "method": "upi",
  "vpa": "user@paytm",
  "status": "success",
  "created_at": "2024-01-15T10:31:00Z",
  "updated_at": "2024-01-15T10:31:10Z"
}
```

#### List Payments

```http
GET /api/v1/payments
```

**Headers:** Authentication required

**Response (200):**

```json
[
  {
    "id": "pay_H8sK3jD9s2L1pQr",
    "order_id": "order_NXhj67fGH2jk9mPq",
    "amount": 50000,
    "currency": "INR",
    "method": "upi",
    "vpa": "user@paytm",
    "status": "success",
    "created_at": "2024-01-15T10:31:00Z"
  }
]
```

#### Get Merchant Stats

```http
GET /api/v1/stats
```

**Headers:** Authentication required

**Response (200):**

```json
{
  "total_transactions": 100,
  "total_amount": 500000,
  "success_rate": 95.0
}
```

### Public Endpoints (For Checkout Page)

#### Get Order (Public)

```http
GET /api/v1/orders/{order_id}/public
```

**Response (200):**

```json
{
  "id": "order_NXhj67fGH2jk9mPq",
  "amount": 50000,
  "currency": "INR",
  "status": "created"
}
```

#### Create Payment (Public)

```http
POST /api/v1/payments/public
```

**Request Body:** Same as authenticated payment creation

#### Get Payment Status (Public)

```http
GET /api/v1/payments/{payment_id}/public
```

**Response (200):**

```json
{
  "id": "pay_H8sK3jD9s2L1pQr",
  "status": "success"
}
```

### Error Codes

| Code                 | Description               |
| -------------------- | ------------------------- |
| AUTHENTICATION_ERROR | Invalid API credentials   |
| BAD_REQUEST_ERROR    | Validation errors         |
| NOT_FOUND_ERROR      | Resource not found        |
| INVALID_VPA          | VPA format invalid        |
| INVALID_CARD         | Card validation failed    |
| EXPIRED_CARD         | Card expiry date invalid  |
| PAYMENT_FAILED       | Payment processing failed |

## Payment Flow

1. **Create Order** - Merchant creates order via API
2. **Redirect to Checkout** - Customer redirected to `http://localhost:3001/checkout?order_id=xxx`
3. **Select Payment Method** - Customer chooses UPI or Card
4. **Enter Details** - Customer fills payment form
5. **Process Payment** - System validates and processes payment
6. **Show Result** - Success or failure displayed to customer

## Validation Rules

### VPA Format

- Pattern: `^[a-zA-Z0-9._-]+@[a-zA-Z0-9]+$`
- Examples: `user@paytm`, `john.doe@okhdfcbank`

### Card Validation

- **Luhn Algorithm** for card number validation
- **Length**: 13-19 digits
- **Network Detection**:
  - Visa: Starts with 4
  - Mastercard: Starts with 51-55
  - Amex: Starts with 34 or 37
  - RuPay: Starts with 60, 65, or 81-89

### Expiry Validation

- Month: 1-12
- Year: Accepts 2-digit (25) or 4-digit (2025) format
- Must be current month or future

## Environment Variables

| Variable              | Description                   | Default |
| --------------------- | ----------------------------- | ------- |
| DATABASE_URL          | PostgreSQL connection string  | -       |
| PORT                  | API server port               | 8000    |
| TEST_MODE             | Enable deterministic testing  | false   |
| TEST_PAYMENT_SUCCESS  | Force payment success/failure | true    |
| TEST_PROCESSING_DELAY | Processing delay in ms        | 1000    |

## Development

### Running Locally (without Docker)

```bash
cd gateway
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver 0.0.0.0:8000
```

### Running Tests

```bash
cd gateway
python manage.py test
```
