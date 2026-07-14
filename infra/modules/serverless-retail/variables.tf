variable "project_name" {
  type = string
}

variable "lambda_zip_path" {
  type = string
}

variable "github_repository" {
  type = string
}

variable "github_branch" {
  type = string
}

variable "terraform_state_bucket_name" {
  type = string
}

variable "create_github_oidc_provider" {
  type = bool
}

variable "github_oidc_provider_arn" {
  type = string
}

