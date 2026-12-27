# DevForge IDP — Internal Developer Platform & "Golden Path" (Platform Engineering)

[![Platform Verification CI](https://github.com/mhieudzvcl/internal-developer-platform/actions/workflows/platform-ci.yml/badge.svg)](https://github.com/mhieudzvcl/internal-developer-platform/actions/workflows/platform-ci.yml)
[![Golden Terraform Modules CI](https://github.com/mhieudzvcl/internal-developer-platform/actions/workflows/terraform-modules-ci.yml/badge.svg)](https://github.com/mhieudzvcl/internal-developer-platform/actions/workflows/terraform-modules-ci.yml)

> **Self-Service Internal Developer Platform (IDP)** implementing **Platform Engineering Golden Paths**, **Reusable GitHub Actions Workflows** (Gitleaks + Trivy + Syft SBOM + **Cosign Keyless OIDC Signing**), **Golden Terraform Modules** (validated with native `terraform test`), **ArgoCD ApplicationSets** (Git Directory + **Ephemeral PR Preview Environments**), **Kyverno Policy-as-Code Guardrails**, and a **Self-Service Web Portal / CLI + Backstage Templates**.

---

## 1. Mục tiêu & Giải pháp "Golden Path"

**Vấn đề thực tế tại các tổ chức nhiều team Developer:**
* Mỗi lần tạo một microservice mới, Developer phải mất **3–5 ngày** tạo ticket nhờ team DevOps cấu hình: GitHub repo, Dockerfile, CI/CD, Helm Chart, Terraform, HTTPS, Prometheus metrics và Dashboard Grafana.
* Kết quả: Team DevOps bị quá tải bởi các ticket lặp lại; mỗi service cấu hình một kiểu gây rủi ro bảo mật và khó vận hành.

**Giải pháp của DevForge IDP (Golden Path — "Con đường vàng"):**
* Developer chỉ cần chọn 1 mẫu (**Golden Template**) trên **DevForge Portal / Backstage** hoặc chạy 1 dòng lệnh CLI (`devforge create-service`), điền `service_name`, `template`, `owner`, `cost_center`.
* Trong **< 5 phút**, hệ thống tự động cung cấp:
  1. **Microservice chuẩn Production** (Go 1.22 hoặc Python FastAPI) kèm `/healthz`, `/readyz`, `/metrics` (Prometheus), W3C `traceparent` OpenTelemetry middleware, structured JSON logging, multi-stage non-root Dockerfile và Unit Tests.
  2. **CI/CD Pipeline 12 dòng** gọi **Reusable Workflow (`@v1`)** tích hợp Gitleaks -> Unit Test -> Build -> Trivy CVE Scan -> Syft SPDX SBOM -> **Cosign Keyless OIDC Signing** -> GitOps Image Tag Promotion.
  3. **Ephemeral Preview Environment tự động cho từng Pull Request** (`pr-<num>.payment-api.devforge.local`) bằng **ArgoCD ApplicationSet PR Generator** — tự động dọn sạch namespace khi PR merge/close.
  4. **Guardrails tự động bằng Kyverno (`Enforce` + `Generate`):** Chặn Pod chạy `root`, thiếu CPU/RAM limits, tag `:latest`, thiếu FinOps labels (`owner`, `cost-center`), ảnh chưa ký Cosign; đồng thời tự động sinh `ResourceQuota`, `LimitRange`, và `NetworkPolicy` cho mỗi Tenant Namespace mới.

---

## 2. Kiến trúc tổng quan (Platform Engineering Architecture)

```mermaid
flowchart TB
    DEV["Developer<br/>(Self-Service: Web Portal / Backstage / CLI)"] --> PORTAL["DevForge Portal & CLI<br/>(portal/ + backstage/)"]

    subgraph PlatformCore["Platform Engineering Core (Reusable Assets)"]
        TPL["Golden Service Templates<br/>(templates/go-rest-api • templates/python-fastapi)"]
        CI_REUSE["Reusable GitHub Actions<br/>(.github/workflows/service-ci.yml@v1)"]
        TF_MOD["Golden Terraform Modules<br/>(S3 • ECR • GitHub OIDC — terraform test)"]
        HELM_LIB["Golden Base Helm Chart<br/>(charts/golden-service: HPA • PDB • ServiceMonitor • NetPol)"]
    end

    PORTAL -->|"1. Scaffold Repo"| NEWREPO["New Service Repository"]
    TPL -.-> PORTAL
    NEWREPO -->|"2. Call Reusable Workflow"| CI_REUSE
    CI_REUSE -->|"3. Sign & Push OCI Image"| REG["Container Registry<br/>(GHCR + Cosign Keyless Signature)"]
    CI_REUSE -->|"4. Register Service in GitOps"| GITOPS["GitOps Directory<br/>(gitops/apps/*)"]

    subgraph K8s["Kubernetes Platform Cluster (k3d / EKS / k3s)"]
        APPSET["ArgoCD ApplicationSet<br/>(Git Generator + PR Preview Generator)"]
        KYV["Kyverno Policy Engine<br/>(Enforce Non-root • Limits • FinOps • Cosign)"]
        NS_PR["Ephemeral Namespace: preview-payment-api-42<br/>(Auto-created & Auto-deleted)"]
        NS_PROD["Tenant Namespace: devforge-payment-api<br/>(Auto ResourceQuota + LimitRange + NetPol)"]
        OBS["Auto-Wired Observability<br/>(Prometheus ServiceMonitor + Alerts + Grafana)"]
    end

    GITOPS -.-> APPSET
    NEWREPO -.->|"Open / Close PR"| APPSET
    APPSET -->|"Admission Check"| KYV
    KYV --> NS_PR & NS_PROD
    NS_PROD --> OBS
```

---

## 3. Cấu trúc Repository

```text
internal-developer-platform/
├── .github/workflows/
│   ├── service-ci.yml                  # Reusable Workflow: Gitleaks, Test, Build, Trivy, Syft SBOM, Cosign Keyless, GitOps
│   ├── terraform-modules-ci.yml        # Automated terraform fmt, validate & native terraform test
│   └── platform-ci.yml                 # End-to-end CI: Helm lint/render, Kyverno CLI tests, Portal & Template E2E tests
├── terraform/
│   ├── modules/
│   │   ├── s3-secure-bucket/           # Encrypted, versioned, TLS-only S3 bucket + FinOps validation + tests/compliance.tftest.hcl
│   │   ├── ecr-repository/             # Immutable tags, scan-on-push, lifecycle policy + tests/compliance.tftest.hcl
│   │   ├── github-oidc-role/           # Least-privilege GitHub OIDC IAM Role scoped per repo/branch + tests/compliance.tftest.hcl
│   │   └── rds-private-postgres/       # Private encrypted Multi-AZ PostgreSQL 16 + Secrets Manager + tests/compliance.tftest.hcl
│   └── examples/complete/              # Reference composition of all 4 Golden Modules
├── templates/
│   ├── go-rest-api/                    # Backstage template.yaml + production Go 1.22 skeleton + unit tests
│   ├── python-fastapi/                 # Backstage template.yaml + production FastAPI skeleton + pytest suite
│   └── go-worker/                      # Backstage template.yaml + Go async worker skeleton + worker metrics & tests
├── charts/
│   └── golden-service/                 # Golden Base Helm Chart (Hardened Deployment, HPA, PDB, ServiceMonitor, NetworkPolicy)
├── portal/
│   ├── devforge/                       # Lightweight Self-Service Web Portal (FastAPI), GitHub PR Onboarding & CLI Scaffolder
│   ├── tests/                          # Unit, mocked GitHub API & Web Portal integration tests
│   └── Dockerfile                      # Non-root multi-stage container image
├── backstage/
│   ├── app-config.yaml                 # Backstage Track 1 configuration pointing to all 3 Golden Templates
│   └── catalog-info.yaml               # Backstage System, Group & Template Location registry
├── gitops/
│   ├── argocd/                         # AppProject + Git Directory ApplicationSet + Ephemeral PR Preview ApplicationSet
│   ├── apps/                           # Onboarded services (payment-api, recommendation-api, notification-worker)
│   ├── policies/                       # Kyverno Enforce, Mutate, Cosign Verify, Tenant Baseline Generate + kyverno test suite
│   ├── tenants/                        # Multi-tenant Namespaces (team-payments-prod, team-data-prod) with PSS & RBAC
│   └── observability/                  # Grafana Dashboard JSON + PrometheusRule alerts + Loki/Promtail JSON pipeline
├── deploy/                             # Pre-provisioned Prometheus & Grafana configs for local Docker Compose stack
├── scripts/                            # Local k3d bootstrap (.sh/.ps1), Kyverno demo, timed E2E demo & verify-all.py
├── docs/                               # Architecture, ADRs, Implementation Guide, Config Reference & Interview Prep
├── docker-compose.yml                  # 1-command local Portal + Prometheus + Grafana stack
└── Makefile
```

---

## 4. Quickstart (Chạy thử ngay trong 2 phút)

### 4.1. Khởi chạy Self-Service Portal & CLI Scaffolder (Local)

```bash
pip install -r portal/requirements-dev.txt

# 1. Scaffold một Go microservice chuẩn Golden Path bằng 1 lệnh CLI
PYTHONPATH=portal python -m devforge.cli create-service \
  --name order-demo-api \
  --template go-rest-api \
  --owner team-orders \
  --cost-center cc-commerce-01

# 2. Xem danh mục Service Catalog & trạng thái tuân thủ bảo mật
PYTHONPATH=portal python -m devforge.cli list-services

# 3. Khởi động giao diện Web Portal tại http://127.0.0.1:8000
PYTHONPATH=portal python -m devforge.cli serve --port 8000
```

### 4.2. Chạy toàn bộ bộ kiểm thử (Verification Suite)

```bash
# Chạy kiểm thử Portal, Scaffolder, YAML/JSON & Service Catalog
python scripts/verify-all.py

# Chạy native Terraform compliance tests (không cần AWS credentials)
cd terraform/modules/s3-secure-bucket && terraform init -backend=false && terraform test
cd terraform/modules/ecr-repository && terraform init -backend=false && terraform test
cd terraform/modules/github-oidc-role && terraform init -backend=false && terraform test

# Chạy Helm Chart lint & template rendering
helm lint charts/golden-service --strict
helm template payment-api charts/golden-service -f gitops/apps/payment-api/values.yaml

# Chạy Kyverno Policy-as-Code unit tests (Pass compliant pods / Block root, :latest, missing limits & FinOps labels)
kyverno test gitops/policies/tests --detailed-results
```

### 4.3. Dựng cụm Kubernetes Local (k3d + ArgoCD + Kyverno + Prometheus/Grafana)

```bash
# Linux / macOS
bash scripts/bootstrap-local.sh
bash scripts/demo-guardrails.sh

# Windows PowerShell
.\scripts\bootstrap-local.ps1
.\scripts\demo-guardrails.ps1
```

---

## 5. So sánh hiệu quả "Trước và Sau DevForge IDP" (DORA & Developer Experience)

| Chỉ số (Metric) | Trước khi có IDP (Thủ công) | Sau khi có DevForge IDP |
| :--- | :--- | :--- |
| **Time to Hello World (Tạo service mới -> chạy trên Staging)** | 3 – 5 ngày (chờ ticket Ops) | **< 5 phút** (Self-service 100%) |
| **Thời gian tạo môi trường Preview cho PR** | Không có / tự cấu hình tay | **Tự động trong ~60 giây**, tự xóa khi đóng PR |
| **Tỷ lệ tuân thủ bảo mật (Non-root, Limits, Scan)** | Phụ thuộc ý thức từng dev (~40%) | **100% cưỡng chế tự động** (CI + Kyverno) |
| **Chi phí bảo trì CI/CD khi đổi chuẩn công ty** | Phải sửa tay 20–50 repo | **Sửa 1 chỗ duy nhất** ở Reusable Workflow (`@v1`) |

---

## 6. Tài liệu chi tiết trong thư mục `docs/`

1. [`docs/01-architecture-and-adr.md`](./docs/01-architecture-and-adr.md) — Kiến trúc Multi-tenancy, Golden Path, Policy-as-Code (Kyverno), Supply Chain Security (SBOM + Cosign) và 5 **ADR**.
2. [`docs/02-implementation-guide.md`](./docs/02-implementation-guide.md) — Lộ trình triển khai chi tiết từ Phase 0 đến Phase 7 (hỗ trợ cả **Backstage** và **DevForge Lightweight Portal/CLI**).
3. [`docs/03-repo-templates-and-configs.md`](./docs/03-repo-templates-and-configs.md) — Bộ cấu hình mẫu tham chiếu cho Reusable Workflows, Backstage Templates, ArgoCD ApplicationSet, Kyverno Policies và Terraform Test.
4. [`docs/04-cv-and-interview-prep.md`](./docs/04-cv-and-interview-prep.md) — Cách viết CV vị trí DevOps / Platform Engineer, kịch bản demo 3 phút và 12 câu hỏi phỏng vấn chuyên sâu.

---

## 7. Định nghĩa "Hoàn thành" (Definition of Done)

- [x] **3 Golden Service Templates** (`go-rest-api`, `python-fastapi`, `go-worker`) tích hợp sẵn `/healthz`, `/readyz`, `/metrics`, W3C OpenTelemetry trace propagation, non-root Dockerfile, Unit Tests & `catalog-info.yaml`.
- [x] **Reusable GitHub Actions Workflow** (`.github/workflows/service-ci.yml@v1`) tích hợp **Gitleaks + Trivy + Syft SBOM + Cosign Keyless OIDC Sign & Verify + GitOps Promotion**.
- [x] **4 Golden Terraform Modules** (`s3-secure-bucket`, `ecr-repository`, `github-oidc-role`, `rds-private-postgres`) kiểm thử tự động bằng native **`terraform test`** (`mock_provider "aws" {}`) và quét bảo mật IaC bằng **Checkov**.
- [x] **Self-Service Portal & CLI** (`portal/devforge`) hỗ trợ tạo repo + Branch Protection + mở GitOps PR qua GitHub API, kiểm tra tuân thủ `validate-service`, cùng **Backstage Integration** (`backstage/`).
- [x] **ArgoCD ApplicationSets** (`gitops/argocd/`) gồm Git Directory Generator và Ephemeral PR Preview Generator tự động prune/xóa namespace khi đóng PR.
- [x] **Kyverno Policy-as-Code Guardrails** (`gitops/policies/`) cưỡng chế bảo mật (`Enforce`), tự động gắn metadata (`Mutate`), xác thực chữ ký Cosign, tự động sinh `ResourceQuota`/`LimitRange`/`NetworkPolicy` (`Generate`), kiểm thử tự động bằng `kyverno test` và `helm template | kyverno apply` trên CI.
