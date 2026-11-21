---
updatedAt: 2026-11-06T15:31:08.000Z
agentTools:
  projectIndex: https://developer.unipile.com/v2.0/llms.txt
---

# Transfer Accounts & Subscription

This guide explains how to transfer your existing V1 subscription to V2 and optionally migrate your accounts and settings.

<br />

<Callout icon="⚠️" theme="warn">
  ### Important notice about transferring your V1 subscription to V2

  You can transfer your existing V1 subscription to use both V1 and V2 under a **unified billing model**.

  We do not add the usage of both versions together. Instead, we bill only the highest usage peak between V1 and V2. This allows you to migrate gradually without paying twice for accounts that are connected to both versions.

  For example, if your usage peaks at 100 accounts on V1 and 80 accounts on V2, you are billed for 100 accounts, not 180.

  If you choose not to transfer your subscription, you can maintain separate subscriptions for V1 and V2, with billing split across two separate subscriptions and invoices.
</Callout>

<br />

***

# How to transfer subscription and accounts ?

1. Sign up on v2 even if you already have an account on v1 : <https://dashboardv2.unipile.com/register>
2. Create your Organization

<Image src="https://files.readme.io/9f60e6ca0414e709b44a661129b0ccf264df9a1f2aa256b1424ea16dbaca56c7-Screenshot_2026-09-17_at_11.17.06.png" align="left" width="407px" border={true} wrap={false} />

<br />

3. Create a new Application

<Image src="https://files.readme.io/6f895672172ade7d88a4d080958f150f9e3c205b2fe5a8d7db035148ba3d3422-Screenshot_2026-09-17_at_11.17.21.png" align="left" width="407px" border={true} wrap={false} />

<br />

4. In that application, go to **API Keys** > **Service Keys** > **Create Service Key**, and name it Migration for example. ⚠️ **Using an Account API Key won't work.**

<Image src="https://files.readme.io/797a2f3fdd07423b071516f8d0ce404bd6cbf8e994da9ca58d884524e9363e20-Screenshot_2026-11-06_at_16.27.49.png" border={true} />

<br />

5. **Copy** the given token (it will be usefull in step 9)
6. Return to v1 : [https://dashboard.unipile.com/login](https://dashboard.unipile.com/login "https://dashboard.unipile.com/login")
7. Click on **Migrate to V2**

<Image src="https://files.readme.io/267fafacab1545e46914c550e9d39cf207f15ea107fd5be68fec92a04069025b-Screenshot_2026-07-03_at_10.05.10.png" border={true} />

<br />

8. Click continue then select what do you want to transfer to v2. Either the subscription only so you can work from scratch, or subscription with accounts and settings (this can be useful if you have a lot of accounts)
9. Paste your **V2 Service Key** and click Start copy.

<Image src="https://files.readme.io/cabf839e26f5a55413db64d645fb22efba0ca056cd99b8852fa8d7d6f04341fe-Screenshot_2026-07-03_at_10.05.45.png" align="center" border={true} />

<br />

<Callout icon="ℹ️" theme="info">
  ### You can rerun the migration

  You can start the migration again as many times as needed. If you have already migrated your accounts, a later run copies only the accounts that have not been copied to V2 yet, including newly connected accounts.

  <br />

  ### Account IDs and webhooks

  Migrated accounts have different IDs in V2 because V2 uses a different ID format. To find the corresponding V1 account ID, check the account's `metadata.v1_account_id` field in V2.

  Webhooks are not copied during migration. Recreate your webhooks manually in V2.

  <br />

  ### Migrating an account is a copy, not a move

  V1 and V2 are not separate connection environments. When you migrate an account, it is connected in V2 while the existing account remains connected in V1. The same provider account can therefore be connected to both versions at the same time without any issue.
</Callout>

<br />

<Callout icon="⚠️" theme="warn">
  ### WhatsApp accounts

  Existing sessions are preserved during the migration, except for WhatsApp accounts. WhatsApp accounts must be reconnected in V2.
</Callout>

<br />

10. You should now see your subscription status to "Subscribed" in your **Billing & Usage** section of v2, and accounts visible in the **Accounts** list.