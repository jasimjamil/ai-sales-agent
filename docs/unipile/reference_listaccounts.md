---
updatedAt: 2026-08-27T09:52:17.000Z
agentTools:
  projectIndex: https://developer.unipile.com/v2.0/llms.txt
---

# List all Accounts

Returns the Accounts accessible to the API Key in the current Application. Use `account_scope_id` with a Scope ID to return Accounts assigned to that Scope, or `none` to return Accounts without a Scope. Accounts are sorted alphabetically by `name`.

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
    "/v2/accounts/": {
      "get": {
        "operationId": "listAccounts",
        "summary": "List all Accounts",
        "tags": [
          "Accounts"
        ],
        "description": "Returns the Accounts accessible to the API Key in the current Application. Use `account_scope_id` with a Scope ID to return Accounts assigned to that Scope, or `none` to return Accounts without a Scope. Accounts are sorted alphabetically by `name`.",
        "parameters": [
          {
            "schema": {
              "anyOf": [
                {
                  "type": "string",
                  "pattern": "^scope_(.*)$"
                },
                {
                  "type": "string",
                  "enum": [
                    "none"
                  ]
                }
              ]
            },
            "in": "query",
            "name": "account_scope_id",
            "required": false,
            "description": "Filter Accounts by Scope ID, or use `none` to return Accounts without a Scope."
          },
          {
            "schema": {
              "type": "string",
              "enum": [
                "running",
                "errored",
                "disconnected",
                "degraded",
                "partial"
              ]
            },
            "in": "query",
            "name": "status",
            "required": false,
            "description": "Filter to return only accounts of the given status."
          },
          {
            "schema": {
              "type": "string",
              "enum": [
                "linkedin",
                "mock",
                "whatsapp",
                "google",
                "outlook",
                "imap",
                "telegram",
                "instagram",
                "facebook"
              ]
            },
            "in": "query",
            "name": "provider",
            "required": false,
            "description": "Filter to return only accounts of the given provider.\n        - `mock` is mock.\n        - `whatsapp` is WhatsApp.\n        - `linkedin` is LinkedIn.\n        - `instagram` is Instagram.\n        - `facebook` is Facebook.\n        - `google` is Google.\n        - `outlook` is Outlook.\n        - `telegram` is Telegram.\n        - `imap` is IMAP."
          },
          {
            "schema": {
              "type": "string"
            },
            "in": "query",
            "name": "search",
            "required": false,
            "description": "Filter to return only accounts matching the given search term on `name` or `id`."
          },
          {
            "schema": {
              "pattern": "^[0-9]+$",
              "type": "string"
            },
            "in": "query",
            "name": "offset",
            "required": false,
            "description": "A non-negative integer offset used for pagination."
          },
          {
            "schema": {
              "default": "20",
              "pattern": "^[0-9]+$",
              "type": "string"
            },
            "in": "query",
            "name": "limit",
            "required": false,
            "description": "A positive integer limit of items to be returned."
          }
        ],
        "x-samples-languages": [
          "node",
          "python",
          "curl"
        ],
        "x-code-samples": [
          {
            "name": "List accounts",
            "language": "node",
            "install": "npm install unipile",
            "code": "import { UnipileAccounts } from 'unipile';\n\nconst ACCOUNT_ID = 'acc_123456789';\n\nconst unipileAccounts = new UnipileAccounts({ key: 'YOUR_API_KEY' });\n\nconst { data } = await unipileAccounts.listAccounts();"
          },
          {
            "name": "List accounts",
            "language": "python",
            "install": "pip install git+https://github.com/unipile/unipile-python.git",
            "code": "import unipile\n\nACCOUNT_ID = \"acc_123456789\"\n\nconfiguration = unipile.Configuration()\nconfiguration.api_key[\"apiKey\"] = \"YOUR_API_KEY\"\n\nwith unipile.ApiClient(configuration) as api_client:\n    accounts_api = unipile.AccountsApi(api_client)\n\nresponse = accounts_api.list_accounts()"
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
                        "Accounts"
                      ]
                    },
                    "data": {
                      "type": "array",
                      "items": {
                        "title": "Account",
                        "type": "object",
                        "required": [
                          "object",
                          "user_id",
                          "created_at",
                          "id",
                          "application_id",
                          "status",
                          "is_locked",
                          "provider",
                          "metadata"
                        ],
                        "properties": {
                          "object": {
                            "description": "The type of the returned object.",
                            "type": "string",
                            "enum": [
                              "Account"
                            ]
                          },
                          "user_id": {
                            "description": "The ID of the user that owns the account for the provider.",
                            "type": "string"
                          },
                          "name": {
                            "description": "The name of the account. This is usually the display name or public identifier (phone number, email address, etc.) of the user that owns the account.",
                            "type": "string"
                          },
                          "created_at": {
                            "description": "The date and time the account was linked with Unipile.",
                            "type": "string"
                          },
                          "id": {
                            "description": "ID of the account.",
                            "type": "string",
                            "pattern": "^acc_(.*)$"
                          },
                          "application_id": {
                            "description": "ID of the parent application.",
                            "type": "string",
                            "pattern": "^app_(.*)$"
                          },
                          "account_scope_id": {
                            "description": "ID of the Scope assigned to the Account. Once assigned, the Scope cannot be removed or replaced.",
                            "anyOf": [
                              {
                                "type": "string",
                                "pattern": "^scope_(.*)$"
                              },
                              {
                                "type": "null"
                              }
                            ]
                          },
                          "status": {
                            "description": "The current status of the account.\n    - `running` is Operational.\n    - `errored` is Service Interuption.\n    - `disconnected` requires authentication.\n    - `degraded` means at least one product is running while another is errored; inspect `metadata.products_connection_status`.\n    - `partial` means at least one product is running while another requires authentication; inspect `metadata.products_connection_status`.\n    Learn more about [Status & Lifecycle](https://developer.unipile.com/v2.0/docs/status-lifecycle).",
                            "type": "string",
                            "enum": [
                              "running",
                              "errored",
                              "disconnected",
                              "degraded",
                              "partial"
                            ]
                          },
                          "is_locked": {
                            "description": "Whether API access to the account is locked.",
                            "type": "boolean"
                          },
                          "provider": {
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
                          "oauth_scope": {
                            "description": "If the provider is OAuth, this is the scope of comma-separated permissions granted to the account.",
                            "type": "string"
                          },
                          "metadata": {
                            "description": "Metadata associated with the Account.",
                            "type": "object",
                            "properties": {
                              "auto_proxy_country": {
                                "description": "The preferred country for automatic proxy selection. A country inferred from an IP may be outside Unipile’s proxy offering. The current proxy may be in another country when fallback is allowed and no proxy is available in the preferred country.",
                                "type": "string"
                              },
                              "allow_country_fallback": {
                                "description": "Whether an available proxy from another country may be used when none is available in the rotation country, during authentication and throughout the account lifetime. Defaults to true. A country included in Unipile’s proxy offering may still have no proxy currently available. If false, authentication fails when no proxy is available in the rotation country. If the selected proxy later fails and no replacement is available there, the account enters Service interruption. Rotation to another available proxy in that country remains allowed.",
                                "type": "boolean"
                              },
                              "connection_method": {
                                "description": "The authentication method that currently owns the account session lifecycle.",
                                "type": "string",
                                "enum": [
                                  "credentials",
                                  "cookies",
                                  "unilogin"
                                ]
                              },
                              "v1_account_id": {
                                "description": "The ID of the account in the v1 if the account is migrated from v1.",
                                "type": "string"
                              },
                              "v1_instance_port": {
                                "description": "The port of the v1 instance from which the account was migrated.",
                                "type": "number"
                              },
                              "products_connection_status": {
                                "description": "The status of the connection to a product, if the account is connected to multiple products.",
                                "type": "object",
                                "additionalProperties": {
                                  "type": "string",
                                  "enum": [
                                    "running",
                                    "disconnected",
                                    "errored"
                                  ]
                                }
                              },
                              "products_display_names": {
                                "description": "The human-readable name of a product, keyed like products_connection_status, when the product has one (e.g. the name of a Facebook Page).",
                                "type": "object",
                                "additionalProperties": {
                                  "type": "string"
                                }
                              },
                              "custom_data": {
                                "description": "Custom data of the account. This is where you can store custom data using \"Update an account\" method.",
                                "type": "object",
                                "additionalProperties": {
                                  "type": "string"
                                }
                              }
                            }
                          },
                          "initial_sync": {
                            "description": "Sync details if the account has initial sync enabled.",
                            "type": "object",
                            "required": [
                              "status"
                            ],
                            "properties": {
                              "status": {
                                "description": "The state of an account’s initial provider sync.\n  - `pending`sync hasn’t started yet.\n  - `running` sync is currently in progress.\n  - `failed` sync could not be completed due to an error.\n  - `completed` sync finished successfully.\n  .",
                                "type": "string",
                                "enum": [
                                  "pending",
                                  "running",
                                  "failed",
                                  "completed"
                                ]
                              },
                              "started_at": {
                                "description": "The date and time the initial sync started.",
                                "type": "string"
                              }
                            }
                          },
                          "proxy": {
                            "description": "The proxy used for the account.",
                            "type": "object",
                            "required": [
                              "country",
                              "auto_proxy"
                            ],
                            "properties": {
                              "country": {
                                "description": "The country of the proxy. If null, the proxy has no defined country.",
                                "anyOf": [
                                  {
                                    "type": "string"
                                  },
                                  {
                                    "type": "null"
                                  }
                                ]
                              },
                              "auto_proxy": {
                                "description": "Whether the proxy was set automatically by Unipile.",
                                "type": "boolean"
                              },
                              "host": {
                                "description": "The host of the custom proxy.",
                                "type": "string"
                              },
                              "port": {
                                "description": "The port of the custom proxy.",
                                "type": "number"
                              },
                              "username": {
                                "description": "The username used to authenticate to the custom proxy.",
                                "type": "string"
                              },
                              "protocol": {
                                "description": "The protocol of the custom proxy.",
                                "type": "string"
                              }
                            }
                          }
                        }
                      }
                    },
                    "has_more": {
                      "description": "Whether there are more accounts to fetch.",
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