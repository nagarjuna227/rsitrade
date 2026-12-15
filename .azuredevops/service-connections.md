# Azure DevOps Service Connections Setup
# Create these service connections in Azure DevOps -> Project Settings -> Service connections

## 1. Azure Resource Manager Service Connection

### Connection Name: rsi-trading-azure-connection

**Connection Type:** Azure Resource Manager
**Authentication Method:** Service Principal (automatic)
**Scope Level:** Subscription
**Subscription:** Your Azure Subscription
**Resource Group:** Leave empty (pipeline will manage multiple RGs)

**Permissions Required:**
- Contributor role on the subscription
- User Access Administrator (for managed identity assignments)

### Setup Commands:
```bash
# Create service principal for Azure DevOps
az ad sp create-for-rbac --name "rsi-trading-devops-sp" --role Contributor --scopes /subscriptions/{subscription-id}

# Note down the output:
# - appId (Application ID)
# - password (Client Secret)  
# - tenant (Tenant ID)
```

---

## 2. Docker Registry Service Connections

### Development ACR Connection

**Connection Name:** rsi-trading-acr-dev
**Connection Type:** Docker Registry
**Registry Type:** Azure Container Registry
**Azure Subscription:** rsi-trading-azure-connection
**Azure Container Registry:** Select your dev ACR (will be created by pipeline)

### Production ACR Connection  

**Connection Name:** rsi-trading-acr-prod
**Connection Type:** Docker Registry
**Registry Type:** Azure Container Registry
**Azure Subscription:** rsi-trading-azure-connection
**Azure Container Registry:** Select your prod ACR (will be created by pipeline)

---

## 3. Environment Configurations

### Development Environment

**Environment Name:** rsi-trading-development
**Description:** Development environment for RSI trading system testing
**Approvals:** None (automatic deployment)
**Checks:** 
- Business hours restriction (optional)
- Required reviewers: Development team

### Production Environment

**Environment Name:** rsi-trading-production  
**Description:** Production environment for live RSI trading
**Approvals:** Required
**Required Reviewers:** 
- Lead Developer
- DevOps Engineer
- Trading System Manager
**Checks:**
- Business hours restriction: Deploy only during maintenance windows
- Manual intervention: Required before deployment
- Branch control: Only main branch allowed

---

## 4. Pipeline Security Setup

### Branch Policies (Recommended)

#### Main Branch Protection:
```bash
# Require pull request reviews
- Minimum 2 reviewers
- Dismiss stale reviews when new commits are pushed
- Require review from code owners
- Reset approvals when files change

# Status checks
- Require branches to be up to date before merging
- Require status checks to pass: "BuildAndTest"

# Restrictions  
- Restrict pushes that create files larger than 100MB
- Require linear history
```

#### Develop Branch Protection:
```bash
# Require pull request reviews
- Minimum 1 reviewer
- Auto-merge when requirements are met

# Status checks
- Require status checks to pass: "BuildAndTest"
```

---

## 5. Key Vault Integration

### Azure Key Vault Task Setup

The pipeline uses Azure Key Vault tasks to securely retrieve sensitive configuration.

**Required Permissions:**
- Service Principal needs "Get" and "List" permissions on Key Vault secrets
- Managed Identity (created by Bicep) needs "Get" and "List" permissions

### Secret Management:

**Development Secrets:**
- angel-one-api-key-dev
- angel-one-client-id-dev
- angel-one-pin-dev  
- angel-one-totp-secret-dev
- postgresql-admin-password-dev

**Production Secrets:**
- angel-one-api-key-prod
- angel-one-client-id-prod
- angel-one-pin-prod
- angel-one-totp-secret-prod  
- postgresql-admin-password-prod

---

## 6. Monitoring and Alerts Setup

### Application Insights Integration

The pipeline automatically configures Application Insights monitoring.

**Recommended Alerts:**
- High error rate (>5% in 5 minutes)
- Slow response times (>2 seconds average)
- Failed deployments
- Trading system exceptions

### Azure Monitor Alerts

```bash
# Create resource group monitoring
az monitor metrics alert create \
  --name "RSI-TradingSystem-HighCPU" \
  --resource-group "rg-rsitrading-prod" \
  --scopes "/subscriptions/{subscription-id}/resourceGroups/rg-rsitrading-prod" \
  --condition "avg Percentage CPU > 80" \
  --description "Alert when CPU usage is high"

# Create application availability alert  
az monitor metrics alert create \
  --name "RSI-TradingSystem-Availability" \
  --resource-group "rg-rsitrading-prod" \
  --scopes "/subscriptions/{subscription-id}/resourceGroups/rg-rsitrading-prod/providers/Microsoft.Web/sites/{webAppName}" \
  --condition "avg Http5xx > 5" \
  --description "Alert when application has high error rate"
```

---

## 7. Pipeline Permissions Summary

### Service Principal Permissions:
- **Subscription Level:** Contributor, User Access Administrator
- **Key Vault:** Get, List secrets
- **Container Registry:** AcrPush, AcrPull  
- **Web Apps:** Website Contributor
- **Resource Groups:** Contributor

### Managed Identity Permissions:
- **Key Vault:** Get, List secrets (configured by Bicep)
- **Container Registry:** AcrPull (configured by Bicep)
- **Database:** Configured connection string access
- **Redis:** Configured connection string access

This setup ensures secure, automated CI/CD with proper separation between development and production environments.