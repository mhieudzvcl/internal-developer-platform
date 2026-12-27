#!/usr/bin/env bash
set -euo pipefail

echo "==> 1. Testing Kyverno Enforce Guardrail (deploying non-compliant root nginx:latest pod)"
if kubectl run bad-nginx --image=nginx:latest -n default --dry-run=server 2>&1; then
  echo "ERROR: Non-compliant pod was unexpectedly allowed!"
  exit 1
else
  echo "PASS: Kyverno admission webhook blocked the non-compliant pod as expected!"
fi

echo "==> 2. Testing Kyverno Auto-Generation for Tenant Namespace"
kubectl apply -f gitops/tenants/team-payments-namespace.yaml
sleep 3
kubectl get resourcequota,limitrange,networkpolicy -n team-payments-prod
