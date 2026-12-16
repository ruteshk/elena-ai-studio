# Instagram Graph API setup

Automatic publishing uses Meta's official API. You need:

1. **A Professional account.** In Instagram go to Settings → Account type and tools → switch
   to a Creator or Business account. The account must be **public** to publish through the API.
2. **A Facebook Page** linked to that Instagram account (Accounts Center).
3. **A Meta developer app** (developers.facebook.com → My Apps → Create app) with the
   Instagram API product, and these permissions: `instagram_basic`,
   `instagram_content_publish`, `instagram_manage_insights`, `pages_show_list`.
4. **A long-lived access token** and your **Instagram user ID**. Put both in `.env`:
   ```
   IG_USER_ID=1784...
   IG_ACCESS_TOKEN=EAAG...
   ```
   Never commit `.env`. It is already listed in `.gitignore`.
5. **Public video hosting.** Meta downloads the video from a URL. Use any host that serves
   a direct `https://...mp4` link, such as Cloudflare R2, an S3 bucket, or GitHub Releases
   for testing.

Then:

```bash
ai-studio publish 3 --video-url https://your-host/0003.mp4 --dry-run   # check the caption
ai-studio publish 3 --video-url https://your-host/0003.mp4
```

## Known limitations
- The API can't add songs from Instagram's music library. Either mix in a royalty-free track
  (`ai-studio edit 3 --audio track.mp3`) or post from the app when you want a trending sound.
- Meta limits the number of API posts per account per day. Check the current limit in Meta's docs.
- Graph API versions get retired. Update `graph_api_version` in `config/studio.yaml` when needed.
- Insight metric names change over time. Pass `--metrics` to `ai-studio analytics` if one is rejected.
