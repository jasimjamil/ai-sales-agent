---
updatedAt: 2026-11-04T09:39:47.000Z
agentTools:
  projectIndex: https://developer.unipile.com/v2.0/llms.txt
---

# Search companies

Learn how to search for companies on LinkedIn using Unipile API.

Whether you are using **LinkedIn Classic** or **Sales Navigator**, Unipile offers two methods tu run a search :

* **With filters** : you provide any combination of parameters directly in the method body. E.g. : location, headcount, industry, etc.
* **From URL** : you provide the URL of a LinkedIn native search so the filters can be automatically infered.

<br />

> 📘 Note about Search Parameters
>
> Many of the search filters on LinkedIn work with IDs that reference parameters, rather than the parameters themselves.
>
> For example, in the `location` filter, you cannot directly insert `San Francisco`, but instead you should use the corresponding city ID.
>
> Each LinkedIn product has an associated endpoint on Unipile to help you find the IDs of the parameters you need:
>
> * **Classic** : [List Classic Search Parameters](https://developer.unipile.com/v2.0/reference/getclassicsearchparameters)
> * **Sales Navigator** : [List Sales Navigator Search Parameters](https://developer.unipile.com/v2.0/reference/getsalessearchparameters)

> 📘 Note about pagination
>
> Pagination depends on the LinkedIn product. Classic companies search uses cursor-based pagination: omit `cursor`
> on the first request, then pass the response's `next_cursor` as `?cursor=<next_cursor>` while keeping the same
> request body. Stop when `next_cursor` is absent. `offset` and `limit` are not supported for Classic companies
> search. Sales Navigator companies search remains offset-based.

<br />

# Classic Search

## Search with filters

To get a list of companies search results with filters, use the [Perform Companies Search](https://developer.unipile.com/v2.0/reference/performclassiccompaniessearch) endpoint with a parameters body.

```node
const { data } = await linkedInApi.performClassicCompaniesSearch({
  path: {
    account_id: "acc_123456789",
  },
  body: {
    keywords: 'Software development',
    location: ['01234', '56789'],
    industry: ['65321']
  },
});
```
```python
companies = linked_in_api.perform_classic_companies_search(
    "acc_123456789",
    perform_classic_companies_search_request={
        "keywords": "Software development",
        "location": ["01234", "56789"],
        "industry": ["65321"],
    },
)
```
```curl
curl --request POST \
     --url https://api.unipile.com/v2/account_id/linkedin/search/companies \
     --header 'accept: application/json'  
     --data '
{
   "keywords": "Software development",
   "location": ["01234", "56789"],
   "industry": ["65321"]
}'
```

## Search from URL

For a URL to be considered valid in the context of a companies search, it must match the following pattern : `https://www.linkedin.com/search/results/companies`.

To get a list of companies search results out of a URL, use [Perform Classic Search from URL](https://developer.unipile.com/v2.0/reference/performclassicsearchfromurl).

Searches created from a companies URL use the same cursor-based pagination as Classic companies search.

```node
const { data } = await linkedInApi.performClassicSearchFromUrl({
  path: {
    account_id: "acc_123456789",
  },
  body: {
    url: "https://www.linkedin.com/search/results/companies?[...]",
  },
});
```
```python
companies = linked_in_api.perform_classic_search_from_url(
    "acc_123456789",
    {"url": "https://www.linkedin.com/search/results/companies?[...]"},
)
```
```curl
curl --request POST \
     --url https://api.unipile.com/v2/account_id/linkedin/search \
     --header 'accept: application/json'  
     --data '
{
   "url": "https://www.linkedin.com/search/results/companies?[...]"
}'
```

<br />

# Sales Navigator Search

In LinkedIn Sales Navigator lingo, companies are referred to as **accounts**.

## Search with filters

To get a list of accounts search results with filters, use the [Perform Accounts Search](https://developer.unipile.com/v2.0/reference/performsalescompaniessearch) endpoint with a parameters body.

```node
const { data } = await linkedInApi.performSalesCompaniesSearch({
  path: {
    account_id: "acc_123456789",
  },
  body: {
    keywords: 'CEO',
    seniority: {
     include: ['OWNER/PARTNER', 'DIRECTOR']
    }
  },
});
```
```python
accounts = linked_in_api.perform_sales_companies_search(
    "acc_123456789",
    perform_sales_companies_search_request={
        "keywords": "CEO",
        "seniority": {
            "include": ["OWNER/PARTNER", "DIRECTOR"],
        },
    },
)
```
```curl
curl --request POST \
     --url https://api.unipile.com/v2/account_id/linkedin/sales-navigator/search/leads \
     --header 'accept: application/json'  
     --data '
{
   "keywords": "CEO",
   "seniority": {
      "include": ["OWNER/PARTNER", "DIRECTOR"]
   }
}'
```

## Search from URL

For a URL to be considered valid in the context of an accounts search, it must match the following pattern : `https://www.linkedin.com/sales/search/company`.

To get a list of accounts search results out of a URL, use [Perform Sales Navigator Search from URL](https://developer.unipile.com/v2.0/reference/performsalessearchfromurl).

```node
const { data } = await linkedInApi.performSalesSearchFromUrl({
  path: {
    account_id: "acc_123456789",
  },
  body: {
    url: "https://www.linkedin.com/sales/search/company?[...]",
  },
});
```
```python
accounts = linked_in_api.perform_sales_search_from_url(
    "acc_123456789",
    {"url": "https://www.linkedin.com/sales/search/company?[...]"},
)
```
```curl
curl --request POST \
     --url https://api.unipile.com/v2/account_id/linkedin/sales-navigator/search \
     --header 'accept: application/json'  
     --data '
{
   "url": "https://www.linkedin.com/sales/search/company?[...]"
}'
```