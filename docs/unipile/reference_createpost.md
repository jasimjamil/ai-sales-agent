---
updatedAt: 2026-04-24T15:33:11.000Z
agentTools:
  projectIndex: https://developer.unipile.com/v2.0/llms.txt
---

# Create a Post

Creates a new post.<br/><br/>Multipart supported, refer to <a href="https://developer.unipile.com/v2.0/reference/api-usage#sending-files">Sending Files</a>.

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
      "name": "Posts",
      "description": "Posts management"
    }
  ],
  "paths": {
    "/v2/{account_id}/posts": {
      "post": {
        "operationId": "createPost",
        "summary": "Create a Post",
        "tags": [
          "Posts"
        ],
        "description": "Creates a new post.<br/><br/>Multipart supported, refer to <a href=\"https://developer.unipile.com/v2.0/reference/api-usage#sending-files\">Sending Files</a>.",
        "requestBody": {
          "content": {
            "application/json": {
              "schema": {
                "type": "object",
                "required": [
                  "text"
                ],
                "properties": {
                  "text": {
                    "description": "Textual content of the post. User mentions can be added by inserting an @ followed by the ID or public identifier of the user (example: @JohnDoe).",
                    "type": "string"
                  },
                  "attachments": {
                    "description": "The list of files to appear in the post.",
                    "type": "array",
                    "items": {
                      "description": "A file to be uploaded.",
                      "additionalProperties": false,
                      "type": "object",
                      "required": [
                        "content",
                        "content_type",
                        "filename"
                      ],
                      "properties": {
                        "content": {
                          "description": "Content of the file encoded as base64. For large files, prefer using multipart, learn more here: https://developer.unipile.com/v2.0/reference/api-usage#sending-files",
                          "type": "string"
                        },
                        "content_type": {
                          "description": "<a href=\"https://developer.mozilla.org/en-US/docs/Web/HTTP/Basics_of_HTTP/MIME_types/Common_types\">MIME type</a> of the file.",
                          "type": "string"
                        },
                        "filename": {
                          "description": "Name of the file (including extension).",
                          "type": "string"
                        },
                        "metadata": {
                          "description": "Metadata of the the file.",
                          "type": "object",
                          "properties": {
                            "duration": {
                              "description": "Duration of the media file.",
                              "type": "number"
                            },
                            "waveform": {
                              "minItems": 1,
                              "maxItems": 64,
                              "description": "Waveform of an audio file sent as a voice note, as a list of up to 64 amplitude values between 0 and 100. When omitted, it is computed from the audio file if the provider displays one.",
                              "type": "array",
                              "items": {
                                "minimum": 0,
                                "maximum": 100,
                                "type": "integer"
                              }
                            }
                          }
                        }
                      }
                    }
                  },
                  "can_read": {
                    "description": "The visibility level for the new post (if supported by the provider).\n          - `anyone` is visible to anyone.\n          - `relations_only` is visible only to the user's relations.",
                    "default": "anyone",
                    "type": "string",
                    "enum": [
                      "anyone",
                      "relations_only"
                    ]
                  },
                  "can_comment": {
                    "description": "The comment control level for the new post (if supported by the provider).\n          - `anyone` anyone can comment.\n          - `relations_only` only to the user's relations can comment.\n          - `no_one` no one can comment.",
                    "default": "anyone",
                    "type": "string",
                    "enum": [
                      "anyone",
                      "relations_only",
                      "no_one"
                    ]
                  },
                  "quoted_post_id": {
                    "minLength": 1,
                    "description": "The ID of a Post to be quoted. For a simple repost without commentary, leave `text` as an empty string.",
                    "type": "string"
                  },
                  "post_as": {
                    "minLength": 1,
                    "description": "The ID of the User on whose behalf the post should be published (if supported by the provider).",
                    "type": "string"
                  },
                  "specifics": {
                    "allOf": [
                      {},
                      {
                        "description": "Object containing provider-specific post data.",
                        "type": "object",
                        "properties": {
                          "instagram": {
                            "description": "Specific options to apply if the provider of the targeted account is Instagram",
                            "type": "object",
                            "properties": {
                              "location_id": {
                                "description": "The ID of the location to tag the post with.",
                                "type": "string"
                              }
                            }
                          },
                          "linkedin": {
                            "description": "Specific options to apply if the provider of the targeted account is LinkedIn.",
                            "type": "object",
                            "properties": {
                              "document_title": {
                                "minLength": 1,
                                "maxLength": 58,
                                "description": "Display title of the document published with the post. Defaults to the attachment's file name when omitted. Only applies when a single document is attached.",
                                "type": "string"
                              }
                            }
                          }
                        }
                      }
                    ]
                  }
                }
              }
            }
          },
          "required": true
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
            "name": "Create post",
            "language": "node",
            "install": "npm install unipile",
            "code": "import { UnipilePosts } from 'unipile';\n\nconst ACCOUNT_ID = 'acc_123456789';\n\nconst unipilePosts = new UnipilePosts({ key: 'YOUR_API_KEY' });\n\nconst { data } = await unipilePosts.createPost(\n  {\n    path: {\n      account_id: ACCOUNT_ID,\n    },\n    body: {\n      text: 'Hello, world!',\n    },\n  }\n);"
          },
          {
            "name": "Create post",
            "language": "python",
            "install": "pip install git+https://github.com/unipile/unipile-python.git",
            "code": "import unipile\n\nACCOUNT_ID = \"acc_123456789\"\n\nconfiguration = unipile.Configuration()\nconfiguration.api_key[\"apiKey\"] = \"YOUR_API_KEY\"\n\nwith unipile.ApiClient(configuration) as api_client:\n    posts_api = unipile.PostsApi(api_client)\n\nresponse = posts_api.create_post(\n    ACCOUNT_ID,\n    {\n    'text': 'Hello, world!',\n  }\n)"
          }
        ],
        "responses": {
          "201": {
            "description": "Default Response",
            "content": {
              "application/json": {
                "schema": {
                  "title": "Post",
                  "type": "object",
                  "required": [
                    "object",
                    "id",
                    "share_url",
                    "created_at",
                    "text",
                    "author",
                    "user_reacted",
                    "permissions",
                    "reactions_counter",
                    "comments_counter",
                    "reposts_counter",
                    "attachments",
                    "is_repost"
                  ],
                  "properties": {
                    "object": {
                      "type": "string",
                      "enum": [
                        "Post"
                      ]
                    },
                    "id": {
                      "description": "The ID of the post for the provider.",
                      "type": "string"
                    },
                    "share_url": {
                      "description": "The URL to share the post.",
                      "type": "string"
                    },
                    "created_at": {
                      "description": "The creation date of the post. Uses ISO 8601 UTC datetime (YYYY-MM-DDTHH:MM:SS.sssZ).",
                      "type": "string"
                    },
                    "title": {
                      "description": "The title of the post.",
                      "type": "string"
                    },
                    "text": {
                      "description": "The text content of the post.",
                      "type": "string"
                    },
                    "author": {
                      "description": "The author of the post.",
                      "type": "object",
                      "required": [
                        "id",
                        "object",
                        "type",
                        "display_name"
                      ],
                      "properties": {
                        "id": {
                          "description": "Unique identifier of the user for the provider. Usually an internal identifier used by the API only.",
                          "type": "string"
                        },
                        "object": {
                          "type": "string",
                          "enum": [
                            "User"
                          ]
                        },
                        "type": {
                          "description": "Type of the user\n      - `individual` is an individual user.\n      - `organization` is an organization / business entity.\n      - `other` is an other type of entity.",
                          "type": "string",
                          "enum": [
                            "individual",
                            "organization",
                            "other"
                          ]
                        },
                        "public_identifier": {
                          "description": "Public identifier of the user for the provider. Usually a shareable tag visible in urls and profiles. ",
                          "type": "string"
                        },
                        "display_name": {
                          "description": "Display name of the user as exposed by the provider.",
                          "type": "string"
                        },
                        "first_name": {
                          "description": "First name of the user.",
                          "type": "string"
                        },
                        "last_name": {
                          "description": "Last name of the user.",
                          "type": "string"
                        },
                        "profile_url": {
                          "format": "uri",
                          "description": "Public url to the profile of the user.",
                          "type": "string"
                        },
                        "public_picture_url": {
                          "format": "uri",
                          "description": "Public url to the profile picture of the user.",
                          "type": "string"
                        },
                        "private_picture_download_url": {
                          "format": "uri",
                          "description": "Private url to download the profile picture of the user. This url require authentication.",
                          "type": "string"
                        },
                        "description": {
                          "description": "Description of the user.",
                          "type": "string"
                        },
                        "specifics": {
                          "description": "Provider-specific user data."
                        }
                      }
                    },
                    "user_reacted": {
                      "description": "If the account owner has reacted to this post, the value of the reaction (emoji unicode or reaction type), `true` if no details on the reaction, else `false`.",
                      "anyOf": [
                        {
                          "type": "boolean"
                        },
                        {
                          "type": "string"
                        }
                      ]
                    },
                    "permissions": {
                      "description": "The permissions for the account owner on the post.",
                      "type": "object",
                      "required": [
                        "can_share",
                        "can_react",
                        "can_post_comments"
                      ],
                      "properties": {
                        "can_share": {
                          "description": "Whether the account owner can share the post.",
                          "type": "boolean"
                        },
                        "can_react": {
                          "description": "Whether the account owner can react to the post.",
                          "type": "boolean"
                        },
                        "can_post_comments": {
                          "description": "Whether the account owner can comment on the post.",
                          "type": "boolean"
                        }
                      }
                    },
                    "reactions_counter": {
                      "description": "The counter of reactions to the post. `null` if counter is hidden.",
                      "anyOf": [
                        {
                          "description": "A list of reactions to the element.",
                          "type": "array",
                          "items": {
                            "type": "object",
                            "required": [
                              "reaction",
                              "count"
                            ],
                            "properties": {
                              "reaction": {
                                "description": "Value of the reaction. Usually an emoji unicode.",
                                "type": "string"
                              },
                              "count": {
                                "description": "The total count of this reaction.",
                                "type": "number"
                              }
                            }
                          }
                        },
                        {
                          "type": "null"
                        }
                      ]
                    },
                    "comments_counter": {
                      "description": "The number of comments to the post. `null` if counter is hidden.",
                      "anyOf": [
                        {
                          "type": "number"
                        },
                        {
                          "type": "null"
                        }
                      ]
                    },
                    "reposts_counter": {
                      "description": "The number of reposts of the post. `null` if counter is hidden.",
                      "anyOf": [
                        {
                          "type": "number"
                        },
                        {
                          "type": "null"
                        }
                      ]
                    },
                    "poll": {
                      "description": "Data about the poll if the post is a poll.",
                      "type": "object",
                      "required": [
                        "id",
                        "total_votes_count",
                        "question",
                        "is_open",
                        "options"
                      ],
                      "properties": {
                        "id": {
                          "description": "The ID of the poll.",
                          "type": "string"
                        },
                        "total_votes_count": {
                          "description": "The total number of votes for the poll.",
                          "type": "number"
                        },
                        "question": {
                          "description": "The question of the poll.",
                          "type": "string"
                        },
                        "is_open": {
                          "description": "Whether the poll is open. If the poll is closed, the user can only see the results.",
                          "type": "boolean"
                        },
                        "options": {
                          "type": "array",
                          "items": {
                            "type": "object",
                            "required": [
                              "id",
                              "text",
                              "win",
                              "votes_count"
                            ],
                            "properties": {
                              "id": {
                                "description": "The ID of the option.",
                                "type": "string"
                              },
                              "text": {
                                "description": "The displayed text of the option.",
                                "type": "string"
                              },
                              "win": {
                                "description": "Whether the option is the winning option.",
                                "type": "boolean"
                              },
                              "votes_count": {
                                "description": "The number of votes for this option.",
                                "type": "number"
                              }
                            }
                          }
                        }
                      }
                    },
                    "event": {
                      "description": "Data about the event if the post is an event.",
                      "type": "object",
                      "required": [
                        "id",
                        "name",
                        "online"
                      ],
                      "properties": {
                        "id": {
                          "description": "The ID of the event.",
                          "type": "string"
                        },
                        "name": {
                          "description": "The name of the event.",
                          "type": "string"
                        },
                        "url": {
                          "description": "The link to the event.",
                          "type": "string"
                        },
                        "online": {
                          "description": "Whether the event is an online event.",
                          "type": "boolean"
                        },
                        "location": {
                          "description": "The location of the event.",
                          "type": "string"
                        },
                        "description": {
                          "description": "The description of the event.",
                          "type": "string"
                        },
                        "public_picture_url": {
                          "format": "uri",
                          "description": "Public url to the picture of the event.",
                          "type": "string"
                        },
                        "starts_on": {
                          "description": "The date when the event will start. Uses ISO 8601 UTC datetime (YYYY-MM-DDTHH:MM:SS.sssZ).",
                          "type": "string"
                        },
                        "ends_on": {
                          "description": "The date when the event will end. Uses ISO 8601 UTC datetime (YYYY-MM-DDTHH:MM:SS.sssZ).",
                          "type": "string"
                        }
                      }
                    },
                    "attachments": {
                      "description": "List of post attachments.",
                      "type": "array",
                      "items": {
                        "anyOf": [
                          {
                            "title": "Audio",
                            "type": "object",
                            "required": [
                              "object",
                              "id",
                              "is_inline",
                              "mimetype",
                              "url",
                              "type",
                              "voice_note"
                            ],
                            "properties": {
                              "object": {
                                "type": "string",
                                "enum": [
                                  "Attachment"
                                ]
                              },
                              "id": {
                                "description": "The unique identifier of the attachment.",
                                "type": "string"
                              },
                              "file_size": {
                                "description": "The size of the attachment in bytes.",
                                "type": "number"
                              },
                              "is_inline": {
                                "description": "Is the attachment inline in the content.",
                                "type": "boolean"
                              },
                              "content_id": {
                                "description": "Reserved for email attachments. The Content-ID (CID) used to reference the attachment inline in the email HTML body via `cid:`. Provided without the surrounding angle brackets.",
                                "type": "string"
                              },
                              "is_unavailable": {
                                "description": "The attachment is not available for download because it was removed from provider servers.",
                                "type": "boolean"
                              },
                              "mimetype": {
                                "description": "The MIME type of the attachment.",
                                "type": "string"
                              },
                              "url": {
                                "description": "The URL to download the attachment.",
                                "type": "string"
                              },
                              "url_expires_at": {
                                "description": "The URL expiration timestamp. Uses ISO 8601 UTC datetime (YYYY-MM-DDTHH:MM:SS.sssZ).",
                                "type": "string"
                              },
                              "content": {
                                "description": "The file content encoded as base64, when available directly without an additional download.",
                                "type": "string"
                              },
                              "type": {
                                "type": "string",
                                "enum": [
                                  "audio"
                                ]
                              },
                              "duration": {
                                "description": "The duration of the audio in seconds.",
                                "type": "number"
                              },
                              "voice_note": {
                                "description": "The audio is a voice note (should be displayed differently)",
                                "type": "boolean"
                              },
                              "waveform": {
                                "description": "The waveform of the voice note, as a list of amplitude values between 0 and 100.",
                                "type": "array",
                                "items": {
                                  "minimum": 0,
                                  "maximum": 100,
                                  "type": "integer"
                                }
                              }
                            }
                          },
                          {
                            "title": "Image",
                            "type": "object",
                            "required": [
                              "object",
                              "id",
                              "is_inline",
                              "mimetype",
                              "url",
                              "type",
                              "sticker"
                            ],
                            "properties": {
                              "object": {
                                "type": "string",
                                "enum": [
                                  "Attachment"
                                ]
                              },
                              "id": {
                                "description": "The unique identifier of the attachment.",
                                "type": "string"
                              },
                              "file_size": {
                                "description": "The size of the attachment in bytes.",
                                "type": "number"
                              },
                              "is_inline": {
                                "description": "Is the attachment inline in the content.",
                                "type": "boolean"
                              },
                              "content_id": {
                                "description": "Reserved for email attachments. The Content-ID (CID) used to reference the attachment inline in the email HTML body via `cid:`. Provided without the surrounding angle brackets.",
                                "type": "string"
                              },
                              "is_unavailable": {
                                "description": "The attachment is not available for download because it was removed from provider servers.",
                                "type": "boolean"
                              },
                              "mimetype": {
                                "description": "The MIME type of the attachment.",
                                "type": "string"
                              },
                              "url": {
                                "description": "The URL to download the attachment.",
                                "type": "string"
                              },
                              "url_expires_at": {
                                "description": "The URL expiration timestamp. Uses ISO 8601 UTC datetime (YYYY-MM-DDTHH:MM:SS.sssZ).",
                                "type": "string"
                              },
                              "content": {
                                "description": "The file content encoded as base64, when available directly without an additional download.",
                                "type": "string"
                              },
                              "type": {
                                "type": "string",
                                "enum": [
                                  "img"
                                ]
                              },
                              "size": {
                                "description": "The size of the image in pixels.",
                                "type": "object",
                                "required": [
                                  "height",
                                  "width"
                                ],
                                "properties": {
                                  "height": {
                                    "type": "number"
                                  },
                                  "width": {
                                    "type": "number"
                                  }
                                }
                              },
                              "sticker": {
                                "description": "The image is a sticker (should be displayed differently)",
                                "type": "boolean"
                              }
                            }
                          },
                          {
                            "title": "Video",
                            "type": "object",
                            "required": [
                              "object",
                              "id",
                              "is_inline",
                              "mimetype",
                              "url",
                              "type",
                              "size",
                              "gif"
                            ],
                            "properties": {
                              "object": {
                                "type": "string",
                                "enum": [
                                  "Attachment"
                                ]
                              },
                              "id": {
                                "description": "The unique identifier of the attachment.",
                                "type": "string"
                              },
                              "file_size": {
                                "description": "The size of the attachment in bytes.",
                                "type": "number"
                              },
                              "is_inline": {
                                "description": "Is the attachment inline in the content.",
                                "type": "boolean"
                              },
                              "content_id": {
                                "description": "Reserved for email attachments. The Content-ID (CID) used to reference the attachment inline in the email HTML body via `cid:`. Provided without the surrounding angle brackets.",
                                "type": "string"
                              },
                              "is_unavailable": {
                                "description": "The attachment is not available for download because it was removed from provider servers.",
                                "type": "boolean"
                              },
                              "mimetype": {
                                "description": "The MIME type of the attachment.",
                                "type": "string"
                              },
                              "url": {
                                "description": "The URL to download the attachment.",
                                "type": "string"
                              },
                              "url_expires_at": {
                                "description": "The URL expiration timestamp. Uses ISO 8601 UTC datetime (YYYY-MM-DDTHH:MM:SS.sssZ).",
                                "type": "string"
                              },
                              "content": {
                                "description": "The file content encoded as base64, when available directly without an additional download.",
                                "type": "string"
                              },
                              "type": {
                                "type": "string",
                                "enum": [
                                  "video"
                                ]
                              },
                              "duration": {
                                "description": "The duration of the video in seconds.",
                                "type": "number"
                              },
                              "size": {
                                "description": "The size of the video in pixels.",
                                "type": "object",
                                "required": [
                                  "height",
                                  "width"
                                ],
                                "properties": {
                                  "height": {
                                    "type": "number"
                                  },
                                  "width": {
                                    "type": "number"
                                  }
                                }
                              },
                              "gif": {
                                "description": "The video is a GIF (should be displayed differently)",
                                "type": "boolean"
                              }
                            }
                          },
                          {
                            "title": "File / Document",
                            "type": "object",
                            "required": [
                              "object",
                              "id",
                              "is_inline",
                              "mimetype",
                              "url",
                              "type",
                              "filename"
                            ],
                            "properties": {
                              "object": {
                                "type": "string",
                                "enum": [
                                  "Attachment"
                                ]
                              },
                              "id": {
                                "description": "The unique identifier of the attachment.",
                                "type": "string"
                              },
                              "file_size": {
                                "description": "The size of the attachment in bytes.",
                                "type": "number"
                              },
                              "is_inline": {
                                "description": "Is the attachment inline in the content.",
                                "type": "boolean"
                              },
                              "content_id": {
                                "description": "Reserved for email attachments. The Content-ID (CID) used to reference the attachment inline in the email HTML body via `cid:`. Provided without the surrounding angle brackets.",
                                "type": "string"
                              },
                              "is_unavailable": {
                                "description": "The attachment is not available for download because it was removed from provider servers.",
                                "type": "boolean"
                              },
                              "mimetype": {
                                "description": "The MIME type of the attachment.",
                                "type": "string"
                              },
                              "url": {
                                "description": "The URL to download the attachment.",
                                "type": "string"
                              },
                              "url_expires_at": {
                                "description": "The URL expiration timestamp. Uses ISO 8601 UTC datetime (YYYY-MM-DDTHH:MM:SS.sssZ).",
                                "type": "string"
                              },
                              "content": {
                                "description": "The file content encoded as base64, when available directly without an additional download.",
                                "type": "string"
                              },
                              "type": {
                                "type": "string",
                                "enum": [
                                  "file"
                                ]
                              },
                              "filename": {
                                "description": "The name of the file, including the extension.",
                                "type": "string"
                              }
                            }
                          },
                          {
                            "title": "Media Share",
                            "type": "object",
                            "required": [
                              "object",
                              "id",
                              "is_inline",
                              "mimetype",
                              "url",
                              "type",
                              "media_type"
                            ],
                            "properties": {
                              "object": {
                                "type": "string",
                                "enum": [
                                  "Attachment"
                                ]
                              },
                              "id": {
                                "description": "The unique identifier of the attachment.",
                                "type": "string"
                              },
                              "file_size": {
                                "description": "The size of the attachment in bytes.",
                                "type": "number"
                              },
                              "is_inline": {
                                "description": "Is the attachment inline in the content.",
                                "type": "boolean"
                              },
                              "content_id": {
                                "description": "Reserved for email attachments. The Content-ID (CID) used to reference the attachment inline in the email HTML body via `cid:`. Provided without the surrounding angle brackets.",
                                "type": "string"
                              },
                              "is_unavailable": {
                                "description": "The attachment is not available for download because it was removed from provider servers.",
                                "type": "boolean"
                              },
                              "mimetype": {
                                "description": "The MIME type of the attachment.",
                                "type": "string"
                              },
                              "url": {
                                "description": "The URL of the shared content.",
                                "type": "string"
                              },
                              "url_expires_at": {
                                "description": "The URL expiration timestamp. Uses ISO 8601 UTC datetime (YYYY-MM-DDTHH:MM:SS.sssZ).",
                                "type": "string"
                              },
                              "content": {
                                "description": "The file content encoded as base64, when available directly without an additional download.",
                                "type": "string"
                              },
                              "type": {
                                "type": "string",
                                "enum": [
                                  "shared_content"
                                ]
                              },
                              "media_type": {
                                "description": "The type of content being shared.",
                                "type": "string",
                                "enum": [
                                  "post",
                                  "story",
                                  "url",
                                  "reel",
                                  "job_posting"
                                ]
                              },
                              "author": {
                                "description": "The author of the shared content, if applicable.",
                                "type": "string"
                              },
                              "description": {
                                "description": "A brief description of the shared content.",
                                "type": "string"
                              }
                            }
                          },
                          {
                            "title": "Contact Card",
                            "type": "object",
                            "required": [
                              "object",
                              "id",
                              "is_inline",
                              "mimetype",
                              "url",
                              "type",
                              "phones",
                              "emails"
                            ],
                            "properties": {
                              "object": {
                                "type": "string",
                                "enum": [
                                  "Attachment"
                                ]
                              },
                              "id": {
                                "description": "The unique identifier of the attachment.",
                                "type": "string"
                              },
                              "file_size": {
                                "description": "The size of the attachment in bytes.",
                                "type": "number"
                              },
                              "is_inline": {
                                "description": "Is the attachment inline in the content.",
                                "type": "boolean"
                              },
                              "content_id": {
                                "description": "Reserved for email attachments. The Content-ID (CID) used to reference the attachment inline in the email HTML body via `cid:`. Provided without the surrounding angle brackets.",
                                "type": "string"
                              },
                              "is_unavailable": {
                                "description": "The attachment is not available for download because it was removed from provider servers.",
                                "type": "boolean"
                              },
                              "mimetype": {
                                "description": "The MIME type of the attachment.",
                                "type": "string"
                              },
                              "url": {
                                "description": "The URL to download the attachment.",
                                "type": "string"
                              },
                              "url_expires_at": {
                                "description": "The URL expiration timestamp. Uses ISO 8601 UTC datetime (YYYY-MM-DDTHH:MM:SS.sssZ).",
                                "type": "string"
                              },
                              "content": {
                                "description": "The file content encoded as base64, when available directly without an additional download.",
                                "type": "string"
                              },
                              "type": {
                                "type": "string",
                                "enum": [
                                  "contact_card"
                                ]
                              },
                              "display_name": {
                                "description": "The name of the shared contact.",
                                "type": "string"
                              },
                              "organization": {
                                "description": "The organization of the shared contact.",
                                "type": "string"
                              },
                              "phones": {
                                "description": "The phone numbers of the shared contact.",
                                "type": "array",
                                "items": {
                                  "type": "object",
                                  "required": [
                                    "number"
                                  ],
                                  "properties": {
                                    "number": {
                                      "description": "The phone number of the shared contact.",
                                      "type": "string"
                                    },
                                    "type": {
                                      "description": "The label of the phone number, as set by the contact owner (CELL, WORK, ...).",
                                      "type": "string"
                                    }
                                  }
                                }
                              },
                              "emails": {
                                "description": "The email addresses of the shared contact.",
                                "type": "array",
                                "items": {
                                  "type": "object",
                                  "required": [
                                    "address"
                                  ],
                                  "properties": {
                                    "address": {
                                      "description": "The email address of the shared contact.",
                                      "type": "string"
                                    },
                                    "type": {
                                      "description": "The label of the email address, as set by the contact owner (HOME, WORK, ...).",
                                      "type": "string"
                                    }
                                  }
                                }
                              }
                            }
                          }
                        ]
                      }
                    },
                    "analytics": {
                      "description": "Analytics data of the post.",
                      "type": "object",
                      "properties": {
                        "impressions_counter": {
                          "description": "The number of impressions of the post.",
                          "type": "number"
                        },
                        "engagements_counter": {
                          "description": "The number of engagements of the post.",
                          "type": "number"
                        },
                        "engagement_rate": {
                          "description": "The engagement rate of the post.",
                          "type": "number"
                        },
                        "clicks_counter": {
                          "description": "The number of clicks of the post.",
                          "type": "number"
                        },
                        "clickthrough_rate": {
                          "description": "The clickthrough rate of the post.",
                          "type": "number"
                        },
                        "page_viewers_from_this_post_counter": {
                          "description": "The number of page viewers from this post.",
                          "type": "number"
                        },
                        "followers_gained_from_this_post_counter": {
                          "description": "The number of followers gained from this post.",
                          "type": "number"
                        },
                        "users_reached_counter": {
                          "description": "The number of users reached from this post.",
                          "type": "number"
                        }
                      }
                    },
                    "specifics": {
                      "description": "Object containing provider-specific post data."
                    },
                    "is_repost": {
                      "description": "`true` if this post is reposted by someone without quote. Quoted post does not qualify as a repost.",
                      "type": "boolean"
                    },
                    "reposted_by": {
                      "description": "The user who reposted the post if `is_repost` is `true`.",
                      "type": "object",
                      "required": [
                        "id",
                        "object",
                        "type",
                        "display_name"
                      ],
                      "properties": {
                        "id": {
                          "description": "Unique identifier of the user for the provider. Usually an internal identifier used by the API only.",
                          "type": "string"
                        },
                        "object": {
                          "type": "string",
                          "enum": [
                            "User"
                          ]
                        },
                        "type": {
                          "description": "Type of the user\n      - `individual` is an individual user.\n      - `organization` is an organization / business entity.\n      - `other` is an other type of entity.",
                          "type": "string",
                          "enum": [
                            "individual",
                            "organization",
                            "other"
                          ]
                        },
                        "public_identifier": {
                          "description": "Public identifier of the user for the provider. Usually a shareable tag visible in urls and profiles. ",
                          "type": "string"
                        },
                        "display_name": {
                          "description": "Display name of the user as exposed by the provider.",
                          "type": "string"
                        },
                        "first_name": {
                          "description": "First name of the user.",
                          "type": "string"
                        },
                        "last_name": {
                          "description": "Last name of the user.",
                          "type": "string"
                        },
                        "profile_url": {
                          "format": "uri",
                          "description": "Public url to the profile of the user.",
                          "type": "string"
                        },
                        "public_picture_url": {
                          "format": "uri",
                          "description": "Public url to the profile picture of the user.",
                          "type": "string"
                        },
                        "private_picture_download_url": {
                          "format": "uri",
                          "description": "Private url to download the profile picture of the user. This url require authentication.",
                          "type": "string"
                        },
                        "description": {
                          "description": "Description of the user.",
                          "type": "string"
                        },
                        "specifics": {
                          "description": "Provider-specific user data."
                        }
                      }
                    },
                    "quoted_post": {
                      "description": "The post that is quoted in this post.",
                      "type": "object",
                      "required": [
                        "object",
                        "id",
                        "share_url",
                        "created_at",
                        "text",
                        "author",
                        "user_reacted",
                        "permissions",
                        "reactions_counter",
                        "comments_counter",
                        "reposts_counter",
                        "attachments"
                      ],
                      "properties": {
                        "object": {
                          "type": "string",
                          "enum": [
                            "Post"
                          ]
                        },
                        "id": {
                          "description": "The ID of the post for the provider.",
                          "type": "string"
                        },
                        "share_url": {
                          "description": "The URL to share the post.",
                          "type": "string"
                        },
                        "created_at": {
                          "description": "The creation date of the post. Uses ISO 8601 UTC datetime (YYYY-MM-DDTHH:MM:SS.sssZ).",
                          "type": "string"
                        },
                        "title": {
                          "description": "The title of the post.",
                          "type": "string"
                        },
                        "text": {
                          "description": "The text content of the post.",
                          "type": "string"
                        },
                        "author": {
                          "description": "The author of the post.",
                          "type": "object",
                          "required": [
                            "id",
                            "object",
                            "type",
                            "display_name"
                          ],
                          "properties": {
                            "id": {
                              "description": "Unique identifier of the user for the provider. Usually an internal identifier used by the API only.",
                              "type": "string"
                            },
                            "object": {
                              "type": "string",
                              "enum": [
                                "User"
                              ]
                            },
                            "type": {
                              "description": "Type of the user\n      - `individual` is an individual user.\n      - `organization` is an organization / business entity.\n      - `other` is an other type of entity.",
                              "type": "string",
                              "enum": [
                                "individual",
                                "organization",
                                "other"
                              ]
                            },
                            "public_identifier": {
                              "description": "Public identifier of the user for the provider. Usually a shareable tag visible in urls and profiles. ",
                              "type": "string"
                            },
                            "display_name": {
                              "description": "Display name of the user as exposed by the provider.",
                              "type": "string"
                            },
                            "first_name": {
                              "description": "First name of the user.",
                              "type": "string"
                            },
                            "last_name": {
                              "description": "Last name of the user.",
                              "type": "string"
                            },
                            "profile_url": {
                              "format": "uri",
                              "description": "Public url to the profile of the user.",
                              "type": "string"
                            },
                            "public_picture_url": {
                              "format": "uri",
                              "description": "Public url to the profile picture of the user.",
                              "type": "string"
                            },
                            "private_picture_download_url": {
                              "format": "uri",
                              "description": "Private url to download the profile picture of the user. This url require authentication.",
                              "type": "string"
                            },
                            "description": {
                              "description": "Description of the user.",
                              "type": "string"
                            },
                            "specifics": {
                              "description": "Provider-specific user data."
                            }
                          }
                        },
                        "user_reacted": {
                          "description": "If the account owner has reacted to this post, the value of the reaction (emoji unicode or reaction type), `true` if no details on the reaction, else `false`.",
                          "anyOf": [
                            {
                              "type": "boolean"
                            },
                            {
                              "type": "string"
                            }
                          ]
                        },
                        "permissions": {
                          "description": "The permissions for the account owner on the post.",
                          "type": "object",
                          "required": [
                            "can_share",
                            "can_react",
                            "can_post_comments"
                          ],
                          "properties": {
                            "can_share": {
                              "description": "Whether the account owner can share the post.",
                              "type": "boolean"
                            },
                            "can_react": {
                              "description": "Whether the account owner can react to the post.",
                              "type": "boolean"
                            },
                            "can_post_comments": {
                              "description": "Whether the account owner can comment on the post.",
                              "type": "boolean"
                            }
                          }
                        },
                        "reactions_counter": {
                          "description": "The counter of reactions to the post. `null` if counter is hidden.",
                          "anyOf": [
                            {
                              "description": "A list of reactions to the element.",
                              "type": "array",
                              "items": {
                                "type": "object",
                                "required": [
                                  "reaction",
                                  "count"
                                ],
                                "properties": {
                                  "reaction": {
                                    "description": "Value of the reaction. Usually an emoji unicode.",
                                    "type": "string"
                                  },
                                  "count": {
                                    "description": "The total count of this reaction.",
                                    "type": "number"
                                  }
                                }
                              }
                            },
                            {
                              "type": "null"
                            }
                          ]
                        },
                        "comments_counter": {
                          "description": "The number of comments to the post. `null` if counter is hidden.",
                          "anyOf": [
                            {
                              "type": "number"
                            },
                            {
                              "type": "null"
                            }
                          ]
                        },
                        "reposts_counter": {
                          "description": "The number of reposts of the post. `null` if counter is hidden.",
                          "anyOf": [
                            {
                              "type": "number"
                            },
                            {
                              "type": "null"
                            }
                          ]
                        },
                        "poll": {
                          "description": "Data about the poll if the post is a poll.",
                          "type": "object",
                          "required": [
                            "id",
                            "total_votes_count",
                            "question",
                            "is_open",
                            "options"
                          ],
                          "properties": {
                            "id": {
                              "description": "The ID of the poll.",
                              "type": "string"
                            },
                            "total_votes_count": {
                              "description": "The total number of votes for the poll.",
                              "type": "number"
                            },
                            "question": {
                              "description": "The question of the poll.",
                              "type": "string"
                            },
                            "is_open": {
                              "description": "Whether the poll is open. If the poll is closed, the user can only see the results.",
                              "type": "boolean"
                            },
                            "options": {
                              "type": "array",
                              "items": {
                                "type": "object",
                                "required": [
                                  "id",
                                  "text",
                                  "win",
                                  "votes_count"
                                ],
                                "properties": {
                                  "id": {
                                    "description": "The ID of the option.",
                                    "type": "string"
                                  },
                                  "text": {
                                    "description": "The displayed text of the option.",
                                    "type": "string"
                                  },
                                  "win": {
                                    "description": "Whether the option is the winning option.",
                                    "type": "boolean"
                                  },
                                  "votes_count": {
                                    "description": "The number of votes for this option.",
                                    "type": "number"
                                  }
                                }
                              }
                            }
                          }
                        },
                        "event": {
                          "description": "Data about the event if the post is an event.",
                          "type": "object",
                          "required": [
                            "id",
                            "name",
                            "online"
                          ],
                          "properties": {
                            "id": {
                              "description": "The ID of the event.",
                              "type": "string"
                            },
                            "name": {
                              "description": "The name of the event.",
                              "type": "string"
                            },
                            "url": {
                              "description": "The link to the event.",
                              "type": "string"
                            },
                            "online": {
                              "description": "Whether the event is an online event.",
                              "type": "boolean"
                            },
                            "location": {
                              "description": "The location of the event.",
                              "type": "string"
                            },
                            "description": {
                              "description": "The description of the event.",
                              "type": "string"
                            },
                            "public_picture_url": {
                              "format": "uri",
                              "description": "Public url to the picture of the event.",
                              "type": "string"
                            },
                            "starts_on": {
                              "description": "The date when the event will start. Uses ISO 8601 UTC datetime (YYYY-MM-DDTHH:MM:SS.sssZ).",
                              "type": "string"
                            },
                            "ends_on": {
                              "description": "The date when the event will end. Uses ISO 8601 UTC datetime (YYYY-MM-DDTHH:MM:SS.sssZ).",
                              "type": "string"
                            }
                          }
                        },
                        "attachments": {
                          "description": "List of post attachments.",
                          "type": "array",
                          "items": {
                            "anyOf": [
                              {
                                "title": "Audio",
                                "type": "object",
                                "required": [
                                  "object",
                                  "id",
                                  "is_inline",
                                  "mimetype",
                                  "url",
                                  "type",
                                  "voice_note"
                                ],
                                "properties": {
                                  "object": {
                                    "type": "string",
                                    "enum": [
                                      "Attachment"
                                    ]
                                  },
                                  "id": {
                                    "description": "The unique identifier of the attachment.",
                                    "type": "string"
                                  },
                                  "file_size": {
                                    "description": "The size of the attachment in bytes.",
                                    "type": "number"
                                  },
                                  "is_inline": {
                                    "description": "Is the attachment inline in the content.",
                                    "type": "boolean"
                                  },
                                  "content_id": {
                                    "description": "Reserved for email attachments. The Content-ID (CID) used to reference the attachment inline in the email HTML body via `cid:`. Provided without the surrounding angle brackets.",
                                    "type": "string"
                                  },
                                  "is_unavailable": {
                                    "description": "The attachment is not available for download because it was removed from provider servers.",
                                    "type": "boolean"
                                  },
                                  "mimetype": {
                                    "description": "The MIME type of the attachment.",
                                    "type": "string"
                                  },
                                  "url": {
                                    "description": "The URL to download the attachment.",
                                    "type": "string"
                                  },
                                  "url_expires_at": {
                                    "description": "The URL expiration timestamp. Uses ISO 8601 UTC datetime (YYYY-MM-DDTHH:MM:SS.sssZ).",
                                    "type": "string"
                                  },
                                  "content": {
                                    "description": "The file content encoded as base64, when available directly without an additional download.",
                                    "type": "string"
                                  },
                                  "type": {
                                    "type": "string",
                                    "enum": [
                                      "audio"
                                    ]
                                  },
                                  "duration": {
                                    "description": "The duration of the audio in seconds.",
                                    "type": "number"
                                  },
                                  "voice_note": {
                                    "description": "The audio is a voice note (should be displayed differently)",
                                    "type": "boolean"
                                  },
                                  "waveform": {
                                    "description": "The waveform of the voice note, as a list of amplitude values between 0 and 100.",
                                    "type": "array",
                                    "items": {
                                      "minimum": 0,
                                      "maximum": 100,
                                      "type": "integer"
                                    }
                                  }
                                }
                              },
                              {
                                "title": "Image",
                                "type": "object",
                                "required": [
                                  "object",
                                  "id",
                                  "is_inline",
                                  "mimetype",
                                  "url",
                                  "type",
                                  "sticker"
                                ],
                                "properties": {
                                  "object": {
                                    "type": "string",
                                    "enum": [
                                      "Attachment"
                                    ]
                                  },
                                  "id": {
                                    "description": "The unique identifier of the attachment.",
                                    "type": "string"
                                  },
                                  "file_size": {
                                    "description": "The size of the attachment in bytes.",
                                    "type": "number"
                                  },
                                  "is_inline": {
                                    "description": "Is the attachment inline in the content.",
                                    "type": "boolean"
                                  },
                                  "content_id": {
                                    "description": "Reserved for email attachments. The Content-ID (CID) used to reference the attachment inline in the email HTML body via `cid:`. Provided without the surrounding angle brackets.",
                                    "type": "string"
                                  },
                                  "is_unavailable": {
                                    "description": "The attachment is not available for download because it was removed from provider servers.",
                                    "type": "boolean"
                                  },
                                  "mimetype": {
                                    "description": "The MIME type of the attachment.",
                                    "type": "string"
                                  },
                                  "url": {
                                    "description": "The URL to download the attachment.",
                                    "type": "string"
                                  },
                                  "url_expires_at": {
                                    "description": "The URL expiration timestamp. Uses ISO 8601 UTC datetime (YYYY-MM-DDTHH:MM:SS.sssZ).",
                                    "type": "string"
                                  },
                                  "content": {
                                    "description": "The file content encoded as base64, when available directly without an additional download.",
                                    "type": "string"
                                  },
                                  "type": {
                                    "type": "string",
                                    "enum": [
                                      "img"
                                    ]
                                  },
                                  "size": {
                                    "description": "The size of the image in pixels.",
                                    "type": "object",
                                    "required": [
                                      "height",
                                      "width"
                                    ],
                                    "properties": {
                                      "height": {
                                        "type": "number"
                                      },
                                      "width": {
                                        "type": "number"
                                      }
                                    }
                                  },
                                  "sticker": {
                                    "description": "The image is a sticker (should be displayed differently)",
                                    "type": "boolean"
                                  }
                                }
                              },
                              {
                                "title": "Video",
                                "type": "object",
                                "required": [
                                  "object",
                                  "id",
                                  "is_inline",
                                  "mimetype",
                                  "url",
                                  "type",
                                  "size",
                                  "gif"
                                ],
                                "properties": {
                                  "object": {
                                    "type": "string",
                                    "enum": [
                                      "Attachment"
                                    ]
                                  },
                                  "id": {
                                    "description": "The unique identifier of the attachment.",
                                    "type": "string"
                                  },
                                  "file_size": {
                                    "description": "The size of the attachment in bytes.",
                                    "type": "number"
                                  },
                                  "is_inline": {
                                    "description": "Is the attachment inline in the content.",
                                    "type": "boolean"
                                  },
                                  "content_id": {
                                    "description": "Reserved for email attachments. The Content-ID (CID) used to reference the attachment inline in the email HTML body via `cid:`. Provided without the surrounding angle brackets.",
                                    "type": "string"
                                  },
                                  "is_unavailable": {
                                    "description": "The attachment is not available for download because it was removed from provider servers.",
                                    "type": "boolean"
                                  },
                                  "mimetype": {
                                    "description": "The MIME type of the attachment.",
                                    "type": "string"
                                  },
                                  "url": {
                                    "description": "The URL to download the attachment.",
                                    "type": "string"
                                  },
                                  "url_expires_at": {
                                    "description": "The URL expiration timestamp. Uses ISO 8601 UTC datetime (YYYY-MM-DDTHH:MM:SS.sssZ).",
                                    "type": "string"
                                  },
                                  "content": {
                                    "description": "The file content encoded as base64, when available directly without an additional download.",
                                    "type": "string"
                                  },
                                  "type": {
                                    "type": "string",
                                    "enum": [
                                      "video"
                                    ]
                                  },
                                  "duration": {
                                    "description": "The duration of the video in seconds.",
                                    "type": "number"
                                  },
                                  "size": {
                                    "description": "The size of the video in pixels.",
                                    "type": "object",
                                    "required": [
                                      "height",
                                      "width"
                                    ],
                                    "properties": {
                                      "height": {
                                        "type": "number"
                                      },
                                      "width": {
                                        "type": "number"
                                      }
                                    }
                                  },
                                  "gif": {
                                    "description": "The video is a GIF (should be displayed differently)",
                                    "type": "boolean"
                                  }
                                }
                              },
                              {
                                "title": "File / Document",
                                "type": "object",
                                "required": [
                                  "object",
                                  "id",
                                  "is_inline",
                                  "mimetype",
                                  "url",
                                  "type",
                                  "filename"
                                ],
                                "properties": {
                                  "object": {
                                    "type": "string",
                                    "enum": [
                                      "Attachment"
                                    ]
                                  },
                                  "id": {
                                    "description": "The unique identifier of the attachment.",
                                    "type": "string"
                                  },
                                  "file_size": {
                                    "description": "The size of the attachment in bytes.",
                                    "type": "number"
                                  },
                                  "is_inline": {
                                    "description": "Is the attachment inline in the content.",
                                    "type": "boolean"
                                  },
                                  "content_id": {
                                    "description": "Reserved for email attachments. The Content-ID (CID) used to reference the attachment inline in the email HTML body via `cid:`. Provided without the surrounding angle brackets.",
                                    "type": "string"
                                  },
                                  "is_unavailable": {
                                    "description": "The attachment is not available for download because it was removed from provider servers.",
                                    "type": "boolean"
                                  },
                                  "mimetype": {
                                    "description": "The MIME type of the attachment.",
                                    "type": "string"
                                  },
                                  "url": {
                                    "description": "The URL to download the attachment.",
                                    "type": "string"
                                  },
                                  "url_expires_at": {
                                    "description": "The URL expiration timestamp. Uses ISO 8601 UTC datetime (YYYY-MM-DDTHH:MM:SS.sssZ).",
                                    "type": "string"
                                  },
                                  "content": {
                                    "description": "The file content encoded as base64, when available directly without an additional download.",
                                    "type": "string"
                                  },
                                  "type": {
                                    "type": "string",
                                    "enum": [
                                      "file"
                                    ]
                                  },
                                  "filename": {
                                    "description": "The name of the file, including the extension.",
                                    "type": "string"
                                  }
                                }
                              },
                              {
                                "title": "Media Share",
                                "type": "object",
                                "required": [
                                  "object",
                                  "id",
                                  "is_inline",
                                  "mimetype",
                                  "url",
                                  "type",
                                  "media_type"
                                ],
                                "properties": {
                                  "object": {
                                    "type": "string",
                                    "enum": [
                                      "Attachment"
                                    ]
                                  },
                                  "id": {
                                    "description": "The unique identifier of the attachment.",
                                    "type": "string"
                                  },
                                  "file_size": {
                                    "description": "The size of the attachment in bytes.",
                                    "type": "number"
                                  },
                                  "is_inline": {
                                    "description": "Is the attachment inline in the content.",
                                    "type": "boolean"
                                  },
                                  "content_id": {
                                    "description": "Reserved for email attachments. The Content-ID (CID) used to reference the attachment inline in the email HTML body via `cid:`. Provided without the surrounding angle brackets.",
                                    "type": "string"
                                  },
                                  "is_unavailable": {
                                    "description": "The attachment is not available for download because it was removed from provider servers.",
                                    "type": "boolean"
                                  },
                                  "mimetype": {
                                    "description": "The MIME type of the attachment.",
                                    "type": "string"
                                  },
                                  "url": {
                                    "description": "The URL of the shared content.",
                                    "type": "string"
                                  },
                                  "url_expires_at": {
                                    "description": "The URL expiration timestamp. Uses ISO 8601 UTC datetime (YYYY-MM-DDTHH:MM:SS.sssZ).",
                                    "type": "string"
                                  },
                                  "content": {
                                    "description": "The file content encoded as base64, when available directly without an additional download.",
                                    "type": "string"
                                  },
                                  "type": {
                                    "type": "string",
                                    "enum": [
                                      "shared_content"
                                    ]
                                  },
                                  "media_type": {
                                    "description": "The type of content being shared.",
                                    "type": "string",
                                    "enum": [
                                      "post",
                                      "story",
                                      "url",
                                      "reel",
                                      "job_posting"
                                    ]
                                  },
                                  "author": {
                                    "description": "The author of the shared content, if applicable.",
                                    "type": "string"
                                  },
                                  "description": {
                                    "description": "A brief description of the shared content.",
                                    "type": "string"
                                  }
                                }
                              },
                              {
                                "title": "Contact Card",
                                "type": "object",
                                "required": [
                                  "object",
                                  "id",
                                  "is_inline",
                                  "mimetype",
                                  "url",
                                  "type",
                                  "phones",
                                  "emails"
                                ],
                                "properties": {
                                  "object": {
                                    "type": "string",
                                    "enum": [
                                      "Attachment"
                                    ]
                                  },
                                  "id": {
                                    "description": "The unique identifier of the attachment.",
                                    "type": "string"
                                  },
                                  "file_size": {
                                    "description": "The size of the attachment in bytes.",
                                    "type": "number"
                                  },
                                  "is_inline": {
                                    "description": "Is the attachment inline in the content.",
                                    "type": "boolean"
                                  },
                                  "content_id": {
                                    "description": "Reserved for email attachments. The Content-ID (CID) used to reference the attachment inline in the email HTML body via `cid:`. Provided without the surrounding angle brackets.",
                                    "type": "string"
                                  },
                                  "is_unavailable": {
                                    "description": "The attachment is not available for download because it was removed from provider servers.",
                                    "type": "boolean"
                                  },
                                  "mimetype": {
                                    "description": "The MIME type of the attachment.",
                                    "type": "string"
                                  },
                                  "url": {
                                    "description": "The URL to download the attachment.",
                                    "type": "string"
                                  },
                                  "url_expires_at": {
                                    "description": "The URL expiration timestamp. Uses ISO 8601 UTC datetime (YYYY-MM-DDTHH:MM:SS.sssZ).",
                                    "type": "string"
                                  },
                                  "content": {
                                    "description": "The file content encoded as base64, when available directly without an additional download.",
                                    "type": "string"
                                  },
                                  "type": {
                                    "type": "string",
                                    "enum": [
                                      "contact_card"
                                    ]
                                  },
                                  "display_name": {
                                    "description": "The name of the shared contact.",
                                    "type": "string"
                                  },
                                  "organization": {
                                    "description": "The organization of the shared contact.",
                                    "type": "string"
                                  },
                                  "phones": {
                                    "description": "The phone numbers of the shared contact.",
                                    "type": "array",
                                    "items": {
                                      "type": "object",
                                      "required": [
                                        "number"
                                      ],
                                      "properties": {
                                        "number": {
                                          "description": "The phone number of the shared contact.",
                                          "type": "string"
                                        },
                                        "type": {
                                          "description": "The label of the phone number, as set by the contact owner (CELL, WORK, ...).",
                                          "type": "string"
                                        }
                                      }
                                    }
                                  },
                                  "emails": {
                                    "description": "The email addresses of the shared contact.",
                                    "type": "array",
                                    "items": {
                                      "type": "object",
                                      "required": [
                                        "address"
                                      ],
                                      "properties": {
                                        "address": {
                                          "description": "The email address of the shared contact.",
                                          "type": "string"
                                        },
                                        "type": {
                                          "description": "The label of the email address, as set by the contact owner (HOME, WORK, ...).",
                                          "type": "string"
                                        }
                                      }
                                    }
                                  }
                                }
                              }
                            ]
                          }
                        },
                        "analytics": {
                          "description": "Analytics data of the post.",
                          "type": "object",
                          "properties": {
                            "impressions_counter": {
                              "description": "The number of impressions of the post.",
                              "type": "number"
                            },
                            "engagements_counter": {
                              "description": "The number of engagements of the post.",
                              "type": "number"
                            },
                            "engagement_rate": {
                              "description": "The engagement rate of the post.",
                              "type": "number"
                            },
                            "clicks_counter": {
                              "description": "The number of clicks of the post.",
                              "type": "number"
                            },
                            "clickthrough_rate": {
                              "description": "The clickthrough rate of the post.",
                              "type": "number"
                            },
                            "page_viewers_from_this_post_counter": {
                              "description": "The number of page viewers from this post.",
                              "type": "number"
                            },
                            "followers_gained_from_this_post_counter": {
                              "description": "The number of followers gained from this post.",
                              "type": "number"
                            },
                            "users_reached_counter": {
                              "description": "The number of users reached from this post.",
                              "type": "number"
                            }
                          }
                        },
                        "specifics": {
                          "description": "Object containing provider-specific post data."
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