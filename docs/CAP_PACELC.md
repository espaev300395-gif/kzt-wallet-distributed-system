# CAP and PACELC

The design favors consistency over availability for financial writes when PostgreSQL is unreachable. Both API nodes use the same authoritative database; a rejected transfer during a database outage returned HTTP 503 and left balances unchanged after recovery. Redis is not authoritative. Its unavailability may disable application rate limiting.

This is a consistency-first design, not a demonstrated partition-tolerant replicated database. PostgreSQL is a single instance; a service-stop experiment is not a network partition experiment. In PACELC terms the design favors consistent transactional updates over lower latency during normal operation, accepting row-lock and commit overhead. No formal partition or replication guarantee is claimed.
