# Chhutta Chillar daily reels

Every day this repo makes one Hindi satire reel narrated by Bablu, the kirana shopkeeper, and posts it to Instagram (@chhutta.chillar). Same pipeline as the Malayalam channel Pottum Podiyum, adapted for Hindi.

| Time (IST) | What happens |
|---|---|
| 3:13 AM | **Make**: reads today's Indian headlines from Google News (Hindi and English feeds), scores the 6 best topics for viral potential (relatable, shareable, humour, emotion, strong ending, usefulness, conversation, curiosity, fresh, safe) against [TOPICS.md](TOPICS.md) and picks the top one, writes one continuous script with a hook opening and the fixed sign-off in the channel bible's voice (Gemini, free tier), makes the voice first as continuous takes (Gemini TTS, free tier, one fixed voice per character), then animates code-drawn 2D characters over the audio: lips move with the voice, eyes blink, camera moves, crossfades, Hindi captions, price stickers and the @chuttachillar watermark, following the shareability checklist in RULES.md. Draws a click-bait cover in the same style and adds it as the last 0.2 s of the reel. Publishes a GitHub release with the reel and an issue "Reel for &lt;date&gt;" with the topic scores, script and caption, labelled `approved`. |
| 7:30 AM | **Post**: every reel labelled `approved` is re-encoded to Instagram's spec, uploaded to Instagram as a Reel with the cover frame set as its cover (marked AI-generated in Instagram's own label, no mark on the video), and the same cover image, video and caption are sent to your Telegram bot chat. The topic, score and Instagram link go into `data/history.json`, and TOPICS.md is regenerated from it. |
| After the post | **Clean up**: deletes reel releases 3 days after posting (7 if never posted), build artifacts after 2 days, run logs after 14 days. History and TOPICS.md are never deleted. |

**Cost: ₹0.** Gemini free tier, free Google News RSS, characters drawn by code, GitHub Actions free minutes, direct upload to Instagram.

Reels post automatically. If the make run starts late and finishes after 7:30 AM, the reel posts as soon as it is ready. To stop a reel, close its issue before 7:30 AM IST. **Posted one yourself?** Actions > **Mark posted manually** > Run workflow: it cancels that day's auto-post and logs the topic as used. To approve each reel by hand instead, set the repository variable `AUTO_POST` to `false`; then add the label `approved` to post one.

## Rules and topic log
* [RULES.md](RULES.md): the channel's standing rules. The pipeline reads them on every run, so editing them changes the output.
* [TOPICS.md](TOPICS.md): every topic used so far, with its viral score and whether it posted. Generated from `data/history.json`.

## One-time setup

### 1. Gemini API key (script and voice, free)
Use the same Google AI Studio key as Pottum Podiyum, or create one at https://aistudio.google.com/apikey. Do **not** turn on billing. (Both channels on one key share the free daily quota; one script and about 10 voice takes per channel a day fits.)

### 2. Instagram posting access
1. Make @chhutta.chillar a professional account (Creator or Business) and link it to a Facebook Page (for example "Chhutta Chillar").
2. In https://business.facebook.com > Settings, add the Instagram account under **Accounts > Instagram accounts** and the Page under **Pages**.
3. Use your existing Meta app or create a new **Business** app at https://developers.facebook.com/apps with the **Instagram** product (Instagram API with Facebook Login).
4. In Business settings > **Users > System users**, assign the system user full control of the new Page, the new Instagram account and the app.
5. **Generate new token** for that system user, pick the app, expiry **Never**, scopes `instagram_basic`, `instagram_content_publish`, `pages_show_list`, `pages_read_engagement`, `business_management`.
6. Open `https://graph.facebook.com/v23.0/me/accounts?fields=name,instagram_business_account&access_token=YOUR_TOKEN` and copy the `instagram_business_account.id` next to the Chhutta Chillar Page. That is `IG_USER_ID`.

### 3. Telegram bot
1. In Telegram, message @BotFather > `/newbot`, and copy the bot token (`TG_BOT_KEY`).
2. Open your new bot and tap **Start** once, so it is allowed to message you.
3. Your personal user id is `TG_CHAT_ID` (for example from @userinfobot). The pipeline never uses getUpdates.

### 4. GitHub secrets
Settings > Secrets and variables > Actions > **New repository secret**:

| Name | Value |
|---|---|
| `GEMINI_API_KEY` | from step 1 |
| `IG_ACCESS_TOKEN` | the system user token from step 2.5 |
| `IG_USER_ID` | the id from step 2.6 |
| `TG_BOT_KEY` | the bot token from step 3.1 |
| `TG_CHAT_ID` | your personal Telegram user id |
| `CF_ACCOUNT_ID`, `CF_API_TOKEN` | Cloudflare account ID and a Workers AI token, on the free plan, for the split-screen pictures (dash.cloudflare.com > Workers AI > Use REST API) |

Optional repository variable (Variables tab): `AUTO_POST=false` holds reels for review.

Then in the **Actions** tab run **Test Telegram connection** (leave the tag empty for a test message, or give a date like `2026-12-12` to resend that reel), and **Make daily reel** > **Run workflow** to make the first reel now.

## Changing things
* Narrator, voices and sign-off: `reelbot/config.py`
* Narrator story, cast, tone rules and guardrails used by the script writer: `prompts/channel_bible.md`
* Character looks and locations: `reelbot/puppets.py` (the `CHAR` table sets skin, hair, clothes and accessories)
* Times: the two cron-job.org jobs (Asia/Kolkata time) that call workflow_dispatch for `make-reel.yml` (body `{"ref":"main","inputs":{"scheduled":"true"}}`) and `post-reel.yml` (body `{"ref":"main"}`). The `cron` lines in `.github/workflows/` (UTC; IST is UTC+5:30) are only a backup.
