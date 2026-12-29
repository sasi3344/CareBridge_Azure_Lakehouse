-- ============================================================================
-- CareBridge Enterprise Lakehouse - Serving Database Creation (Azure SQL DDL)
-- Target Cloud Service: Azure SQL Database (Serverless / General Purpose)
-- Local Simulation:     SQLite 3 (data/gold/carebridge_serving.db)
-- NOTE: No passwords or keys hardcoded. Use Microsoft Entra ID authentication.
-- ============================================================================

-- Azure SQL Database creation (run on master in Azure deployment):
-- CREATE DATABASE CareBridgeAnalytics (EDITION = 'GeneralPurpose', SERVICE_OBJECTIVE = 'GP_S_Gen5_2');
-- GO

-- Logical schemas (Azure SQL):
-- CREATE SCHEMA gold AUTHORIZATION dbo;
-- CREATE SCHEMA sec  AUTHORIZATION dbo;
-- CREATE SCHEMA audit AUTHORIZATION dbo;
-- GO

-- In SQLite local simulation, table prefixes (`gold_*`, `vw_*`) represent schemas.
