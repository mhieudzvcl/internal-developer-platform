param(
    [string]$ClusterName = "devforge"
)

$ErrorActionPreference = "Stop"

Write-Host "==> Creating k3d cluster '$ClusterName'" -ForegroundColor Cyan
$clusters = k3d cluster list --no-headers 2>$null
if (-not ($clusters -match "^$ClusterName\s")) {
    k3d cluster create $ClusterName --agents 2 --port "8080:80@loadbalancer"
} else {
    Write-Host "Cluster '$ClusterName' already exists, reusing."
}

Write-Host "==> Adding Helm repositories" -ForegroundColor Cyan
helm repo add argo https://argoproj.github.io/argo-helm
helm repo add kyverno https://kyverno.github.io/kyverno/
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts
helm repo update

Write-Host "==> Installing ArgoCD" -ForegroundColor Cyan
helm upgrade --install argocd argo/argo-cd `
    --namespace argocd --create-namespace `
    --set "server.extraArgs={--insecure}" `
    --wait

Write-Host "==> Installing Kyverno Policy Engine" -ForegroundColor Cyan
helm upgrade --install kyverno kyverno/kyverno `
    --namespace kyverno --create-namespace `
    --set admissionController.replicas=1 `
    --wait

Write-Host "==> Installing kube-prometheus-stack" -ForegroundColor Cyan
helm upgrade --install kube-prometheus-stack prometheus-community/kube-prometheus-stack `
    --namespace monitoring --create-namespace `
    --set prometheus.prometheusSpec.serviceMonitorSelectorNilUsesHelmValues=false `
    --wait

Write-Host "==> Applying Kyverno Policies, ArgoCD ApplicationSets & Observability" -ForegroundColor Cyan
kubectl apply -f gitops/policies/kyverno-security-guardrails.yaml
kubectl apply -f gitops/policies/kyverno-mutate-platform-defaults.yaml
kubectl apply -f gitops/policies/kyverno-generate-tenant-baseline.yaml
kubectl apply -f gitops/argocd/appproject-devforge.yaml
kubectl apply -f gitops/argocd/applicationset-services.yaml
kubectl apply -f gitops/observability/prometheus-alerts.yaml
kubectl apply -f gitops/observability/loki-logging-config.yaml
kubectl apply -f gitops/tenants/team-payments-namespace.yaml
kubectl apply -f gitops/tenants/team-data-namespace.yaml

Write-Host "==> DevForge IDP local platform is ready!" -ForegroundColor Green
Write-Host "ArgoCD UI:  kubectl port-forward svc/argocd-server -n argocd 8443:80"
Write-Host "Grafana UI: kubectl port-forward svc/kube-prometheus-stack-grafana -n monitoring 3000:80"
