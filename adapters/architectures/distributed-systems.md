# Architecture Adapter: Distributed Systems & Microservices

- **Support status:** `explicitly_supported`
- **Signals:** Multiple service directories, message brokers (Kafka/RabbitMQ/NATS/SQS), RPC/gRPC, Kubernetes, service meshes, distributed locks.
- **Primary risk focus:**
  - **Reliability:** partial failures, network partitions, clock skew, duplicate/reordered delivery (at-least-once ≠ exactly-once!), missing fencing tokens, retry storms/cascading failures, backpressure, dead-letter queue handling.
  - **Architectural:** contract/schema compatibility during rolling deploys, distributed trace/correlation/tenant ID propagation, split-brain consistency, hidden synchronous fan-out chains, config drift across services.
  - **Security:** mutual TLS / service-to-service authn/authz (do not trust internal network blindly!), confused-deputy privilege escalation, secret rotation.
  - **Mathematical:** quorum math (`N/2 + 1`), backoff jitter, token-bucket/rate-limit math, eventual consistency convergence.
