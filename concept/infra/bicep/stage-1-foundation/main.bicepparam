using 'main.bicep'

param location = 'southeastasia'
param environment = 'dev'
param project = 'avis'
param deployerPrincipalId = readEnvironmentVariable('DEPLOYER_PRINCIPAL_ID', '')