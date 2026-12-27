# 02 — Hướng dẫn Triển khai Chi tiết Từng Bước (Step-by-Step Implementation Guide)

Lộ trình chia làm **7 Phase**, dự kiến hoàn thành trong **2–3 tuần**. Bạn có thể chạy hoàn toàn miễn phí trên **k3d/Kind (local)** trước, sau đó triển khai lên cụm **EKS/k3s** khi cần quay demo hoặc kết nối từ Internet.

---

## Phase 0: Quy hoạch Hệ sinh thái Multi-Repo (Ngày 1)

Để mô phỏng đúng cách các công ty công nghệ vận hành Platform Engineering, hãy tạo 1 GitHub Organization miễn phí (ví dụ `devforge-platform-lab`, hoặc dùng tài khoản cá nhân với prefix `devforge-`):

1. `devforge-ci-workflows`: Chứa các Reusable GitHub Actions Workflows (`@v1.0.0`).
2. `devforge-terraform-modules`: Chứa Golden Terraform Modules + `terraform test`.
3. `devforge-templates`: Chứa Golden Service Templates (Go REST API, Python FastAPI) + Golden Helm Base Chart.
4. `devforge-gitops`: Repo trung tâm điều khiển cụm K8s (ArgoCD ApplicationSets, Kyverno Policies, Tenant Namespaces).
5. `devforge-portal`: Backstage app (Track 1) hoặc Lightweight Web/CLI Scaffolder (Track 2).

**Nghiệm thu Phase 0:**
- Có cụm Kubernetes sẵn sàng (`k3d cluster create devforge --port "8080:80@loadbalancer"` hoặc EKS/k3s từ Dự án 1).

---

## Phase 1: Xây dựng Golden Terraform Modules kèm Automated Testing (Ngày 2–4)

### 1.1. Xây dựng 2–3 Module chuẩn Doanh nghiệp trong `devforge-terraform-modules`
* `modules/s3-secure-bucket`: Mặc định bật Block Public Access, SSE-KMS/AES256, Versioning, bắt buộc truyền biến `owner` và `cost_center` (validate bằng `validation {}` block!).
* `modules/ecr-repository`: Mặc định bật `scan_on_push = true`, `image_tag_mutability = "IMMUTABLE"`, Lifecycle Policy giữ 15 image.
* `modules/github-oidc-role`: Tạo IAM Role cho một service mới chỉ có quyền push đúng ECR repo của chính nó.

### 1.2. Viết Unit/Contract Test bằng `terraform test` (Native Terraform 1.6+)
* Tạo file `modules/s3-secure-bucket/tests/compliance.tftest.hcl` sử dụng `mock_provider "aws" {}` để kiểm tra:
  * Tên bucket không hợp lệ -> `expect_failures`.
  * Bắt buộc có tags `Owner` và `CostCenter`.
  * `block_public_acls == true` và `restrict_public_buckets == true`.
* Thiết lập GitHub Actions chạy `terraform fmt -check`, `terraform test`, `checkov`, `terraform-docs` (tự sinh bảng Input/Output vào `README.md`!).
* Gắn git tag `v1.0.0`.

**Nghiệm thu Phase 1:**
- `terraform test` chạy xanh 100% không cần AWS credentials.

---

## Phase 2: Xây dựng Reusable CI/CD + Supply Chain Security (Ngày 5–7)

Trong repo `devforge-ci-workflows`:
1. Viết workflow `.github/workflows/service-ci.yml` nhận trigger `on: workflow_call` với các tham số đầu vào (`service_name`, `language`, `dockerfile_path`, `gitops_repo`).
2. Các bước bên trong Reusable Workflow:
   * **Step 1:** Chạy lint & unit test tự động theo `language` (`go` hoặc `python`).
   * **Step 2:** Quét secret bằng **Gitleaks**.
   * **Step 3:** Build & Push Docker image lên **GHCR** (`ghcr.io/<org>/<service>:<sha>`).
   * **Step 4:** Quét CVE bằng **Trivy** (fail nếu có `CRITICAL`).
   * **Step 5:** Sinh **SBOM** (chuẩn SPDX JSON) bằng `anchore/sbom-action` và upload artifact.
   * **Step 6:** **Ký số Image bằng Cosign Keyless** (`sigstore/cosign-installer` + `cosign sign --yes <image>@<digest>`).
   * **Step 7:** Nếu là nhánh `main` -> tự động cập nhật image digest/tag sang repo `devforge-gitops`!
3. Đánh tag `v1` và `v1.0.0` cho repo `devforge-ci-workflows`.

**Nghiệm thu Phase 2:**
- Kiểm tra chữ ký số của image bằng lệnh:
  ```powershell
  cosign verify ghcr.io/<org>/<service>:<tag> --certificate-identity-regexp="https://github.com/<org>/.*" --certificate-oidc-issuer="https://token.actions.githubusercontent.com"
  ```
  Trả về `Verified OK`!

---

## Phase 3: Xây dựng Golden Service Templates & Base Helm Chart (Ngày 8–10)

### 3.1. Tạo 2 Golden Templates trong `devforge-templates`
* **`templates/go-rest-api`:**
  * Cấu trúc thư mục chuẩn (`cmd/`, `internal/`), sẵn `/healthz`, `/readyz`, `/metrics` (Prometheus), Structured JSON log, OpenTelemetry middleware, Graceful Shutdown.
  * Multi-stage Distroless Dockerfile (non-root).
  * File `.github/workflows/ci.yml` chỉ 15 dòng gọi `devforge-ci-workflows/.github/workflows/service-ci.yml@v1`.
  * File `catalog-info.yaml` (metadata cho Backstage / Service Catalog).
* **`templates/python-fastapi`:** Tương tự dành cho team Python/AI.

### 3.2. Tạo Golden Base Helm Chart (`charts/golden-service`)
* Developer **không cần tự viết 500 dòng YAML Kubernetes**. Họ chỉ cung cấp file `values.yaml` dài ~20 dòng (`image`, `port`, `replicas`, `env`, `owner`, `costCenter`).
* Base Helm Chart tự sinh đầy đủ: `Deployment` (hardened securityContext + probes + limits), `Service`, `Ingress`, `HPA`, `PDB`, `ServiceMonitor` (tự nối vào Prometheus!).

---

## Phase 4: Dựng Self-Service Portal (Chọn 1 trong 2 Track) (Ngày 11–13)

### Track 1 (Khuyên dùng nếu máy có >= 16GB RAM): Backstage (CNCF Incubating)
1. Khởi tạo Backstage app: `npx @backstage/create-app@latest`.
2. Cấu hình `app-config.yaml` kết nối **GitHub Integration** (GitHub Token hoặc GitHub App).
3. Đăng ký 2 **Software Templates** (`template.yaml`) vào Catalog.
4. Khi Developer bấm **Create** trên giao diện web Backstage:
   * Action `fetch:template` -> render code theo tên service mới.
   * Action `publish:github` -> tự tạo repo mới trên GitHub và push code.
   * Action `publish:github:pull-request` -> tự mở PR đăng ký service mới vào `devforge-gitops/apps/<service-name>/values.yaml`!
   * Action `catalog:register` -> đưa service mới lên bản đồ Service Catalog của Backstage.

### Track 2 (Nhẹ máy, chạy mọi VPS nhỏ): Tự viết `devforge` Web Portal + CLI (Go hoặc FastAPI + HTMX)
* Viết 1 trang Web gọn đẹp (1 form chọn Template, nhập `Service Name`, `Owner`, `Team`, `CPU/RAM Tier`) hoặc CLI `devforge init`:
  * Render template (Cookiecutter / Go `text/template`).
  * Gọi GitHub REST API tạo repo, push code mẫu và mở PR vào `devforge-gitops`.
  * Hiển thị bảng **Service Catalog** liệt kê toàn bộ các service đang chạy, owner, trạng thái CI và link Grafana!

**Nghiệm thu Phase 4:**
- Bấm nút trên Portal (hoặc chạy 1 lệnh CLI) -> sau < 30 giây có ngay 1 GitHub Repo mới đang chạy CI xanh lè + 1 PR tự động trong `devforge-gitops`.

---

## Phase 5: ArgoCD ApplicationSet & Ephemeral PR Preview Environments (Ngày 14–16)

1. Cài đặt **ArgoCD** trong namespace `argocd`.
2. Áp dụng **`ApplicationSet` #1 (Production/Staging Services — Git Directory Generator):**
   * Quét toàn bộ thư mục `apps/*` trong `devforge-gitops`.
   * Khi PR đăng ký service mới được merge -> ArgoCD tự động tạo namespace, deploy service bằng `golden-service` Helm Chart, nối Ingress và `ServiceMonitor`.
3. Áp dụng **`ApplicationSet` #2 (Ephemeral PR Previews — Pull Request Generator):**
   * Theo dõi các Pull Request có gắn nhãn `preview` trên repo service.
   * Khi mở PR #12 -> ArgoCD tự tạo Application `order-api-pr-12` trong namespace `preview-order-api-12` với host `pr-12.order-api.local`.
   * Khi đóng/merge PR #12 -> ArgoCD **tự động prune và xóa sạch** toàn bộ pod + namespace!

**Nghiệm thu Phase 5:**
- Mở 1 PR sửa dòng chữ trả về của API -> gắn nhãn `preview` -> trong ~60 giây gọi `curl` vào endpoint preview thấy bản mới -> đóng PR -> `kubectl get ns` xác nhận namespace preview tự động biến mất!

---

## Phase 6: Policy-as-Code Guardrails với Kyverno (Ngày 17–19)

1. Cài đặt **Kyverno** bằng Helm vào namespace `kyverno`.
2. Triển khai **5 ClusterPolicy bắt buộc (`validationFailureAction: Enforce`)**:
   * `disallow-root-user`: Bắt buộc `runAsNonRoot: true`.
   * `require-resource-requests-limits`: Bắt buộc khai báo CPU/RAM requests & limits.
   * `disallow-latest-tag`: Cấm deploy image tag `:latest`.
   * `require-finops-labels`: Bắt buộc có label `owner` và `cost-center`.
   * `verify-cosign-signature`: Chỉ cho phép chạy image từ `ghcr.io/<org>/*` có chữ ký Cosign hợp lệ!
3. Triển khai **1 ClusterPolicy dạng `Generate` (Cực kỳ ấn tượng!):**
   * `auto-secure-new-namespace`: Bất cứ khi nào có Namespace mới mang nhãn `devforge.io/tenant=true` được tạo ra -> Kyverno **tự động sinh** sẵn `ResourceQuota`, `LimitRange` và `NetworkPolicy` (default-deny) vào trong namespace đó!

### Bài kiểm chứng Guardrails (Chụp ảnh đưa vào README!)
Chạy thử 1 pod vi phạm bảo mật:
```powershell
kubectl run bad-nginx --image=nginx:latest -n default
```
Kết quả mong đợi: Kubernetes API Server lập tức **từ chối (`Error from server: admission webhook "validate.kyverno.svc-fail" denied the request`)** và liệt kê rõ các policy bị vi phạm!

---

## Phase 7: Demo "Zero to Production in 5 Minutes" & Đóng gói (Ngày 20–21)

1. Kết nối Prometheus + Grafana (có sẵn `ServiceMonitor` trong Golden Chart -> service mới tạo xong là tự động hiện metric lên Grafana mà Developer không cần cấu hình thêm!).
2. Thực hiện bài test tổng thể đo thời gian bằng đồng hồ bấm giờ:
   * Tạo service mới `payment-demo-api` qua Portal -> CI chạy & ký ảnh bằng Cosign -> ArgoCD tự deploy -> Grafana tự hiện metric -> thử deploy 1 pod vi phạm bị Kyverno chặn -> mở 1 PR tạo Ephemeral Preview Environment -> đóng PR tự xóa.
3. Quay video demo 3 phút và hoàn thiện sơ đồ + bảng số liệu trước/sau trong `README.md`.
