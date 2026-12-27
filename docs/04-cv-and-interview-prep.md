# 04 — Hướng dẫn Đưa vào CV, Kịch bản Demo & Bộ Câu hỏi Phỏng vấn

---

## 1. Cách viết vào CV (Định vị DevOps / Cloud / Platform Engineer)

### Phiên bản Tiếng Anh (Khuyên dùng)
> **DevForge IDP — Self-Service Internal Developer Platform & Golden Path (Backstage, Kubernetes, ArgoCD, Kyverno, Terraform)** | *GitHub Org Link • Video Demo*
> * Architected a self-service **Internal Developer Platform (IDP)** enabling developers to scaffold production-ready Go/Python microservices (repo, CI/CD, Helm chart, GitOps registration, Prometheus `ServiceMonitor`) in **< 5 minutes**, cutting service onboarding lead time by **> 90%**.
> * Standardized organization-wide delivery via **versioned Reusable GitHub Actions Workflows** (`@v1`) enforcing **Software Supply Chain Security** (Gitleaks, Trivy, **Syft SBOM**, and **Cosign Keyless OIDC image signing**), alongside **Golden Terraform Modules** verified with native `terraform test`.
> * Automated **Ephemeral Pull Request Preview Environments** using **ArgoCD ApplicationSet (PR Generator)** with automatic namespace provisioning and zero-orphan teardown upon PR closure.
> * Enforced multi-tenant Kubernetes governance using **Kyverno Policy-as-Code** (`Enforce` mode) blocking root containers, missing resource limits, `:latest` tags, unsigned images, and auto-generating `ResourceQuota` and `NetworkPolicy` for new tenant namespaces.

### Phiên bản Tiếng Việt
> **DevForge IDP — Nền tảng Tự phục vụ cho Lập trình viên (Internal Developer Platform & Golden Path)**
> * Thiết kế và xây dựng **Internal Developer Platform (IDP)** (Backstage/CLI + Golden Service Templates + Base Helm Chart) giúp lập trình viên khởi tạo microservice chuẩn Production kèm CI/CD, GitOps và Monitoring chỉ trong **< 5 phút**.
> * Chuẩn hóa quy trình giao vận bằng **Reusable GitHub Actions Workflows** tích hợp bảo mật chuỗi cung ứng phần mềm (**Trivy, Syft SBOM, Cosign Keyless Image Signing**) và bộ **Golden Terraform Modules** có kiểm thử tự động (`terraform test`).
> * Triển khai **ArgoCD ApplicationSet (PR Generator)** tự động dựng **Ephemeral Preview Environment** cho từng Pull Request và tự xóa khi đóng PR; áp dụng **Kyverno Policy-as-Code** cưỡng chế bảo mật multi-tenancy trên toàn cụm Kubernetes.

---

## 2. Kịch bản quay Video Demo 3 phút ("Zero to Production in 5 Minutes")

* **0:00 – 0:30:** Giới thiệu vấn đề "DevOps ticket bottleneck" và kiến trúc DevForge IDP.
* **0:30 – 1:15:** Trên **Backstage / DevForge Portal**, điền tên service mới (`order-demo-api`), chọn owner & cost-center -> bấm **Create** -> cho thấy GitHub Repo mới được tạo và PR đăng ký vào `devforge-gitops` xuất hiện tự động.
* **1:15 – 1:50:** Mở GitHub Actions của repo vừa tạo cho thấy file CI chỉ có 12 dòng gọi **Reusable Workflow**, chạy xanh mượt kèm bước tạo **SBOM** và ký ảnh bằng **Cosign**.
* **1:50 – 2:25:** Mở 1 Pull Request gắn nhãn `preview` -> chuyển sang ArgoCD thấy **ApplicationSet** tự sinh môi trường `order-demo-api-pr-1` -> truy cập URL preview -> đóng PR và thấy namespace tự biến mất!
* **2:25 – 3:00:** Chạy lệnh `kubectl run bad-pod --image=nginx:latest` -> cho thấy **Kyverno** chặn đứng ngay tại Admission Webhook với thông báo lỗi rõ ràng.

---

## 3. Bộ 12 Câu hỏi Phỏng vấn Chuyên sâu về Platform Engineering & Governance

1. **Platform Engineering khác gì với DevOps truyền thống?**
   * *Ý trả lời:* DevOps là văn hóa & tập hợp thực hành ("you build it, you run it"). Tuy nhiên khi hạ tầng Kubernetes/Cloud quá phức tạp, gánh nặng nhận thức (cognitive load) lên Developer rất lớn. Platform Engineering đóng gói hạ tầng và quy trình tốt nhất thành một **sản phẩm nội bộ (IDP)** dạng tự phục vụ (Golden Path) để Developer tập trung vào nghiệp vụ nhưng vẫn đảm bảo chuẩn vận hành & bảo mật.
2. **Làm sao đo lường hiệu quả của một Internal Developer Platform? (DORA Metrics)**
   * *Ý trả lời:* Theo dõi **4 chỉ số DORA** (Deployment Frequency, Lead Time for Changes, Change Failure Rate, Mean Time to Recovery - MTTR) kết hợp chỉ số **Developer Experience** như Onboarding Time (Time to First PR / Time to Production) và tỷ lệ tự nguyện sử dụng Golden Path (Adoption Rate).
3. **Bạn hiểu thế nào về Software Supply Chain Security? SBOM và Cosign giải quyết vấn đề gì?**
   * *Ý trả lời:* Kẻ tấn công ngày nay hay chèn mã độc vào thư viện phụ thuộc (dependency) hoặc đẩy image giả vào registry. **SBOM** liệt kê toàn bộ thành phần/thư viện trong image giúp nhanh chóng biết dịch vụ nào bị ảnh hưởng khi nổ ra zero-day (như Log4Shell). **Cosign** ký mật mã cho image tại CI và **Kyverno** kiểm tra chữ ký trước khi chạy, đảm bảo chỉ image build hợp lệ từ CI công ty mới được chạy trên Production.
4. **ArgoCD `ApplicationSet` khác gì `Application` thông thường? Khi nào dùng PR Generator vs Git Generator?**
   * *Ý trả lời:* Một `Application` quản lý 1 app; `ApplicationSet` là template tự động sinh ra hàng chục/hàng trăm `Application` từ nguồn động (danh sách thư mục Git, danh sách Cluster, hoặc danh sách Pull Request đang mở). Git Generator dùng để tự động onboard service/cluster mới; PR Generator dùng cho Ephemeral Preview Environments.
5. **Admission Controller trên Kubernetes hoạt động ở giai đoạn nào của vòng đời request `kubectl apply`?**
   * *Ý trả lời:* Khi request đi tới `kube-apiserver`: `Authentication` (xác thực danh tính) -> `Authorization` (RBAC) -> `Mutating Admission Webhooks` (có thể chỉnh sửa/thêm trường vào YAML) -> `Schema Validation` -> `Validating Admission Webhooks` (như Kyverno/OPA kiểm tra và chấp nhận hoặc từ chối) -> cuối cùng mới ghi vào `etcd`.
6. **Nếu triển khai một Kyverno Policy mới lên cụm Production đang có 100 dịch vụ cũ chưa tuân thủ, bạn làm thế nào để không làm gián đoạn deploy của mọi người?**
   * *Ý trả lời:* Bật chế độ **`Audit`** trước (không chặn deploy, chỉ tạo `PolicyReport` liệt kê các dịch vụ vi phạm), gửi thông báo + thời hạn khắc phục cho các team, hỗ trợ nâng cấp qua Golden Helm Chart, sau khi tỷ lệ vi phạm về 0 mới chuyển sang chế độ **`Enforce`**.
7. **Làm sao thiết kế Multi-Tenancy an toàn trên một cụm Kubernetes dùng chung cho nhiều team?**
   * *Ý trả lời:* Kết hợp cô lập ở nhiều tầng: (1) Namespace riêng cho từng team/app; (2) **RBAC** giới hạn quyền Developer chỉ trong namespace của họ; (3) **ResourceQuota & LimitRange** chống "noisy neighbor" chiếm hết CPU/RAM; (4) **NetworkPolicy** chặn truy cập ngang giữa các namespace; (5) **Kyverno** chặn container đặc quyền (`privileged`, `hostPath`, `hostNetwork`).
8. **Nếu Ephemeral Preview Environment mở 50 PR cùng lúc gây quá tải cụm K8s thì giải quyết thế nào?**
   * *Ý trả lời:* (1) Chỉ bật preview khi PR có gắn nhãn `preview` (opt-in) thay vì mọi PR; (2) Áp dụng `ResourceQuota` nhỏ hơn cho namespace preview và dùng `replicas: 1`; (3) Dùng Cluster Autoscaler / **Karpenter** với **Spot Instances** dành riêng cho preview node pool; (4) Tự động scale-to-zero hoặc xóa môi trường preview nếu PR không hoạt động quá 48 giờ.
9. **Làm sao quản lý phiên bản cho Golden Terraform Modules và Reusable Workflows mà không làm vỡ pipeline của các team đang dùng?**
   * *Ý trả lời:* Áp dụng **Semantic Versioning** (`v1.0.0`, `v1.1.0`, `v2.0.0`). Các thay đổi tương thích ngược (non-breaking) cập nhật nhánh tag major `@v1`; các thay đổi phá vỡ tương thích (breaking changes) phát hành `@v2` kèm Migration Guide và thời gian deprecation rõ ràng.
10. **Tại sao bạn chọn `terraform test` cho Golden Modules? Nó khác gì với `terraform validate`?**
    * *Ý trả lời:* `terraform validate` chỉ kiểm tra cú pháp HCL đúng hay sai. `terraform test` kiểm tra **hành vi và quy tắc nghiệp vụ/bảo mật** thực tế (ví dụ: truyền input thiếu tag `CostCenter` có bị từ chối không, resource S3 sinh ra có bật encryption mặc định không) mà không cần tạo tài nguyên thật nhờ `mock_provider`.
11. **Nếu Developer cần cấu hình đặc thù mà Golden Path không hỗ trợ, bạn xử lý sao?**
    * *Ý trả lời:* Golden Path nên đáp ứng **80% nhu cầu phổ biến** và luôn có "lối thoát an toàn" (escape hatch) cho 20% đặc thù: cho phép mở rộng Helm values có kiểm soát hoặc đóng góp PR (InnerSource) vào Golden Template/Module nếu nhu cầu đó hữu ích cho nhiều team.
12. **Làm sao tích hợp FinOps (Showback / Chargeback) vào Platform này?**
    * *Ý trả lời:* Cưỡng chế nhãn `owner` và `cost-center` qua Kyverno (cho K8s) và Terraform Validation (cho AWS), sau đó kết nối với **OpenCost / Kubecost** và **AWS Cost Allocation Tags** để báo cáo chính xác mỗi tháng từng team tiêu tốn bao nhiêu tiền Cloud.
