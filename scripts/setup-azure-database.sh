# Azure Database Configuration for RSI Trading System

# 1. Create Azure Database for PostgreSQL
az postgres flexible-server create \
  --resource-group rg-rsi-trading \
  --name rsi-trading-db \
  --location eastus \
  --admin-user rsitrading \
  --admin-password YourSecurePassword123! \
  --sku-name Standard_B1ms \
  --tier Burstable \
  --version 15

# 2. Create database
az postgres flexible-server db create \
  --resource-group rg-rsi-trading \
  --server-name rsi-trading-db \
  --database-name rsitrading

# 3. Configure firewall (allow Azure services)
az postgres flexible-server firewall-rule create \
  --resource-group rg-rsi-trading \
  --name rsi-trading-db \
  --rule-name AllowAzureServices \
  --start-ip-address 0.0.0.0 \
  --end-ip-address 0.0.0.0

# 4. Create Redis Cache
az redis create \
  --resource-group rg-rsi-trading \
  --name rsi-trading-cache \
  --location eastus \
  --sku Basic \
  --vm-size c0

# 5. Update App Service settings
az webapp config appsettings set \
  --resource-group rg-rsi-trading \
  --name rsibot \
  --settings \
    DATABASE_URL="postgresql://rsitrading:YourSecurePassword123!@rsi-trading-db.postgres.database.azure.com:5432/rsitrading?sslmode=require" \
    REDIS_URL="redis://rsi-trading-cache.redis.cache.windows.net:6380,password=YourRedisKey,ssl=True,abortConnect=False"