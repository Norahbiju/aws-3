# Serverless Flask retail application

A stateless Python/Flask retail storefront deployed in `ap-south-1` as one AWS Lambda function behind a public API Gateway HTTP API. There is no database, queue, cache, or separate application backend.

```text
Browser / API client
        |
        v
API Gateway HTTP API ($default stage and route)
        |
        v
Lambda: serverless-retail-app
        |
        v
Flask routes, templates, static CSS, in-memory product catalog
```

GitHub Actions deploys the stack with Terraform using short-lived AWS credentials obtained through GitHub OIDC. All application resources are defined in one module under `infra/modules/serverless-retail`, called once by `infra/main.tf`.

## Documentation

- [Application internals](docs/README-APPLICATION.md)
- [AWS and Terraform infrastructure](docs/README-INFRASTRUCTURE.md)
- [IAM permissions and GitHub OIDC](docs/README-IAM-OIDC.md)
- [Deployment runbook and what was provisioned](docs/README-DEPLOYMENT-RUNBOOK.md)
- [AWS Console provisioning walkthrough](docs/README-AWS-CONSOLE.md)

## Current deployment

| Item | Value |
|---|---|
| AWS account | `484632959006` |
| Region | `ap-south-1` |
| Application URL | `https://ntl5m6hlia.execute-api.ap-south-1.amazonaws.com` |
| Lambda | `serverless-retail-app` |
| API Gateway API ID | `ntl5m6hlia` |
| GitHub deployment role | `serverless-retail-github-actions` |
| Terraform state bucket | `484632959006-aws-3-terraform-state` |
| GitHub repository | `Norahbiju/aws-3` |

## Application routes

| Route | Response |
|---|---|
| `/` | Retail storefront HTML |
| `/health` | Service health JSON |
| `/api/products` | Complete in-memory catalog JSON |
| `/api/products/{id}` | One product or HTTP 404 |

Test the live application from PowerShell:

```powershell
$url = "https://ntl5m6hlia.execute-api.ap-south-1.amazonaws.com"
Invoke-RestMethod "$url/health"
Invoke-RestMethod "$url/api/products"
```

## Normal deployment

After the one-time bootstrap, a push to `main` performs build, test, `terraform fmt`, `validate`, `plan`, and `apply` using OIDC. No permanent AWS access keys remain in GitHub.

```powershell
git add .
git commit -m "Describe the change"
git push origin main
```

The supplied Windows provider archive is ignored by Git. It is only an optional local fallback for Zscaler-constrained validation through `scripts/prepare-provider.ps1`; the GitHub-hosted runner downloads the pinned provider during `terraform init`.
