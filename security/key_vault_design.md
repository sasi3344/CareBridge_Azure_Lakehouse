# Azure Key Vault Secret Management Design

In a production Azure deployment, **zero secrets** exist in source files, `.env` committed to Git, ADF JSON templates, or Databricks notebooks.

## Secret Inventory (Target Azure Deployment)
| Secret Name | Purpose | Consumer Service | Rotation Policy |
|---|---|---|---|
| `kv-sql-connection-string` | Fallback SQL metadata connection (Entra preferred) | Azure Data Factory | 90 days |
| `kv-partner-cdc-api-key` | Partner clinic CDC feed authentication | ADF / Azure Functions | 60 days |
| `kv-databricks-pat-ci` | CI/CD deployment service token (OIDC preferred) | GitHub Actions | 30 days |
| `kv-alert-webhook-url` | Teams / Slack alert webhook for Azure Monitor | Logic Apps / Alerting | 90 days |

## Integration Pattern
1. **ADF → Key Vault:** Linked Service `ls_akv_carebridge` authenticates via ADF Managed Identity (`Key Vault Secrets User`).
2. **Databricks → Key Vault:** Secret Scope `carebridge-kv-scope` backed by Azure Key Vault, accessed via `dbutils.secrets.get("carebridge-kv-scope", "<secret-name>")`.
3. **Local Simulation:** Uses environment variables templated in `.env.example`; real `.env` is ignored via `.gitignore`.
