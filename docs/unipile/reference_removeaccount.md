---
updatedAt: 2026-08-27T09:52:17.000Z
agentTools:
  projectIndex: https://developer.unipile.com/v2.0/llms.txt
---

# Remove an Account

Remove an Account from Unipile by its ID. This action is irreversible and will remove all data associated with the Account.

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
      "delete": {
        "operationId": "removeAccount",
        "summary": "Remove an Account",
        "tags": [
          "Accounts"
        ],
        "description": "Remove an Account from Unipile by its ID. This action is irreversible and will remove all data associated with the Account.",
        "parameters": [
          {
            "schema": {
              "type": "string",
              "pattern": "^acc_(.*)$"
            },
            "in": "path",
            "name": "account_id",
            "required": true,
            "description": "The ID of the Account to remove."
          }
        ],
        "x-samples-languages": [
          "node",
          "python",
          "curl"
        ],
        "x-code-samples": [
          {
            "name": "Remove account",
            "language": "node",
            "install": "npm install unipile",
            "code": "import { UnipileAccounts } from 'unipile';\n\nconst ACCOUNT_ID = 'acc_123456789';\n\nconst unipileAccounts = new UnipileAccounts({ key: 'YOUR_API_KEY' });\n\nconst { data } = await unipileAccounts.removeAccount(\n  {\n    path: {\n      account_id: ACCOUNT_ID,\n    },\n  }\n);"
          },
          {
            "name": "Remove account",
            "language": "python",
            "install": "pip install git+https://github.com/unipile/unipile-python.git",
            "code": "import unipile\n\nACCOUNT_ID = \"acc_123456789\"\n\nconfiguration = unipile.Configuration()\nconfiguration.api_key[\"apiKey\"] = \"YOUR_API_KEY\"\n\nwith unipile.ApiClient(configuration) as api_client:\n    accounts_api = unipile.AccountsApi(api_client)\n\nresponse = accounts_api.remove_account(\n    ACCOUNT_ID\n)"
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