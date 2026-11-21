---
updatedAt: 2026-08-27T09:52:17.000Z
agentTools:
  projectIndex: https://developer.unipile.com/v2.0/llms.txt
---

# List all Webhook Conversations

Returns a list of all Webhook Conversations associated with the current Application. The conversations are returned sorted by their creation date, with the most recent appearing first.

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
    "/v2/webhooks/conversations/": {
      "get": {
        "operationId": "listWebhookConversations",
        "summary": "List all Webhook Conversations",
        "tags": [
          "Webhooks"
        ],
        "description": "Returns a list of all Webhook Conversations associated with the current Application. The conversations are returned sorted by their creation date, with the most recent appearing first.",
        "parameters": [
          {
            "schema": {
              "type": "string",
              "pattern": "^we_(.*)$"
            },
            "in": "query",
            "name": "endpoint_id",
            "required": true,
            "description": "Filter to return only conversations for the given endpoint."
          },
          {
            "schema": {
              "type": "string",
              "pattern": "^evt_(.*)$"
            },
            "in": "query",
            "name": "event_id",
            "required": false,
            "description": "Filter to return only conversations for the given event."
          },
          {
            "schema": {
              "type": "string",
              "pattern": "^acc_(.*)$"
            },
            "in": "query",
            "name": "account_id",
            "required": false,
            "description": "Filter to return only conversations for events from the given account."
          },
          {
            "schema": {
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
            },
            "in": "query",
            "name": "event_type",
            "required": false,
            "description": "Filter to return only conversations for events of the given type."
          },
          {
            "schema": {
              "type": "string",
              "enum": [
                "success",
                "failed"
              ]
            },
            "in": "query",
            "name": "status",
            "required": false,
            "description": "The delivery status of an event, based on its latest delivery attempt to the endpoint. `success` means the endpoint returned a 2xx HTTP status; `failed` means it returned another status or did not respond."
          },
          {
            "schema": {
              "format": "date-time",
              "type": "string"
            },
            "in": "query",
            "name": "created_after",
            "required": false,
            "description": "Filter to return only conversations created at or after the given date and time, in ISO 8601 format."
          },
          {
            "schema": {
              "format": "date-time",
              "type": "string"
            },
            "in": "query",
            "name": "created_before",
            "required": false,
            "description": "Filter to return only conversations created before the given date and time, in ISO 8601 format."
          },
          {
            "schema": {
              "type": "string"
            },
            "in": "query",
            "name": "offset",
            "required": false,
            "description": "An offset used for pagination."
          },
          {
            "schema": {
              "type": "string"
            },
            "in": "query",
            "name": "limit",
            "required": false,
            "description": "A limit used for pagination."
          }
        ],
        "x-samples-languages": [
          "node",
          "python",
          "curl"
        ],
        "x-code-samples": [
          {
            "name": "List webhook conversations",
            "language": "node",
            "install": "npm install unipile",
            "code": "import { UnipileWebhooks } from 'unipile';\n\nconst ACCOUNT_ID = 'acc_123456789';\n\nconst unipileWebhooks = new UnipileWebhooks({ key: 'YOUR_API_KEY' });\n\nconst { data } = await unipileWebhooks.listWebhookConversations(\n  {\n    query: {\n      endpoint_id: 'we_123456789',\n    },\n  }\n);"
          },
          {
            "name": "List webhook conversations",
            "language": "python",
            "install": "pip install git+https://github.com/unipile/unipile-python.git",
            "code": "import unipile\n\nACCOUNT_ID = \"acc_123456789\"\n\nconfiguration = unipile.Configuration()\nconfiguration.api_key[\"apiKey\"] = \"YOUR_API_KEY\"\n\nwith unipile.ApiClient(configuration) as api_client:\n    webhooks_api = unipile.WebhooksApi(api_client)\n\nresponse = webhooks_api.list_webhook_conversations(\n    'we_123456789'\n)"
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
                    "object",
                    "data",
                    "has_more"
                  ],
                  "properties": {
                    "object": {
                      "type": "string",
                      "enum": [
                        "WebhookConversations"
                      ]
                    },
                    "data": {
                      "type": "array",
                      "items": {
                        "type": "object",
                        "required": [
                          "first_attempt",
                          "event_type",
                          "created_at",
                          "http_status",
                          "endpoint_url",
                          "response_body",
                          "latency_ms",
                          "response_time_ms",
                          "object",
                          "id",
                          "endpoint_id",
                          "event_id"
                        ],
                        "properties": {
                          "first_attempt": {
                            "description": "Whether this delivery was the first attempt to send the webhook. `false` indicates a retry.",
                            "type": "boolean"
                          },
                          "event_type": {
                            "description": "The type of the event that was delivered.",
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
                          },
                          "created_at": {
                            "description": "The date and time at which the delivery attempt was made, in ISO 8601 format.",
                            "type": "string"
                          },
                          "http_status": {
                            "description": "The HTTP status code returned by the endpoint.",
                            "anyOf": [
                              {
                                "type": "integer"
                              },
                              {
                                "type": "null"
                              }
                            ]
                          },
                          "endpoint_url": {
                            "description": "The URL the webhook was delivered to.",
                            "type": "string"
                          },
                          "response_body": {
                            "description": "The body of the HTTP response returned by the endpoint.",
                            "anyOf": [
                              {
                                "type": "string"
                              },
                              {
                                "type": "null"
                              }
                            ]
                          },
                          "latency_ms": {
                            "description": "The time between the event occurrence and this delivery attempt, in milliseconds.",
                            "anyOf": [
                              {
                                "type": "integer"
                              },
                              {
                                "type": "null"
                              }
                            ]
                          },
                          "response_time_ms": {
                            "description": "The response time of the webhook endpoint for this delivery attempt, in milliseconds.",
                            "anyOf": [
                              {
                                "type": "integer"
                              },
                              {
                                "type": "null"
                              }
                            ]
                          },
                          "object": {
                            "description": "The type of the returned object.",
                            "type": "string",
                            "enum": [
                              "WebhookConversation"
                            ]
                          },
                          "id": {
                            "description": "Unique identifier of the webhook conversation.",
                            "type": "string",
                            "pattern": "^wc_(.*)$"
                          },
                          "endpoint_id": {
                            "description": "Unique identifier of the webhook endpoint the event was delivered to.",
                            "type": "string",
                            "pattern": "^we_(.*)$"
                          },
                          "event_id": {
                            "description": "Unique identifier of the event that was delivered.",
                            "type": "string",
                            "pattern": "^evt_(.*)$"
                          }
                        }
                      }
                    },
                    "has_more": {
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