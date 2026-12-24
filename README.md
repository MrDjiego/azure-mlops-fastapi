# Azure MLOps FastAPI Blueprint (Terraform + Zero-Secrets + OIDC)

Production-ready MLOps inference microservice built with **FastAPI**, containerized as an immutable OCI image, provisioned declaratively with **Terraform (IaC)**, and deployed to **Azure Container Apps** using **Zero-Secrets** security and **OIDC** CI/CD.

## Architecture Highlights
- **Infrastructure as Code (Terraform):** 100% of Azure resources defined in `infra/` for one-command provisioning (`terraform apply`) and $0 teardown (`terraform destroy`).
- **Zero-Secrets Security:** User-Assigned Managed Identities with least-privilege RBAC (`AcrPull`, `Storage Blob Data Reader`, `Key Vault Secrets User`)—no static connection strings or admin keys.
- **Passwordless CI/CD (OIDC):** GitHub Actions authenticates to Azure via Workload Identity Federation (`deploy.yml`) and runs automated Terraform/Python validation on every push (`ci.yml`).
- **Serverless Compute & Observability:** Azure Container Apps (Consumption plan, scale-to-zero) emitting structured JSON telemetry (latency, status, model version) to Log Analytics.

## Repository Structure
```text
.
├── infra/                  # Terraform IaC (ACA, ACR, Storage, Key Vault, RBAC, OIDC)
│   ├── main.tf
│   ├── providers.tf
│   ├── variables.tf
│   └── outputs.tf
├── .github/workflows/
│   ├── ci.yml              # Automated Terraform fmt/validate + Python checks
│   └── deploy.yml          # OIDC build & deploy pipeline to ACR + ACA
├── main.py                 # FastAPI inference service with structured JSON logging
├── Dockerfile              # Minimal production container image
└── requirements.txt
```

## Quick Start (Provision from Scratch)

```bash
git clone [https://github.com/MrDjiego/azure-mlops-fastapi.git](https://github.com/MrDjiego/azure-mlops-fastapi.git)
cd azure-mlops-fastapi/infra

az login
export ARM_SUBSCRIPTION_ID=$(az account show --query id -o tsv)

terraform init
terraform plan
terraform apply
```

### Tear Down ($0 Cost)
```bash
terraform destroy
```

## API Endpoints
- `GET /health` — Service health check.
- `POST /predict` — Protected inference endpoint (requires `X-API-Key` validated against Azure Key Vault).
