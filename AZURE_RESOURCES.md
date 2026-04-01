# Azure Resources Reference

This document is the single source of truth for all Azure resources, environment variables, and infrastructure required to run the MVP Summit Feedback application.

---

## Architecture Overview

```
┌─────────────────────────────────────────────────────────┐
│                  Azure Static Web Apps                   │
│                                                         │
│  ┌──────────────┐          ┌──────────────────────────┐ │
│  │   Frontend    │  /api/* │   Azure Functions (Python)│ │
│  │  (HTML/CSS/JS)│ ───────▸│   - /api/topics          │ │
│  │  /frontend    │         │   - /api/feedback         │ │
│  └──────────────┘         │   - /api/speech-token     │ │
│                            │   - /api/mgmt-*           │ │
│                            └─────┬──────────┬──────────┘ │
└──────────────────────────────────┼──────────┼────────────┘
                                   │          │
                          ┌────────▼──┐  ┌────▼───────────┐
                          │ Cosmos DB  │  │ Speech Services│
                          │ (Serverless)│  │  (Token Auth)  │
                          └───────────┘  └────────────────┘
                                   │
                          ┌────────▼──┐
                          │ App Insights│
                          │ + Log Analytics│
                          └───────────┘
```

---

## Azure Resources Inventory

| Resource | Azure Type | SKU / Tier | Purpose |
|----------|-----------|------------|---------|
| **Static Web App** | `Microsoft.Web/staticSites` | Free | Hosts frontend (HTML/CSS/JS) and API (Azure Functions Python 3.11) |
| **Cosmos DB Account** | `Microsoft.DocumentDB/databaseAccounts` | Serverless | NoSQL database for feedback and topic storage |
| **Cosmos DB Database** | — | — | Database: `mvp-summit-feedback` |
| **Cosmos DB Container: `topics`** | — | Partition key: `/category` | Stores product topics for feedback categorization |
| **Cosmos DB Container: `feedback`** | — | Partition key: `/topic_id` | Stores user-submitted feedback entries |
| **Speech Services** | `Microsoft.CognitiveServices/accounts` | S0 (Standard) | Provides speech-to-text tokens for voice capture |
| **Application Insights** | `Microsoft.Insights/components` | — | Monitoring and logging for Azure Functions |
| **Log Analytics Workspace** | `Microsoft.OperationalInsights/workspaces` | PerGB2018 | Backing store for Application Insights |

---

## Environment Variables

### Azure Static Web App — Application Settings (Production)

These must be configured as SWA app settings after deployment:

```bash
az staticwebapp appsettings set --name <app-name> --resource-group <rg> --setting-names \
  COSMOS_ENDPOINT="https://<account>.documents.azure.com:443/" \
  COSMOS_KEY="<primary-key>" \
  COSMOS_DATABASE="mvp-summit-feedback" \
  JWT_SECRET="<random-secret>" \
  ADMIN_USERNAME="admin" \
  ADMIN_PASSWORD="<strong-password>" \
  SPEECH_KEY="<speech-key>" \
  SPEECH_REGION="<region>"
```

| Variable | Required | Default | Used By | Description |
|----------|----------|---------|---------|-------------|
| `COSMOS_ENDPOINT` | **Yes** | — | `api/cosmos.py` | Cosmos DB account endpoint URL |
| `COSMOS_KEY` | **Yes** | — | `api/cosmos.py` | Cosmos DB account primary key |
| `COSMOS_DATABASE` | No | `mvp-summit-feedback` | `api/cosmos.py` | Cosmos DB database name |
| `JWT_SECRET` | **Yes** | — | `api/auth.py` | Secret key for signing/verifying admin JWT tokens |
| `ADMIN_USERNAME` | No | `admin` | `api/auth.py` | Admin dashboard login username |
| `ADMIN_PASSWORD` | No | `change-me` | `api/auth.py` | Admin dashboard login password |
| `SPEECH_KEY` | No* | — | `api/function_app.py` | Azure Speech Services subscription key |
| `SPEECH_REGION` | No* | — | `api/function_app.py` | Azure Speech Services region (e.g., `eastus`) |

> \* `SPEECH_KEY` and `SPEECH_REGION` are required only if voice capture is used. The `/api/speech-token` endpoint returns a 503 if they are not set.

### Local Development — `api/local.settings.json`

Used by `swa start` and Azure Functions Core Tools:

```json
{
  "IsEncrypted": false,
  "Values": {
    "AzureWebJobsStorage": "",
    "FUNCTIONS_WORKER_RUNTIME": "python",
    "COSMOS_ENDPOINT": "https://<account>.documents.azure.com:443/",
    "COSMOS_KEY": "<primary-key>",
    "COSMOS_DATABASE": "mvp-summit-feedback",
    "JWT_SECRET": "local-dev-secret",
    "ADMIN_USERNAME": "admin",
    "ADMIN_PASSWORD": "admin",
    "SPEECH_KEY": "<speech-key>",
    "SPEECH_REGION": "<region>"
  }
}
```

### Local Development — `.env` (FastAPI dev server only)

These variables are used only by the local FastAPI app in `app/`, which is **not** deployed to Azure:

| Variable | Default | Used By | Description |
|----------|---------|---------|-------------|
| `APP_NAME` | — | Unused in code | App metadata (not referenced anywhere) |
| `SECRET_KEY` | `dev-secret-change-me` | `app/main.py` | FastAPI session middleware secret |
| `DATABASE_URL` | `sqlite:///./db/feedback.db` | `app/database.py` | SQLAlchemy connection string |
| `ADMIN_USERNAME` | `admin` | `app/seed.py` | Seeds the local admin user |
| `ADMIN_PASSWORD` | `change-me` | `app/seed.py` | Seeds the local admin password |
| `BASE_URL` | `http://localhost:8000` | `scripts/generate_qr.py` | Base URL for QR code generation |

---

## GitHub Actions Secrets

| Secret | Description |
|--------|-------------|
| `AZURE_STATIC_WEB_APPS_API_TOKEN` | Deployment token for Azure Static Web Apps (generated when linking the repo) |

---

## Cosmos DB Structure

**Database:** `mvp-summit-feedback`

### Container: `topics`

| Field | Type | Description |
|-------|------|-------------|
| `id` | string | Topic slug (e.g., `foundry-agents`) |
| `name` | string | Display name |
| `category` | string | **Partition key** — topic category |
| `description` | string | Topic description |
| `active` | boolean | Whether the topic is available for selection |

### Container: `feedback`

| Field | Type | Description |
|-------|------|-------------|
| `id` | string (UUID) | Auto-generated unique ID |
| `topic_id` | string | **Partition key** — references topic `id` |
| `content` | string | Feedback text (required) |
| `source` | string | Submission channel: `online`, `kiosk`, `voice`, `qr_code` |
| `session_name` | string | Optional booth/session identifier |
| `created_at` | string (ISO 8601) | UTC timestamp |

---

## Deployment

### CI/CD Pipeline

Deployment is automated via GitHub Actions (`.github/workflows/deploy.yml`):
- **Push to `main`** → builds and deploys frontend + API to Azure Static Web Apps
- **Pull request to `main`** → creates a staging preview environment
- **PR closed** → tears down the staging environment

### Recreating Resources from Scratch

1. **Deploy infrastructure** using the Bicep template:
   ```bash
   az group create --name <rg> --location <location>
   az deployment group create --resource-group <rg> --template-file infra/main.bicep --parameters appName=<name>
   ```

2. **Configure app settings** with the outputs from the Bicep deployment:
   ```bash
   az staticwebapp appsettings set --name <app-name> --resource-group <rg> --setting-names \
     COSMOS_ENDPOINT="<output>" \
     COSMOS_KEY="<output>" \
     COSMOS_DATABASE="mvp-summit-feedback" \
     JWT_SECRET="<generate-a-secret>" \
     ADMIN_USERNAME="admin" \
     ADMIN_PASSWORD="<choose-password>" \
     SPEECH_KEY="<output>" \
     SPEECH_REGION="<output>"
   ```

3. **Link the GitHub repo** to the Static Web App and configure the deployment token as a GitHub secret (`AZURE_STATIC_WEB_APPS_API_TOKEN`).

4. **Push to `main`** to trigger the first deployment.

---

## Known Discrepancies

> **README.md vs actual code:** The README references `COSMOS_CONNECTION_STRING` in setup instructions, but the deployed Azure Functions code (`api/cosmos.py`) actually uses `COSMOS_ENDPOINT` + `COSMOS_KEY`. Use the latter — they are what the code expects.

---

## File Reference

| File | Purpose |
|------|---------|
| `frontend/` | Static HTML/CSS/JS served by Azure Static Web Apps |
| `api/function_app.py` | Azure Functions HTTP endpoints (Python v2 model) |
| `api/cosmos.py` | Cosmos DB client, queries, and data operations |
| `api/auth.py` | JWT authentication for admin endpoints |
| `api/host.json` | Azure Functions host configuration (logging, extensions) |
| `api/requirements.txt` | Python dependencies for Azure Functions |
| `staticwebapp.config.json` | SWA routing, headers, security, and API runtime config |
| `.github/workflows/deploy.yml` | CI/CD pipeline for Azure Static Web Apps deployment |
| `infra/main.bicep` | Bicep template to provision all Azure resources |
| `app/` | Local-only FastAPI app (not deployed) — uses SQLite |
| `scripts/dev_server.py` | Minimal local dev server with in-memory storage |
