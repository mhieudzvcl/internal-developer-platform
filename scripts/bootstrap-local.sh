#!/usr/bin/env bash
set -euo pipefail

CLUSTER_NAME="${CLUSTER_NAME:-devforge}"

echo "==> Creating k3d cluster '${CLUSTER_NAME}'"
if ! k3d cluster list | grep -q "^${CLUSTER_NAME} "; then
  k3d cluster create "${CLUSTER_NAME}" --agents 2 --port "8080:80@loadbalancer"
else
  echo "Cluster '${CLUSTER_NAME}' already exists, reusing."
fi

echo "==> Adding Helm repositories"
helm repo add argo https://argoproj.github.io/argo-helm
helm repo add kyverno https://kyverno.github.io/kyverno/
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts
helm repo update

echo "==> Installing ArgoCD"
helm upgrade --install argocd argo/argo-cd \
  --namespace argocd --create-namespace \
  --set server.extraArgs="{--insecure}" \
  --wait

echo "==> Installing Kyverno Policy Engine"
helm upgrade --install kyverno kyverno/kyverno \
  --namespace kyverno --create-namespace \
  --set admissionController.replicas=1 \
  --wait

echo "==> Installing kube-prometheus-stack (Prometheus + Grafana)"
helm upgrade --install kube-prometheus-stack prometheus-community/kube-prometheus-stack \
  --namespace monitoring --create-namespace \
  --set prometheus.prometheusSpec.serviceMonitorSelectorNilUsesHelmValues=false \
  --wait

echo "==> Applying Kyverno Security, Mutate & Multi-Tenancy Guardrails"
kubectl apply -f gitops/policies/kyverno-security-guardrails.yaml
kubectl apply -f gitops/policies/kyverno-mutate-platform-defaults.yaml
kubectl apply -f gitops/policies/kyverno-generate-tenant-baseline.yaml

echo "==> Applying ArgoCD Project & ApplicationSets"
kubectl apply -f gitops/argocd/appproject-devforge.yaml
kubectl apply -f gitops/argocd/applicationset-services.yaml

echo "==> Applying Observability Alerts, Loki Logging & Tenant Namespaces"
kubectl apply -f gitops/observability/prometheus-alerts.yaml
kubectl apply -f gitops/observability/loki-logging-config.yaml
kubectl apply -f gitops/tenants/team-payments-namespace.yaml
kubectl apply -f gitops/tenants/team-data-namespace.yaml

echo "==> DevForge IDP local platform is ready!"
echo "ArgoCD UI:  kubectl port-forward svc/argocd-server -n argocd 8443:80"
echo "Grafana UI: kubectl port-forward svc/kube-prometheus-stack-grafana -n monitoring 3000:80"
