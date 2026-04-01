// MVP Summit Feedback — Azure Infrastructure
// Provisions: Cosmos DB (serverless), Speech Services, Static Web App,
//             Application Insights + Log Analytics

@description('Base name used to derive resource names')
param appName string

@description('Azure region for all resources')
param location string = resourceGroup().location

@description('Cosmos DB database name')
param cosmosDbName string = 'mvp-summit-feedback'

@description('Azure Speech Services pricing tier')
@allowed(['F0', 'S0'])
param speechSku string = 'S0'

@description('Azure Static Web App pricing tier')
@allowed(['Free', 'Standard'])
param staticWebAppSku string = 'Free'

// ---------------------------------------------------------------------------
// Naming
// ---------------------------------------------------------------------------

var cosmosAccountName = '${appName}-cosmos'
var speechAccountName = '${appName}-speech'
var staticWebAppName = '${appName}-swa'
var logAnalyticsName = '${appName}-logs'
var appInsightsName = '${appName}-insights'

// ---------------------------------------------------------------------------
// Log Analytics Workspace (required by Application Insights)
// ---------------------------------------------------------------------------

resource logAnalytics 'Microsoft.OperationalInsights/workspaces@2023-09-01' = {
  name: logAnalyticsName
  location: location
  properties: {
    sku: {
      name: 'PerGB2018'
    }
    retentionInDays: 30
  }
}

// ---------------------------------------------------------------------------
// Application Insights
// ---------------------------------------------------------------------------

resource appInsights 'Microsoft.Insights/components@2020-02-02' = {
  name: appInsightsName
  location: location
  kind: 'web'
  properties: {
    Application_Type: 'web'
    WorkspaceResourceId: logAnalytics.id
  }
}

// ---------------------------------------------------------------------------
// Cosmos DB Account (Serverless)
// ---------------------------------------------------------------------------

resource cosmosAccount 'Microsoft.DocumentDB/databaseAccounts@2023-11-15' = {
  name: cosmosAccountName
  location: location
  kind: 'GlobalDocumentDB'
  properties: {
    databaseAccountOfferType: 'Standard'
    capabilities: [
      { name: 'EnableServerless' }
    ]
    locations: [
      {
        locationName: location
        failoverPriority: 0
      }
    ]
    consistencyPolicy: {
      defaultConsistencyLevel: 'Session'
    }
  }
}

// ---------------------------------------------------------------------------
// Cosmos DB Database
// ---------------------------------------------------------------------------

resource cosmosDatabase 'Microsoft.DocumentDB/databaseAccounts/sqlDatabases@2023-11-15' = {
  parent: cosmosAccount
  name: cosmosDbName
  properties: {
    resource: {
      id: cosmosDbName
    }
  }
}

// ---------------------------------------------------------------------------
// Cosmos DB Containers
// ---------------------------------------------------------------------------

resource topicsContainer 'Microsoft.DocumentDB/databaseAccounts/sqlDatabases/containers@2023-11-15' = {
  parent: cosmosDatabase
  name: 'topics'
  properties: {
    resource: {
      id: 'topics'
      partitionKey: {
        paths: ['/category']
        kind: 'Hash'
      }
    }
  }
}

resource feedbackContainer 'Microsoft.DocumentDB/databaseAccounts/sqlDatabases/containers@2023-11-15' = {
  parent: cosmosDatabase
  name: 'feedback'
  properties: {
    resource: {
      id: 'feedback'
      partitionKey: {
        paths: ['/topic_id']
        kind: 'Hash'
      }
    }
  }
}

// ---------------------------------------------------------------------------
// Azure Speech Services
// ---------------------------------------------------------------------------

resource speechAccount 'Microsoft.CognitiveServices/accounts@2023-10-01-preview' = {
  name: speechAccountName
  location: location
  kind: 'SpeechServices'
  sku: {
    name: speechSku
  }
  properties: {}
}

// ---------------------------------------------------------------------------
// Azure Static Web App
// ---------------------------------------------------------------------------

resource staticWebApp 'Microsoft.Web/staticSites@2022-09-01' = {
  name: staticWebAppName
  location: location
  sku: {
    name: staticWebAppSku
    tier: staticWebAppSku
  }
  properties: {}
}

// ---------------------------------------------------------------------------
// Outputs
// ---------------------------------------------------------------------------

// NOTE: The following outputs include sensitive values (keys) which are needed
// for configuring SWA app settings after deployment. The Bicep linter warns
// about this — it is intentional. Alternatively, retrieve keys manually:
//   az cosmosdb keys list --name <account> --resource-group <rg>
//   az cognitiveservices account keys list --name <account> --resource-group <rg>

@description('Cosmos DB account endpoint')
output cosmosEndpoint string = cosmosAccount.properties.documentEndpoint

@description('Cosmos DB account primary key')
output cosmosKey string = cosmosAccount.listKeys().primaryMasterKey

@description('Cosmos DB database name')
output cosmosDatabaseName string = cosmosDbName

@description('Azure Speech Services key')
output speechKey string = speechAccount.listKeys().key1

@description('Azure Speech Services region')
output speechRegion string = location

@description('Static Web App name')
output staticWebAppName string = staticWebApp.name

@description('Static Web App default hostname')
output staticWebAppHostname string = staticWebApp.properties.defaultHostname

@description('Application Insights instrumentation key')
output appInsightsInstrumentationKey string = appInsights.properties.InstrumentationKey
