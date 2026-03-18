# MVP Summit Feedback

A web app for collecting real-time session feedback at the MVP Summit. Supports in-person kiosks with QR codes, online submission, voice capture, and an admin dashboard for reviewing and exporting responses.

Built on **Azure Static Web Apps** + **Azure Functions** (Python) + **Azure Cosmos DB**.

## Features

- **QR Code Check-in** — Generate per-topic QR codes that link attendees directly to the feedback form
- **Kiosk Mode** — Simplified tablet interface for in-person feedback stations
- **Voice Capture** — Browser-based speech-to-text feedback submission
- **Online Form** — Topic picker landing page for remote attendees
- **Admin Dashboard** — Filter, review, and export feedback with login protection

## Architecture

```
frontend/            # Static HTML/CSS/JS (served by Azure SWA)
├── index.html
├── submit.html
├── thank-you.html
├── kiosk.html
├── voice.html
├── admin/
│   ├── login.html
│   └── dashboard.html
├── css/
├── js/
└── qr/              # Generated QR code images
api/                 # Azure Functions (Python v2)
scripts/             # Utilities (QR generator, etc.)
```

## Prerequisites

- **Azure subscription**
- **Azure CLI** (`az`) — [Install](https://learn.microsoft.com/cli/azure/install-azure-cli)
- **SWA CLI** — `npm install -g @azure/static-web-apps-cli`
- **Python 3.11+**

## Azure Setup

### 1. Create Cosmos DB

```bash
az cosmosdb create --name <account-name> --resource-group <rg> --capabilities EnableServerless
az cosmosdb sql database create --account-name <account-name> --resource-group <rg> --name feedback-db
az cosmosdb sql container create --account-name <account-name> --resource-group <rg> \
  --database-name feedback-db --name feedback --partition-key-path /topic_id
az cosmosdb sql container create --account-name <account-name> --resource-group <rg> \
  --database-name feedback-db --name topics --partition-key-path /id
```

### 2. Create Azure Static Web App

Link your GitHub repository when creating the resource in the Azure Portal, or use the CLI:

```bash
az staticwebapp create --name <app-name> --resource-group <rg> \
  --source https://github.com/<owner>/<repo> --branch main \
  --app-location "/frontend" --api-location "/api" --output-location ""
```

### 3. Configure App Settings

```bash
az staticwebapp appsettings set --name <app-name> --resource-group <rg> --setting-names \
  COSMOS_CONNECTION_STRING="<connection-string>" \
  COSMOS_DATABASE="feedback-db" \
  JWT_SECRET="<your-secret>" \
  ADMIN_USERNAME="admin" \
  ADMIN_PASSWORD="<your-password>"
```

## Local Development

```bash
# 1. Install the SWA CLI
npm install -g @azure/static-web-apps-cli

# 2. Create api/local.settings.json
cat > api/local.settings.json <<'EOF'
{
  "IsEncrypted": false,
  "Values": {
    "AzureWebJobsStorage": "",
    "FUNCTIONS_WORKER_RUNTIME": "python",
    "COSMOS_CONNECTION_STRING": "<your-connection-string>",
    "COSMOS_DATABASE": "feedback-db",
    "JWT_SECRET": "local-dev-secret",
    "ADMIN_USERNAME": "admin",
    "ADMIN_PASSWORD": "admin"
  }
}
EOF

# 3. Start the local dev server
swa start frontend --api-location api
# Open http://localhost:4280
```

## Generating QR Codes

```bash
python scripts/generate_qr.py --base-url https://your-app.azurestaticapps.net
```

QR code images are saved to `frontend/qr/` by default. Use `--output-dir` to change the destination.

## URL Reference

| URL | Purpose |
|-----|---------|
| `/` | Landing page — topic picker for online attendees |
| `/submit.html?topic=X` | Feedback form with topic pre-selected |
| `/kiosk.html?topic=X` | Kiosk mode — simplified tablet interface |
| `/voice.html` | Voice capture — browser speech-to-text |
| `/admin/login.html` | Admin login |
| `/admin/dashboard.html` | Admin dashboard — filter, review, export |

## Topic Slugs

Use these slugs as the `?topic=` parameter for submit and kiosk URLs.

| Topic | Slug | Example Kiosk URL |
|-------|------|-------------------|
| Foundry Agents | `foundry-agents` | `/kiosk.html?topic=foundry-agents` |
| Observability | `observability` | `/kiosk.html?topic=observability` |
| Foundry Models | `foundry-models` | `/kiosk.html?topic=foundry-models` |
| Foundry Control Plane | `foundry-control-plane` | `/kiosk.html?topic=foundry-control-plane` |
| Foundry Local | `foundry-local` | `/kiosk.html?topic=foundry-local` |
| Foundry IQ | `foundry-iq` | `/kiosk.html?topic=foundry-iq` |
| Agent Framework | `agent-framework` | `/kiosk.html?topic=agent-framework` |
| Foundry SDK/API | `foundry-sdk-api` | `/kiosk.html?topic=foundry-sdk-api` |
| Speech Services | `speech-services` | `/kiosk.html?topic=speech-services` |
| Other / Not Listed | `other` | `/kiosk.html?topic=other` |

> **Tip:** Replace `/kiosk.html` with `/submit.html` for the standard feedback form. These same slugs are used for QR code generation.

## Environment Variables

Configure these as Azure Static Web App **application settings** (or in `api/local.settings.json` for local dev):

| Variable | Description | Default |
|----------|-------------|---------|
| `COSMOS_CONNECTION_STRING` | Cosmos DB connection string | *(required)* |
| `COSMOS_DATABASE` | Cosmos DB database name | `feedback-db` |
| `JWT_SECRET` | Secret key for JWT token signing | *(required)* |
| `ADMIN_USERNAME` | Admin login username | `admin` |
| `ADMIN_PASSWORD` | Admin login password | *(required)* |

## Deployment

Deployment is automatic via **GitHub Actions**. Pushing to `main` triggers the workflow in `.github/workflows/deploy.yml`, which builds and deploys the static frontend and API functions to Azure Static Web Apps.

Pull requests get automatic staging environments for preview.
