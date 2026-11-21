---
updatedAt: 2026-04-24T15:33:11.000Z
agentTools:
  projectIndex: https://developer.unipile.com/v2.0/llms.txt
---

# Perform People Search

Returns a list of people from search results.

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
    "/v2/{account_id}/linkedin/sales-navigator/search/people": {
      "post": {
        "operationId": "performSalesPeopleSearch",
        "summary": "Perform People Search",
        "tags": [
          "LinkedIn"
        ],
        "description": "Returns a list of people from search results.",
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
                  "current_company": {
                    "description": "You can also use company names in plain text format.\n  \nNative filter : Company / Current company\n  ",
                    "type": "object",
                    "properties": {
                      "include": {
                        "description": "A list of parameter IDs. Use <a href=\"https://developer.unipile.com/v2.0/reference/getsalessearchparameters\">List Search Parameters</a> with `COMPANY or ACCOUNT_LIST` type to find out the possible values.",
                        "type": "array",
                        "items": {
                          "type": "string"
                        }
                      },
                      "exclude": {
                        "description": "A list of parameter IDs. Use <a href=\"https://developer.unipile.com/v2.0/reference/getsalessearchparameters\">List Search Parameters</a> with `COMPANY or ACCOUNT_LIST` type to find out the possible values.",
                        "type": "array",
                        "items": {
                          "type": "string"
                        }
                      }
                    }
                  },
                  "past_company": {
                    "description": "You can also use company names in plain text format.\n  \nNative filter : Company / Past company\n  ",
                    "type": "object",
                    "properties": {
                      "include": {
                        "description": "A list of parameter IDs. Use <a href=\"https://developer.unipile.com/v2.0/reference/getsalessearchparameters\">List Search Parameters</a> with `COMPANY or ACCOUNT_LIST` type to find out the possible values.",
                        "type": "array",
                        "items": {
                          "type": "string"
                        }
                      },
                      "exclude": {
                        "description": "A list of parameter IDs. Use <a href=\"https://developer.unipile.com/v2.0/reference/getsalessearchparameters\">List Search Parameters</a> with `COMPANY or ACCOUNT_LIST` type to find out the possible values.",
                        "type": "array",
                        "items": {
                          "type": "string"
                        }
                      }
                    }
                  },
                  "company_headcount": {
                    "description": "A list of headcount ranges.",
                    "type": "array",
                    "items": {
                      "description": "\n  \nNative filter : Company / Company headcount\n  ",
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
                  "company_type": {
                    "description": "A list of company types.",
                    "type": "array",
                    "items": {
                      "description": "\n  \nNative filter : Company / Company type\n  ",
                      "type": "string",
                      "enum": [
                        "PUBLIC_COMPANY",
                        "PRIVATELY_HELD",
                        "NON_PROFIT",
                        "EDUCATIONAL_INSTITUTION",
                        "PARTNERSHIP",
                        "SELF_EMPLOYED",
                        "SELF_OWNED",
                        "GOVERNMENT_AGENCY"
                      ]
                    }
                  },
                  "company_location": {
                    "description": "\n  \nNative filter : Company / Company headquarters location\n  ",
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
                  "function": {
                    "description": "\n  \nNative filter : Role / Function\n  ",
                    "type": "object",
                    "properties": {
                      "include": {
                        "description": "A list of parameter IDs. Use <a href=\"https://developer.unipile.com/v2.0/reference/getsalessearchparameters\">List Search Parameters</a> with `JOB_FUNCTION` type to find out the possible values.",
                        "type": "array",
                        "items": {
                          "type": "string"
                        }
                      },
                      "exclude": {
                        "description": "A list of parameter IDs. Use <a href=\"https://developer.unipile.com/v2.0/reference/getsalessearchparameters\">List Search Parameters</a> with `JOB_FUNCTION` type to find out the possible values.",
                        "type": "array",
                        "items": {
                          "type": "string"
                        }
                      }
                    }
                  },
                  "current_job_title": {
                    "description": "You can also use job titles in plain text format.\n  \nNative filter : Role / Current job title\n  ",
                    "type": "object",
                    "properties": {
                      "include": {
                        "description": "A list of parameter IDs. Use <a href=\"https://developer.unipile.com/v2.0/reference/getsalessearchparameters\">List Search Parameters</a> with `JOB_TITLE` type to find out the possible values.",
                        "type": "array",
                        "items": {
                          "type": "string"
                        }
                      },
                      "exclude": {
                        "description": "A list of parameter IDs. Use <a href=\"https://developer.unipile.com/v2.0/reference/getsalessearchparameters\">List Search Parameters</a> with `JOB_TITLE` type to find out the possible values.",
                        "type": "array",
                        "items": {
                          "type": "string"
                        }
                      }
                    }
                  },
                  "past_job_title": {
                    "description": "You can also use job titles in plain text format.\n  \nNative filter : Role / Past job title\n  ",
                    "type": "object",
                    "properties": {
                      "include": {
                        "description": "A list of parameter IDs. Use <a href=\"https://developer.unipile.com/v2.0/reference/getsalessearchparameters\">List Search Parameters</a> with `JOB_TITLE` type to find out the possible values.",
                        "type": "array",
                        "items": {
                          "type": "string"
                        }
                      },
                      "exclude": {
                        "description": "A list of parameter IDs. Use <a href=\"https://developer.unipile.com/v2.0/reference/getsalessearchparameters\">List Search Parameters</a> with `JOB_TITLE` type to find out the possible values.",
                        "type": "array",
                        "items": {
                          "type": "string"
                        }
                      }
                    }
                  },
                  "seniority": {
                    "description": "\n  \nNative filter : Role / Seniority level\n  ",
                    "type": "object",
                    "properties": {
                      "include": {
                        "type": "array",
                        "items": {
                          "type": "string",
                          "enum": [
                            "OWNER/PARTNER",
                            "CXO",
                            "VICE_PRESIDENT",
                            "DIRECTOR",
                            "EXPERIENCED_MANAGER",
                            "ENTRY_LEVEL_MANAGER",
                            "STRATEGIC",
                            "SENIOR",
                            "ENTRY_LEVEL",
                            "IN_TRAINING"
                          ]
                        }
                      },
                      "exclude": {
                        "type": "array",
                        "items": {
                          "type": "string",
                          "enum": [
                            "OWNER/PARTNER",
                            "CXO",
                            "VICE_PRESIDENT",
                            "DIRECTOR",
                            "EXPERIENCED_MANAGER",
                            "ENTRY_LEVEL_MANAGER",
                            "STRATEGIC",
                            "SENIOR",
                            "ENTRY_LEVEL",
                            "IN_TRAINING"
                          ]
                        }
                      }
                    }
                  },
                  "years_in_company": {
                    "description": "A list of years ranges.",
                    "type": "array",
                    "items": {
                      "description": "\n  \nNative filter : Role / Years in current company\n  ",
                      "type": "object",
                      "properties": {
                        "min": {
                          "type": "number",
                          "enum": [
                            1,
                            3,
                            6,
                            10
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
                                3
                              ]
                            },
                            {
                              "type": "number",
                              "enum": [
                                6
                              ]
                            },
                            {
                              "type": "number",
                              "enum": [
                                10
                              ]
                            }
                          ]
                        },
                        "max": {
                          "type": "number",
                          "enum": [
                            1,
                            2,
                            5,
                            10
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
                                2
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
                            }
                          ]
                        }
                      }
                    }
                  },
                  "years_in_position": {
                    "description": "A list of years ranges.",
                    "type": "array",
                    "items": {
                      "description": "\n  \nNative filter : Role / Years in current position\n  ",
                      "type": "object",
                      "properties": {
                        "min": {
                          "type": "number",
                          "enum": [
                            1,
                            3,
                            6,
                            10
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
                                3
                              ]
                            },
                            {
                              "type": "number",
                              "enum": [
                                6
                              ]
                            },
                            {
                              "type": "number",
                              "enum": [
                                10
                              ]
                            }
                          ]
                        },
                        "max": {
                          "type": "number",
                          "enum": [
                            1,
                            2,
                            5,
                            10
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
                                2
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
                            }
                          ]
                        }
                      }
                    }
                  },
                  "location": {
                    "description": "\n  \nNative filter : Personal / Geography / Region\n  ",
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
                    "description": "\n  \nNative filter : Personal / Geography / Postal code\n  ",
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
                      },
                      "radius": {
                        "description": "The distance radius around the postal code in miles.",
                        "type": "number",
                        "enum": [
                          1,
                          5,
                          10,
                          25,
                          35,
                          50,
                          75,
                          100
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
                              25
                            ]
                          },
                          {
                            "type": "number",
                            "enum": [
                              35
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
                              75
                            ]
                          },
                          {
                            "type": "number",
                            "enum": [
                              100
                            ]
                          }
                        ]
                      }
                    }
                  },
                  "industry": {
                    "description": "\n  \nNative filter : Personal / Industry\n  ",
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
                  "first_name": {
                    "description": "A list of names.",
                    "type": "array",
                    "items": {
                      "description": "\n  \nNative filter : Personal / First name\n  ",
                      "type": "string"
                    }
                  },
                  "last_name": {
                    "description": "A list of names.",
                    "type": "array",
                    "items": {
                      "description": "\n  \nNative filter : Personal / Last name\n  ",
                      "type": "string"
                    }
                  },
                  "profile_language": {
                    "description": "A list of parameter IDs. Use <a href=\"https://developer.unipile.com/v2.0/reference/getsalessearchparameters\">List Search Parameters</a> with `PROFILE_LANGUAGE` type to find out the possible values.\n  \nNative filter : Personal / Profile language\n  ",
                    "type": "array",
                    "items": {
                      "type": "string"
                    }
                  },
                  "years_of_experience": {
                    "description": "A list of years ranges.",
                    "type": "array",
                    "items": {
                      "description": "\n  \nNative filter : Personal / Years of experience\n  ",
                      "type": "object",
                      "properties": {
                        "min": {
                          "type": "number",
                          "enum": [
                            1,
                            3,
                            6,
                            10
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
                                3
                              ]
                            },
                            {
                              "type": "number",
                              "enum": [
                                6
                              ]
                            },
                            {
                              "type": "number",
                              "enum": [
                                10
                              ]
                            }
                          ]
                        },
                        "max": {
                          "type": "number",
                          "enum": [
                            1,
                            2,
                            5,
                            10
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
                                2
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
                            }
                          ]
                        }
                      }
                    }
                  },
                  "group": {
                    "description": "\n  \nNative filter : Personal / Groups\n  ",
                    "type": "object",
                    "properties": {
                      "include": {
                        "description": "A list of parameter IDs. Use <a href=\"https://developer.unipile.com/v2.0/reference/getsalessearchparameters\">List Search Parameters</a> with `GROUP` type to find out the possible values.",
                        "type": "array",
                        "items": {
                          "type": "string"
                        }
                      },
                      "exclude": {
                        "description": "A list of parameter IDs. Use <a href=\"https://developer.unipile.com/v2.0/reference/getsalessearchparameters\">List Search Parameters</a> with `GROUP` type to find out the possible values.",
                        "type": "array",
                        "items": {
                          "type": "string"
                        }
                      }
                    }
                  },
                  "school": {
                    "description": "\n  \nNative filter : Personal / School\n  ",
                    "type": "object",
                    "properties": {
                      "include": {
                        "description": "A list of parameter IDs. Use <a href=\"https://developer.unipile.com/v2.0/reference/getsalessearchparameters\">List Search Parameters</a> with `SCHOOL` type to find out the possible values.",
                        "type": "array",
                        "items": {
                          "type": "string"
                        }
                      },
                      "exclude": {
                        "description": "A list of parameter IDs. Use <a href=\"https://developer.unipile.com/v2.0/reference/getsalessearchparameters\">List Search Parameters</a> with `SCHOOL` type to find out the possible values.",
                        "type": "array",
                        "items": {
                          "type": "string"
                        }
                      }
                    }
                  },
                  "following_your_company": {
                    "description": "Whether the users are following your company.\n  \nNative filter : Buyer intent / Following your company\n  ",
                    "type": "boolean"
                  },
                  "viewed_your_profile_recently": {
                    "description": "Whether the users visited your profile recently.\n  \nNative filter : Buyer intent / Viewed your profile recently\n  ",
                    "type": "boolean"
                  },
                  "network_distance": {
                    "description": "A list of connection degrees (1 for First, 2 for Second, 3 for Third+ and GROUP for Common group members).\n  \nNative filter : Best path in / Connection\n  ",
                    "type": "array",
                    "items": {
                      "anyOf": [
                        {
                          "type": "number",
                          "enum": [
                            1,
                            2,
                            3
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
                                2
                              ]
                            },
                            {
                              "type": "number",
                              "enum": [
                                3
                              ]
                            }
                          ]
                        },
                        {
                          "type": "string",
                          "enum": [
                            "GROUP"
                          ]
                        }
                      ]
                    }
                  },
                  "connections_of": {
                    "description": "A list of parameter IDs. Use <a href=\"https://developer.unipile.com/v2.0/reference/getsalessearchparameters\">List Search Parameters</a> with `RELATION` type to find out the possible values.\n  \nNative filter : Best path in / Connections of\n  ",
                    "type": "array",
                    "items": {
                      "type": "string"
                    }
                  },
                  "past_colleague": {
                    "description": "Whether the users are past colleagues of yours.\n  \nNative filter : Best path in / Past colleague\n  ",
                    "type": "boolean"
                  },
                  "shared_experiences": {
                    "description": "Whether the users share professionnal experiences with you.\n  \nNative filter : Buyer intent / Shared experiences\n  ",
                    "type": "boolean"
                  },
                  "changed_jobs": {
                    "description": "Whether the users recently changed jobs.\n  \nNative filter : Recent updates / Changed jobs\n  ",
                    "type": "boolean"
                  },
                  "posted_on_linkedin": {
                    "description": "Whether the users recently published posts on LinkedIn.\n  \nNative filter : Recent updates / Posted on Linkedin\n  ",
                    "type": "boolean"
                  },
                  "persona": {
                    "description": "A list of parameter IDs. Use <a href=\"https://developer.unipile.com/v2.0/reference/getsalessearchparameters\">List Search Parameters</a> with `PERSONA` type to find out the possible values.\n  \nNative filter : Workflow / Persona\n  ",
                    "type": "array",
                    "items": {
                      "type": "string"
                    }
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
                  },
                  "lead_list": {
                    "description": "\n  \nNative filter : Workflow / Lead lists\n  ",
                    "type": "object",
                    "properties": {
                      "include": {
                        "description": "A list of parameter IDs. Use <a href=\"https://developer.unipile.com/v2.0/reference/getsalessearchparameters\">List Search Parameters</a> with `LEAD_LIST` type to find out the possible values.",
                        "type": "array",
                        "items": {
                          "type": "string"
                        }
                      },
                      "exclude": {
                        "description": "A list of parameter IDs. Use <a href=\"https://developer.unipile.com/v2.0/reference/getsalessearchparameters\">List Search Parameters</a> with `LEAD_LIST` type to find out the possible values.",
                        "type": "array",
                        "items": {
                          "type": "string"
                        }
                      }
                    }
                  },
                  "recent_interaction": {
                    "description": "\n  \nNative filter : Workflow / People you interacted with\n  ",
                    "type": "object",
                    "properties": {
                      "viewed_profile": {
                        "description": "Whether you recently visited the users's profiles.\n                 Explicitely set True or False to include or exclude the option.\n  \nNative filter : Viewed profile\n  ",
                        "type": "boolean"
                      },
                      "messaged": {
                        "description": "Whether you recently sent a message to the users.\n                 Explicitely set True or False to include or exclude the option.\n  \nNative filter : Messaged\n  ",
                        "type": "boolean"
                      }
                    }
                  },
                  "saved_resources": {
                    "description": "\n  \nNative filter : Workflow / Saved leads and accounts\n  ",
                    "type": "object",
                    "properties": {
                      "saved_leads": {
                        "description": "Whether the users should be included in one of your lists.\n                 Explicitely set True or False to include or exclude the option.\n  \nNative filter : All my saved leads\n  ",
                        "type": "boolean"
                      },
                      "saved_accounts": {
                        "description": "Whether the users should be included in one of your lists.\n                 Explicitely set True or False to include or exclude the option.\n  \nNative filter : All my saved accounts\n  ",
                        "type": "boolean"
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
            "name": "Perform sales people search",
            "language": "node",
            "install": "npm install unipile",
            "code": "import { UnipileLinkedIn } from 'unipile';\n\nconst ACCOUNT_ID = 'acc_123456789';\n\nconst unipileLinkedIn = new UnipileLinkedIn({ key: 'YOUR_API_KEY' });\n\nconst { data } = await unipileLinkedIn.performSalesPeopleSearch(\n  {\n    path: {\n      account_id: ACCOUNT_ID,\n    },\n    body: {\n      keywords: 'value',\n    },\n  }\n);"
          },
          {
            "name": "Perform sales people search",
            "language": "python",
            "install": "pip install git+https://github.com/unipile/unipile-python.git",
            "code": "import unipile\n\nACCOUNT_ID = \"acc_123456789\"\n\nconfiguration = unipile.Configuration()\nconfiguration.api_key[\"apiKey\"] = \"YOUR_API_KEY\"\n\nwith unipile.ApiClient(configuration) as api_client:\n    linked_in_api = unipile.LinkedInApi(api_client)\n\nresponse = linked_in_api.perform_sales_people_search(\n    ACCOUNT_ID,\n    {\n    'keywords': 'value',\n  }\n)"
          }
        ],
        "responses": {
          "200": {
            "description": "Default Response",
            "content": {
              "application/json": {
                "schema": {
                  "title": "People Search",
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
                          "network_distance",
                          "product",
                          "has_been_viewed",
                          "has_been_saved",
                          "has_posted_recently",
                          "has_viewed_your_profile",
                          "was_hired_recently",
                          "was_promoted_recently",
                          "follows_your_company",
                          "is_premium",
                          "is_past_colleague",
                          "is_open_profile",
                          "contact_info",
                          "lists_count",
                          "notes_count",
                          "education",
                          "skills",
                          "work_experience",
                          "languages",
                          "volunteering"
                        ],
                        "properties": {
                          "object": {
                            "type": "string",
                            "enum": [
                              "PeopleSearchResult"
                            ]
                          },
                          "id": {
                            "description": "The ID of the user.",
                            "type": "string"
                          },
                          "member_id": {
                            "description": "The LinkedIn internal member ID of the user.",
                            "type": "string"
                          },
                          "display_name": {
                            "description": "The display name of the User.",
                            "type": "string"
                          },
                          "public_identifier": {
                            "description": "The public identifier of the User.",
                            "type": "string"
                          },
                          "profile_url": {
                            "description": "The profile URL of the User.",
                            "type": "string"
                          },
                          "public_picture_url": {
                            "description": "The public picture URL of the User.",
                            "type": "string"
                          },
                          "public_picture_url_large": {
                            "description": "The public picture URL of the User in large size.",
                            "type": "string"
                          },
                          "relations_count": {
                            "description": "The number of relations of the User.",
                            "type": "number"
                          },
                          "location": {
                            "description": "The location of the User.",
                            "type": "string"
                          },
                          "headline": {
                            "description": "The headline of the User.",
                            "type": "string"
                          },
                          "network_distance": {
                            "allOf": [
                              {
                                "description": "Network distance to a User.\n      `SELF`: Yourself.\n      `FIRST_DEGREE`: 1st degree connection.\n      `SECOND_DEGREE`: 2nd degree connection (connection of a 1st degree).\n      `THIRD_DEGREE`: 3rd degree connection (connection of a 2nd degree).\n      `OUT_OF_NETWORK`: Unreachable user.'",
                                "anyOf": [
                                  {
                                    "type": "string",
                                    "enum": [
                                      "SELF"
                                    ]
                                  },
                                  {
                                    "type": "string",
                                    "enum": [
                                      "FIRST_DEGREE"
                                    ]
                                  },
                                  {
                                    "type": "string",
                                    "enum": [
                                      "SECOND_DEGREE"
                                    ]
                                  },
                                  {
                                    "type": "string",
                                    "enum": [
                                      "THIRD_DEGREE"
                                    ]
                                  },
                                  {
                                    "type": "string",
                                    "enum": [
                                      "OUT_OF_NETWORK"
                                    ]
                                  }
                                ]
                              },
                              {
                                "description": "Network distance to a User.\n      `SELF`: Yourself.\n      `FIRST_DEGREE`: 1st degree connection.\n      `SECOND_DEGREE`: 2nd degree connection (connection of a 1st degree).\n      `THIRD_DEGREE`: 3rd degree connection (connection of a 2nd degree).\n      `OUT_OF_NETWORK`: Unreachable user.'",
                                "anyOf": [
                                  {
                                    "type": "string",
                                    "enum": [
                                      "SELF"
                                    ]
                                  },
                                  {
                                    "type": "string",
                                    "enum": [
                                      "FIRST_DEGREE"
                                    ]
                                  },
                                  {
                                    "type": "string",
                                    "enum": [
                                      "SECOND_DEGREE"
                                    ]
                                  },
                                  {
                                    "type": "string",
                                    "enum": [
                                      "THIRD_DEGREE"
                                    ]
                                  },
                                  {
                                    "type": "string",
                                    "enum": [
                                      "OUT_OF_NETWORK"
                                    ]
                                  }
                                ]
                              }
                            ]
                          },
                          "can_send_inmail": {
                            "description": "Whether it is possible to send an inMail to this User.",
                            "type": "boolean"
                          },
                          "product": {
                            "type": "string",
                            "enum": [
                              "sales_navigator"
                            ]
                          },
                          "shared_relations_count": {
                            "description": "The number of relations that you share with the User.",
                            "type": "number"
                          },
                          "summary": {
                            "description": "The summary of the User.",
                            "type": "string"
                          },
                          "has_been_viewed": {
                            "description": "Whether you have already visited the User's profile.",
                            "type": "boolean"
                          },
                          "has_been_saved": {
                            "description": "Whether the User has been saved to a list.",
                            "type": "boolean"
                          },
                          "has_posted_recently": {
                            "description": "Whether the User has posted recently.",
                            "type": "boolean"
                          },
                          "has_viewed_your_profile": {
                            "description": "Whether the User has already visited your profile.",
                            "type": "boolean"
                          },
                          "was_hired_recently": {
                            "description": "Whether the User was hired recently.",
                            "type": "boolean"
                          },
                          "was_promoted_recently": {
                            "description": "Whether the User was promoted recently.",
                            "type": "boolean"
                          },
                          "follows_your_company": {
                            "description": "Whether the User is folliwing your company.",
                            "type": "boolean"
                          },
                          "is_premium": {
                            "description": "Whether the User has a premium subscription.",
                            "type": "boolean"
                          },
                          "is_past_colleague": {
                            "description": "Whether the User is a past colleague of yours.",
                            "type": "boolean"
                          },
                          "is_open_profile": {
                            "description": "Whether the User has an Open Profile. The Open Profile feature allows anyone on LinkedIn to contact a Premium member for free.",
                            "type": "boolean"
                          },
                          "websites": {
                            "description": "A list of websites of the User.",
                            "type": "array",
                            "items": {
                              "type": "string"
                            }
                          },
                          "addresses": {
                            "description": "A list of addresses of the User.",
                            "type": "array",
                            "items": {
                              "type": "string"
                            }
                          },
                          "contact_info": {
                            "description": "Contact information of the User.",
                            "type": "object",
                            "properties": {
                              "phones": {
                                "description": "A list of phone numbers of the User.",
                                "type": "array",
                                "items": {
                                  "type": "string"
                                }
                              },
                              "emails": {
                                "description": "A list of email addresses of the User.",
                                "type": "array",
                                "items": {
                                  "type": "string"
                                }
                              }
                            }
                          },
                          "latest_contact": {
                            "description": "The last contact you had with the User.",
                            "type": "object",
                            "required": [
                              "type",
                              "performed_at"
                            ],
                            "properties": {
                              "type": {
                                "type": "string",
                                "enum": [
                                  "MESSAGE",
                                  "INVITATION_SENT",
                                  "INVITATION_ACCEPTED",
                                  "PROFILE_VIEW"
                                ]
                              },
                              "performed_at": {
                                "description": "The date on which the action was performed. Uses ISO 8601 UTC datetime (YYYY-MM-DDTHH:MM:SS.sssZ).",
                                "type": "string"
                              },
                              "resource_id": {
                                "description": "The ID of the resource that may have been created, like a message or an invitation.",
                                "type": "string"
                              }
                            }
                          },
                          "lists_count": {
                            "description": "The number of lists you own on which the User appears.",
                            "type": "number"
                          },
                          "notes_count": {
                            "description": "The number of notes you own about the User.",
                            "type": "number"
                          },
                          "social_handles": {
                            "type": "object",
                            "properties": {
                              "twitter": {
                                "type": "string"
                              }
                            },
                            "description": "Social handles of the User."
                          },
                          "industry": {
                            "description": "The industry in which the User works.",
                            "type": "string"
                          },
                          "education": {
                            "type": "array",
                            "items": {
                              "type": "object",
                              "required": [
                                "school"
                              ],
                              "properties": {
                                "id": {
                                  "description": "Id of the education entry.",
                                  "type": "string"
                                },
                                "school": {
                                  "type": "object",
                                  "required": [
                                    "id"
                                  ],
                                  "properties": {
                                    "id": {
                                      "anyOf": [
                                        {
                                          "description": "Unique identifier of the school.",
                                          "type": "string"
                                        },
                                        {
                                          "type": "null"
                                        }
                                      ]
                                    },
                                    "name": {
                                      "description": "Name of the school.",
                                      "type": "string"
                                    },
                                    "picture_url": {
                                      "description": "Public url to the profile picture of the school.",
                                      "type": "string"
                                    },
                                    "profile_url": {
                                      "description": "Public url to the profile of the school.",
                                      "type": "string"
                                    }
                                  }
                                },
                                "degree": {
                                  "description": "Name of the degree.",
                                  "type": "string"
                                },
                                "description": {
                                  "description": "Description of the education.",
                                  "type": "string"
                                },
                                "activities": {
                                  "description": "Activities carried out during education.",
                                  "type": "string"
                                },
                                "skills": {
                                  "description": "Skills acquired through training.",
                                  "type": "array",
                                  "items": {
                                    "type": "string"
                                  }
                                },
                                "skills_preview": {
                                  "description": "Insight of the skills acquired through training.",
                                  "type": "string"
                                },
                                "grade": {
                                  "description": "Reached academic level of the education.",
                                  "type": "string"
                                },
                                "fields_of_study": {
                                  "description": "Fields of study of the education.",
                                  "type": "array",
                                  "items": {
                                    "type": "string"
                                  }
                                },
                                "started_on": {
                                  "description": "Start date of the education in MM/DD/YYYY format.",
                                  "type": "string"
                                },
                                "ended_on": {
                                  "description": "End date of the education in MM/DD/YYYY format.",
                                  "type": "string"
                                }
                              }
                            }
                          },
                          "skills": {
                            "type": "array",
                            "items": {
                              "type": "object",
                              "required": [
                                "name",
                                "endorsement_count"
                              ],
                              "properties": {
                                "name": {
                                  "description": "Name of the skill.",
                                  "type": "string"
                                },
                                "endorsement_count": {
                                  "description": "Number of people who endorsed the skill.",
                                  "type": "number"
                                }
                              }
                            }
                          },
                          "work_experience": {
                            "type": "array",
                            "items": {
                              "type": "object",
                              "required": [
                                "company",
                                "job_title"
                              ],
                              "properties": {
                                "id": {
                                  "description": "Id of the work experience entry.",
                                  "type": "string"
                                },
                                "company": {
                                  "type": "object",
                                  "required": [
                                    "id"
                                  ],
                                  "properties": {
                                    "name": {
                                      "description": "Name of the company.",
                                      "type": "string"
                                    },
                                    "id": {
                                      "anyOf": [
                                        {
                                          "description": "Unique identifier of the company.",
                                          "type": "string"
                                        },
                                        {
                                          "type": "null"
                                        }
                                      ]
                                    },
                                    "public_identifier": {
                                      "description": "Public identifier of the company.",
                                      "type": "string"
                                    },
                                    "picture_url": {
                                      "description": "Public url to the profile picture of the company.",
                                      "type": "string"
                                    },
                                    "profile_url": {
                                      "description": "Public url to the profile of the company.",
                                      "type": "string"
                                    },
                                    "industries": {
                                      "description": "Industry types of the company.",
                                      "type": "array",
                                      "items": {
                                        "type": "string"
                                      }
                                    },
                                    "headcount_range": {
                                      "description": "The employee count range reported for the company, when available.",
                                      "type": "object",
                                      "properties": {
                                        "from": {
                                          "description": "The lower bound of the employee count range.",
                                          "type": "number"
                                        },
                                        "to": {
                                          "description": "The upper bound of the employee count range.",
                                          "type": "number"
                                        }
                                      }
                                    }
                                  }
                                },
                                "job_title": {
                                  "description": "Job title of the experience.",
                                  "type": "string"
                                },
                                "started_on": {
                                  "description": "Start date of the experience in MM/DD/YYYY format.",
                                  "type": "string"
                                },
                                "ended_on": {
                                  "description": "End date of the experience in MM/DD/YYYY format.",
                                  "type": "string"
                                },
                                "location": {
                                  "description": "Location of the experience.",
                                  "type": "string"
                                },
                                "description": {
                                  "description": "Description of the experience.",
                                  "type": "string"
                                },
                                "employment_type": {
                                  "description": "Employment type of the experience.",
                                  "anyOf": [
                                    {
                                      "type": "string",
                                      "enum": [
                                        "SELF_EMPLOYED"
                                      ]
                                    },
                                    {
                                      "type": "string",
                                      "enum": [
                                        "CONTRACT"
                                      ]
                                    },
                                    {
                                      "type": "string",
                                      "enum": [
                                        "CONTRACT_PART_TIME"
                                      ]
                                    },
                                    {
                                      "type": "string",
                                      "enum": [
                                        "PERMANENT"
                                      ]
                                    },
                                    {
                                      "type": "string",
                                      "enum": [
                                        "PERMANENT_PART_TIME"
                                      ]
                                    },
                                    {
                                      "type": "string",
                                      "enum": [
                                        "INTERNSHIP"
                                      ]
                                    },
                                    {
                                      "type": "string",
                                      "enum": [
                                        "APPRENTICESHIP"
                                      ]
                                    },
                                    {
                                      "type": "string",
                                      "enum": [
                                        "FREELANCE"
                                      ]
                                    },
                                    {
                                      "type": "string",
                                      "enum": [
                                        "FREELANCE_ARTS_WORKER"
                                      ]
                                    },
                                    {
                                      "type": "string",
                                      "enum": [
                                        "CIVIL_SERVICE_INTERNSHIP"
                                      ]
                                    },
                                    {
                                      "type": "string",
                                      "enum": [
                                        "VOLUNTEERING"
                                      ]
                                    },
                                    {
                                      "type": "string",
                                      "enum": [
                                        "CIVIL_SERVANT"
                                      ]
                                    },
                                    {
                                      "type": "string",
                                      "enum": [
                                        "TEMPORARY"
                                      ]
                                    }
                                  ]
                                },
                                "workplace_type": {
                                  "description": "Workplace type of the experience.",
                                  "type": "string",
                                  "enum": [
                                    "ON_SITE",
                                    "HYBRID",
                                    "REMOTE"
                                  ]
                                },
                                "skills": {
                                  "description": "Skills acquired with experience.",
                                  "type": "array",
                                  "items": {
                                    "type": "string"
                                  }
                                },
                                "skills_preview": {
                                  "description": "Insight of the skills acquired with experience.",
                                  "type": "string"
                                }
                              }
                            }
                          },
                          "languages": {
                            "type": "array",
                            "items": {
                              "type": "object",
                              "required": [
                                "language"
                              ],
                              "properties": {
                                "language": {
                                  "description": "Name of the language.",
                                  "type": "string"
                                },
                                "proficiency": {
                                  "description": "Level of fluency in the language.",
                                  "anyOf": [
                                    {
                                      "type": "string",
                                      "enum": [
                                        "ELEMENTARY"
                                      ]
                                    },
                                    {
                                      "type": "string",
                                      "enum": [
                                        "LIMITED_WORKING"
                                      ]
                                    },
                                    {
                                      "type": "string",
                                      "enum": [
                                        "PROFESSIONAL_WORKING"
                                      ]
                                    },
                                    {
                                      "type": "string",
                                      "enum": [
                                        "FULL_PROFESSIONAL"
                                      ]
                                    },
                                    {
                                      "type": "string",
                                      "enum": [
                                        "NATIVE_OR_BILINGUAL"
                                      ]
                                    }
                                  ]
                                }
                              }
                            }
                          },
                          "volunteering": {
                            "type": "array",
                            "items": {
                              "type": "object",
                              "required": [
                                "role"
                              ],
                              "properties": {
                                "organization": {
                                  "type": "object",
                                  "required": [
                                    "id"
                                  ],
                                  "properties": {
                                    "name": {
                                      "description": "Name of the company.",
                                      "type": "string"
                                    },
                                    "id": {
                                      "anyOf": [
                                        {
                                          "description": "Unique identifier of the company.",
                                          "type": "string"
                                        },
                                        {
                                          "type": "null"
                                        }
                                      ]
                                    },
                                    "public_identifier": {
                                      "description": "Public identifier of the company.",
                                      "type": "string"
                                    },
                                    "picture_url": {
                                      "description": "Public url to the profile picture of the company.",
                                      "type": "string"
                                    },
                                    "profile_url": {
                                      "description": "Public url to the profile of the company.",
                                      "type": "string"
                                    },
                                    "industries": {
                                      "description": "Industry types of the company.",
                                      "type": "array",
                                      "items": {
                                        "type": "string"
                                      }
                                    },
                                    "headcount_range": {
                                      "description": "The employee count range reported for the company, when available.",
                                      "type": "object",
                                      "properties": {
                                        "from": {
                                          "description": "The lower bound of the employee count range.",
                                          "type": "number"
                                        },
                                        "to": {
                                          "description": "The upper bound of the employee count range.",
                                          "type": "number"
                                        }
                                      }
                                    }
                                  }
                                },
                                "role": {
                                  "description": "Role in the experience.",
                                  "type": "string"
                                },
                                "cause": {
                                  "description": "Cause of the experience.",
                                  "type": "string"
                                },
                                "description": {
                                  "description": "Description of the experience.",
                                  "type": "string"
                                },
                                "started_on": {
                                  "description": "Start date of the experience in MM/DD/YYYY format.",
                                  "type": "string"
                                },
                                "ended_on": {
                                  "description": "End date of the experience in MM/DD/YYYY format.",
                                  "type": "string"
                                }
                              }
                            }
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