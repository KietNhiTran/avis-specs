using './main.bicep'

param project = 'avis'
param environment = 'dev'
param location = 'southeastasia'
param regionShort = 'sea'
param secondaryLocation = 'australiaeast'
param secondaryRegionShort = 'aue'

// Override with: az deployment sub create --parameters deployerPrincipalId=<your-object-id>
// Or set via environment variable before running deploy.sh:
//   For users:              export DEPLOYER_PRINCIPAL_ID=$(az ad signed-in-user show --query id -o tsv)
//   For service principals: export DEPLOYER_PRINCIPAL_ID=$(az ad sp show --id <CLIENT_ID> --query id -o tsv)
// IMPORTANT: For SPs, use `az ad sp show`, NOT `az ad app show` — Application
//            object IDs cause "PrincipalTypeNotSupported" on role assignments.
// No default — deployment fails fast if DEPLOYER_PRINCIPAL_ID is not set.
param deployerPrincipalId = readEnvironmentVariable('DEPLOYER_PRINCIPAL_ID')
param deployerPrincipalType = readEnvironmentVariable('DEPLOYER_PRINCIPAL_TYPE', 'User')

param logRetentionDays = 30
param logDailyQuotaGb = 1
param kvSoftDeleteRetentionDays = 90
