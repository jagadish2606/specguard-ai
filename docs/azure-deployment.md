# Deploying SpecGuard AI to Azure

This guide deploys SpecGuard AI as two containerized **Azure App Service** Web Apps
(Linux containers) backed by **Azure Database for PostgreSQL — Flexible Server**, with
the AI layer powered by a **Microsoft Foundry** resource (Azure OpenAI + Foundry IQ).

All commands use the [Azure CLI](https://learn.microsoft.com/cli/azure/). Replace
placeholder values (`<...>`) with your own names — they must be globally unique where
noted.

---

## 1. Resource group & shared variables

```bash
az login

RESOURCE_GROUP="specguard-ai-rg"
LOCATION="eastus"
APP_PLAN="specguard-plan"
ACR_NAME="specguardacr<unique>"          # Azure Container Registry — globally unique
DB_SERVER_NAME="specguard-db-<unique>"   # globally unique
DB_ADMIN_USER="specguardadmin"
DB_ADMIN_PASSWORD="<choose-a-strong-password>"
FOUNDRY_RESOURCE_NAME="specguard-foundry-<unique>"
BACKEND_APP_NAME="specguard-api-<unique>"
FRONTEND_APP_NAME="specguard-app-<unique>"

az group create --name $RESOURCE_GROUP --location $LOCATION
```

---

## 2. PostgreSQL (Azure Database for PostgreSQL — Flexible Server)

```bash
az postgres flexible-server create \
  --resource-group $RESOURCE_GROUP \
  --name $DB_SERVER_NAME \
  --location $LOCATION \
  --admin-user $DB_ADMIN_USER \
  --admin-password $DB_ADMIN_PASSWORD \
  --sku-name Standard_B1ms \
  --tier Burstable \
  --storage-size 32 \
  --version 16 \
  --public-access 0.0.0.0-255.255.255.255   # tighten to App Service outbound IPs in production

az postgres flexible-server db create \
  --resource-group $RESOURCE_GROUP \
  --server-name $DB_SERVER_NAME \
  --database-name specguard
```

Your `DATABASE_URL` will be:

```
postgresql+psycopg2://<DB_ADMIN_USER>:<DB_ADMIN_PASSWORD>@<DB_SERVER_NAME>.postgres.database.azure.com:5432/specguard?sslmode=require
```

---

## 3. Microsoft Foundry (Azure OpenAI + Foundry IQ)

1. In the [Azure AI Foundry portal](https://ai.azure.com), create a new **Foundry
   resource** (or Azure OpenAI resource) named `$FOUNDRY_RESOURCE_NAME` in your
   resource group and region.
2. **Deploy a chat-completion model** (e.g. `gpt-4o`) — note the *deployment name*;
   this becomes `AZURE_OPENAI_DEPLOYMENT_NAME`.
3. From the resource's **Keys and Endpoint** page, note:
   - `AZURE_OPENAI_ENDPOINT` (e.g. `https://<resource>.openai.azure.com`)
   - `AZURE_OPENAI_API_KEY`
4. **Set up Foundry IQ** knowledge retrieval:
   - Create a knowledge index (e.g. `specguard-knowledge`) and ingest the four
     curated knowledge sources referenced by SpecGuard's agents:
     - OWASP Top 10
     - Software Architecture Patterns
     - Scalability Best Practices
     - Security Design Principles
   - Note the Foundry IQ retrieval endpoint and API key — these become
     `FOUNDRY_IQ_ENDPOINT` / `FOUNDRY_IQ_API_KEY`, and the index name becomes
     `FOUNDRY_IQ_INDEX_NAME`.

> SpecGuard degrades gracefully without these — see "Offline/demo mode" in the main
> README — so you can deploy and demo the full pipeline first, then wire in live
> Foundry credentials.

---

## 4. Container registry & image build/push

```bash
az acr create --resource-group $RESOURCE_GROUP --name $ACR_NAME --sku Basic
az acr login --name $ACR_NAME

# Backend
az acr build --registry $ACR_NAME --image specguard-backend:latest ./backend

# Frontend (bake the deployed backend's public URL in at build time)
az acr build --registry $ACR_NAME --image specguard-frontend:latest \
  --build-arg VITE_API_BASE_URL="https://${BACKEND_APP_NAME}.azurewebsites.net" \
  ./frontend
```

---

## 5. App Service plan & Web Apps for Containers

```bash
az appservice plan create \
  --resource-group $RESOURCE_GROUP \
  --name $APP_PLAN \
  --is-linux \
  --sku B1

# --- Backend Web App ---
az webapp create \
  --resource-group $RESOURCE_GROUP \
  --plan $APP_PLAN \
  --name $BACKEND_APP_NAME \
  --deployment-container-image-name "${ACR_NAME}.azurecr.io/specguard-backend:latest"

az webapp config appsettings set \
  --resource-group $RESOURCE_GROUP \
  --name $BACKEND_APP_NAME \
  --settings \
    APP_ENV=production \
    APP_DEBUG=false \
    SECRET_KEY="<generate-a-random-secret>" \
    CORS_ORIGINS="https://${FRONTEND_APP_NAME}.azurewebsites.net" \
    DATABASE_URL="postgresql+psycopg2://${DB_ADMIN_USER}:${DB_ADMIN_PASSWORD}@${DB_SERVER_NAME}.postgres.database.azure.com:5432/specguard?sslmode=require" \
    AZURE_OPENAI_ENDPOINT="https://${FOUNDRY_RESOURCE_NAME}.openai.azure.com" \
    AZURE_OPENAI_API_KEY="<your-key>" \
    AZURE_OPENAI_API_VERSION="2024-10-21" \
    AZURE_OPENAI_DEPLOYMENT_NAME="gpt-4o" \
    FOUNDRY_IQ_ENDPOINT="https://${FOUNDRY_RESOURCE_NAME}.services.ai.azure.com" \
    FOUNDRY_IQ_API_KEY="<your-key>" \
    FOUNDRY_IQ_INDEX_NAME="specguard-knowledge" \
    WEBSITES_PORT=8000

# --- Frontend Web App ---
az webapp create \
  --resource-group $RESOURCE_GROUP \
  --plan $APP_PLAN \
  --name $FRONTEND_APP_NAME \
  --deployment-container-image-name "${ACR_NAME}.azurecr.io/specguard-frontend:latest"

az webapp config appsettings set \
  --resource-group $RESOURCE_GROUP \
  --name $FRONTEND_APP_NAME \
  --settings WEBSITES_PORT=80
```

Grant both Web Apps pull access to the registry (or use `az webapp config container set`
with registry credentials / a managed identity + `AcrPull` role assignment):

```bash
az webapp identity assign --resource-group $RESOURCE_GROUP --name $BACKEND_APP_NAME
az webapp identity assign --resource-group $RESOURCE_GROUP --name $FRONTEND_APP_NAME

ACR_ID=$(az acr show --name $ACR_NAME --query id -o tsv)
for APP in $BACKEND_APP_NAME $FRONTEND_APP_NAME; do
  PRINCIPAL_ID=$(az webapp identity show --resource-group $RESOURCE_GROUP --name $APP --query principalId -o tsv)
  az role assignment create --assignee $PRINCIPAL_ID --scope $ACR_ID --role AcrPull
done

az webapp config set --resource-group $RESOURCE_GROUP --name $BACKEND_APP_NAME --generic-configurations '{"acrUseManagedIdentityCreds": true}'
az webapp config set --resource-group $RESOURCE_GROUP --name $FRONTEND_APP_NAME --generic-configurations '{"acrUseManagedIdentityCreds": true}'
```

---

## 6. Migrations

The backend container's `CMD` runs `alembic upgrade head` automatically on startup
(see `backend/Dockerfile`), so the schema is created/updated on first deploy. To run
migrations manually against the Azure Postgres instance instead:

```bash
DATABASE_URL="postgresql+psycopg2://${DB_ADMIN_USER}:${DB_ADMIN_PASSWORD}@${DB_SERVER_NAME}.postgres.database.azure.com:5432/specguard?sslmode=require" \
  alembic upgrade head
```

---

## 7. Verify

```bash
curl https://${BACKEND_APP_NAME}.azurewebsites.net/health
open https://${FRONTEND_APP_NAME}.azurewebsites.net
```

`/health` should report `azure_openai_configured: true` and `foundry_iq_configured: true`
once your Foundry credentials are set.

---

## 8. Continuous deployment (optional)

Enable CI/CD from your container registry so new pushes to `latest` trigger automatic
redeploys:

```bash
az webapp deployment container config \
  --resource-group $RESOURCE_GROUP \
  --name $BACKEND_APP_NAME \
  --enable-cd true

az webapp deployment container config \
  --resource-group $RESOURCE_GROUP \
  --name $FRONTEND_APP_NAME \
  --enable-cd true
```

---

## Notes & production hardening

- **Secrets**: prefer **Azure Key Vault references** in App Service settings over
  plaintext app settings for `AZURE_OPENAI_API_KEY`, `FOUNDRY_IQ_API_KEY`,
  `DATABASE_URL`, and `SECRET_KEY`.
- **Networking**: restrict the PostgreSQL Flexible Server's firewall to the App
  Service's outbound IP ranges (or use VNet integration + private endpoints).
- **Scaling**: the agent pipeline runs the three specialist agents concurrently and is
  I/O-bound (LLM + retrieval calls) — scale out the backend Web App plan and consider
  moving `/analyze` to a background task queue (e.g. Azure Service Bus + a worker Web
  Job) for higher throughput.
- **Storage**: swap `app/services/storage_service.py` for Azure Blob Storage if you
  need uploaded documents to survive container restarts/redeploys at scale (App
  Service's local filesystem is ephemeral per-instance).
