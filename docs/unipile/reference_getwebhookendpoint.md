---
updatedAt: 2026-08-27T09:52:17.000Z
agentTools:
  projectIndex: https://developer.unipile.com/v2.0/llms.txt
---

# Get a Webhook Endpoint

Retrieves a webhook endpoint by ID.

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
      "get": {
        "operationId": "getWebhookEndpoint",
        "summary": "Get a Webhook Endpoint",
        "tags": [
          "Webhooks"
        ],
        "description": "Retrieves a webhook endpoint by ID.",
        "parameters": [
          {
            "schema": {
              "type": "string",
              "pattern": "^we_(.*)$"
            },
            "in": "path",
            "name": "id",
            "required": true,
            "description": "The ID of the Webhook Endpoint to retrieve."
          }
        ],
        "x-samples-languages": [
          "node",
          "python",
          "curl"
        ],
        "x-code-samples": [
          {
            "name": "Get webhook endpoint",
            "language": "node",
            "install": "npm install unipile",
            "code": "import { UnipileWebhooks } from 'unipile';\n\nconst ACCOUNT_ID = 'acc_123456789';\n\nconst unipileWebhooks = new UnipileWebhooks({ key: 'YOUR_API_KEY' });\n\nconst { data } = await unipileWebhooks.getWebhookEndpoint(\n  {\n    path: {\n      id: 'we_123456789',\n    },\n  }\n);"
          },
          {
            "name": "Get webhook endpoint",
            "language": "python",
            "install": "pip install git+https://github.com/unipile/unipile-python.git",
            "code": "import unipile\n\nACCOUNT_ID = \"acc_123456789\"\n\nconfiguration = unipile.Configuration()\nconfiguration.api_key[\"apiKey\"] = \"YOUR_API_KEY\"\n\nwith unipile.ApiClient(configuration) as api_client:\n    webhooks_api = unipile.WebhooksApi(api_client)\n\nresponse = webhooks_api.get_webhook_endpoint(\n    'we_123456789'\n)"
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
                    "enabled",
                    "description",
                    "url",
                    "trigger_events",
                    "secret",
                    "object",
                    "id",
                    "application_id",
                    "account_ids",
                    "account_targets"
                  ],
                  "properties": {
                    "enabled": {
                      "type": "boolean"
                    },
                    "description": {
                      "anyOf": [
                        {
                          "type": "string"
                        },
                        {
                          "type": "null"
                        }
                      ]
                    },
                    "url": {
                      "type": "string"
                    },
                    "trigger_events": {
                      "type": "array",
                      "items": {
                        "type": "string",
                        "enum": [
                          "account.status.disconnected",
                          "account.status.running",
                          "account.status.errored",
                          "account.status.degraded",
                          "account.status.partial",
                          "account.locked",
                          "account.unlocked",
                          "account.add",
                          "account.reconnect",
                          "account.remove",
                          "account.initial_sync.running",
                          "account.initial_sync.failed",
                          "account.initial_sync.completed",
                          "message.new",
                          "message.update",
                          "message.delete",
                          "message.receipt.read",
                          "message.receipt.delivery",
                          "message.reaction.new",
                          "message.reaction.delete",
                          "chat.delete",
                          "chat.update",
                          "email.new",
                          "email.new.bounce",
                          "email.update",
                          "email.delete",
                          "email.draft.new",
                          "email.draft.delete",
                          "email.folder.create",
                          "email.folder.update",
                          "email.folder.delete",
                          "calendar.create",
                          "calendar.update",
                          "calendar.delete",
                          "calendar.event.new",
                          "calendar.event.update",
                          "calendar.event.delete",
                          "tracking.open",
                          "tracking.click",
                          "relation.new",
                          "follower.new",
                          "blocked.new"
                        ]
                      }
                    },
                    "secret": {
                      "maxLength": 36,
                      "type": "string"
                    },
                    "object": {
                      "type": "string",
                      "enum": [
                        "WebhookEndpoint"
                      ]
                    },
                    "id": {
                      "type": "string",
                      "pattern": "^we_(.*)$"
                    },
                    "application_id": {
                      "type": "string",
                      "pattern": "^app_(.*)$"
                    },
                    "account_ids": {
                      "type": "array",
                      "items": {
                        "type": "string",
                        "pattern": "^acc_(.*)$"
                      }
                    },
                    "account_targets": {
                      "type": "array",
                      "items": {
                        "type": "object",
                        "required": [
                          "account_name",
                          "account_provider",
                          "object",
                          "id",
                          "status"
                        ],
                        "properties": {
                          "account_name": {
                            "anyOf": [
                              {
                                "maxLength": 255,
                                "type": "string"
                              },
                              {
                                "type": "null"
                              }
                            ]
                          },
                          "account_provider": {
                            "description": "The provider's of the Account.\n    - `mock` is mock.\n    - `whatsapp` is WhatsApp.\n    - `linkedin` is LinkedIn.\n    - `instagram` is Instagram.\n    - `facebook` is Facebook.\n    - `google` is Google.\n    - `outlook` is Outlook.\n    - `telegram` is Telegram.\n    - `imap` is IMAP.",
                            "type": "string",
                            "enum": [
                              "mock",
                              "whatsapp",
                              "linkedin",
                              "google",
                              "outlook",
                              "imap",
                              "telegram",
                              "instagram",
                              "facebook"
                            ]
                          },
                          "object": {
                            "type": "string",
                            "enum": [
                              "WebhookEndpointAccountTarget"
                            ]
                          },
                          "id": {
                            "type": "string",
                            "pattern": "^acc_(.*)$"
                          },
                          "status": {
                            "type": "string",
                            "enum": [
                              "active",
                              "deleted"
                            ]
                          }
                        }
                      }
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