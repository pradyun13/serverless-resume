<div align="center">

# ☁️ Serverless Resume Site on AWS

**A production-style, fully serverless resume website with a live visitor counter — provisioned with Terraform and deployed through a keyless GitHub Actions pipeline.**

![AWS](https://img.shields.io/badge/AWS-232F3E?logo=amazonaws&logoColor=white)
![Terraform](https://img.shields.io/badge/Terraform-844FBA?logo=terraform&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![GitHub Actions](https://img.shields.io/badge/CI%2FCD-GitHub%20Actions-2088FF?logo=githubactions&logoColor=white)
![Cost](https://img.shields.io/badge/Cost-%3C%20%241%2Fmo-brightgreen)

[**🌐 Live Demo**](https://YOUR-DOMAIN-OR-CLOUDFRONT-URL) · [Architecture](#-architecture) · [Quick Start](#-quick-start) · [Lessons Learned](#-lessons-learned)

</div>

---

## 📌 Overview

This project hosts a static resume website on AWS with **zero servers to manage**. A small serverless API tracks visitor counts, and every piece of infrastructure is defined as code and deployed automatically on each push to `main`.

**Why I built it:** to demonstrate hands-on skills in cloud architecture, Infrastructure as Code, serverless design, least-privilege security and CI/CD, using patterns found in real production environments.

## ✨ Features

- **Global delivery**: static site served over HTTPS through CloudFront's CDN
- **Private origin**: S3 bucket is fully locked down; only CloudFront can read it (Origin Access Control)
- **Serverless API**: API Gateway → Lambda → DynamoDB visitor counter with atomic updates
- **100% Infrastructure as Code**: every resource defined in Terraform
- **Keyless CI/CD**: GitHub Actions authenticates to AWS via OIDC, with no long-lived access keys
- **Automated testing**: unit tests (pytest + moto) and `terraform validate` gate every deploy
- **Least-privilege IAM**: the Lambda role can perform exactly one action on one table
- **Pay-per-use**: runs for well under $1/month

## 🏗 Architecture

![Architecture](docs/images/architecture.png)

| Layer | Service | Purpose |
|---|---|---|
| DNS | Route 53 | Custom domain routing *(optional)* |
| CDN / TLS | CloudFront + ACM | Global caching, HTTPS, HTTP→HTTPS redirect |
| Storage | S3 (private) | Static assets, accessible only via CloudFront OAC |
| API | API Gateway (HTTP API) | Public `GET /count` endpoint with CORS |
| Compute | Lambda (Python 3.12) | Increments and returns the visitor count |
| Database | DynamoDB (on-demand) | Stores the counter, no capacity planning |
| IaC | Terraform | Reproducible infrastructure |
| CI/CD | GitHub Actions | Test → plan → apply → publish → invalidate |

## 🔄 CI/CD Pipeline

![Pipeline](docs/images/cicd-pipeline.png)

Pull requests run tests and validation. Merges to `main` deploy everything end to end, including a CloudFront cache invalidation so changes appear immediately.

## 📁 Project Structure

```
.
├── .github/workflows/deploy.yml   # CI/CD pipeline
├── api/counter.py                 # Lambda function
├── infra/main.tf                  # All AWS infrastructure
├── site/                          # Static website (HTML/CSS/JS)
├── tests/test_counter.py          # Unit tests (moto-mocked DynamoDB)
└── docs/images/                   # Diagrams and screenshots
```

## 🔍 Key Implementation Details

### 1. Secure S3 origin (no public bucket)
The bucket blocks all public access. A bucket policy allows reads **only** from this specific CloudFront distribution:

```hcl
data "aws_iam_policy_document" "site" {
  statement {
    actions   = ["s3:GetObject"]
    resources = ["${aws_s3_bucket.site.arn}/*"]
    principals {
      type        = "Service"
      identifiers = ["cloudfront.amazonaws.com"]
    }
    condition {
      test     = "StringEquals"
      variable = "AWS:SourceArn"
      values   = [aws_cloudfront_distribution.cdn.arn]
    }
  }
}
```

### 2. Atomic visitor counter
`ADD` is a single atomic DynamoDB operation, so concurrent visitors never cause lost updates:

```python
resp = TABLE.update_item(
    Key={"id": "views"},
    UpdateExpression="ADD #c :one",
    ExpressionAttributeNames={"#c": "count"},
    ExpressionAttributeValues={":one": 1},
    ReturnValues="UPDATED_NEW",
)
```

### 3. Least-privilege IAM
The Lambda role is scoped to a single action on a single table, not `dynamodb:*` on `*`:

```hcl
Statement = [{
  Effect   = "Allow"
  Action   = ["dynamodb:UpdateItem"]
  Resource = aws_dynamodb_table.counter.arn
}]
```

### 4. Keyless deployments with OIDC
No `AWS_ACCESS_KEY_ID` is stored in GitHub. The workflow exchanges a short-lived OIDC token for temporary credentials:

```yaml
permissions:
  id-token: write
  contents: read
steps:
  - uses: aws-actions/configure-aws-credentials@v4
    with:
      role-to-assume: ${{ secrets.AWS_ROLE_ARN }}
      aws-region: ap-south-1
```

## 🚀 Quick Start

**Prerequisites:** AWS account, [AWS CLI](https://aws.amazon.com/cli/), [Terraform ≥ 1.6](https://developer.hashicorp.com/terraform/install), Python 3.12.

```bash
# 1. Clone
git clone https://github.com/<your-username>/serverless-resume.git
cd serverless-resume

# 2. Run tests locally
pip install boto3 moto pytest && pytest -q

# 3. Deploy infrastructure
cd infra
terraform init
terraform apply -var="bucket_name=<globally-unique-name>"

# 4. Put the API URL (from `terraform output api_url`) into site/index.html, then publish
cd ..
aws s3 sync site/ s3://$(terraform -chdir=infra output -raw bucket) --delete
```

Open the `site_url` output in your browser.

**For CI/CD:** create an IAM role trusting GitHub's OIDC provider, then add the repo secret `AWS_ROLE_ARN` and the repo variable `BUCKET_NAME`.

**Tear down:** `terraform -chdir=infra destroy`

## 📸 Screenshots

| Live site | Pipeline run |
|---|---|
| ![Site](docs/images/screenshot-site.png) | ![Actions](docs/images/screenshot-actions.png) |

| Terraform apply | AWS resources |
|---|---|
| ![Terraform](docs/images/screenshot-terraform.png) | ![Console](docs/images/screenshot-console.png) |

## 💰 Cost

| Service | Typical monthly cost |
|---|---|
| S3 + CloudFront | Pennies (free tier covers most personal traffic) |
| Lambda + API Gateway | Free tier covers ~1M requests |
| DynamoDB (on-demand) | Pennies |
| Route 53 *(optional)* | ~$0.50 per hosted zone |
| **Total** | **< $1** |

## 🧠 Lessons Learned

- **OAC vs. OAI**: Origin Access Control is the current approach and supports SigV4 and SSE-KMS.
- **CORS must be configured in two places**: the API and the browser fetch must agree on the allowed origin.
- **CloudFront caching hides deploys**: forgetting to invalidate makes it look like the deploy failed.
- **OIDC removes a whole class of risk**: no leaked keys, short-lived credentials, auditable role sessions.

## 🔮 Future Improvements

- [ ] Custom domain with ACM certificate and Route 53
- [ ] Remote Terraform state (S3 + DynamoDB locking)
- [ ] CloudWatch alarms and dashboard for Lambda errors and latency
- [ ] AWS WAF rate limiting on the API
- [ ] Multi-environment setup (dev / prod) with Terraform workspaces

## 👤 Author

**Your Name** · [LinkedIn](https://linkedin.com/in/your-profile) · [GitHub](https://github.com/your-username)

---
<sub>If you found this useful, a ⭐ on the repo is appreciated.</sub>
