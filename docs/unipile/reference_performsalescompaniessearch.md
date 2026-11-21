---
updatedAt: 2026-04-24T15:33:11.000Z
agentTools:
  projectIndex: https://developer.unipile.com/v2.0/llms.txt
---

# Perform Companies Search

Returns a list of companies from search results.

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
    "/v2/{account_id}/linkedin/sales-navigator/search/companies": {
      "post": {
        "operationId": "performSalesCompaniesSearch",
        "summary": "Perform Companies Search",
        "tags": [
          "LinkedIn"
        ],
        "description": "Returns a list of companies from search results.",
        "requestBody": {
          "content": {
            "application/json": {
              "schema": {
                "additionalProperties": false,
                "type": "object",
                "properties": {
                  "keywords": {
                    "description": "A keyword or group of keywords.",
                    "type": "string"
                  },
                  "save_search": {
                    "description": "Allows you to save the current search.",
                    "type": "object",
                    "required": [
                      "name"
                    ],
                    "properties": {
                      "name": {
                        "description": "A name to identify the search.",
                        "type": "string"
                      }
                    }
                  },
                  "load_saved_search": {
                    "description": "Saved search to be loaded. Overrides all other filters.",
                    "type": "object",
                    "required": [
                      "id"
                    ],
                    "properties": {
                      "id": {
                        "description": "A parameter ID. Use <a href=\"https://developer.unipile.com/v2.0/reference/getsalessearchparameters\">List Search Parameters</a> with `SAVED_PEOPLE_SEARCH` type to find out the possible values.\n  \nNative filter : Saved search\n  ",
                        "type": "string"
                      },
                      "last_viewed_at": {
                        "description": "A Unix timestamp indicating the last time the search results were accessed, to be used to retrieve only the new results.",
                        "type": "number"
                      }
                    }
                  },
                  "load_recent_search": {
                    "description": "Recent search to be loaded. Overrides all other filters.",
                    "type": "object",
                    "required": [
                      "id"
                    ],
                    "properties": {
                      "id": {
                        "description": "A parameter ID. Use <a href=\"https://developer.unipile.com/v2.0/reference/getsalessearchparameters\">List Search Parameters</a> with `RECENT_SEARCH` type to find out the possible values.\n  \nNative filter : Recent search\n  ",
                        "type": "string"
                      }
                    }
                  },
                  "annual_revenue": {
                    "description": "\n  \nNative filter : Company attributes / Annual revenue\n  ",
                    "type": "object",
                    "required": [
                      "currency"
                    ],
                    "properties": {
                      "min": {
                        "type": "number",
                        "enum": [
                          0,
                          0.5,
                          1,
                          2.5,
                          5,
                          10,
                          20,
                          50,
                          100,
                          500,
                          1000
                        ],
                        "anyOf": [
                          {
                            "type": "number",
                            "enum": [
                              0
                            ]
                          },
                          {
                            "type": "number",
                            "enum": [
                              0.5
                            ]
                          },
                          {
                            "type": "number",
                            "enum": [
                              1
                            ]
                          },
                          {
                            "type": "number",
                            "enum": [
                              2.5
                            ]
                          },
                          {
                            "type": "number",
                            "enum": [
                              5
                            ]
                          },
                          {
                            "type": "number",
                            "enum": [
                              10
                            ]
                          },
                          {
                            "type": "number",
                            "enum": [
                              20
                            ]
                          },
                          {
                            "type": "number",
                            "enum": [
                              50
                            ]
                          },
                          {
                            "type": "number",
                            "enum": [
                              100
                            ]
                          },
                          {
                            "type": "number",
                            "enum": [
                              500
                            ]
                          },
                          {
                            "type": "number",
                            "enum": [
                              1000
                            ]
                          }
                        ]
                      },
                      "max": {
                        "type": "number",
                        "enum": [
                          0.5,
                          1,
                          2.5,
                          5,
                          10,
                          20,
                          50,
                          100,
                          500,
                          1000
                        ],
                        "anyOf": [
                          {
                            "type": "number",
                            "enum": [
                              0.5
                            ]
                          },
                          {
                            "type": "number",
                            "enum": [
                              1
                            ]
                          },
                          {
                            "type": "number",
                            "enum": [
                              2.5
                            ]
                          },
                          {
                            "type": "number",
                            "enum": [
                              5
                            ]
                          },
                          {
                            "type": "number",
                            "enum": [
                              10
                            ]
                          },
                          {
                            "type": "number",
                            "enum": [
                              20
                            ]
                          },
                          {
                            "type": "number",
                            "enum": [
                              50
                            ]
                          },
                          {
                            "type": "number",
                            "enum": [
                              100
                            ]
                          },
                          {
                            "type": "number",
                            "enum": [
                              500
                            ]
                          },
                          {
                            "type": "number",
                            "enum": [
                              1000
                            ]
                          }
                        ]
                      },
                      "currency": {
                        "type": "string",
                        "pattern": "^[A-Z]{3}$"
                      }
                    }
                  },
                  "headcount": {
                    "description": "A list of headcount ranges.",
                    "type": "array",
                    "items": {
                      "description": "\n  \nNative filter : Company attributes / Company headcount\n  ",
                      "type": "object",
                      "properties": {
                        "min": {
                          "type": "number",
                          "enum": [
                            1,
                            11,
                            51,
                            201,
                            501,
                            1001,
                            5001,
                            10001
                          ],
                          "anyOf": [
                            {
                              "type": "number",
                              "enum": [
                                1
                              ]
                            },
                            {
                              "type": "number",
                              "enum": [
                                11
                              ]
                            },
                            {
                              "type": "number",
                              "enum": [
                                51
                              ]
                            },
                            {
                              "type": "number",
                              "enum": [
                                201
                              ]
                            },
                            {
                              "type": "number",
                              "enum": [
                                501
                              ]
                            },
                            {
                              "type": "number",
                              "enum": [
                                1001
                              ]
                            },
                            {
                              "type": "number",
                              "enum": [
                                5001
                              ]
                            },
                            {
                              "type": "number",
                              "enum": [
                                10001
                              ]
                            }
                          ]
                        },
                        "max": {
                          "type": "number",
                          "enum": [
                            0,
                            10,
                            50,
                            200,
                            500,
                            1000,
                            5000,
                            10000
                          ],
                          "anyOf": [
                            {
                              "type": "number",
                              "enum": [
                                0
                              ]
                            },
                            {
                              "type": "number",
                              "enum": [
                                10
                              ]
                            },
                            {
                              "type": "number",
                              "enum": [
                                50
                              ]
                            },
                            {
                              "type": "number",
                              "enum": [
                                200
                              ]
                            },
                            {
                              "type": "number",
                              "enum": [
                                500
                              ]
                            },
                            {
                              "type": "number",
                              "enum": [
                                1000
                              ]
                            },
                            {
                              "type": "number",
                              "enum": [
                                5000
                              ]
                            },
                            {
                              "type": "number",
                              "enum": [
                                10000
                              ]
                            }
                          ]
                        }
                      }
                    }
                  },
                  "headcount_growth": {
                    "description": "\n  \nNative filter : Company attributes / Company headcount growth\n  ",
                    "type": "object",
                    "required": [
                      "min",
                      "max"
                    ],
                    "properties": {
                      "min": {
                        "type": "number"
                      },
                      "max": {
                        "type": "number"
                      }
                    }
                  },
                  "location": {
                    "description": "\n  \nNative filter : Company attributes / Headquarters location / Region\n  ",
                    "type": "object",
                    "properties": {
                      "include": {
                        "description": "A list of parameter IDs. Use <a href=\"https://developer.unipile.com/v2.0/reference/getsalessearchparameters\">List Search Parameters</a> with `LOCATION` type to find out the possible values.",
                        "type": "array",
                        "items": {
                          "type": "string"
                        }
                      },
                      "exclude": {
                        "description": "A list of parameter IDs. Use <a href=\"https://developer.unipile.com/v2.0/reference/getsalessearchparameters\">List Search Parameters</a> with `LOCATION` type to find out the possible values.",
                        "type": "array",
                        "items": {
                          "type": "string"
                        }
                      }
                    }
                  },
                  "postal_code": {
                    "description": "\n  \nNative filter : Company attributes / Headquarters location / Postal code\n  ",
                    "type": "object",
                    "properties": {
                      "include": {
                        "description": "A list of parameter IDs. Use <a href=\"https://developer.unipile.com/v2.0/reference/getsalessearchparameters\">List Search Parameters</a> with `POSTAL_CODE` type to find out the possible values.",
                        "type": "array",
                        "items": {
                          "type": "string"
                        }
                      },
                      "exclude": {
                        "description": "A list of parameter IDs. Use <a href=\"https://developer.unipile.com/v2.0/reference/getsalessearchparameters\">List Search Parameters</a> with `POSTAL_CODE` type to find out the possible values.",
                        "type": "array",
                        "items": {
                          "type": "string"
                        }
                      }
                    }
                  },
                  "industry": {
                    "description": "\n  \nNative filter : Company attributes / Industry\n  ",
                    "type": "object",
                    "properties": {
                      "include": {
                        "description": "A list of parameter IDs. Use <a href=\"https://developer.unipile.com/v2.0/reference/getsalessearchparameters\">List Search Parameters</a> with `INDUSTRY` type to find out the possible values.",
                        "type": "array",
                        "items": {
                          "type": "string"
                        }
                      },
                      "exclude": {
                        "description": "A list of parameter IDs. Use <a href=\"https://developer.unipile.com/v2.0/reference/getsalessearchparameters\">List Search Parameters</a> with `INDUSTRY` type to find out the possible values.",
                        "type": "array",
                        "items": {
                          "type": "string"
                        }
                      }
                    }
                  },
                  "followers": {
                    "description": "A list of followers ranges.",
                    "type": "array",
                    "items": {
                      "description": "\n  \nNative filter : Company attributes / Number of followers\n  ",
                      "type": "object",
                      "properties": {
                        "min": {
                          "type": "number",
                          "enum": [
                            1,
                            51,
                            101,
                            1001,
                            5001
                          ],
                          "anyOf": [
                            {
                              "type": "number",
                              "enum": [
                                1
                              ]
                            },
                            {
                              "type": "number",
                              "enum": [
                                51
                              ]
                            },
                            {
                              "type": "number",
                              "enum": [
                                101
                              ]
                            },
                            {
                              "type": "number",
                              "enum": [
                                1001
                              ]
                            },
                            {
                              "type": "number",
                              "enum": [
                                5001
                              ]
                            }
                          ]
                        },
                        "max": {
                          "type": "number",
                          "enum": [
                            50,
                            100,
                            1000,
                            5000
                          ],
                          "anyOf": [
                            {
                              "type": "number",
                              "enum": [
                                50
                              ]
                            },
                            {
                              "type": "number",
                              "enum": [
                                100
                              ]
                            },
                            {
                              "type": "number",
                              "enum": [
                                1000
                              ]
                            },
                            {
                              "type": "number",
                              "enum": [
                                5000
                              ]
                            }
                          ]
                        }
                      }
                    }
                  },
                  "department_headcount": {
                    "description": "\n  \nNative filter : Company attributes / Department headcount\n  ",
                    "type": "object",
                    "required": [
                      "min",
                      "max",
                      "department"
                    ],
                    "properties": {
                      "min": {
                        "type": "number"
                      },
                      "max": {
                        "type": "number"
                      },
                      "department": {
                        "description": "A parameter ID. Use <a href=\"https://developer.unipile.com/v2.0/reference/getsalessearchparameters\">List Search Parameters</a> with `JOB_FUNCTION` type to find out the possible values.",
                        "type": "string"
                      }
                    }
                  },
                  "department_headcount_growth": {
                    "description": "\n  \nNative filter : Company attributes / Department headcount growth\n  ",
                    "type": "object",
                    "required": [
                      "min",
                      "max",
                      "department"
                    ],
                    "properties": {
                      "min": {
                        "type": "number"
                      },
                      "max": {
                        "type": "number"
                      },
                      "department": {
                        "description": "A parameter ID. Use <a href=\"https://developer.unipile.com/v2.0/reference/getsalessearchparameters\">List Search Parameters</a> with `JOB_FUNCTION` type to find out the possible values.",
                        "type": "string"
                      }
                    }
                  },
                  "fortune": {
                    "description": "A list of fortune ranges.",
                    "type": "array",
                    "items": {
                      "description": "\n  \nNative filter : Company attributes / Fortune\n  ",
                      "type": "object",
                      "properties": {
                        "min": {
                          "type": "number",
                          "enum": [
                            51,
                            101,
                            251
                          ],
                          "anyOf": [
                            {
                              "type": "number",
                              "enum": [
                                51
                              ]
                            },
                            {
                              "type": "number",
                              "enum": [
                                101
                              ]
                            },
                            {
                              "type": "number",
                              "enum": [
                                251
                              ]
                            }
                          ]
                        },
                        "max": {
                          "type": "number",
                          "enum": [
                            50,
                            100,
                            250,
                            500
                          ],
                          "anyOf": [
                            {
                              "type": "number",
                              "enum": [
                                50
                              ]
                            },
                            {
                              "type": "number",
                              "enum": [
                                100
                              ]
                            },
                            {
                              "type": "number",
                              "enum": [
                                250
                              ]
                            },
                            {
                              "type": "number",
                              "enum": [
                                500
                              ]
                            }
                          ]
                        }
                      }
                    }
                  },
                  "spotlights": {
                    "description": "A list of spotlights.",
                    "type": "array",
                    "items": {
                      "description": "Smart filter to help you prioritize accounts.\n  \nNative filter : Spotlights\n  ",
                      "type": "string",
                      "enum": [
                        "HIRING_ON_LINKEDIN",
                        "RECENT_LEADERSHIP_CHANGE",
                        "RECENT_FUNDING_EVENTS",
                        "FIRST_DEGREE_CONNECTIONS"
                      ]
                    }
                  },
                  "saved_accounts": {
                    "description": "Whether to include all your saved accounts in the results.\n  \nNative filter : Workflow / Saved accounts / All my saved accounts\n  ",
                    "type": "boolean"
                  },
                  "account_list": {
                    "description": "\n  \nNative filter : Workflow / Account lists\n  ",
                    "type": "object",
                    "properties": {
                      "include": {
                        "description": "A list of parameter IDs. Use <a href=\"https://developer.unipile.com/v2.0/reference/getsalessearchparameters\">List Search Parameters</a> with `ACCOUNT_LIST` type to find out the possible values.",
                        "type": "array",
                        "items": {
                          "type": "string"
                        }
                      },
                      "exclude": {
                        "description": "A list of parameter IDs. Use <a href=\"https://developer.unipile.com/v2.0/reference/getsalessearchparameters\">List Search Parameters</a> with `ACCOUNT_LIST` type to find out the possible values.",
                        "type": "array",
                        "items": {
                          "type": "string"
                        }
                      }
                    }
                  }
                }
              }
            }
          }
        },
        "parameters": [
          {
            "schema": {
              "minimum": 0,
              "type": "integer"
            },
            "in": "query",
            "name": "offset",
            "required": false,
            "description": "An offset used for pagination."
          },
          {
            "schema": {
              "default": 25,
              "minimum": 1,
              "maximum": 100,
              "type": "integer"
            },
            "in": "query",
            "name": "limit",
            "required": false,
            "description": "The limit of items to be returned. The maximum allowed value depends on the provider. This is a ceiling, not a guarantee: some providers can return fewer items than requested for a given page."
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
        "x-mcp-read-only": true,
        "x-samples-languages": [
          "node",
          "python",
          "curl"
        ],
        "x-code-samples": [
          {
            "name": "Perform sales companies search",
            "language": "node",
            "install": "npm install unipile",
            "code": "import { UnipileLinkedIn } from 'unipile';\n\nconst ACCOUNT_ID = 'acc_123456789';\n\nconst unipileLinkedIn = new UnipileLinkedIn({ key: 'YOUR_API_KEY' });\n\nconst { data } = await unipileLinkedIn.performSalesCompaniesSearch(\n  {\n    path: {\n      account_id: ACCOUNT_ID,\n    },\n    body: {\n      keywords: 'value',\n    },\n  }\n);"
          },
          {
            "name": "Perform sales companies search",
            "language": "python",
            "install": "pip install git+https://github.com/unipile/unipile-python.git",
            "code": "import unipile\n\nACCOUNT_ID = \"acc_123456789\"\n\nconfiguration = unipile.Configuration()\nconfiguration.api_key[\"apiKey\"] = \"YOUR_API_KEY\"\n\nwith unipile.ApiClient(configuration) as api_client:\n    linked_in_api = unipile.LinkedInApi(api_client)\n\nresponse = linked_in_api.perform_sales_companies_search(\n    ACCOUNT_ID,\n    {\n    'keywords': 'value',\n  }\n)"
          }
        ],
        "responses": {
          "200": {
            "description": "Default Response",
            "content": {
              "application/json": {
                "schema": {
                  "title": "Companies Search",
                  "type": "object",
                  "required": [
                    "data"
                  ],
                  "properties": {
                    "data": {
                      "type": "array",
                      "items": {
                        "type": "object",
                        "required": [
                          "object",
                          "id",
                          "display_name",
                          "product",
                          "lists_count",
                          "notes_count",
                          "has_been_saved",
                          "is_starred"
                        ],
                        "properties": {
                          "object": {
                            "type": "string",
                            "enum": [
                              "CompanySearchResult"
                            ]
                          },
                          "id": {
                            "description": "The ID of the Company.",
                            "type": "string"
                          },
                          "display_name": {
                            "description": "The display name of the Company.",
                            "type": "string"
                          },
                          "public_identifier": {
                            "description": "The public identifier of the Company.",
                            "type": "string"
                          },
                          "profile_url": {
                            "description": "The profile URL of the Company.",
                            "type": "string"
                          },
                          "public_picture_url": {
                            "description": "The public picture URL of the Company.",
                            "type": "string"
                          },
                          "public_picture_url_large": {
                            "description": "The public picture URL of the Company in large size.",
                            "type": "string"
                          },
                          "location": {
                            "description": "The location of the Company.",
                            "type": "string"
                          },
                          "industry": {
                            "description": "The industry to which the Company belongs.",
                            "type": "string"
                          },
                          "summary": {
                            "description": "The summary of the Company's activities.",
                            "type": "string"
                          },
                          "relations_count": {
                            "description": "The number of the relations of the Company.",
                            "type": "number"
                          },
                          "product": {
                            "type": "string",
                            "enum": [
                              "sales_navigator"
                            ]
                          },
                          "type": {
                            "description": "The type of the Company.",
                            "type": "string"
                          },
                          "headcount": {
                            "description": "The number of employees of the Company.",
                            "type": "number"
                          },
                          "headcount_range": {
                            "description": "The employees count range the Company falls into.",
                            "type": "object",
                            "properties": {
                              "from": {
                                "description": "The lower bound of the range.",
                                "type": "number"
                              },
                              "to": {
                                "description": "The higher bound of the range.",
                                "type": "number"
                              }
                            }
                          },
                          "specialties": {
                            "description": "A list of the company's activities.",
                            "type": "array",
                            "items": {
                              "type": "string"
                            }
                          },
                          "is_hiring_on_linkedin": {
                            "description": "Whether the Company is hiring on LinkedIn.",
                            "type": "boolean"
                          },
                          "lists_count": {
                            "description": "The number of lists you own on which the Company appears.",
                            "type": "number"
                          },
                          "notes_count": {
                            "description": "The number of notes you own about the Company.",
                            "type": "number"
                          },
                          "website": {
                            "description": "The webiste URL of the Company.",
                            "type": "string"
                          },
                          "founded_on": {
                            "description": "The year in which the Company was founded.",
                            "type": "number"
                          },
                          "has_been_saved": {
                            "description": "Whether the Company has been saved to a list.",
                            "type": "boolean"
                          },
                          "is_starred": {
                            "description": "Whether the Company is on starred state.",
                            "type": "boolean"
                          }
                        }
                      }
                    },
                    "total_count": {
                      "description": "Total number of results if supported by the provider.",
                      "type": "number"
                    },
                    "next_cursor": {
                      "description": "Cursor to get the next page of results if supported. Else use `offset`.",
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