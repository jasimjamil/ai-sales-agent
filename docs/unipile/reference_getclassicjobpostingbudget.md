---
updatedAt: 2026-04-24T15:33:11.000Z
agentTools:
  projectIndex: https://developer.unipile.com/v2.0/llms.txt
---

# Get the Budget for a Job Posting

Returns available budget ranges, recommended budgets, and estimated impact.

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
      "name": "LinkedIn",
      "description": "Specific LinkedIn methods"
    }
  ],
  "paths": {
    "/v2/{account_id}/linkedin/jobs/{job_id}/budget": {
      "get": {
        "operationId": "getClassicJobPostingBudget",
        "summary": "Get the Budget for a Job Posting",
        "tags": [
          "LinkedIn"
        ],
        "description": "Returns available budget ranges, recommended budgets, and estimated impact.",
        "parameters": [
          {
            "schema": {
              "type": "string"
            },
            "in": "path",
            "name": "job_id",
            "required": true,
            "description": "The ID of the Job to get the budget of."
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
            "name": "Get classic job posting budget",
            "language": "node",
            "install": "npm install unipile",
            "code": "import { UnipileLinkedIn } from 'unipile';\n\nconst ACCOUNT_ID = 'acc_123456789';\n\nconst unipileLinkedIn = new UnipileLinkedIn({ key: 'YOUR_API_KEY' });\n\nconst { data } = await unipileLinkedIn.getClassicJobPostingBudget(\n  {\n    path: {\n      job_id: 'job_id',\n      account_id: ACCOUNT_ID,\n    },\n  }\n);"
          },
          {
            "name": "Get classic job posting budget",
            "language": "python",
            "install": "pip install git+https://github.com/unipile/unipile-python.git",
            "code": "import unipile\n\nACCOUNT_ID = \"acc_123456789\"\n\nconfiguration = unipile.Configuration()\nconfiguration.api_key[\"apiKey\"] = \"YOUR_API_KEY\"\n\nwith unipile.ApiClient(configuration) as api_client:\n    linked_in_api = unipile.LinkedInApi(api_client)\n\nresponse = linked_in_api.get_classic_job_posting_budget(\n    'job_id',\n    ACCOUNT_ID\n)"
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
                    "product",
                    "promoted",
                    "free"
                  ],
                  "properties": {
                    "object": {
                      "type": "string",
                      "enum": [
                        "JobPostingBudget"
                      ]
                    },
                    "product": {
                      "type": "string",
                      "enum": [
                        "classic"
                      ]
                    },
                    "promoted": {
                      "description": "Promoted mode.",
                      "type": "object",
                      "required": [
                        "currency",
                        "daily",
                        "total",
                        "estimated_daily_applicants_count"
                      ],
                      "properties": {
                        "currency": {
                          "description": "The Budget currency.",
                          "type": "string"
                        },
                        "daily": {
                          "description": "The daily Budget.",
                          "type": "object",
                          "required": [
                            "min",
                            "max",
                            "recommended",
                            "promoted_plus_recommended"
                          ],
                          "properties": {
                            "min": {
                              "description": "The minimum Budget amount to be spent.",
                              "type": "number"
                            },
                            "max": {
                              "description": "The maximum Budget amount to be spent.",
                              "type": "number"
                            },
                            "recommended": {
                              "description": "The recommended Budget amount to be spent.",
                              "type": "number"
                            },
                            "promoted_plus_recommended": {
                              "description": "The recommended Budget amount to be spent in Promoted plus mode (AI powered candidates filtering).",
                              "type": "number"
                            }
                          }
                        },
                        "total": {
                          "description": "The total Budget.",
                          "type": "object",
                          "required": [
                            "min",
                            "max",
                            "recommended",
                            "promoted_plus_recommended"
                          ],
                          "properties": {
                            "min": {
                              "description": "The minimum Budget amount to be spent.",
                              "type": "number"
                            },
                            "max": {
                              "description": "The maximum Budget amount to be spent.",
                              "type": "number"
                            },
                            "recommended": {
                              "description": "The recommended Budget amount to be spent.",
                              "type": "number"
                            },
                            "promoted_plus_recommended": {
                              "description": "The recommended Budget amount to be spent in Promoted plus mode (AI powered candidates filtering).",
                              "type": "number"
                            }
                          }
                        },
                        "estimated_daily_applicants_count": {
                          "description": "The estimated number of applicants per day.",
                          "type": "number"
                        }
                      }
                    },
                    "free": {
                      "description": "Free mode.",
                      "type": "object",
                      "required": [
                        "eligible",
                        "estimated_daily_applicants_count"
                      ],
                      "properties": {
                        "eligible": {
                          "description": "Whether the job posting can be published for free.",
                          "type": "boolean"
                        },
                        "estimated_daily_applicants_count": {
                          "description": "The estimated number of applicants per day.",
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