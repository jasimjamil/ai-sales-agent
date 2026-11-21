---
updatedAt: 2026-04-24T15:33:11.000Z
agentTools:
  projectIndex: https://developer.unipile.com/v2.0/llms.txt
---

# Search locations

Return a list of Instagram locations. Use `latitude` and `longitude` to orient search query results by influencing their relevance ranking. When a search query is performed, locations that are considered most relevant in relation to the provided geographic coordinates are prioritized in the results. This can be used to tag a Post with a location.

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
      "name": "Instagram",
      "description": "Specific Instagram methods"
    }
  ],
  "paths": {
    "/v2/{account_id}/instagram/search/locations": {
      "get": {
        "operationId": "searchLocations",
        "summary": "Search locations",
        "tags": [
          "Instagram"
        ],
        "description": "Return a list of Instagram locations. Use `latitude` and `longitude` to orient search query results by influencing their relevance ranking. When a search query is performed, locations that are considered most relevant in relation to the provided geographic coordinates are prioritized in the results. This can be used to tag a Post with a location.",
        "parameters": [
          {
            "schema": {
              "example": 48.8566,
              "type": "number"
            },
            "in": "query",
            "name": "latitude",
            "required": false,
            "description": "The latitude coordinate to orient search query results by influencing their relevance ranking."
          },
          {
            "schema": {
              "example": 2.3522,
              "type": "number"
            },
            "in": "query",
            "name": "longitude",
            "required": false,
            "description": "The longitude coordinate to orient search query results by influencing their relevance ranking."
          },
          {
            "schema": {
              "example": "Paris",
              "type": "string"
            },
            "in": "query",
            "name": "search_query",
            "required": false,
            "description": "The search query to filter locations by name."
          },
          {
            "schema": {
              "type": "string",
              "pattern": "^acc_(.*)$"
            },
            "in": "path",
            "name": "account_id",
            "required": true,
            "description": "ID of the Account (acc_xxx) to call the method on behalf of."
          }
        ],
        "x-samples-languages": [
          "node",
          "python",
          "curl"
        ],
        "x-code-samples": [
          {
            "name": "Search locations",
            "language": "node",
            "install": "npm install unipile",
            "code": "import { UnipileInstagram } from 'unipile';\n\nconst ACCOUNT_ID = 'acc_123456789';\n\nconst unipileInstagram = new UnipileInstagram({ key: 'YOUR_API_KEY' });\n\nconst { data } = await unipileInstagram.searchLocations(\n  {\n    path: {\n      account_id: ACCOUNT_ID,\n    },\n  }\n);"
          },
          {
            "name": "Search locations",
            "language": "python",
            "install": "pip install git+https://github.com/unipile/unipile-python.git",
            "code": "import unipile\n\nACCOUNT_ID = \"acc_123456789\"\n\nconfiguration = unipile.Configuration()\nconfiguration.api_key[\"apiKey\"] = \"YOUR_API_KEY\"\n\nwith unipile.ApiClient(configuration) as api_client:\n    instagram_api = unipile.InstagramApi(api_client)\n\nresponse = instagram_api.search_locations(\n    ACCOUNT_ID\n)"
          }
        ],
        "responses": {
          "200": {
            "description": "Default Response",
            "content": {
              "application/json": {
                "schema": {
                  "type": "array",
                  "items": {
                    "type": "object",
                    "required": [
                      "object",
                      "id",
                      "source",
                      "name"
                    ],
                    "properties": {
                      "object": {
                        "type": "string",
                        "enum": [
                          "InstagramLocation"
                        ]
                      },
                      "id": {
                        "description": "The unique identifier of the Instagram location.",
                        "type": "string"
                      },
                      "source": {
                        "description": "The source provider of the location.",
                        "type": "string"
                      },
                      "name": {
                        "description": "The name of the location.",
                        "type": "string"
                      },
                      "address": {
                        "description": "The street address of the location.",
                        "type": "string"
                      },
                      "latitude": {
                        "description": "The latitude coordinate of the location.",
                        "type": "number"
                      },
                      "longitude": {
                        "description": "The longitude coordinate of the location.",
                        "type": "number"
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