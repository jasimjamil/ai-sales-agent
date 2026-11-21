---
updatedAt: 2026-08-27T09:52:17.000Z
agentTools:
  projectIndex: https://developer.unipile.com/v2.0/llms.txt
---

# Update an Account

Update an Account by ID.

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
    "/v2/accounts/{account_id}": {
      "patch": {
        "operationId": "updateAccount",
        "summary": "Update an Account",
        "tags": [
          "Accounts"
        ],
        "description": "Update an Account by ID.",
        "requestBody": {
          "content": {
            "application/json": {
              "schema": {
                "additionalProperties": false,
                "type": "object",
                "properties": {
                  "account_scope_id": {
                    "description": "The Scope to permanently assign to an unscoped Account. This field requires a Service API Key, and the Scope cannot be removed or replaced after assignment.",
                    "type": "string",
                    "pattern": "^scope_(.*)$"
                  },
                  "metadata": {
                    "description": "Custom key-value data for the account. Replaces the account `metadata.custom_data` field; other metadata fields are not modified. Any fields not provided will be removed.",
                    "type": "object",
                    "additionalProperties": {
                      "type": "string"
                    }
                  },
                  "auto_proxy_country": {
                    "description": "The rotation country to use for Automatic Proxy Protection. Choose from the <a href=\"https://developer.unipile.com/v2.0/docs/proxys#countries\">countries where Unipile offers automatic proxies</a>. A proxy may be temporarily unavailable even in a country included in the offering.",
                    "type": "string"
                  },
                  "allow_country_fallback": {
                    "description": "Whether Automatic Proxy Protection may use an available proxy from another country when none is available in the rotation country, during authentication and throughout the account lifetime. Defaults to true. An explicitly selected rotation country must be part of Unipile’s proxy offering for the provider, but a proxy may still be temporarily unavailable there. If false, authentication fails when no proxy is available in the rotation country; if the selected proxy later fails without an available replacement there, the account enters Service interruption.",
                    "type": "boolean"
                  },
                  "proxy": {
                    "description": "A new proxy configuration for the account. This will restart the account. Set to `null` to remove the proxy. Removing the proxy will revert the account to using Automatic Proxy Protection if required for the provider.",
                    "anyOf": [
                      {
                        "title": "Custom proxy",
                        "description": "A custom proxy used to connect to the account provider. When Automatic Proxy Protection applies to the provider, Unipile manages the proxy by default. A custom proxy overrides Automatic Proxy Protection. Read more in the Proxy documentation.",
                        "type": "object",
                        "required": [
                          "host",
                          "port"
                        ],
                        "properties": {
                          "host": {
                            "minLength": 1,
                            "maxLength": 255,
                            "description": "The hostname or IP address of the proxy, without a scheme, port, path or credentials. Enclose IPv6 addresses in brackets.",
                            "type": "string"
                          },
                          "port": {
                            "minimum": 1,
                            "maximum": 65535,
                            "description": "The port of the proxy, between 1 and 65535.",
                            "type": "integer"
                          },
                          "username": {
                            "description": "The username to connect to the proxy. Omitted, null or empty credentials select unauthenticated access when both credentials are absent. SOCKS5 requires both a non-empty username and password for authentication, each at most 255 bytes.",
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
                          "password": {
                            "description": "The password to connect to the proxy. Omitted, null or empty credentials select unauthenticated access when both credentials are absent. SOCKS5 requires both a non-empty username and password for authentication, each at most 255 bytes. HTTP Basic authentication permits an empty username or password.",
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
                          "protocol": {
                            "default": "https",
                            "description": "The protocol of the proxy. Defaults to `https`.\n        - `https` is HTTPS.\n        - `http` is HTTP.\n          - `socks5` is SOCKS5.\n          - `socks4` is SOCKS4.",
                            "type": "string",
                            "enum": [
                              "https",
                              "http",
                              "socks5",
                              "socks4"
                            ]
                          }
                        }
                      },
                      {
                        "type": "null"
                      }
                    ]
                  }
                }
              }
            }
          }
        },
        "parameters": [
          {
            "schema": {
              "type": "string",
              "pattern": "^acc_(.*)$"
            },
            "in": "path",
            "name": "account_id",
            "required": true,
            "description": "The ID of the Account to update."
          }
        ],
        "x-samples-languages": [
          "node",
          "python",
          "curl"
        ],
        "x-code-samples": [
          {
            "name": "Update account",
            "language": "node",
            "install": "npm install unipile",
            "code": "import { UnipileAccounts } from 'unipile';\n\nconst ACCOUNT_ID = 'acc_123456789';\n\nconst unipileAccounts = new UnipileAccounts({ key: 'YOUR_API_KEY' });\n\nconst { data } = await unipileAccounts.updateAccount(\n  {\n    path: {\n      account_id: ACCOUNT_ID,\n    },\n    body: {\n      account_scope_id: 'account_scope_id',\n    },\n  }\n);"
          },
          {
            "name": "Update account",
            "language": "python",
            "install": "pip install git+https://github.com/unipile/unipile-python.git",
            "code": "import unipile\n\nACCOUNT_ID = \"acc_123456789\"\n\nconfiguration = unipile.Configuration()\nconfiguration.api_key[\"apiKey\"] = \"YOUR_API_KEY\"\n\nwith unipile.ApiClient(configuration) as api_client:\n    accounts_api = unipile.AccountsApi(api_client)\n\nresponse = accounts_api.update_account(\n    ACCOUNT_ID,\n    {\n    'account_scope_id': 'account_scope_id',\n  }\n)"
          }
        ],
        "responses": {
          "200": {
            "description": "Default Response",
            "content": {
              "application/json": {
                "schema": {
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