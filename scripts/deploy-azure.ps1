# RSI Trading System - Azure Deployment Script
# Deploys the complete algorithmic trading system to Azure Web App for Containers

param(
    [Parameter(Mandatory=$true)]
    [string]$EnvironmentName,
    
    [Parameter(Mandatory=$false)]
    [string]$Location = "eastus",
    
    [Parameter(Mandatory=$false)]
    [string]$SubscriptionId = "",
    
    [Parameter(Mandatory=$true)]
    [string]$PostgreSqlAdminPassword,
    
    [Parameter(Mandatory=$false)]
    [string]$AngelOneApiKey = "",
    
    [Parameter(Mandatory=$false)]
    [string]$AngelOneClientId = "",
    
    [Parameter(Mandatory=$false)]
    [string]$AngelOnePin = "",
    
    [Parameter(Mandatory=$false)]
    [string]$AngelOneTotpSecret = ""
)

# Script configuration
$ErrorActionPreference = "Stop"
$resourceGroupName = "rg-$EnvironmentName"
$deploymentName = "rsi-trading-$(Get-Date -Format 'yyyyMMdd-HHmmss')"

Write-Host "🚀 Starting RSI Trading System Azure Deployment" -ForegroundColor Green
Write-Host "Environment: $EnvironmentName" -ForegroundColor Cyan
Write-Host "Location: $Location" -ForegroundColor Cyan
Write-Host "Resource Group: $resourceGroupName" -ForegroundColor Cyan

try {
    # Step 1: Login and set subscription
    Write-Host "`n🔐 Checking Azure authentication..." -ForegroundColor Yellow
    
    $account = az account show --output json 2>$null | ConvertFrom-Json
    if (-not $account) {
        Write-Host "Please login to Azure..." -ForegroundColor Red
        az login
        $account = az account show --output json | ConvertFrom-Json
    }
    
    Write-Host "✅ Logged in as: $($account.user.name)" -ForegroundColor Green
    
    if ($SubscriptionId) {
        Write-Host "Setting subscription to: $SubscriptionId" -ForegroundColor Cyan
        az account set --subscription $SubscriptionId
    }
    
    $currentSubscription = az account show --query "id" --output tsv
    Write-Host "✅ Using subscription: $currentSubscription" -ForegroundColor Green

    # Step 2: Create resource group
    Write-Host "`n📦 Creating resource group..." -ForegroundColor Yellow
    
    $existingRg = az group show --name $resourceGroupName --output json 2>$null
    if ($existingRg) {
        Write-Host "✅ Resource group '$resourceGroupName' already exists" -ForegroundColor Green
    } else {
        az group create --name $resourceGroupName --location $Location --tags "azd-env-name=$EnvironmentName" "project=rsi-trading-system"
        Write-Host "✅ Resource group '$resourceGroupName' created" -ForegroundColor Green
    }

    # Step 3: Validate Bicep template
    Write-Host "`n🔍 Validating Bicep template..." -ForegroundColor Yellow
    
    $validationResult = az deployment group validate `
        --resource-group $resourceGroupName `
        --template-file "infra/main.bicep" `
        --parameters "infra/main.parameters.json" `
        --parameters "environmentName=$EnvironmentName" `
        --parameters "location=$Location" `
        --parameters "postgresqlAdminPassword=$PostgreSqlAdminPassword" `
        --parameters "angelOneApiKey=$AngelOneApiKey" `
        --parameters "angelOneClientId=$AngelOneClientId" `
        --parameters "angelOnePin=$AngelOnePin" `
        --parameters "angelOneTotpSecret=$AngelOneTotpSecret" `
        --output json
    
    if ($LASTEXITCODE -eq 0) {
        Write-Host "✅ Bicep template validation passed" -ForegroundColor Green
    } else {
        throw "Bicep template validation failed"
    }

    # Step 4: Preview deployment changes
    Write-Host "`n👀 Previewing deployment changes..." -ForegroundColor Yellow
    
    az deployment group what-if `
        --resource-group $resourceGroupName `
        --template-file "infra/main.bicep" `
        --parameters "infra/main.parameters.json" `
        --parameters "environmentName=$EnvironmentName" `
        --parameters "location=$Location" `
        --parameters "postgresqlAdminPassword=$PostgreSqlAdminPassword" `
        --parameters "angelOneApiKey=$AngelOneApiKey" `
        --parameters "angelOneClientId=$AngelOneClientId" `
        --parameters "angelOnePin=$AngelOnePin" `
        --parameters "angelOneTotpSecret=$AngelOneTotpSecret"

    Write-Host "`n⚠️  Review the changes above. Continue with deployment? (y/N)" -ForegroundColor Yellow
    $confirmation = Read-Host
    if ($confirmation -ne "y" -and $confirmation -ne "Y") {
        Write-Host "❌ Deployment cancelled by user" -ForegroundColor Red
        exit 1
    }

    # Step 5: Deploy infrastructure
    Write-Host "`n🏗️  Deploying Azure infrastructure..." -ForegroundColor Yellow
    Write-Host "This may take 10-15 minutes..." -ForegroundColor Cyan
    
    $deploymentOutput = az deployment group create `
        --name $deploymentName `
        --resource-group $resourceGroupName `
        --template-file "infra/main.bicep" `
        --parameters "infra/main.parameters.json" `
        --parameters "environmentName=$EnvironmentName" `
        --parameters "location=$Location" `
        --parameters "postgresqlAdminPassword=$PostgreSqlAdminPassword" `
        --parameters "angelOneApiKey=$AngelOneApiKey" `
        --parameters "angelOneClientId=$AngelOneClientId" `
        --parameters "angelOnePin=$AngelOnePin" `
        --parameters "angelOneTotpSecret=$AngelOneTotpSecret" `
        --output json
    
    if ($LASTEXITCODE -ne 0) {
        throw "Azure infrastructure deployment failed"
    }
    
    $deployment = $deploymentOutput | ConvertFrom-Json
    Write-Host "✅ Infrastructure deployment completed!" -ForegroundColor Green

    # Step 6: Extract deployment outputs
    Write-Host "`n📋 Extracting deployment information..." -ForegroundColor Yellow
    
    $outputs = $deployment.properties.outputs
    $webAppName = $outputs.webAppName.value
    $webAppUrl = $outputs.webAppUrl.value
    $acrName = $outputs.containerRegistryName.value
    $acrLoginServer = $outputs.containerRegistryLoginServer.value
    $keyVaultName = $outputs.keyVaultName.value
    $managedIdentityClientId = $outputs.managedIdentityClientId.value

    Write-Host "Web App: $webAppName" -ForegroundColor Green
    Write-Host "URL: $webAppUrl" -ForegroundColor Green
    Write-Host "Container Registry: $acrName" -ForegroundColor Green
    Write-Host "Key Vault: $keyVaultName" -ForegroundColor Green

    # Step 7: Build and push Docker image
    Write-Host "`n🐳 Building and pushing Docker image..." -ForegroundColor Yellow
    
    # Login to Azure Container Registry
    az acr login --name $acrName
    
    # Build and tag the image
    $imageName = "$acrLoginServer/rsi-trading-system:latest"
    Write-Host "Building image: $imageName" -ForegroundColor Cyan
    
    docker build -t $imageName .
    if ($LASTEXITCODE -ne 0) {
        throw "Docker build failed"
    }
    
    # Push the image
    Write-Host "Pushing image to registry..." -ForegroundColor Cyan
    docker push $imageName
    if ($LASTEXITCODE -ne 0) {
        throw "Docker push failed"
    }
    
    Write-Host "✅ Docker image pushed successfully" -ForegroundColor Green

    # Step 8: Update Web App configuration
    Write-Host "`n⚙️  Updating Web App configuration..." -ForegroundColor Yellow
    
    # Update the Web App to use the new image
    az webapp config container set `
        --name $webAppName `
        --resource-group $resourceGroupName `
        --docker-custom-image-name $imageName `
        --docker-registry-server-url "https://$acrLoginServer"
    
    # Restart the Web App to ensure it picks up the new image
    Write-Host "Restarting Web App to load new configuration..." -ForegroundColor Cyan
    az webapp restart --name $webAppName --resource-group $resourceGroupName
    
    Write-Host "✅ Web App configuration updated" -ForegroundColor Green

    # Step 9: Test deployment
    Write-Host "`n🧪 Testing deployment..." -ForegroundColor Yellow
    
    Write-Host "Waiting 30 seconds for application to start..." -ForegroundColor Cyan
    Start-Sleep -Seconds 30
    
    try {
        $healthResponse = Invoke-RestMethod -Uri "$webAppUrl/health" -Method Get -TimeoutSec 30
        if ($healthResponse.status -eq "healthy") {
            Write-Host "✅ Health check passed!" -ForegroundColor Green
        } else {
            Write-Warning "⚠️  Health check returned: $($healthResponse.status)"
        }
    } catch {
        Write-Warning "⚠️  Health check failed: $($_.Exception.Message)"
        Write-Host "The application may still be starting up. Please check manually." -ForegroundColor Yellow
    }

    # Step 10: Display summary
    Write-Host "`n🎉 RSI Trading System Deployment Completed Successfully!" -ForegroundColor Green
    Write-Host "=" * 60 -ForegroundColor Green
    Write-Host "🌐 Application URL: $webAppUrl" -ForegroundColor Cyan
    Write-Host "📊 Dashboard: $webAppUrl" -ForegroundColor Cyan
    Write-Host "📚 API Docs: $webAppUrl/api/docs" -ForegroundColor Cyan
    Write-Host "🔍 Health Check: $webAppUrl/health" -ForegroundColor Cyan
    Write-Host "🏗️  Resource Group: $resourceGroupName" -ForegroundColor Cyan
    Write-Host "🔑 Key Vault: $keyVaultName" -ForegroundColor Cyan
    Write-Host "📦 Container Registry: $acrName" -ForegroundColor Cyan
    Write-Host "=" * 60 -ForegroundColor Green
    
    Write-Host "`n📋 Next Steps:" -ForegroundColor Yellow
    Write-Host "1. Configure Angel One API credentials in Key Vault if not already done" -ForegroundColor White
    Write-Host "2. Test the trading functionality via the web interface" -ForegroundColor White
    Write-Host "3. Run backtesting to validate strategy performance" -ForegroundColor White
    Write-Host "4. Set up monitoring alerts in Application Insights" -ForegroundColor White
    Write-Host "5. Configure custom domain and SSL certificate (optional)" -ForegroundColor White
    
    # Save deployment information
    $deploymentInfo = @{
        EnvironmentName = $EnvironmentName
        ResourceGroupName = $resourceGroupName
        WebAppName = $webAppName
        WebAppUrl = $webAppUrl
        ContainerRegistry = $acrName
        KeyVaultName = $keyVaultName
        DeploymentDate = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
        ManagedIdentityClientId = $managedIdentityClientId
    }
    
    $deploymentInfo | ConvertTo-Json -Depth 2 | Out-File -FilePath ".azure/deployment-info.json" -Encoding UTF8
    Write-Host "`n💾 Deployment information saved to .azure/deployment-info.json" -ForegroundColor Green

} catch {
    Write-Host "`n❌ Deployment Failed!" -ForegroundColor Red
    Write-Host "Error: $($_.Exception.Message)" -ForegroundColor Red
    Write-Host "`nFor troubleshooting:" -ForegroundColor Yellow
    Write-Host "1. Check the Azure portal for detailed error messages" -ForegroundColor White
    Write-Host "2. Review the deployment logs in the resource group" -ForegroundColor White
    Write-Host "3. Ensure all prerequisites are met (Docker, Azure CLI, etc.)" -ForegroundColor White
    Write-Host "4. Verify network connectivity and permissions" -ForegroundColor White
    exit 1
}