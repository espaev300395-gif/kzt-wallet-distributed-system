# CAP and PACELC

The wallet prioritizes consistency and partition tolerance (CP) for money movement. PostgreSQL transactions and row locks prevent split-brain balance decisions; when the database is unavailable, writes fail closed.

PACELC: during a partition, choose consistency over availability. Else, choose consistency and bounded latency over maximum availability. Redis may be unavailable without changing correctness because it is not authoritative. Nginx can route reads, but financial writes always commit to the same PostgreSQL cluster.
