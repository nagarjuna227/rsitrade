# Azure DevOps Variable Groups Setup
# Create these variable groups in Azure DevOps -> Pipelines -> Library

## Variable Group: rsi-trading-dev-variables
# Development environment variables

environmentName: rsitrading-dev
location: eastus
containerRegistryName: acrrsitrading  # Will be suffixed with unique token
webAppName: app-rsitrading-dev        # Will be suffixed with unique token
keyVaultName: kv-rsitrading-dev       # Will be suffixed with unique token

# Database Configuration
postgresqlAdminPassword: [SECURE] DevPassword123!

# Angel One API Configuration (Development/Sandbox)
angelOneApiKey: [SECURE] your_dev_api_key
angelOneClientId: [SECURE] your_dev_client_id  
angelOnePin: [SECURE] your_dev_pin
angelOneTotpSecret: [SECURE] your_dev_totp_secret

# Docker Registry Service Connection
dockerRegistryServiceConnection: rsi-trading-acr-dev

---

## Variable Group: rsi-trading-prod-variables
# Production environment variables

environmentName: rsitrading-prod
location: eastus
containerRegistryName: acrrsitrading  # Will be suffixed with unique token
webAppName: app-rsitrading-prod       # Will be suffixed with unique token  
keyVaultName: kv-rsitrading-prod      # Will be suffixed with unique token

# Database Configuration
postgresqlAdminPassword: [SECURE] ProdPassword123!

# Angel One API Configuration (Production)
angelOneApiKey: [SECURE] your_prod_api_key
angelOneClientId: [SECURE] your_prod_client_id
angelOnePin: [SECURE] your_prod_pin
angelOneTotpSecret: [SECURE] your_prod_totp_secret

# Docker Registry Service Connection
dockerRegistryServiceConnection: rsi-trading-acr-prod