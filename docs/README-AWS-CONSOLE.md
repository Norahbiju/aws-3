# AWS Console provisioning walkthrough

This is the console equivalent of the Terraform stack. It is intended for learning or reproducing the design in a different clean account.

> Do not create these same resources again in account `484632959006`. They already exist and are owned by Terraform state. Manual duplicates or replacements will cause drift or `AlreadyExists` failures. If you manually create resources that Terraform must later own, import every resource into the correct module address before applying.

## 1. Select the region

Sign in to AWS Console and select **Asia Pacific (Mumbai) — `ap-south-1`**. IAM is global, but Lambda, API Gateway and CloudWatch Logs are regional.

## 2. Build the Lambda ZIP locally

From the repository root on Windows:

```powershell
Remove-Item -Recurse -Force .lambda-package, build -ErrorAction SilentlyContinue
New-Item -ItemType Directory -Path .lambda-package, build | Out-Null

python -m pip install `
  --requirement app/requirements.txt `
  --target .lambda-package `
  --platform manylinux2014_x86_64 `
  --implementation cp `
  --python-version 3.12 `
  --only-binary=:all:

Copy-Item app/app.py .lambda-package/app.py
Copy-Item app/templates .lambda-package/templates -Recurse
Copy-Item app/static .lambda-package/static -Recurse
Compress-Archive -Path .lambda-package/* -DestinationPath build/lambda.zip
```

## 3. Create the Lambda execution role

1. Open **IAM -> Roles -> Create role**.
2. Select **AWS service** and **Lambda**.
3. Attach `AWSLambdaBasicExecutionRole`.
4. Name the role `serverless-retail-lambda-execution`.
5. Create the role.
6. Open its **Trust relationships** tab and confirm the trusted service is `lambda.amazonaws.com`.

Do not attach AdministratorAccess. The application only needs logging.

## 4. Create CloudWatch log groups

Open **CloudWatch -> Logs -> Log groups** and create:

```text
/aws/lambda/serverless-retail-app
/aws/apigateway/serverless-retail
```

For each group, set retention to 14 days. Pre-creating the Lambda group ensures the desired retention is present before the first invocation.

## 5. Create the Lambda function

1. Open **Lambda -> Functions -> Create function**.
2. Select **Author from scratch**.
3. Function name: `serverless-retail-app`.
4. Runtime: Python 3.12.
5. Architecture: x86_64.
6. Under permissions, choose **Use an existing role**.
7. Select `serverless-retail-lambda-execution`.
8. Create the function.
9. Open **Code -> Upload from -> .zip file** and upload `build/lambda.zip`.
10. Open **Runtime settings -> Edit** and set handler to `app.lambda_handler`.
11. Open **Configuration -> General configuration -> Edit**:
    - Memory: 256 MB
    - Timeout: 15 seconds
12. Open **Configuration -> Environment variables** and add `FLASK_ENV=production`.

You can test with an API Gateway HTTP API v2 event, but the public integration is created next.

## 6. Create the HTTP API

1. Open **API Gateway -> Create API**.
2. Under **HTTP API**, choose **Build**.
3. API name: `serverless-retail-http-api`.
4. Add a Lambda integration in `ap-south-1` and select `serverless-retail-app`.
5. Configure a `$default` route pointing to that integration. In console versions that request method/path instead, create an `ANY /{proxy+}` route plus `ANY /`; `$default` is the closest match to Terraform.
6. Create a `$default` stage and enable automatic deployment.
7. Finish creating the API.

The console normally adds Lambda invocation permission when the integration is created. Verify it under **Lambda -> serverless-retail-app -> Configuration -> Permissions -> Resource-based policy**. It must allow:

```text
Principal: apigateway.amazonaws.com
Action: lambda:InvokeFunction
Source: this API's execute-api ARN
```

Without this resource-based permission, API Gateway receives an integration authorization error even if the Lambda execution role is correct.

## 7. Configure API access logging

1. Open the API's `$default` stage.
2. Edit logging/access-log settings.
3. Set the destination to the ARN of `/aws/apigateway/serverless-retail`.
4. Use a JSON format containing request ID, request time, HTTP method, route key, status, response length and integration error.
5. Save and confirm auto-deploy completes.

Open the stage's invoke URL and test `/health` and `/api/products`.

## 8. Create or reuse the GitHub OIDC provider

The provider already exists in the current account. In a clean account:

1. Open **IAM -> Identity providers -> Add provider**.
2. Provider type: **OpenID Connect**.
3. Provider URL: `https://token.actions.githubusercontent.com`.
4. Audience: `sts.amazonaws.com`.
5. Add the provider. The console retrieves the certificate information.

Only one provider with this URL is needed per AWS account.

## 9. Create the GitHub deployment role

1. Open **IAM -> Roles -> Create role**.
2. Choose **Web identity**.
3. Select `token.actions.githubusercontent.com`.
4. Audience: `sts.amazonaws.com`.
5. If prompted for GitHub organization/repository/branch, enter:
   - Organization: `Norahbiju`
   - Repository: `aws-3`
   - Branch: `main`
6. Name the role `serverless-retail-github-actions`.
7. Create it and edit the trust policy to match the exact policy in [README-IAM-OIDC.md](README-IAM-OIDC.md).

Add an inline policy named `serverless-retail-terraform-deploy`. To reproduce the least-privilege policy accurately, use the statements in `infra/modules/serverless-retail/main.tf` under `data "aws_iam_policy_document" "github_deploy"`. The policy must cover only:

- the two application IAM roles and restricted `iam:PassRole`
- the GitHub OIDC provider
- `serverless-retail-app`
- API Gateway APIs in `ap-south-1`
- the two CloudWatch log groups, including both base and `:*` ARNs
- the Terraform state bucket and its objects

Do not attach AdministratorAccess to the steady-state GitHub role.

## 10. Create the Terraform state bucket

This is required for Terraform/GitHub automation, not for a purely manual application.

1. Open **S3 -> Create bucket**.
2. Name it `484632959006-aws-3-terraform-state` or use an account-unique equivalent.
3. Region: `ap-south-1`.
4. Keep all public-access blocks enabled.
5. Enable bucket versioning.
6. Enable server-side encryption with SSE-S3/AES-256.
7. Create the bucket.

The deployment role needs bucket list/configuration reads and object get/put/delete for Terraform state and lock files.

## 11. Configure GitHub

In **GitHub repository -> Settings -> Secrets and variables -> Actions -> Variables**, add:

```text
AWS_ROLE_ARN=arn:aws:iam::484632959006:role/serverless-retail-github-actions
AWS_REGION=ap-south-1
TF_STATE_BUCKET=484632959006-aws-3-terraform-state
```

The workflow already has `id-token: write`, so it can exchange its GitHub token for an AWS STS role session.

## 12. Manual-console and Terraform ownership warning

If you completed all console steps with the same names, do not immediately run the existing Terraform state against them. Choose one of these approaches:

1. Delete the manual resources and let Terraform recreate them.
2. Use different names for the manual learning stack.
3. Import every manual resource into its exact `module.serverless_retail...` address, review the entire plan, and only then apply.

The deployed environment uses option zero: Terraform created and owns the application resources; the console walkthrough is documentation, not a second provisioning action.
