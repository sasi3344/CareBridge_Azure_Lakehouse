# Extension F: Automated Multi-Environment Deployment & Git Promotion Strategy

## Environment Matrix
| Setting | `config/environment_dev.yaml` | `config/environment_test.yaml` | `config/environment_prod.yaml` |
|---|---|---|---|
| Resource Group | `rg-carebridge-dev` | `rg-carebridge-test` | `rg-carebridge-prod` |
| Storage Account | `stcarebridgedev` | `stcarebridgetest` | `stcarebridgeprod` |
| Unity Catalog | `carebridge_dev` | `carebridge_test` | `carebridge_prod` |
| Max Rejection Rate | `25.0%` | `15.0%` | `5.0%` |
| Financial Tolerance | `0.01` | `0.01` | `0.00` |
| Log Retention | `7 days` | `30 days` | `365 days` |
| Compute Profile | Local `local[2]` | Local `local[4]` | Databricks Autoscale 2–8 workers (Photon) |

## Git-Based Promotion Workflow
```
feature/* ──(PR + pytest + lint)──► develop (auto-deploy DEV)
                                       │
                                       ▼ (release PR + integration & failure-injection drills)
                                     staging (auto-deploy TEST)
                                       │
                                       ▼ (manual approval gate + signed tag)
                                      main   (auto-deploy PROD via ARM/Bicep + Databricks Asset Bundles)
```

1. Zero hardcoded paths or secrets across environments.
2. Same codebase promoted; only YAML environment configuration and Key Vault scope change.
3. Rollback achieved by reverting the Git release tag and restoring Delta tables via Time Travel if needed.
