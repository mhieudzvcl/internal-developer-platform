# ${{ values.service_name }}

Scaffolded via **DevForge IDP Golden Path (`go-worker`)**.

- **Owner:** `${{ values.owner }}`
- **FinOps Cost Center:** `${{ values.cost_center }}`
- **Probes & Metrics:** `/healthz`, `/readyz`, `/metrics` on port `${{ values.port }}`

## Local Development

```bash
go test -race ./...
go run ./cmd/worker
```
