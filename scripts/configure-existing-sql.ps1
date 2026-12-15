# Update Azure App Service with your SQL Database connection
# Run this in PowerShell/Azure CLI

$resourceGroup = "rg-rsi-trading"  # Update if different
$webAppName = "rsibot"
$sqlConnectionString = "Server=tcp:dealhuntsqlserver.database.windows.net,1433;Initial Catalog=dealhuntsql;Persist Security Info=False;User ID=dealhuntdb;Password=<your-password>;MultipleActiveResultSets=False;Encrypt=True;TrustServerCertificate=False;Connection Timeout=30"

Write-Host "🔗 Updating RSI Bot with your SQL Database connection..." -ForegroundColor Green

# Update the app settings
az webapp config appsettings set `
  --resource-group $resourceGroup `
  --name $webAppName `
  --settings `
    "DATABASE_URL=$sqlConnectionString" `
    "DATABASE_TYPE=sqlserver" `
    "SQL_SERVER=dealhuntsqlserver.database.windows.net" `
    "SQL_DATABASE=dealhuntsql" `
    "SQL_USER=dealhuntdb"

Write-Host "✅ App Service updated with SQL Database settings!" -ForegroundColor Green
Write-Host ""
Write-Host "📋 Configuration Applied:" -ForegroundColor Cyan
Write-Host "Database Server: dealhuntsqlserver.database.windows.net" -ForegroundColor White
Write-Host "Database Name: dealhuntsql" -ForegroundColor White
Write-Host "Database User: dealhuntdb" -ForegroundColor White
Write-Host "Database Type: SQL Server" -ForegroundColor White