# ${{ values.service_name }}

Scaffolded via **DevForge IDP Golden Path (`go-rest-api`)**.

- **Owner:** `${{ values.owner }}`
- **FinOps Cost Center:** `${{ values.cost_center }}`
- **Endpoints:** `/healthz`, `/readyz`, `/metrics`, `/api/v1/info`

## Local Development

```bash
go test -race ./...
go run ./cmd/server
```
