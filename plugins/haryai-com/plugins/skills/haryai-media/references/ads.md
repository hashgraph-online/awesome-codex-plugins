# Send a finished video to an ad account

For a user who wants the clip in Meta (Facebook, Instagram) or TikTok ads. The commands and limits are from Meta's and TikTok's own docs, read on 2026-12-29; HaryAI hasn't run them on an ad account, so when one is refused, read the tool's `--help` or its schema and follow that.

## Before either

- The user has watched the clip with the sound on and said yes to it.
- Vertical ads: run `tools.mjs safe` on a frame (SKILL.md, free tools) and look at the picture.
- Ask before every step that writes to the ad account. Create things paused, and never turn an ad on or change a budget unless the user asked for exactly that, with the amount.
- Tokens stay in the user's terminal or `.env`. Never ask for one in the chat, print one or commit one.
- An ad with AI-made video needs the platform's AI setting on where it has one (TikTok: "This ad contains AI-generated content"). Tell the user; don't leave it out.

## Meta: the Ads CLI

macOS or Linux, Python 3.12 or later: `pip install meta-ads`. Ask before installing. It needs a system user token from Business Settings and a Facebook Page. A user who only has an Instagram login, or is on Windows, uploads the saved mp4 in Ads Manager by hand: give them the file path and stop there.

`ACCESS_TOKEN` and `AD_ACCOUNT_ID` are environment variables. Setup and the token's permissions: https://developers.facebook.com/documentation/ads-commerce/ads-ai-connectors/ads-cli/setup/get-started

```sh
meta auth status
meta ads page list
meta ads creative create --name "<name>" --page-id <PAGE_ID> --video ./clip.mp4 --body "<text>" --title "<headline>" --link-url <url> --call-to-action SHOP_NOW
```

That is enough when the user already has an ad set. Otherwise (budget in cents):

```sh
meta ads campaign create --name "<name>" --objective OUTCOME_TRAFFIC --daily-budget <cents>
meta ads adset create --campaign-id <CAMPAIGN_ID> --name "<name>" --optimization-goal LINK_CLICKS --billing-event IMPRESSIONS --targeting-countries US
meta ads ad create --adset-id <AD_SET_ID> --name "<name>" --creative-id <CREATIVE_ID>
```

Meta's tutorial passes the parent id without a flag (`adset create <CAMPAIGN_ID>`); its command reference uses the flags above. Campaigns, ad sets and ads start paused. Meta's MCP server has no documented tool that uploads a video file, so use the CLI for the file.

## TikTok: its MCP server

TikTok's own server, for any TikTok for Business account; no developer account. In Claude Code:

```sh
claude mcp add --transport http tiktok-ads https://business-api.tiktok.com/open_mcp/tt-ads-mcp-layer
```

The user then authorizes it with `/mcp`; it lasts 30 days. This address loads a few tools and finds the rest when asked; the one ending in `tt-ads-mcp-flat` loads all of them.

1. Upload with `file_video_ad_upload`: the ad account's `advertiser_id`, `upload_type` `UPLOAD_BY_URL`, `video_url` and a `file_name` of at most 100 characters. `haryai.mjs video` prints the clip's link when it's done; it lasts 24 hours, and `haryai.mjs video --task <id>` prints it again. TikTok suggests under 10 MB for a video sent by link; a larger one goes in through Ads Manager by hand.
2. Keep the video id it returns; `file_video_ad_info_get` shows the video.
3. Create a campaign only when asked. TikTok's docs say that from 2027-01-01 the older campaign, ad group and ad tools stop working for Sales, App Promotion and Lead Generation: use the ones starting with `smart_plus_`.
