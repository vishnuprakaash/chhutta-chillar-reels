# Chhutta Chillar standing rules

These rules are permanent. The script writer and the topic scorer read this file on every run, so changing it here changes what the pipeline does.

## Story and narration
1. **One continuous story.** The narration is one coherent piece with a clear flow of meaning, told by Bablu like a shopkeeper telling a regular customer what happened. Every sentence follows from the one before. Never separate lines or jokes stitched together.
2. **Hook opening.** The first line is a short (under 12 words), scroll-stopping opener: a surprising fact or number, a contradiction, or Bablu confessing something. Never a greeting ("नमस्ते", "दोस्तों"), never "आज बात करेंगे", never the channel name. The hook is also the first sentence of the story, so the flow is never broken.
3. Cast members speak only right after Bablu sets them up, in one short sentence, and Bablu picks up straight after.
4. Ends with the fixed sign-off: "ये सब छुट्टा चिल्लर है भाई... पर जोड़ोगे तो काम आएगा। कल फिर गिनेंगे।" ("It's all just loose change, brother... but add it up and it comes in handy. We'll count again tomorrow."). It plays on the channel name: the small coins of daily life look worthless, but collected together they add up to something. "We'll count again tomorrow" is the only nudge to come back: implicit, never explicit. Scripts must never ask viewers to follow, like, share or subscribe.
5. Tone: light on the surface, sharp underneath, social satire in the spirit of Jaspal Bhatti's Flop Show (straight face, absurd systems, the common man's helplessness), but about today: UPI, reels, coaching, EMIs, delivery apps. A pinch of nationalism only where it fits naturally (see the channel bible).
6. **Original characters only.** Never a real person's likeness, voice imitation or film clips; never copy dialogues, scenes or characters from any film or show.

## Shareability checklist (on top of the satire base, never replacing it)
The satire tone, the continuous story, the hook opening and the sign-off stay exactly as above. Every reel also has:
- **Emotion:** one clear emotion (humour, surprise, nostalgia, happiness or inspiration).
- **Usefulness:** one practical takeaway woven into the story (a money-saving tip, important info, something worth knowing), in Bablu's voice, never a lecture.
- **Curiosity:** one "most people don't know this" fact or the real reason behind something, true and sourced.
- **Conversation starter:** the last line before the sign-off is a rhetorical question like "आपके साथ भी हुआ है ना?" or "आप किसकी तरफ हो?". Implicit only, never "comment, like or follow".
- **Simplicity:** plain language, one clear message, attractive visuals, short and engaging.

## Topics
7. **Score before choosing.** Every day, the best candidate topics from the news are scored for viral potential: relatable, shareable, humour, emotion, strong ending, usefulness, conversation potential, curiosity, fresh and safe. The top safe topic becomes the reel. **A reel is never made on an unscored topic:** if the scoring call fails, it is tried up to 4 times, 5 minutes apart, and the script writer never picks a topic on its own.
7b. **Fallback topic bank.** After each successful scoring, the unused scored candidates (never the chosen one, never low freshness) are saved in `data/topic_bank.json`: at most 12, none older than 3 days. If scoring fails all 4 times, the best saved candidate that is recent (3 days) and not too similar to any topic in TOPICS.md is used, and the reel's issue and Telegram message say "Ranking was unavailable, this is a saved runner-up". If none qualifies, the build fails loudly instead.
7a. **Fact and logic check before the voice.** After the script is written, a second pass checks every line and sticker against the headlines: any number, amount, duration, place or event the headlines don't contain is removed or generalised, and any joke that contradicts the facts (like EMIs on a car someone won for free) is rewritten. Two facts may be set against each other only if they really connect (the same money, the same people, a real cause); one fact never "explains" an unrelated one (the mistake: a statewide remittance total of 970 crore a day set against a tea shop having no coin change), and no line claims what the headlines don't support (e.g. where "most" of some money goes). If a punchline needs such a stretch, a different one is written. Hook, flow, voice and the closing question stay. The changes are listed in the reel's issue.
8. **No repeats.** A topic that repeats or closely resembles anything in [TOPICS.md](TOPICS.md) scores as stale and is not chosen. The same story told from a new angle counts as a repeat. If a reel is rebuilt for a date that already has a posted reel, the posted entry stays in the log (never overwritten), and marking a reel posted only updates that date's unposted entry.
9. Prefer topics that leave natural room for a future brand tie-in (an everyday product, app or service that could plausibly sit on Bablu's shelf or in the story), but never name, praise or mock a real brand in the script now.
10. All guardrails in `prompts/channel_bible.md` apply (no communal angles, no named private people, no jokes about victims, no party names).
10a. **Neutral on faith and other sensitive topics.** The story laughs at the situation, never at either camp, and never takes the side of the critics or the defenders in the comments.

## Video
11. **Watermark** "@chuttachillar" (exact spelling) in the top-right corner of every reel.
12. **No "AI-generated" label on the video.** Only Instagram's own AI flag (`is_ai_generated`) is set on the post.
12a. **Click-bait cover for every reel.** The script writer also returns the cover: a short shocking headline, a big sticker (a number or amount works best), a punch line, whose face (and expression) and one prop. The cover is drawn in code in the same style as the reel's characters (free, no image APIs): a bold coloured sunburst background (no scene behind the text), a white headline with a thick black outline and one word in yellow, and one of three layouts (closeup: one huge reacting face with the prop circled and an arrow; versus: two characters facing off with a बनाम badge; reveal: a character beside a giant circled prop with an arrow). The face varies with the story (angry, crying, smug, confused, shocked, excited, annoyed), and neither the layout nor the face repeats from the previous cover. Main text and faces stay inside Instagram's 3:4 grid crop, plus the @chuttachillar watermark. It is added as the last 0.2 s of the reel and the post sets `thumb_offset` to that frame, so it becomes the Instagram cover with nothing to edit in the app. The cover image is also sent to Telegram with the reel. It must stay true to the reel: no false claims, no real person's name or likeness.

## Delivery
13. Every reel is made at 3:13 AM IST and posts to Instagram (@chhutta.chillar) at 7:30 AM IST, and the same cover image, video and caption are sent to Vishnu's private chat with the Telegram bot (chat set by the `TG_CHAT_ID` secret, Vishnu's personal user id; never found through getUpdates). The timing comes from cron-job.org (free), which starts the make and post workflows on time through GitHub's workflow_dispatch API; GitHub's own schedule stays only as a backup, because it can start hours late. Whichever trigger runs second does nothing: a made reel is not remade and a posted reel is never posted or sent to Telegram twice. If the reel is ready after 7:30 AM, it posts as soon as it is ready instead of skipping the day.
13a. **Posted by hand?** Run **Mark posted manually** in the Actions tab (date defaults to today). It cancels that day's auto-post (and the day's make run, if it hasn't run yet) and logs the topic as used so it never repeats.

## Storage
14. **Clean up every day**, right after the 7:30 AM post: a reel's video, audio and script are deleted from GitHub 3 days after it posts (7 days if it never posted), build files after 2 days, and run logs after 14 days. TOPICS.md and the topic history are never deleted.

## Cost
15. **Completely free.** Gemini free tier only (no billing), free news feeds, code-drawn characters, GitHub Actions free minutes, direct upload to Instagram. Never add a paid service.

## Focus
16. No side features or extras beyond what Vishnu asked for. When a choice is needed, give one recommended option, not a list.

## Instagram upload (lessons learned on the Malayalam channel)
17. **Encode every reel to Instagram's spec before upload:** H.264 High, level 4.1, yuv420p, 30 fps, keyframe every 2 s; AAC audio at **128 kbps, 48 kHz, stereo**. A reel with 192 kbps mono audio was refused by Instagram's upload server (`400 ProcessingFailedError`); re-encoding to this spec fixed it. The post step re-encodes every reel automatically, so never remove that step or raise the audio bitrate.
18. **Upload to the `uri` Instagram returns with the container** (`Authorization: OAuth <token>`, `offset: 0`, `file_size`), never a hand-built upload address. On an upload refusal, check the video format first before changing the request.
19. Gemini TTS needs `api_version` `v1beta`.
