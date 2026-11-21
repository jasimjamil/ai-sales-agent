---
updatedAt: 2026-10-29T10:35:00.000Z
agentTools:
  projectIndex: https://developer.unipile.com/v2.0/llms.txt
---

# Synchronize an Account

Request a full history synchronization for an Account, including after an earlier synchronization completed. Currently supported for WhatsApp accounts. The response confirms that the request was sent; completion is asynchronous and the history returned depends on the provider. An active synchronization prevents another request until it completes or an error is detected.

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
      "name": "Accounts",
      "description": "Accounts management"
    }
  ],
  "paths": {
    "/v2/accounts/{account_id}/sync": {
      "post": {
        "operationId": "syncAccount",
        "summary": "Synchronize an Account",
        "tags": [
          "Accounts"
        ],
        "description": "Request a full history synchronization for an Account, including after an earlier synchronization completed. Currently supported for WhatsApp accounts. The response confirms that the request was sent; completion is asynchronous and the history returned depends on the provider. An active synchronization prevents another request until it completes or an error is detected.",
        "parameters": [
          {
            "schema": {
              "type": "string",
              "pattern": "^acc_(.*)$"
            },
            "in": "path",
            "name": "account_id",
            "required": true,
            "description": "The ID of the Account to synchronize."
          }
        ],
        "responses": {
          "202": {
            "description": "Confirmation that a full history synchronization was requested. Completion is asynchronous.",
            "content": {
              "application/json": {
                "schema": {
                  "description": "Confirmation that a full history synchronization was requested. Completion is asynchronous.",
                  "type": "object",
                  "required": [
                    "object",
                    "request_id"
                  ],
                  "properties": {
                    "object": {
                      "description": "Object type identifier, always \"AccountSyncRequested\".",
                      "type": "string",
                      "enum": [
                        "AccountSyncRequested"
                      ]
                    },
                    "request_id": {
                      "description": "Identifier of the history synchronization request sent to the provider.",
                      "type": "string"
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