---
updatedAt: 2026-10-08T07:32:45.000Z
agentTools:
  projectIndex: https://developer.unipile.com/v2.0/llms.txt
---

# Replay a Webhook Event

Queues a new delivery of a stored event to all currently enabled endpoints listening to this event and matching its account, even after successful delivery. Uses the original event ID and payload, with the current endpoint URL and secret. An optional endpoint_id targets one original endpoint. Deliveries use the normal automatic retries and appear in webhook conversations. Returns 202 when queued; delivery happens asynchronously.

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
    "/v2/webhooks/events/{id}/replay": {
      "post": {
        "operationId": "replayWebhookEvent",
        "summary": "Replay a Webhook Event",
        "tags": [
          "Webhooks"
        ],
        "description": "Queues a new delivery of a stored event to all currently enabled endpoints listening to this event and matching its account, even after successful delivery. Uses the original event ID and payload, with the current endpoint URL and secret. An optional endpoint_id targets one original endpoint. Deliveries use the normal automatic retries and appear in webhook conversations. Returns 202 when queued; delivery happens asynchronously.",
        "parameters": [
          {
            "schema": {
              "type": "string",
              "pattern": "^we_(.*)$"
            },
            "in": "query",
            "name": "endpoint_id",
            "required": false,
            "description": "Replay only to this original endpoint. Omit to replay to all currently enabled endpoints listening to this event and matching its account."
          },
          {
            "schema": {
              "type": "string",
              "pattern": "^evt_(.*)$"
            },
            "in": "path",
            "name": "id",
            "required": true
          }
        ],
        "responses": {
          "202": {
            "description": "Default Response",
            "content": {
              "application/json": {
                "schema": {
                  "type": "object",
                  "required": [
                    "object",
                    "event_id",
                    "endpoint_ids"
                  ],
                  "properties": {
                    "object": {
                      "type": "string",
                      "enum": [
                        "EventReplay"
                      ]
                    },
                    "event_id": {
                      "type": "string",
                      "pattern": "^evt_(.*)$"
                    },
                    "endpoint_ids": {
                      "type": "array",
                      "items": {
                        "type": "string",
                        "pattern": "^we_(.*)$"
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