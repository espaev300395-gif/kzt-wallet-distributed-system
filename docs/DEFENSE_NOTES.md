# Defense Notes

- Why PostgreSQL is authoritative: money requires durable ACID transactions.
- Why double entry: every transfer has equal debit and credit, making reconciliation possible.
- Why row locks: concurrent transfers must serialize balance decisions.
- Why idempotency is in PostgreSQL: Redis eviction or a node restart must not duplicate money movement.
- Why two API nodes: stateless JWT requests scale horizontally behind Nginx.
- Main limitation: a production deployment needs TLS termination, secret management, observability, and a carefully managed PostgreSQL HA topology.
