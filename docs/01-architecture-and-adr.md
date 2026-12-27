# 01 — Kiến trúc Platform Engineering, Guardrails & Architecture Decision Records (ADR)

---

## 1. Triết lý Thiết kế: "Paved Road" & "Platform as a Product"

Một sai lầm phổ biến của DevOps truyền thống là trở thành "người gác cổng" (ticket-ops), làm chậm tốc độ phát hành sản phẩm. **Platform Engineering** giải quyết vấn đề này bằng 2 nguyên tắc:

1. **Golden Path (Paved Road):** Làm cho *cách làm đúng chuẩn bảo mật & vận hành* trở thành *cách làm nhanh nhất và dễ nhất* đối với Developer.
2. **Guardrails, Not Gates (Lan can bảo vệ thay vì cổng chặn thủ công):** Cho phép Developer tự phục vụ (Self-Service), nhưng dùng **Policy-as-Code (Kyverno)** và **Reusable CI** để tự động chặn những cấu hình nguy hiểm thay vì con người phải review thủ công từng file YAML.

---

## 2. Thiết kế 5 Trụ cột Kiến trúc của DevForge IDP

### Trụ cột 1: Self-Service Scaffolder (Backstage hoặc DevForge CLI/Web)
* Cho phép Developer tạo service mới từ Template có sẵn.
* Tự động thực hiện 4 việc qua GitHub API:
  1. Render template (điền tên service, port, owner, team).
  2. Tạo repository mới trên GitHub + thiết lập Branch Protection cho `main`.
  3. Tạo file đăng ký service (`services/<service-name>.yaml`) trong `platform-gitops` repo.
  4. Gửi thông báo kèm link Repo + link ArgoCD + link Grafana Dashboard cho Developer.

### Trụ cột 2: Standardized CI/CD & Software Supply Chain Security
* Mỗi service mới chỉ có 1 file `.github/workflows/ci.yml` dài **15 dòng**, gọi tới `platform-ci-workflows/.github/workflows/service-ci.yml@v1`.
* Bên trong Reusable Workflow thực hiện chuỗi bảo mật chuỗi cung ứng phần mềm (Supply Chain Security — chuẩn SLSA):
  1. Lint & Unit test.
  2. Build multi-stage Docker image & push lên GHCR/ECR.
  3. Sinh **SBOM** (Software Bill of Materials) chuẩn SPDX/CycloneDX bằng **Syft**.
  4. Quét lỗ hổng CVE bằng **Trivy**.
  5. **Ký số Container Image bằng Cosign (Keyless OIDC)** — chứng minh image này thực sự được build từ GitHub Actions chính chủ, không bị kẻ gian giả mạo push lên Registry!

### Trụ cột 3: Golden Terraform Modules & Automated Infra Testing
* Các module hạ tầng dùng chung (S3 Bucket chuẩn mã hóa, RDS chuẩn private, ECR có lifecycle, IAM Role OIDC) được đóng gói theo chuẩn Semantic Versioning (`v1.0.0`, `v1.1.0`).
* Mọi PR sửa module đều tự động chạy **`terraform test`** (tính năng testing native từ Terraform 1.6+) và `checkov` trước khi phát hành phiên bản mới.

### Trụ cột 4: Dynamic Ephemeral Environments (ArgoCD ApplicationSet)
* Dùng **ArgoCD ApplicationSet** với 2 Generator:
  1. **Git Directory Generator:** Tự động phát hiện mọi service mới đăng ký trong thư mục `platform-gitops/apps/*` và triển khai lên cụm K8s mà không cần tạo `Application` bằng tay.
  2. **Pull Request Generator:** Cứ mỗi khi Developer mở một Pull Request có gắn nhãn `preview` -> ArgoCD tự tạo namespace `pr-<number>-<service>`, deploy bản code của PR đó với URL riêng để QA/PM test -> khi PR được merge hoặc đóng, ArgoCD **tự động xóa sạch toàn bộ namespace** để không lãng phí tài nguyên!

### Trụ cột 5: Multi-Tenancy & Policy-as-Code Guardrails (Kyverno)
* Mỗi team/ứng dụng được cô lập trong Namespace riêng kèm:
  * `ResourceQuota` (giới hạn tổng CPU/RAM của cả namespace, tránh 1 team chiếm hết tài nguyên cluster).
  * `LimitRange` (gán default CPU/RAM nếu pod quên khai báo).
  * `NetworkPolicy` (chặn giao tiếp ngang trái phép giữa các namespace).
* **Kyverno Admission Controller** cưỡng chế các `ClusterPolicy` ở chế độ `Enforce`:
  1. `require-non-root`: Từ chối mọi Pod chạy user `root` (`UID 0`).
  2. `require-requests-limits`: Từ chối mọi Container không khai báo CPU/Memory `requests` và `limits`.
  3. `disallow-latest-tag`: Từ chối dùng tag `:latest` trên môi trường production.
  4. `require-standard-labels`: Bắt buộc phải có label `app.kubernetes.io/owner` và `cost-center` để phục vụ FinOps chargeback/showback!
  5. *(Nâng cao)* `verify-image-signature`: Chỉ cho phép chạy image đã được ký bằng **Cosign** từ CI của công ty.

---

## 3. Architecture Decision Records (ADR)

### ADR-001: Chọn Kyverno thay vì OPA Gatekeeper cho Kubernetes Policy-as-Code
* **Bối cảnh:** Cần một Admission Controller để kiểm soát bảo mật và tiêu chuẩn triển khai trên Kubernetes.
* **Quyết định:** Chọn **Kyverno**.
* **Lý do:**
  * Viết policy hoàn toàn bằng **YAML thuần chuẩn Kubernetes** (không phải học thêm ngôn ngữ mới như Rego của OPA), giúp cả team DevOps lẫn Developer dễ đọc và bảo trì.
  * Hỗ trợ sẵn tính năng **Verify Image Signatures (Cosign)**, **Mutate** (tự động gắn label/sidecar) và **Generate** (tự động sinh `NetworkPolicy` + `ResourceQuota` mỗi khi có Namespace mới được tạo!).
* **Đánh đổi:** OPA linh hoạt hơn nếu cần áp dụng policy cho cả ngoài Kubernetes (Terraform JSON plan, Envoy API authorization).

### ADR-002: Chọn Reusable GitHub Actions Workflows (`workflow_call`) thay vì Copy-Paste Pipeline
* **Bối cảnh:** Khi số lượng microservice tăng lên 10+, việc copy file `ci.yml` vào từng repo khiến việc nâng cấp security scanner hay đổi quy trình trở thành ác mộng.
* **Quyết định:** Tập trung hóa logic CI/CD vào repo `platform-ci-workflows` gắn tag phiên bản (`@v1`).
* **Lý do:** Sửa 1 nơi áp dụng cho toàn bộ tổ chức; Developer vẫn có thể chủ động nâng cấp phiên bản an toàn theo SemVer (`@v1` -> `@v2`).

### ADR-003: Hỗ trợ cả 2 phương án Portal (Backstage vs. Lightweight DevForge CLI/Web)
* **Bối cảnh:** Backstage (của Spotify) là tiêu chuẩn vàng trong ngành Platform Engineering nhưng cần Node.js + Postgres và tốn ~1–1.5GB RAM khi chạy.
* **Quyết định:** Cung cấp kiến trúc tương thích **Backstage Software Templates (`template.yaml`)**, đồng thời cho phép triển khai bản **Lightweight CLI/Web Portal** cho máy cá nhân cấu hình thấp.
* **Lý do:** Tối ưu trải nghiệm thực hành mà vẫn giữ nguyên 100% giá trị kiến trúc Golden Path.

### ADR-004: Dùng Cosign Keyless Signing (Sigstore) thay vì quản lý Private Key thủ công
* **Bối cảnh:** Ký Docker image bằng khóa RSA truyền thống đòi hỏi phải lưu trữ, bảo vệ và xoay vòng Private Key rất phức tạp.
* **Quyết định:** Dùng **Cosign Keyless** tận dụng chính OIDC token của GitHub Actions + Fulcio CA + Rekor Transparency Log.
* **Lý do:** Không cần quản lý bất kỳ secret key nào, mọi chữ ký được ghi công khai bất biến vào Rekor log để Kyverno xác thực trước khi cho Pod chạy.

### ADR-005: Ephemeral Preview Environments bằng ArgoCD ApplicationSet thay vì tạo môi trường Staging dùng chung
* **Bối cảnh:** Môi trường Staging dùng chung thường xuyên bị kẹt (bottleneck) khi 3 Developer cùng muốn test 3 tính năng khác nhau.
* **Quyết định:** Sinh môi trường độc lập theo vòng đời Pull Request (`ApplicationSet` PR Generator).
* **Lý do:** Tăng tốc review/QA, loại bỏ xung đột môi trường test, và tự động thu hồi tài nguyên ngay khi đóng PR để kiểm soát chi phí.
