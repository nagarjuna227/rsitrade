// RSI Trading System - Main Bicep Template
// Deploys a comprehensive algorithmic trading system to Azure Web App for Containers
// with PostgreSQL database, Redis cache, and secure credential management

targetScope = 'resourceGroup'

@description('Environment name for resource naming')
param environmentName string

@description('Azure region for resource deployment')
param location string = resourceGroup().location

@description('SKU for App Service Plan')
@allowed(['B1', 'B2', 'S1', 'S2', 'P1V2', 'P2V2'])
param appServicePlanSku string = 'B1'

@description('PostgreSQL server administrator login')
param postgresqlAdminLogin string = 'rsiadmin'

@description('PostgreSQL server administrator password')
@secure()
param postgresqlAdminPassword string

@description('Angel One API key for trading')
@secure()
param angelOneApiKey string = ''

@description('Angel One client ID')
@secure()
param angelOneClientId string = ''

@description('Angel One PIN')
@secure()
param angelOnePin string = ''

@description('Angel One TOTP secret')
@secure()
param angelOneTotpSecret string = ''

// Generate unique token for resource naming
var resourceToken = uniqueString(subscription().id, resourceGroup().id, location, environmentName)
var tags = {
  'azd-env-name': environmentName
  'project': 'rsi-trading-system'
  'environment': environmentName
}

// User-Assigned Managed Identity (required by AZD rules)
resource managedIdentity 'Microsoft.ManagedIdentity/userAssignedIdentities@2023-01-31' = {
  name: 'mi${resourceToken}'
  location: location
  tags: tags
}

// Log Analytics Workspace for monitoring
resource logAnalyticsWorkspace 'Microsoft.OperationalInsights/workspaces@2023-09-01' = {
  name: 'law${resourceToken}'
  location: location
  tags: tags
  properties: {
    sku: {
      name: 'PerGB2018'
    }
    retentionInDays: 90
  }
}

// Application Insights for performance monitoring
resource applicationInsights 'Microsoft.Insights/components@2020-02-02' = {
  name: 'ai${resourceToken}'
  location: location
  kind: 'web'
  tags: tags
  properties: {
    Application_Type: 'web'
    WorkspaceResourceId: logAnalyticsWorkspace.id
    publicNetworkAccessForIngestion: 'Enabled'
    publicNetworkAccessForQuery: 'Enabled'
  }
}

// Key Vault for secure credential storage
resource keyVault 'Microsoft.KeyVault/vaults@2023-07-01' = {
  name: 'kv${resourceToken}'
  location: location
  tags: tags
  properties: {
    sku: {
      family: 'A'
      name: 'standard'
    }
    tenantId: subscription().tenantId
    purgeProtection: true // Required by deployment rules - DO NOT disable
    enableRbacAuthorization: true
    enabledForTemplateDeployment: true
    publicNetworkAccess: 'Enabled'
    networkAcls: {
      defaultAction: 'Allow'
      bypass: 'AzureServices'
    }
  }
}

// Key Vault Secrets Officer role for Managed Identity
resource keyVaultSecretsOfficerRole 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(keyVault.id, managedIdentity.id, 'Key Vault Secrets Officer')
  scope: keyVault
  properties: {
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', 'b86a8fe4-44ce-4948-aee5-eccb2c155cd7') // Key Vault Secrets Officer
    principalId: managedIdentity.properties.principalId
    principalType: 'ServicePrincipal'
  }
}

// Azure Cache for Redis
resource redisCache 'Microsoft.Cache/redis@2023-08-01' = {
  name: 'redis${resourceToken}'
  location: location
  tags: tags
  properties: {
    sku: {
      name: 'Basic'
      family: 'C'
      capacity: 1
    }
    enableNonSslPort: false
    minimumTlsVersion: '1.2'
    publicNetworkAccess: 'Enabled'
    redisConfiguration: {
      'maxmemory-policy': 'allkeys-lru'
    }
  }
}

// Azure Database for PostgreSQL Flexible Server
resource postgresqlServer 'Microsoft.DBforPostgreSQL/flexibleServers@2023-06-01-preview' = {
  name: 'psql${resourceToken}'
  location: location
  tags: tags
  sku: {
    name: 'Standard_B1ms'
    tier: 'Burstable'
  }
  properties: {
    administratorLogin: postgresqlAdminLogin
    administratorLoginPassword: postgresqlAdminPassword
    version: '15'
    storage: {
      storageSizeGB: 32
      autoGrow: 'Enabled'
    }
    backup: {
      backupRetentionDays: 7
      geoRedundantBackup: 'Disabled'
    }
    highAvailability: {
      mode: 'Disabled'
    }
    maintenanceWindow: {
      customWindow: 'Enabled'
      dayOfWeek: 0
      startHour: 2
      startMinute: 0
    }
    authConfig: {
      passwordAuth: 'Enabled'
      activeDirectoryAuth: 'Enabled'
    }
  }
}

// PostgreSQL database
resource postgresqlDatabase 'Microsoft.DBforPostgreSQL/flexibleServers/databases@2023-06-01-preview' = {
  parent: postgresqlServer
  name: 'rsitrading'
  properties: {
    charset: 'UTF8'
    collation: 'en_US.UTF8'
  }
}

// PostgreSQL firewall rule to allow Azure services
resource postgresqlFirewallRule 'Microsoft.DBforPostgreSQL/flexibleServers/firewallRules@2023-06-01-preview' = {
  parent: postgresqlServer
  name: 'AllowAzureServices'
  properties: {
    startIpAddress: '0.0.0.0'
    endIpAddress: '0.0.0.0'
  }
}

// Container Registry
resource containerRegistry 'Microsoft.ContainerRegistry/registries@2023-07-01' = {
  name: 'acr${resourceToken}'
  location: location
  tags: tags
  sku: {
    name: 'Basic'
  }
  properties: {
    adminUserEnabled: false
    anonymousPullEnabled: false // Required by deployment rules - DO NOT enable
    publicNetworkAccess: 'Enabled'
  }
}

// AcrPull role assignment for Managed Identity
resource acrPullRoleAssignment 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(containerRegistry.id, managedIdentity.id, 'AcrPull')
  scope: containerRegistry
  properties: {
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', '7f951dda-4ed3-4680-a7ca-43fe172d538d') // AcrPull
    principalId: managedIdentity.properties.principalId
    principalType: 'ServicePrincipal'
  }
}

// App Service Plan
resource appServicePlan 'Microsoft.Web/serverfarms@2023-01-01' = {
  name: 'asp-${resourceToken}'
  location: location
  tags: tags
  kind: 'linux'
  properties: {
    reserved: true
  }
  sku: {
    name: appServicePlanSku
    tier: appServicePlanSku == 'B1' ? 'Basic' : (appServicePlanSku == 'S1' ? 'Standard' : 'PremiumV2')
  }
}

// Web App for Containers
resource webApp 'Microsoft.Web/sites@2023-01-01' = {
  name: 'app-${resourceToken}'
  location: location
  tags: union(tags, {
    'azd-service-name': 'rsi-trading-system' // Required by AZD rules
  })
  kind: 'app,linux,container'
  identity: {
    type: 'UserAssigned'
    userAssignedIdentities: {
      '${managedIdentity.id}': {}
    }
  }
  properties: {
    serverFarmId: appServicePlan.id
    httpsOnly: true
    siteConfig: {
      linuxFxVersion: 'DOCKER|${containerRegistry.properties.loginServer}/rsi-trading-system:latest'
      alwaysOn: true
      ftpsState: 'Disabled'
      minTlsVersion: '1.2'
      appSettings: [
        {
          name: 'WEBSITES_ENABLE_APP_SERVICE_STORAGE'
          value: 'false'
        }
        {
          name: 'DOCKER_REGISTRY_SERVER_URL'
          value: 'https://${containerRegistry.properties.loginServer}'
        }
        {
          name: 'APPLICATIONINSIGHTS_CONNECTION_STRING'
          value: applicationInsights.properties.ConnectionString
        }
        {
          name: 'DATABASE_URL'
          value: 'postgresql://${postgresqlAdminLogin}:${postgresqlAdminPassword}@${postgresqlServer.properties.fullyQualifiedDomainName}:5432/${postgresqlDatabase.name}?sslmode=require'
        }
        {
          name: 'REDIS_URL'
          value: 'rediss://:${redisCache.listKeys().primaryKey}@${redisCache.properties.hostName}:6380/0'
        }
        {
          name: 'KEY_VAULT_URL'
          value: keyVault.properties.vaultUri
        }
        {
          name: 'AZURE_CLIENT_ID'
          value: managedIdentity.properties.clientId
        }
        {
          name: 'ENVIRONMENT'
          value: 'production'
        }
        {
          name: 'LOG_LEVEL'
          value: 'INFO'
        }
        {
          name: 'PORT'
          value: '8000'
        }
      ]
    }
  }
}

// App Service Site Extension (required by deployment rules)
resource siteExtension 'Microsoft.Web/sites/siteextensions@2023-01-01' = {
  parent: webApp
  name: 'python391x64' 
  properties: {}
}

// Store Angel One API credentials in Key Vault
resource angelOneApiKeySecret 'Microsoft.KeyVault/vaults/secrets@2023-07-01' = if (angelOneApiKey != '') {
  parent: keyVault
  name: 'angel-one-api-key'
  properties: {
    value: angelOneApiKey
    contentType: 'text/plain'
  }
  dependsOn: [
    keyVaultSecretsOfficerRole
  ]
}

resource angelOneClientIdSecret 'Microsoft.KeyVault/vaults/secrets@2023-07-01' = if (angelOneClientId != '') {
  parent: keyVault
  name: 'angel-one-client-id'
  properties: {
    value: angelOneClientId
    contentType: 'text/plain'
  }
  dependsOn: [
    keyVaultSecretsOfficerRole
  ]
}

resource angelOnePinSecret 'Microsoft.KeyVault/vaults/secrets@2023-07-01' = if (angelOnePin != '') {
  parent: keyVault
  name: 'angel-one-pin'
  properties: {
    value: angelOnePin
    contentType: 'text/plain'
  }
  dependsOn: [
    keyVaultSecretsOfficerRole
  ]
}

resource angelOneTotpSecret 'Microsoft.KeyVault/vaults/secrets@2023-07-01' = if (angelOneTotpSecret != '') {
  parent: keyVault
  name: 'angel-one-totp-secret'
  properties: {
    value: angelOneTotpSecret
    contentType: 'text/plain'
  }
  dependsOn: [
    keyVaultSecretsOfficerRole
  ]
}

// Outputs (RESOURCE_GROUP_ID required by AZD rules)
output RESOURCE_GROUP_ID string = resourceGroup().id
output webAppName string = webApp.name
output webAppUrl string = 'https://${webApp.properties.defaultHostName}'
output containerRegistryName string = containerRegistry.name
output containerRegistryLoginServer string = containerRegistry.properties.loginServer
output keyVaultName string = keyVault.name
output keyVaultUrl string = keyVault.properties.vaultUri
output postgresqlServerName string = postgresqlServer.name
output postgresqlDatabaseName string = postgresqlDatabase.name
output redisCacheName string = redisCache.name
output applicationInsightsName string = applicationInsights.name
output managedIdentityClientId string = managedIdentity.properties.clientId
output managedIdentityId string = managedIdentity.id
