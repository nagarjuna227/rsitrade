# Azure SQL Database Setup for RSI Trading System
# This script creates and configures Azure SQL Database

# Variables
$resourceGroup = "rg-rsi-trading"
$location = "eastus"
$serverName = "rsi-trading-sql-server"
$databaseName = "rsi-trading-db"
$adminUser = "rsitrading"
$adminPassword = "<your-password>"  # Change this to a secure password

Write-Host "🚀 Setting up Azure SQL Database for RSI Trading System..." -ForegroundColor Green

# 1. Create SQL Server
Write-Host "📊 Creating SQL Server..." -ForegroundColor Yellow
az sql server create `
  --resource-group $resourceGroup `
  --name $serverName `
  --location $location `
  --admin-user $adminUser `
  --admin-password $adminPassword

# 2. Create SQL Database (Serverless for cost efficiency)
Write-Host "💾 Creating SQL Database..." -ForegroundColor Yellow
az sql db create `
  --resource-group $resourceGroup `
  --server $serverName `
  --name $databaseName `
  --edition GeneralPurpose `
  --compute-model Serverless `
  --family Gen5 `
  --capacity 2 `
  --auto-pause-delay 60 `
  --min-capacity 0.5

# 3. Configure firewall rules
Write-Host "🔒 Configuring firewall rules..." -ForegroundColor Yellow

# Allow Azure services
az sql server firewall-rule create `
  --resource-group $resourceGroup `
  --server $serverName `
  --name "AllowAzureServices" `
  --start-ip-address 0.0.0.0 `
  --end-ip-address 0.0.0.0

# Allow your current IP (for management)
$myIp = (Invoke-RestMethod -Uri "https://ipinfo.io/ip").Trim()
az sql server firewall-rule create `
  --resource-group $resourceGroup `
  --server $serverName `
  --name "AllowMyIP" `
  --start-ip-address $myIp `
  --end-ip-address $myIp

# 4. Create Redis Cache for real-time data
Write-Host "⚡ Creating Redis Cache..." -ForegroundColor Yellow
az redis create `
  --resource-group $resourceGroup `
  --name "rsi-trading-cache" `
  --location $location `
  --sku Basic `
  --vm-size c0

# 5. Get connection strings
Write-Host "🔗 Getting connection strings..." -ForegroundColor Yellow

$sqlConnectionString = az sql db show-connection-string `
  --server $serverName `
  --name $databaseName `
  --client ado.net `
  --output tsv

# Replace placeholders with actual values
$sqlConnectionString = $sqlConnectionString.Replace("<username>", $adminUser)
$sqlConnectionString = $sqlConnectionString.Replace("<password>", $adminPassword)

$redisConnectionString = az redis show-connection-string `
  --resource-group $resourceGroup `
  --name "rsi-trading-cache" `
  --query primaryConnectionString `
  --output tsv

Write-Host "✅ Azure SQL Database setup completed!" -ForegroundColor Green
Write-Host ""
Write-Host "📋 Connection Details:" -ForegroundColor Cyan
Write-Host "SQL Server: $serverName.database.windows.net" -ForegroundColor White
Write-Host "Database: $databaseName" -ForegroundColor White
Write-Host "SQL Connection String:" -ForegroundColor White
Write-Host $sqlConnectionString -ForegroundColor Gray
Write-Host ""
Write-Host "Redis Connection String:" -ForegroundColor White
Write-Host $redisConnectionString -ForegroundColor Gray
Write-Host ""

# 6. Update App Service settings
Write-Host "⚙️ Updating App Service settings..." -ForegroundColor Yellow
az webapp config appsettings set `
  --resource-group $resourceGroup `
  --name "rsibot" `
  --settings `
    "DATABASE_URL=$sqlConnectionString" `
    "REDIS_URL=$redisConnectionString" `
    "DATABASE_TYPE=sqlserver"

Write-Host "🎉 All done! Your RSI Trading System now has Azure SQL Database!" -ForegroundColor Green
Write-Host ""
Write-Host "Next steps:" -ForegroundColor Yellow
Write-Host "1. Run the database schema script (init_azure_sql.sql)" -ForegroundColor White
Write-Host "2. Update your application code to use SQL Server" -ForegroundColor White
Write-Host "3. Deploy the updated application" -ForegroundColor White