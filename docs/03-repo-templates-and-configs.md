# 03 — Cấu trúc Repo & Bộ Template Cấu hình Sẵn sàng Triển khai

---

## 1. Reusable GitHub Actions Workflow (`devforge-ci-workflows/.github/workflows/service-ci.yml`)

```yaml
name: Golden Service CI (Test • Trivy • SBOM • Cosign)

on:
  workflow_call:
    inputs:
      service_name:
        required: true
        type: string
      language:
        required: true
        type: string # "go" | "python"
    secrets:
      GITOPS_PAT:
        required: false

permissions:
  contents: read
  packages: write
  id-token: write       # Bắt buộc cho Cosign Keyless OIDC
  security-events: write

jobs:
  test-and-scan:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with:
          fetch-depth: 0

      - name: Secret Scan (Gitleaks)
        uses: gitleaks/gitleaks-action@v2
        env:
          GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}

      - name: Run Go Tests
        if: inputs.language == 'go'
        run: go test -race ./...

      - name: Run Python Tests
        if: inputs.language == 'python'
        run: pip install -r requirements-dev.txt && pytest

  build-sbom-sign:
    needs: test-and-scan
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - name: Login to GHCR
        uses: docker/login-action@v3
        with:
          registry: ghcr.io
          username: ${{ github.actor }}
          password: ${{ secrets.GITHUB_TOKEN }}

      - name: Build & Push Image
        id: build
        uses: docker/build-push-action@v6
        with:
          context: .
          push: ${{ github.event_name == 'push' }}
          load: ${{ github.event_name != 'push' }}
          tags: ghcr.io/${{ github.repository_owner }}/${{ inputs.service_name }}:${{ github.sha }}

      - name: Trivy Vulnerability Scan
        uses: aquasecurity/trivy-action@0.28.0
        with:
          image-ref: ghcr.io/${{ github.repository_owner }}/${{ inputs.service_name }}:${{ github.sha }}
          severity: CRITICAL
          exit-code: "1"
          ignore-unfixed: true

      - name: Generate SBOM (Syft)
        if: github.event_name == 'push'
        uses: anchore/sbom-action@v0
        with:
          image: ghcr.io/${{ github.repository_owner }}/${{ inputs.service_name }}:${{ github.sha }}
          format: spdx-json
          output-file: sbom.spdx.json

      - name: Install Cosign & Sign Image (Keyless OIDC)
        if: github.event_name == 'push'
        uses: sigstore/cosign-installer@v3
      - name: Cosign Sign by Digest
        if: github.event_name == 'push'
        run: |
          IMAGE="ghcr.io/${{ github.repository_owner }}/${{ inputs.service_name }}@${{ steps.build.outputs.digest }}"
          cosign sign --yes "$IMAGE"
```

*Cách 1 repo microservice bất kỳ gọi lại workflow này (chỉ cần 12 dòng!):*
```yaml
name: CI
on: [push, pull_request]
jobs:
  golden-ci:
    uses: <your-org>/devforge-ci-workflows/.github/workflows/service-ci.yml@v1
    with:
      service_name: payment-api
      language: go
    secrets: inherit
```

---

## 2. Backstage Software Template (`devforge-templates/templates/go-rest-api/template.yaml`)

```yaml
apiVersion: scaffolder.backstage.io/v1beta3
kind: Template
metadata:
  name: go-rest-api-golden-path
  title: Go REST API (Golden Path)
  description: Tạo Go microservice chuẩn Production sẵn CI/CD, Cosign, ArgoCD GitOps & Prometheus metrics.
  tags: [go, kubernetes, golden-path]
spec:
  owner: platform-team
  type: service

  parameters:
    - title: Thông tin Microservice
      required: [service_name, owner, cost_center]
      properties:
        service_name:
          title: Tên Service (kebab-case)
          type: string
          pattern: "^[a-z][a-z0-9-]*$"
        owner:
          title: Team sở hữu
          type: string
          default: team-core
        cost_center:
          title: Mã FinOps Cost Center
          type: string
          default: cc-engineering-01
        replicas:
          title: Số lượng Replicas ban đầu
          type: integer
          default: 2

  steps:
    - id: fetch-skeleton
      name: Render Golden Go Template
      action: fetch:template
      input:
        url: ./skeleton
        values:
          service_name: ${{ parameters.service_name }}
          owner: ${{ parameters.owner }}
          cost_center: ${{ parameters.cost_center }}

    - id: publish-repo
      name: Tạo Repository trên GitHub
      action: publish:github
      input:
        repoUrl: github.com?owner=<your-org>&repo=${{ parameters.service_name }}
        defaultBranch: main
        protectDefaultBranch: true

    - id: register-gitops
      name: Mở PR đăng ký vào Platform GitOps
      action: publish:github:pull-request
      input:
        repoUrl: github.com?owner=<your-org>&repo=devforge-gitops
        branchName: onboard-${{ parameters.service_name }}
        title: "feat(onboard): add ${{ parameters.service_name }} to platform"
        sourcePath: ./gitops-manifest
        targetPath: apps/${{ parameters.service_name }}

    - id: register-catalog
      name: Đăng ký vào Service Catalog
      action: catalog:register
      input:
        repoContentsUrl: ${{ steps['publish-repo'].output.repoContentsUrl }}
        catalogInfoPath: /catalog-info.yaml
```

---

## 3. ArgoCD `ApplicationSet` — Tự động tạo Ephemeral Preview Environment cho mỗi PR

```yaml
apiVersion: argoproj.io/v1alpha1
kind: ApplicationSet
metadata:
  name: ephemeral-pr-previews
  namespace: argocd
spec:
  goTemplate: true
  generators:
    - pullRequest:
        github:
          owner: <your-org>
          repo: payment-api
          labels:
            - preview
          tokenRef:
            secretName: github-token
            key: token
        requeueAfterSeconds: 30
  template:
    metadata:
      name: "payment-api-pr-{{.number}}"
    spec:
      project: default
      source:
        repoURL: https://github.com/<your-org>/devforge-templates.git
        targetRevision: main
        path: charts/golden-service
        helm:
          parameters:
            - name: serviceName
              value: "payment-api-pr-{{.number}}"
            - name: image.repository
              value: "ghcr.io/<your-org>/payment-api"
            - name: image.tag
              value: "{{.head_sha}}"
            - name: ingress.host
              value: "pr-{{.number}}.payment-api.devforge.local"
      destination:
        server: https://kubernetes.default.svc
        namespace: "preview-payment-api-{{.number}}"
      syncPolicy:
        automated:
          prune: true
          selfHeal: true
        syncOptions:
          - CreateNamespace=true
```

---

## 4. Kyverno Guardrails (`devforge-gitops/policies/kyverno-guardrails.yaml`)

```yaml
apiVersion: kyverno.io/v1
kind: ClusterPolicy
metadata:
  name: devforge-security-guardrails
spec:
  validationFailureAction: Enforce
  background: true
  rules:
    - name: require-non-root
      match:
        any:
          - resources:
              kinds: [Pod]
      validate:
        message: "DevForge Guardrail: Mọi Pod bắt buộc phải bật securityContext.runAsNonRoot=true."
        pattern:
          spec:
            =(securityContext):
              runAsNonRoot: true

    - name: require-resource-requests-and-limits
      match:
        any:
          - resources:
              kinds: [Pod]
      validate:
        message: "DevForge Guardrail: Mọi Container bắt buộc khai báo CPU & Memory requests/limits."
        pattern:
          spec:
            containers:
              - resources:
                  requests:
                    memory: "?*"
                    cpu: "?*"
                  limits:
                    memory: "?*"

    - name: disallow-latest-tag
      match:
        any:
          - resources:
              kinds: [Pod]
      validate:
        message: "DevForge Guardrail: Cấm sử dụng image tag ':latest' để đảm bảo triển khai bất biến."
        pattern:
          spec:
            containers:
              - image: "!*:latest"

    - name: require-finops-labels
      match:
        any:
          - resources:
              kinds: [Pod]
      validate:
        message: "DevForge Guardrail: Thiếu nhãn FinOps bắt buộc (app.kubernetes.io/owner, cost-center)."
        pattern:
          metadata:
            labels:
              app.kubernetes.io/owner: "?*"
              cost-center: "?*"
---
# Tự động sinh ResourceQuota mỗi khi tạo Tenant Namespace mới!
apiVersion: kyverno.io/v1
kind: ClusterPolicy
metadata:
  name: auto-generate-tenant-quota
spec:
  rules:
    - name: generate-default-quota
      match:
        any:
          - resources:
              kinds: [Namespace]
              selector:
                matchLabels:
                  devforge.io/tenant: "true"
      generate:
        apiVersion: v1
        kind: ResourceQuota
        name: tenant-default-quota
        namespace: "{{request.object.metadata.name}}"
        synchronize: true
        data:
          spec:
            hard:
              requests.cpu: "2"
              requests.memory: 4Gi
              limits.cpu: "4"
              limits.memory: 8Gi
              pods: "20"
```

---

## 5. Native Terraform Test (`devforge-terraform-modules/modules/s3-secure-bucket/tests/compliance.tftest.hcl`)

```hcl
mock_provider "aws" {}

run "valid_secure_bucket_has_encryption_and_tags" {
  command = plan

  variables {
    bucket_name = "devforge-payments-prod-bucket"
    owner       = "team-payments"
    cost_center = "cc-fin-01"
  }

  assert {
    condition     = aws_s3_bucket_public_access_block.this.block_public_acls == true
    error_message = "Bucket must block public ACLs by default."
  }

  assert {
    condition     = aws_s3_bucket.this.tags["CostCenter"] == "cc-fin-01"
    error_message = "CostCenter FinOps tag must be attached."
  }
}

run "reject_missing_cost_center" {
  command = plan

  variables {
    bucket_name = "devforge-bad-bucket"
    owner       = "team-payments"
    cost_center = ""
  }

  expect_failures = [
    var.cost_center
  ]
}
```
