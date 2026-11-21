---
updatedAt: 2026-08-27T09:52:17.000Z
agentTools:
  projectIndex: https://developer.unipile.com/v2.0/llms.txt
---

# Delete a Webhook Endpoint

Deletes a webhook endpoint by ID.

# OpenAPI definition

```json
{
  "openapi": "3.1.0",
  "info": {
    "title": "Unipile API",
    "description": "Unified API for messaging, calendars, emails and socials.",
    "version": "2.73.0",
    "contact": {
      "name": "Unipile",
      "url": "https://www.unipile.com/contact-us/"
    }
  },
  "servers": [
    {
      "url": "https://api.unipile.com"
    }
  ],
  "security": [
    {
      "apiKey": []
    }
  ],
  "tags": [
    {
      "name": "Webhooks",
      "description": "Webhooks management"
    }
  ],
  "paths": {
    "/v2/webhooks/endpoints/{id}": {
      "delete": {
        "operationId": "deleteWebhookEndpoint",
        "summary": "Delete a Webhook Endpoint",
        "tags": [
          "Webhooks"
        ],
        "description": "Deletes a webhook endpoint by ID.",
        "parameters": [
          {
            "schema": {
              "type": "string",
              "pattern": "^we_(.*)$"
            },
            "in": "path",
            "name": "id",
            "required": true,
            "description": "The ID of the Webhook Endpoint to delete."
          }
        ],
        "x-samples-languages": [
          "node",
          "python",
          "curl"
        ],
        "x-code-samples": [
          {
            "name": "Delete webhook endpoint",
            "language": "node",
            "install": "npm install unipile",
            "code": "import { UnipileWebhooks } from 'unipile';\n\nconst ACCOUNT_ID = 'acc_123456789';\n\nconst unipileWebhooks = new UnipileWebhooks({ key: 'YOUR_API_KEY' });\n\nconst { data } = await unipileWebhooks.deleteWebhookEndpoint(\n  {\n    path: {\n      id: 'we_123456789',\n    },\n  }\n);"
          },
          {
            "name": "Delete webhook endpoint",
            "language": "python",
            "install": "pip install git+https://github.com/unipile/unipile-python.git",
            "code": "import unipile\n\nACCOUNT_ID = \"acc_123456789\"\n\nconfiguration = unipile.Configuration()\nconfiguration.api_key[\"apiKey\"] = \"YOUR_API_KEY\"\n\nwith unipile.ApiClient(configuration) as api_client:\n    webhooks_api = unipile.WebhooksApi(api_client)\n\nresponse = webhooks_api.delete_webhook_endpoint(\n    'we_123456789'\n)"
          }
        ],
        "responses": {
          "200": {
            "description": "Default Response",
            "content": {
              "application/json": {
                "schema": {
                  "type": "object",
                  "required": [
                    "success"
                  ],
                  "properties": {
                    "success": {
                      "type": "boolean"
                    }
                  }
                }
              }
            }
          }
        }
      }
    }
  },
  "components": {
    "securitySchemes": {
      "apiKey": {
        "type": "apiKey",
        "in": "header",
        "name": "X-API-KEY"
      }
    }
  }
}
```