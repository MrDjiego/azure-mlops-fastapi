variable "project_name" {
  description = "Base name for resources"
  type        = string
  default     = "mlops-fastapi"
}

variable "location" {
  description = "Azure region"
  type        = string
  default     = "southcentralus"
}

variable "github_oidc_subject" {
  description = "Exact GitHub OIDC subject claim for main branch"
  type        = string
  default     = "repo:MrDjiego@36087885/azure-mlops-fastapi@1509428119:ref:refs/heads/main"
}
