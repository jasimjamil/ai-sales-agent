---
updatedAt: 2026-11-18T16:15:24.000Z
agentTools:
  projectIndex: https://developer.unipile.com/v2.0/llms.txt
---

# Register with Microsoft

To connect Microsoft accounts to Unipile via OAuth authentication, you need to register your app in Azure Active Directory (AAD). You will then configure Unipile to use your AAD application ID. If you encounter any difficulties registering your application in Azure AD, contact-us, and we'll be happy to assist you!

# Create Your Free Microsoft Azure Account

If you don't already have one, create your free Microsoft Azure account. You will use this account to create the Microsoft developer application used for authenticating end-users via OAuth with Unipile.

<br />

***

# Creating an App Registration

* Log in to <https://portal.azure.com> and go to the Microsoft Entra ID (previously Azure Active Directory) service.

<Image src="https://files.readme.io/b7b4591-1-Azure_Active_Directory.png" align="center" />

* Click on "New registration".

<Image src="https://files.readme.io/f22f350-2-new_registration.png" align="center" />

* You will be presented with the following screen:

1. **Name your app** (this name will be visible to customers).
2. **Set the audience for this app to the second option** "Accounts in any organizational directory (Any Microsoft Entra ID - Multitenant) and personal Microsoft accounts (e. g. Skype, Xbox)" to be able to log in to any Office 365 account (business and personal).

<br />

***

# Specifying Redirect URI

Head to the "Authentification" panel and click "Add Uri" on Web part and add :

`https://api.unipile.com/v2/auth/oauth/callback`

<br />

***

# Specifying API Permissions

Ensure your app has the correct API permissions:

* Head to the "API permissions" panel and click "Add a permission".

<Image src="https://files.readme.io/a90b991-5-Add_a_permission.png" align="center" />

* Choose the Microsoft Graph set of permissions.

<Image src="https://files.readme.io/dcf2d72-6-choose_microsoft_graph.png" align="center" />

* Then add all wanted permissions (Read more in [Methods & Scope](https://developer.unipile.com/v2.0/docs/oauth-permissions))

This is what your application permissions screen should look like.

<Image src="https://files.readme.io/a111759-8-_application_permissions_screen.png" align="center" />

<br />

***

# Creating OAuth Credentials

* Head to the "Certificates & secrets" panel and click "New client secret".

<Image src="https://files.readme.io/1a3779d-9-_New_client_secret.png" align="center" />

* Name the secret and set an expiration date of "Never", then click "Add".

<Image src="https://files.readme.io/0187642-10-_the_secret_and_set_an_expiration_date.png" align="center" />

* Copy the secret (column "Value") to a safe place. You won't be able to retrieve it from this page afterward!

<Image src="https://files.readme.io/ba37277-11-Copy_the_secret.png" align="center" />

<br />

***

# Configure Unipile to Use Your Microsoft OAuth Credentials

Go to the Unipile Dashboard and log in.

Open **Configuration → OAuth**, find **Microsoft Outlook**, and choose **Custom**.

Copy-paste the Application (Client) ID from the Overview page and the secret (value) from the Clients secrets page and click "Save".

You are now all set to start connecting Microsoft accounts to Unipile.

<br />

***

# Becoming a Verified Publisher

With verification :

<Image src="https://files.readme.io/2b9f3ff-consent-prompt.png" align="center" />

Without for professional account :

<Image src="https://files.readme.io/f849a4f-Screenshot_from_2024-05-30_11-47-15.png" align="center" />

<br />

## Create An Account

* Become a Verified Member of the Microsoft Partner Network (MPN): <https://partner.microsoft.com/en-US/partnership>
* In the first step, choose the "Partner" option, and on the next page, select "Microsoft AI Cloud Partner Program."<br />If you can't select "Microsoft AI Cloud Partner Program," it is because you need a work account. If your company does not have a Microsoft subscription, you need to create one by following the steps in the "To create a new tenant" section of this Microsoft tutorial: <https://learn.microsoft.com/en-us/entra/fundamentals/create-new-tenant><br />You will need a bank card, but you can choose the option not to be invoiced (only for usage you will not use). Complete the process by creating a user on your new tenant, e.g., <partner@yourcompany.onmicrosoft.com>, and restart the partner process with this account.
* Complete all your company information.

<br />

## Verify Your Domain

Create a file named "microsoft-identity-association.json" and host it to your website : https\:// YOUR DOMAIN .com/.well-known/microsoft-identity-association.json

```
  {
   "associatedApplications": [
      {
         "applicationId": "replace me with your app id (client)"
      }
   ]
  }
```

Click Verify and save domain.

<br />

## Add your Partner Global Account (PGA) ID to your Azure App

* Find your PGA ID following these instructions : <https://learn.microsoft.com/en-us/partner-center/account-structure>
* From the Azure portal home page, go to "App Registrations".
* Click on your app and click "Branding & properties".
* At the bottom of the page, enter your ID and click "Save".

When all is completed a blue checkmark appears next to your publisher display name in the Publisher Verification section.

You can find more details on [this page of Microsoft documentation](https://learn.microsoft.com/en-us/entra/identity-platform/publisher-verification-overview)