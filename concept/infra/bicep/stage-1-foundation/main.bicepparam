using './main.bicep'

param project = 'avis'
param environment = 'dev'
param location = 'southeastasia'
param regionShort = 'sea'

// Override with: az deployment sub create --parameters deployerPrincipalId=<your-object-id>
// Or set via environment variable before running deploy.sh:
//   export DEPLOYER_PRINCIPAL_ID=$(az ad signed-in-user show --query id -o tsv)
// No default — deployment fails fast if DEPLOYER_PRINCIPAL_ID is not set.
param deployerPrincipalId = readEnvironmentVariable('DEPLOYER_PRINCIPAL_ID')
param deployerPrincipalType = 'User'

param logRetentionDays = 30
param logDailyQuotaGb = 1
param kvSoftDeleteRetentionDays = 90
