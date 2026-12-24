# Azure MLOps FastAPI

Production-oriented FastAPI inference service deployed on Azure Container Apps (Consumption plan) with a zero-secrets security model and OIDC-based CI/CD.

## Architecture

- **Compute:** Azure Container Apps (`min-replicas: 0`, `max-replicas: 3`, HTTP concurrency autoscaling).
- **Container Registry:** Azure Container Registry (ACR) using OCI-compliant images built via Docker Buildx, pulled without admin credentials.
- **Storage:** Azure Blob Storage storing model configuration artifacts (`artifacts/model_config.json`), accessed with least-privilege RBAC (`Storage Blob Data Reader`).
- **Secrets Management:** Azure Key Vault with RBAC authorization (`Key Vault Secrets User`), queried at runtime via SDK and cached in memory (`lru_cache`).
- **Identity:** User-Assigned Managed Identity (`id-fastapi-runtime`) for all runtime Azure SDK and ACR operations. Zero static credentials or connection strings.
- **CI/CD:** GitHub Actions authenticating to Azure via Workload Identity Federation (OIDC) scoped to the `main` branch, tagging images by commit SHA.

## API Endpoints

| Method | Endpoint | Auth | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/health` | None | Liveness probe and active environment status. |
| `POST` | `/predict` | `X-API-Key` | Computes inference score using parameters loaded from Blob Storage and validates API key against Key Vault. |

### Example Request

```bash
curl -X POST "https://<app-fqdn>/predict" \
  -H "Content-Type: application/json" \
  -H "X-API-Key: <api-key>" \
  -d '{"features": [10.0, 20.0]}'
```

## Local Development

```bash
pip install -r requirements.txt
uvicorn main:app --reload
```

When `STORAGE_ACCOUNT_URL` and `KEY_VAULT_URL` are unset, the service runs in local fallback mode without requiring Azure connectivity.

## Deployment Flow

1. Push to `main` triggers `.github/workflows/deploy.yml`.
2. GitHub Actions exchanges an OIDC token with Entra ID via `id-github-deploy`.
3. Docker Buildx builds and pushes an OCI image tagged with `${{ github.sha }}` to ACR.
4. Azure Container Apps rolls out a new revision pointing to the immutable image tag.

## Infrastructure as Code (Terraform)

All Azure resources (Resource Group, ACR, Storage Account, Key Vault, User-Assigned Managed Identities, OIDC Federated Credential, Least-Privilege RBAC, Log Analytics, and Container Apps) are declaratively defined in `infra/`.

### Provision from scratch
```bash
cd infra
az login
export ARM_SUBSCRIPTION_ID=$(az account show --query id -o tsv)
terraform init
terraform plan
terraform apply
```

### Tear down ($0 cost)
```bash
terraform destroy
```
