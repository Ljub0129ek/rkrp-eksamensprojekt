// DESIGN. Ikke kørt og ikke prøvet mod en rigtig Azure-konto.
// Skabelon til produktion: Container Apps for API'et og MySQL Flexible Server til data.
// Brug: se infra/README.md

@description('Navn der bruges som start på alle ressourcer')
param navn string = 'rkrp-jin'

param location string = resourceGroup().location

@description('Image fra ghcr.io, fx ghcr.io/ljub0129ek/rkrp-eksamensprojekt')
param imageNavn string

@description('Tag på image, fx commit-sha. Rollback = deploy et ældre tag')
param imageTag string

@secure()
param dbPassword string

@secure()
@description('API-nøgler på formen klient:nøgle,klient2:nøgle2')
param apiKeys string

param dbUser string = 'app'
param dbNavn string = 'journey_impact'

resource logs 'Microsoft.OperationalInsights/workspaces@2023-09-01' = {
  name: '${navn}-logs'
  location: location
  properties: {
    sku: { name: 'PerGB2018' }
    retentionInDays: 30
  }
}

resource miljoe 'Microsoft.App/managedEnvironments@2024-03-01' = {
  name: '${navn}-miljoe'
  location: location
  properties: {
    appLogsConfiguration: {
      destination: 'log-analytics'
      logAnalyticsConfiguration: {
        customerId: logs.properties.customerId
        sharedKey: logs.listKeys().primarySharedKey
      }
    }
  }
}

resource mysql 'Microsoft.DBforMySQL/flexibleServers@2023-12-30' = {
  name: '${navn}-mysql'
  location: location
  sku: {
    name: 'Standard_B1ms'
    tier: 'Burstable'
  }
  properties: {
    version: '8.0.21'
    administratorLogin: dbUser
    administratorLoginPassword: dbPassword
    storage: { storageSizeGB: 20 }
    backup: { backupRetentionDays: 7 }
  }
}

resource database 'Microsoft.DBforMySQL/flexibleServers/databases@2023-12-30' = {
  parent: mysql
  name: dbNavn
  properties: {
    charset: 'utf8mb4'
    collation: 'utf8mb4_0900_ai_ci'
  }
}

// Forenkling: åben for Azure-tjenester. I rigtig drift bruges privat netværk.
resource firewall 'Microsoft.DBforMySQL/flexibleServers/firewallRules@2023-12-30' = {
  parent: mysql
  name: 'tillad-azure-tjenester'
  properties: {
    startIpAddress: '0.0.0.0'
    endIpAddress: '0.0.0.0'
  }
}

resource api 'Microsoft.App/containerApps@2024-03-01' = {
  name: '${navn}-api'
  location: location
  properties: {
    managedEnvironmentId: miljoe.id
    configuration: {
      ingress: {
        external: true
        targetPort: 8000
      }
      secrets: [
        { name: 'db-password', value: dbPassword }
        { name: 'api-keys', value: apiKeys }
      ]
    }
    template: {
      containers: [
        {
          name: 'api'
          image: '${imageNavn}:${imageTag}'
          resources: {
            cpu: json('0.5')
            memory: '1Gi'
          }
          env: [
            { name: 'DB_HOST', value: mysql.properties.fullyQualifiedDomainName }
            { name: 'DB_PORT', value: '3306' }
            { name: 'DB_NAME', value: dbNavn }
            { name: 'DB_USER', value: dbUser }
            { name: 'DB_PASSWORD', secretRef: 'db-password' } // pragma: allowlist secret
            { name: 'API_KEYS', secretRef: 'api-keys' } // pragma: allowlist secret
            { name: 'ML_ENABLED', value: 'true' }
          ]
          probes: [
            {
              type: 'Liveness'
              httpGet: { path: '/health', port: 8000 }
            }
          ]
        }
      ]
      scale: {
        minReplicas: 1
        maxReplicas: 1 // rate limit ligger i hukommelsen, så der må kun være én
      }
    }
  }
}

output apiAdresse string = 'https://${api.properties.configuration.ingress.fqdn}'
