# Architecture Adapter: Infrastructure as Code & CI/CD

- **Support status:** `explicitly_supported`
- **Signals:** `Dockerfile`/`Containerfile`, `docker-compose*.yml`, Kubernetes/Helm manifests, Terraform/HCL (`*.tf`), GitHub Actions (`.github/workflows/*`), `.gitlab-ci.yml`, Ansible.
- **Primary risk focus:**
  - **Security:** running containers as root, privileged mode, host network/PID/socket mounts (`/var/run/docker.sock`), wildcard IAM/RBAC (`*`), unpinned container tags (`:latest`) or GitHub Actions (`@main` instead of SHA), excessive `GITHUB_TOKEN` permissions, `pull_request_target` checkout of untrusted fork code, secrets baked into image layers or CI logs.
  - **Reliability:** missing resource limits/requests, missing readiness/liveness probes, single-replica SPOF, destructive Terraform state changes, unguarded rollback.
  - **Architectural:** dev/staging/prod config drift, network exposure (0.0.0.0/0 ingress), egress unrestricted, secret rotation mechanics, supply-chain attestation.
- **Tools:** `hadolint`, `trivy`, `checkov`, `tfsec`, `actionlint`, `kubeconform`, `conftest` (only if installed locally; read-only).
