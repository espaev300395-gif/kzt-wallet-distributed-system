# ERD

```mermaid
erDiagram
  USERS ||--o{ WALLETS : owns
  USERS ||--o{ IDEMPOTENCY_RECORDS : creates
  USERS ||--o{ REFRESH_TOKENS : owns
  USERS |o--o{ AUDIT_LOGS : acts
  WALLETS ||--o| LEDGER_ACCOUNTS : maps_to
  WALLETS ||--o{ TRANSFERS : sends
  WALLETS ||--o{ TRANSFERS : receives
  TRANSFERS ||--o{ LEDGER_ENTRIES : posts
  LEDGER_ACCOUNTS ||--o{ LEDGER_ENTRIES : records
  USERS {
    uuid id PK
    string email
    string password_hash
    string role
    boolean is_active
    datetime created_at
  }
  WALLETS {
    uuid id PK
    uuid owner_id FK
    string currency
    numeric balance
    int version
    boolean is_frozen
    datetime created_at
  }
  LEDGER_ACCOUNTS {
    uuid id PK
    uuid wallet_id FK
    string code
  }
  TRANSFERS {
    uuid id PK
    uuid sender_wallet_id FK
    uuid receiver_wallet_id FK
    numeric amount
    string currency
    string status
    string description
    datetime created_at
  }
  LEDGER_ENTRIES {
    uuid id PK
    uuid transfer_id FK
    uuid account_id FK
    string direction
    numeric amount
    string currency
    datetime created_at
  }
  IDEMPOTENCY_RECORDS {
    uuid id PK
    uuid user_id FK
    string key
    string request_hash
    string response_json
    int status_code
    datetime created_at
  }
  REFRESH_TOKENS {
    uuid id PK
    uuid user_id FK
    string token_hash
    datetime expires_at
    datetime revoked_at
    datetime created_at
  }
  AUDIT_LOGS {
    uuid id PK
    uuid actor_user_id FK
    string action
    string entity_type
    uuid entity_id
    string details
    datetime created_at
  }
```

The application creates one ledger account per wallet and exactly two entries for a successful transfer; these counts are application invariants, not enforced by the relationship cardinalities alone. Idempotency keys are unique per user. Audit actor is nullable. The refresh-token table exists without a refresh API.
