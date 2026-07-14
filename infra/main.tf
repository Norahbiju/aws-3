module "serverless_retail" {
  source = "./modules/serverless-retail"

  project_name                = var.project_name
  lambda_zip_path             = var.lambda_zip_path
  github_repository           = var.github_repository
  github_branch               = var.github_branch
  terraform_state_bucket_name = var.terraform_state_bucket_name
  create_github_oidc_provider = var.create_github_oidc_provider
  github_oidc_provider_arn    = var.github_oidc_provider_arn
}

