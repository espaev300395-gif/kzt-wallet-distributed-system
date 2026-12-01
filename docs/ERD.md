# ERD

```mermaid
erDiagram
  USERS ||--o{ WALLETS : owns
  USERS ||--o{ IDEMPOTENCY_RECORDS : creates
  WALLETS ||--|| LEDGER_ACCOUNTS : maps_to
  WALLETS ||--o{ TRANSFERS : sends
  WALLETS ||--o{ TRANSFERS : receives
  TRANSFERS ||--|{ LEDGER_ENTRIES : posts
  LEDGER_ACCOUNTS ||--o{ LEDGER_ENTRIES : records
  USERS { uuid id PK string email string password_hash string role }
  WALLETS { uuid id PK uuid owner_id FK string currency numeric balance int version }
  LEDGER_ACCOUNTS { uuid id PK uuid wallet_id FK string code }
  TRANSFERS { uuid id PK uuid sender_wallet_id FK uuid receiver_wallet_id FK numeric amount }
  LEDGER_ENTRIES { uuid id PK uuid transfer_id FK uuid account_id FK string direction numeric amount }
  IDEMPOTENCY_RECORDS { uuid id PK uuid user_id FK string key string request_hash }
```
