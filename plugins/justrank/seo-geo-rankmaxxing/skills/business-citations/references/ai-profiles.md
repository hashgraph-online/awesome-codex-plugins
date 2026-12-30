# Business profiles that AI assistants read

Checked on 2026-12-14 against the services' own help pages. These services change often: open the
current help page before each submission, and if a step differs, follow the service, not this file.

Priority, for every business type including SaaS and online-only services:

1. **Businesses in ChatGPT** - the business's own profile inside ChatGPT.
2. **Bing Places for Business** - Bing's business listings, read by Bing search, Microsoft Copilot
   and assistants that search the web through Bing.
3. Then **Google Business Profile** and **Apple Business** for businesses that meet customers in
   person, and the rest of the directory list.

A claimed profile does not guarantee that an assistant names the business. Say so to the user.

## 1. Businesses in ChatGPT

What it is: a free business profile in ChatGPT (beta, launched November 2026). The owner claims the
business, verifies it and controls the facts ChatGPT shows about it: website, description,
category, policies such as delivery and returns, and for shops a product feed. A claimed profile
gets a verified mark. Help page: https://help.openai.com/en/articles/20001635-setting-up-your-business-on-chatgpt

Who: local stores and restaurants, and ecommerce and online services, in countries where ChatGPT is
offered (claiming outside the U.S. opened on 2026-11-19). The business needs a website. Only the
owner or a person they authorised may claim it.

Steps:

1. Sign in to ChatGPT on the web with an account the company controls (a shared business account,
   not a former employee's private one; there is no documented transfer to another account).
2. Open https://chatgpt.com/business-hub (Business Hub in the sidebar).
3. Search the business by name. Pick the right one by comparing the website and, for a local
   business, the address and city. If it is not found, add it.
4. Verify ownership with one of the methods offered for the country: business phone (text message,
   WhatsApp or automated call), business e-mail on the company domain, website domain (DNS TXT
   record, HTML meta tag, an uploaded HTML file or Cloudflare), or a Shopify store. Some features
   ask for an identity check through Persona.
5. Fill the profile from `rankmaxxing/business-profile.md`: description (use the approved one),
   category, website, legal name, policies. Logo changes are not available at the moment.
6. Submit. OpenAI reviews the claim and sends the decision by e-mail.

Before publishing, check every field with the user: a draft can be deleted ("Delete draft" in the
••• menu), a published profile cannot be deleted, unpublished or hidden, not even by support.

"A business profile has already been submitted for this website" means a draft exists: continue
that draft, do not create a second one. If someone else claimed the business, use "Dispute
ownership" in the ••• menu.

The verification step needs the owner (phone, e-mail inbox, DNS or identity check). In browser mode
prepare everything up to that step and hand over with the exact action.

## 2. Bing Places for Business

What it is: free business listings for Bing search and maps, now at https://www.bing.com/forbusiness
(moved from bingplaces.com). Bing data also feeds Microsoft Copilot.

Who: businesses that meet customers at an address, businesses that serve an area (the address can
be hidden from the public), and online-only businesses such as SaaS and online shops. Check the
current eligibility in the panel for an online-only business before you start.

Two ways in:

- **Import from Google Business Profile** (the fastest): sign in, choose to add a business and
  import from Google. A listing verified in Google is verified in Bing without another step.
  Publishing takes about a week or two. Categories may not import correctly: check them. Later edits
  are made in Google and synced. Look for a duplicate after the import.
- **Add or claim by hand**: search the business first and claim the existing listing instead of
  adding a second one. Verify ownership by phone, e-mail or a postcard, whichever the panel offers.

Use the exact name, address, phone and website from the business profile. Support:
https://www.bing.com/forbusiness/contactSupport

## In the tracker

Add both to `rankmaxxing/citations-tracker.md` like any directory, with the verification method,
who has to act and the date. For ChatGPT, note which ChatGPT account manages the profile.
