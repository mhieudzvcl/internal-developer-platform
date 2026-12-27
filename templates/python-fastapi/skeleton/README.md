# ${{ values.service_name }}

Scaffolded via **DevForge IDP Golden Path (`python-fastapi`)**.

- **Owner:** `${{ values.owner }}`
- **FinOps Cost Center:** `${{ values.cost_center }}`
- **Endpoints:** `/healthz`, `/readyz`, `/metrics`, `/api/v1/info`

## Local Development

```bash
pip install -r requirements-dev.txt
pytest -v
uvicorn app.main:app --reload --port ${{ values.port }}
```
