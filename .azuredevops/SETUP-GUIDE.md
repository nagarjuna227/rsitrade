# RSI Trading System - Azure DevOps CI/CD Setup Guide

## 🚀 Complete Pipeline Setup Guide

This guide will help you set up a professional CI/CD pipeline for your RSI Trading System using Azure DevOps.

### 📋 Prerequisites

1. **Azure DevOps Organization** - Create or use existing
2. **Azure Subscription** - With appropriate permissions
3. **GitHub/Azure Repos** - Repository for your code
4. **Service Principal** - For Azure resource management

---

## 🔧 Step 1: Repository Setup

### Push Code to Repository
```bash
# Initialize git repository (if not already done)
cd c:\Users\Nagarjuna\rsi-trading-system
git init
git add .
git commit -m "Initial commit: RSI Trading System with Azure DevOps CI/CD"

# Add remote repository (replace with your repo URL)
git remote add origin https://dev.azure.com/your-org/your-project/_git/rsi-trading-system
git push -u origin main

# Create develop branch
git checkout -b develop
git push -u origin develop
```

---

## 🏗️ Step 2: Azure DevOps Project Setup

### 2.1 Create New Project
1. Go to Azure DevOps: https://dev.azure.com
2. Create new project: **"RSI-Trading-System"**
3. Select **Git** for version control
4. Set visibility to **Private**

### 2.2 Import Repository
If using GitHub or external repo:
1. Go to **Repos** → **Import repository**
2. Enter your repository URL
3. Complete import process

---

## 🔑 Step 3: Service Connections

### 3.1 Azure Resource Manager Connection
1. Go to **Project Settings** → **Service connections**
2. Click **New service connection** → **Azure Resource Manager**
3. Select **Service principal (automatic)**
4. Choose your **Subscription**
5. Leave **Resource group** empty
6. Name: `rsi-trading-azure-connection`
7. Click **Save**

### 3.2 Container Registry Connections
Create two ACR service connections:

**Development ACR:**
1. **New service connection** → **Docker Registry**
2. Registry type: **Azure Container Registry**
3. Subscription: Select your subscription
4. Name: `rsi-trading-acr-dev`

**Production ACR:**
1. **New service connection** → **Docker Registry**
2. Registry type: **Azure Container Registry** 
3. Subscription: Select your subscription
4. Name: `rsi-trading-acr-prod`

---

## 📊 Step 4: Variable Groups

### 4.1 Development Variables
1. Go to **Pipelines** → **Library** → **Variable groups**
2. Click **+ Variable group**
3. Name: `rsi-trading-dev-variables`

Add these variables:
```
environmentName: rsitrading-dev
location: eastus
containerRegistryName: [will be set after first deployment]
webAppName: [will be set after first deployment]
keyVaultName: [will be set after first deployment]
dockerRegistryServiceConnection: rsi-trading-acr-dev
```

Add these **secure variables** (click lock icon):
```
postgresqlAdminPassword: DevPassword123!
angelOneApiKey: your_dev_api_key
angelOneClientId: your_dev_client_id
angelOnePin: your_dev_pin
angelOneTotpSecret: your_dev_totp_secret
```

### 4.2 Production Variables
Create another variable group: `rsi-trading-prod-variables`

Add these variables:
```
environmentName: rsitrading-prod
location: eastus
containerRegistryName: [will be set after first deployment]
webAppName: [will be set after first deployment]
keyVaultName: [will be set after first deployment]
dockerRegistryServiceConnection: rsi-trading-acr-prod
```

Add these **secure variables**:
```
postgresqlAdminPassword: ProdPassword123!@#
angelOneApiKey: your_prod_api_key
angelOneClientId: your_prod_client_id
angelOnePin: your_prod_pin
angelOneTotpSecret: your_prod_totp_secret
```

---

## 🌍 Step 5: Environments

### 5.1 Development Environment
1. Go to **Pipelines** → **Environments**
2. Click **New environment**
3. Name: `rsi-trading-development`
4. Description: `Development environment for RSI trading system`
5. No approvals needed

### 5.2 Production Environment  
1. Click **New environment**
2. Name: `rsi-trading-production`
3. Description: `Production environment for live trading`
4. **Add approvals and checks:**
   - **Approvals**: Add required reviewers
   - **Business hours**: Optional restriction
   - **Branch control**: Only allow `main` branch

---

## 🔄 Step 6: Pipeline Creation

### 6.1 Create Pipeline
1. Go to **Pipelines** → **Pipelines**
2. Click **New pipeline**
3. Select your repository location
4. Choose **Existing Azure Pipelines YAML file**
5. Select `/azure-pipelines.yml`
6. Click **Continue**

### 6.2 Pipeline Configuration
1. Review the pipeline YAML
2. Click **Save and run**
3. The first run will likely fail - this is expected
4. We need to authorize service connections

### 6.3 Authorize Connections
During first run, you'll see permission requests:
1. Click **View** on each permission request
2. Click **Permit** for each service connection
3. Re-run the pipeline

---

## 🎯 Step 7: Branch Policies (Recommended)

### 7.1 Main Branch Protection
1. Go to **Repos** → **Branches**
2. Click on **main** branch → **Branch policies**

Configure these policies:
- **Require a minimum number of reviewers**: 2
- **Check for linked work items**: Enable
- **Check for comment resolution**: Enable
- **Build validation**: Add `RSI-Trading-System` pipeline

### 7.2 Develop Branch Protection
1. Configure **develop** branch policies:
- **Require a minimum number of reviewers**: 1
- **Build validation**: Add `RSI-Trading-System` pipeline

---

## 📈 Step 8: Monitoring Setup

### 8.1 Enable Pipeline Analytics
1. Go to **Pipelines** → **Analytics**
2. Enable **Pipeline pass rate**
3. Enable **Pipeline duration**
4. Set up **Deployment frequency** tracking

### 8.2 Notification Rules
1. Go to **Project Settings** → **Notifications**
2. Add rules for:
   - **Build completion** → Email team
   - **Build failure** → Slack/Teams notification
   - **Deployment approval** → Manager notification

---

## 🚀 Step 9: First Deployment

### 9.1 Test Development Deployment
```bash
# Push to develop branch to trigger dev deployment
git checkout develop
git push origin develop

# Monitor pipeline in Azure DevOps
# Check deployment in Azure Portal
```

### 9.2 Production Deployment  
```bash
# Create pull request from develop to main
# After PR approval and merge, production deployment will trigger
git checkout main
git merge develop
git push origin main
```

---

## 🔍 Step 10: Verification

### 10.1 Check Deployed Resources
After successful deployment, verify in Azure Portal:
- **Resource Groups**: `rg-rsitrading-dev`, `rg-rsitrading-prod`
- **Web Apps**: Running with correct Docker images
- **Databases**: PostgreSQL with trading schema
- **Key Vaults**: Containing secrets
- **Container Registries**: With pushed images

### 10.2 Test Applications
```bash
# Development
curl https://app-rsitrading-dev-{token}.azurewebsites.net/health

# Production  
curl https://app-rsitrading-prod-{token}.azurewebsites.net/health
```

---

## 🎉 Success! Your Pipeline is Ready

### Pipeline Features:
- ✅ **Automated CI/CD** for both environments
- ✅ **Docker containerization** with security scanning
- ✅ **Infrastructure as Code** with Bicep
- ✅ **Secure secret management** via Key Vault
- ✅ **Comprehensive testing** with coverage reports
- ✅ **Deployment approvals** for production
- ✅ **Health checks** and validation
- ✅ **Performance monitoring** with Application Insights

### Next Steps:
1. **Configure Angel One API** credentials in Key Vault
2. **Run backtesting** to validate strategy performance  
3. **Set up monitoring alerts** in Azure Monitor
4. **Enable trading** and monitor performance
5. **Scale resources** based on trading volume

Your RSI Trading System is now production-ready with enterprise-grade CI/CD! 🎯