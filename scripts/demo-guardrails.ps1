$ErrorActionPreference = "Continue"

Write-Host "==> 1. Testing Kyverno Enforce Guardrail (non-compliant root nginx:latest pod)" -ForegroundColor Cyan
kubectl run bad-nginx --image=nginx:latest -n default --dry-run=server
if ($LASTEXITCODE -eq 0) {
    Write-Host "ERROR: Non-compliant pod was unexpectedly allowed!" -ForegroundColor Red
    exit 1
} else {
    Write-Host "PASS: Kyverno admission webhook blocked the non-compliant pod as expected!" -ForegroundColor Green
}

Write-Host "==> 2. Verifying Kyverno Auto-Generated Multi-Tenant Controls" -ForegroundColor Cyan
kubectl apply -f gitops/tenants/team-payments-namespace.yaml
Start-Sleep -Seconds 3
kubectl get resourcequota,limitrange,networkpolicy -n team-payments-prod
