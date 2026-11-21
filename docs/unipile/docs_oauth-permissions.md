---
updatedAt: 2026-11-18T16:15:24.000Z
agentTools:
  projectIndex: https://developer.unipile.com/v2.0/llms.txt
---

# Permissions required

Choose Google and Microsoft OAuth scopes for the Methods API and realtime events you use.

The tables below show which OAuth scopes the account owner must grant to call each Methods API endpoint or receive each realtime event. Find the methods and events your application uses, then combine their required scopes into one list.

There are two stages to requesting these permissions. First, declare the scopes when you [register your OAuth application with Google or Microsoft](https://developer.unipile.com/v2.0/docs/configure-oauth). This defines the permissions your application is allowed to ask account owners for. Add those scopes to the Provider OAuth settings in Unipile. Then, when an owner connects their account, Unipile requests the scopes from that owner for consent. You can request the configured scopes or a smaller set for an individual account using [Create Auth Link](https://developer.unipile.com/v2.0/reference/createauthlink) or [Start Auth Intent](https://developer.unipile.com/v2.0/reference/startauthintent). Only scopes granted for that account enable the corresponding methods and events.

The basic identity scopes are always requested: `openid` and `email` for Google, and `User.Read` for Microsoft. They let Unipile identify the account and obtain its email address. You can connect an account with only these basic scopes, but no email or calendar methods or realtime events will work.

The Email and Calendar products shown for the account in the Dashboard are determined automatically from the scopes granted at connection. A product can appear even if some of its methods or events are unavailable: each one still needs the scopes listed below. Google accepts a partial set of the scopes requested; Microsoft currently rejects the connection if fewer scopes are granted than requested. To change an existing account's permissions, [reconnect it](https://developer.unipile.com/v2.0/docs/configure-oauth).

Google scopes in the tables omit the `https://www.googleapis.com/auth/` prefix; use the full URL in your OAuth configuration. Microsoft names are delegated Microsoft Graph permissions. **`or` means any one of the listed scopes is sufficient; `and` means both are required.**

# Emails API

| Method                                        | Google                                                                      | Microsoft                                                                |
| :-------------------------------------------- | :-------------------------------------------------------------------------- | :----------------------------------------------------------------------- |
| [List all Emails](https://developer.unipile.com/v2.0/reference/getemailslist)          | `gmail.modify` or `gmail.readonly`                                          | `Mail.Read` or `Mail.ReadWrite` (`Mail.ReadBasic` with `meta_only=true`) |
| [List folder Emails](https://developer.unipile.com/v2.0/reference/getfolderemailslist) | `gmail.modify` or `gmail.readonly`                                          | `Mail.Read` or `Mail.ReadWrite` (`Mail.ReadBasic` with `meta_only=true`) |
| [Get an Email Thread](https://developer.unipile.com/v2.0/reference/getthread)          | `gmail.modify` or `gmail.readonly` (`gmail.metadata` with `meta_only=true`) | `Mail.Read` or `Mail.ReadWrite` (`Mail.ReadBasic` with `meta_only=true`) |
| [Get an Email](https://developer.unipile.com/v2.0/reference/getemail)                  | `gmail.modify` or `gmail.readonly` (`gmail.metadata` with `meta_only=true`) | `Mail.Read` or `Mail.ReadWrite` (`Mail.ReadBasic` with `meta_only=true`) |
| [Trash an Email](https://developer.unipile.com/v2.0/reference/trashemail)              | `gmail.modify`                                                              | `Mail.ReadWrite`                                                         |
| [Get an Email Attachment](https://developer.unipile.com/v2.0/reference/getattachment1) | `gmail.modify` or `gmail.readonly`                                          | `Mail.Read` or `Mail.ReadWrite`                                          |
| [Modify an Email](https://developer.unipile.com/v2.0/reference/modifyemail)            | `gmail.modify`                                                              | `Mail.ReadWrite`                                                         |
| [Unread an Email](https://developer.unipile.com/v2.0/reference/unreademail)            | `gmail.modify`                                                              | `Mail.ReadWrite`                                                         |
| [Read an Email](https://developer.unipile.com/v2.0/reference/reademail)                | `gmail.modify`                                                              | `Mail.ReadWrite`                                                         |
| [Send Email](https://developer.unipile.com/v2.0/docs/send-emails)                 | `gmail.modify` or `gmail.compose` or `gmail.send`¹                          | `Mail.Send` **and** `Mail.ReadWrite`²                                    |
| [List all Drafts](https://developer.unipile.com/v2.0/reference/getdraftslist)          | `gmail.modify` or `gmail.compose` or `gmail.readonly`                       | `Mail.Read` or `Mail.ReadWrite`                                          |
| [Get a Draft](https://developer.unipile.com/v2.0/reference/getdraft)                   | `gmail.modify` or `gmail.compose` or `gmail.readonly`                       | `Mail.Read` or `Mail.ReadWrite`                                          |
| [Create a Draft](https://developer.unipile.com/v2.0/reference/createdraft)             | `gmail.modify` or `gmail.compose`¹                                          | `Mail.ReadWrite`                                                         |
| [Delete a Draft](https://developer.unipile.com/v2.0/reference/deletedraft)             | `gmail.modify` or `gmail.compose`                                           | `Mail.ReadWrite`                                                         |
| [Update a Draft](https://developer.unipile.com/v2.0/reference/updatedraft)             | `gmail.modify` or `gmail.compose`¹                                          | `Mail.ReadWrite`                                                         |
| [Send a Draft](https://developer.unipile.com/v2.0/reference/senddraft)                 | `gmail.modify` or `gmail.compose`                                           | `Mail.Send` **and** `Mail.ReadWrite`²                                    |
| [List all Folders](https://developer.unipile.com/v2.0/reference/getfolderslist)        | `gmail.modify` or `gmail.labels` or `gmail.readonly` or `gmail.metadata`    | `Mail.ReadBasic` or `Mail.ReadWrite` or `Mail.Read`                      |
| [Get a Folder](https://developer.unipile.com/v2.0/reference/getfolder)                 | `gmail.modify` or `gmail.labels` or `gmail.readonly` or `gmail.metadata`    | `Mail.ReadBasic` or `Mail.ReadWrite` or `Mail.Read`                      |
| [Create a Folder](https://developer.unipile.com/v2.0/reference/createfolder)           | `gmail.modify` or `gmail.labels`                                            | `Mail.ReadWrite`                                                         |
| [Delete a Folder](https://developer.unipile.com/v2.0/reference/deletefolder)           | `gmail.modify` or `gmail.labels`                                            | `Mail.ReadWrite`                                                         |
| [Update a Folder](https://developer.unipile.com/v2.0/reference/updatefolder)           | `gmail.modify` or `gmail.labels`                                            | `Mail.ReadWrite`                                                         |
| [List all Email Senders](https://developer.unipile.com/v2.0/reference/getemailsenders) | `gmail.settings.basic` or `gmail.readonly` or `gmail.modify`                | `User.Read`                                                              |
| [List all Contacts](https://developer.unipile.com/v2.0/reference/getcontactslist)      | `contacts.readonly` or `contacts`                                           | `Contacts.Read` or `Contacts.ReadWrite`                                  |

¹ If `reply_to_message_id` is supplied, Unipile reads the original Gmail message. Add `gmail.metadata`, `gmail.readonly`, or `gmail.modify` to the sending/draft scope. Retaining existing attachments while updating a draft requires `gmail.readonly` or `gmail.modify`. Without an explicit `from`, Unipile uses the connected account's email if it cannot read the Gmail profile.

² Unipile creates or reads a draft before sending through Microsoft Graph; `Mail.Send` alone is insufficient. For Outlook `Modify an Email` or `Update a Draft`, requests that use categories also read the category list (`MailboxSettings.Read` or `MailboxSettings.ReadWrite`), and creating a new category requires `MailboxSettings.ReadWrite`.

<br />

***

# Calendar API

| Method                                                         | Google                                                                                           | Microsoft                                                                                |
| :------------------------------------------------------------- | :----------------------------------------------------------------------------------------------- | :--------------------------------------------------------------------------------------- |
| [List all Calendars](https://developer.unipile.com/v2.0/reference/getcalendarslist)                     | `calendar.calendarlist.readonly` or `calendar.calendarlist` or `calendar.readonly` or `calendar` | (`Calendars.ReadBasic` or `Calendars.Read` or `Calendars.ReadWrite`) **and** `User.Read` |
| [Get a Calendar](https://developer.unipile.com/v2.0/reference/getcalendar)                              | `calendar.calendars.readonly` or `calendar.calendars` or `calendar.readonly` or `calendar`       | (`Calendars.ReadBasic` or `Calendars.Read` or `Calendars.ReadWrite`) **and** `User.Read` |
| [Create a Calendar](https://developer.unipile.com/v2.0/reference/createcalendar)                        | `calendar`³                                                                                      | `Calendars.ReadWrite`                                                                    |
| [Update a Calendar](https://developer.unipile.com/v2.0/reference/updatecalendar)                        | `calendar.calendarlist` or `calendar`                                                            | `Calendars.ReadWrite`                                                                    |
| [Delete a Calendar](https://developer.unipile.com/v2.0/reference/deletecalendar)                        | `calendar.calendars` or `calendar`                                                               | `Calendars.ReadWrite`                                                                    |
| [List all calendar events](https://developer.unipile.com/v2.0/reference/getcalendareventlist)           | `calendar.events.readonly` or `calendar.events` or `calendar.readonly` or `calendar`             | `Calendars.Read` or `Calendars.ReadWrite`                                                |
| [Get a calendar event](https://developer.unipile.com/v2.0/reference/getcalendarevent)                   | `calendar.events.readonly` or `calendar.events` or `calendar.readonly` or `calendar`             | `Calendars.Read` or `Calendars.ReadWrite`                                                |
| [Create a calendar event](https://developer.unipile.com/v2.0/reference/createcalendarevent)             | `calendar.events` or `calendar`                                                                  | `Calendars.ReadWrite`                                                                    |
| [Update a calendar event](https://developer.unipile.com/v2.0/reference/updatecalendarevent)             | `calendar.events` or `calendar`                                                                  | `Calendars.ReadWrite`                                                                    |
| [Delete a Calendar event](https://developer.unipile.com/v2.0/reference/deletecalendarevent)             | `calendar.events` or `calendar`                                                                  | `Calendars.ReadWrite`                                                                    |
| [Respond to a calendar event](https://developer.unipile.com/v2.0/reference/setcalendareventrsvp)        | `calendar.events` or `calendar`                                                                  | `Calendars.ReadWrite`                                                                    |
| [Cancel a calendar event](https://developer.unipile.com/v2.0/reference/cancelcalendarevent)             | `calendar.events` or `calendar`                                                                  | `Calendars.ReadWrite`                                                                    |
| [Restore a cancelled calendar event](https://developer.unipile.com/v2.0/reference/restorecalendarevent) | `calendar.events` or `calendar`                                                                  | Not supported by Outlook                                                                 |

³ Creating a Google calendar with `background_color` makes a second `calendarList.update` call. The `calendar` scope covers both calls; without a color, `calendar.calendars` is sufficient.

# Realtime events

These are the event types emitted by the Google and Outlook realtime services. Select their scopes if your application needs the corresponding [webhooks](https://developer.unipile.com/v2.0/docs/configure-a-webhook). The scopes below follow Unipile's **current realtime checks**, which can be stricter than the provider API: a read-only Google Calendar scope, for example, can list events through the Methods API but does not enable calendar event polling.

| Event type                                                             | Google                                                                                                                        | Microsoft                                 |
| :--------------------------------------------------------------------- | :---------------------------------------------------------------------------------------------------------------------------- | :---------------------------------------- |
| `email.new`, `email.new.bounce`, `email.delete`                        | `gmail.readonly` or `gmail.modify`                                                                                            | `Mail.Read` or `Mail.ReadWrite`           |
| `email.draft.new`, `email.draft.delete`                                | `gmail.readonly` or `gmail.modify`                                                                                            | Not emitted by Outlook realtime           |
| `email.folder.create`, `email.folder.update`, `email.folder.delete`    | `gmail.labels` or `gmail.metadata` or `gmail.readonly` or `gmail.modify`                                                      | `Mail.Read` or `Mail.ReadWrite`           |
| `calendar.create`, `calendar.delete`                                   | `calendar`                                                                                                                    | `Calendars.Read` or `Calendars.ReadWrite` |
| `calendar.update`                                                      | Not emitted by Google realtime                                                                                                | `Calendars.Read` or `Calendars.ReadWrite` |
| `calendar.event.new`, `calendar.event.update`, `calendar.event.delete` | `calendar.events` **and** (`calendar.calendarlist.readonly` or `calendar.calendarlist` or `calendar.readonly` or `calendar`)⁴ | `Calendars.Read` or `Calendars.ReadWrite` |

⁴ Google realtime first calls `calendarList.list` to discover calendars, then `events.list` to poll them. `calendar.events` alone passes the event permission check but cannot complete discovery. The broad `calendar` scope covers discovery, but the current realtime check still requires `calendar.events` explicitly for event notifications.

For scope definitions and provider restrictions, see [Google Gmail scopes](https://developers.google.com/workspace/gmail/api/auth/scopes), [Google Calendar scopes](https://developers.google.com/workspace/calendar/api/auth), [Google People connections](https://developers.google.com/people/api/rest/v1/people.connections/list), and [Microsoft Graph permissions](https://learn.microsoft.com/en-us/graph/permissions-reference).