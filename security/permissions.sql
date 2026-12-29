-- ============================================================================
-- CareBridge Azure SQL & Unity Catalog Permissions Design (Mission G)
-- Implements Least-Privilege RBAC separating INGESTION, TRANSFORMATION, ANALYTICS.
-- Target Platform: Azure SQL Database / Microsoft Entra ID + Databricks Unity Catalog
-- ============================================================================

-- 1. Azure SQL Database Roles (linked to Microsoft Entra ID Security Groups)
-- CREATE USER [grp-carebridge-ingestion]      FROM EXTERNAL PROVIDER;
-- CREATE USER [grp-carebridge-transformation] FROM EXTERNAL PROVIDER;
-- CREATE USER [grp-carebridge-analytics]      FROM EXTERNAL PROVIDER;

-- CREATE ROLE role_ingestion;
-- CREATE ROLE role_transformation;
-- CREATE ROLE role_analytics_readonly;

-- ALTER ROLE role_ingestion           ADD MEMBER [grp-carebridge-ingestion];
-- ALTER ROLE role_transformation      ADD MEMBER [grp-carebridge-transformation];
-- ALTER ROLE role_analytics_readonly  ADD MEMBER [grp-carebridge-analytics];

-- 2. Least-Privilege Grants
-- GRANT SELECT ON SCHEMA::gold TO role_analytics_readonly;
-- DENY  SELECT ON OBJECT::silver.patients (full_name, date_of_birth) TO role_analytics_readonly;
-- DENY  SELECT ON SCHEMA::raw    TO role_analytics_readonly;
-- DENY  INSERT, UPDATE, DELETE ON SCHEMA::gold TO role_analytics_readonly;

-- 3. Unity Catalog Equivalents (Azure Databricks)
-- GRANT USE CATALOG ON CATALOG carebridge_prod TO `grp-carebridge-analytics`;
-- GRANT USE SCHEMA  ON SCHEMA carebridge_prod.gold TO `grp-carebridge-analytics`;
-- GRANT SELECT      ON VIEW carebridge_prod.gold.vw_analytics_patients_safe TO `grp-carebridge-analytics`;
-- REVOKE ALL PRIVILEGES ON SCHEMA carebridge_prod.bronze FROM `grp-carebridge-analytics`;
