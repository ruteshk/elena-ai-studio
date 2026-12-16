# Elena AI Studio · open-source AI Influencer Studio

Plan, generate, check, edit, caption and publish Instagram Reels for a **clearly
disclosed, fictional AI creator**, using free tools and the subscriptions you already have.

**Elena Hayes**, an AI fitness creator, is the example character. Copy
`characters/elena.yaml` to build your own.

```
 trends ─► plan ─► prompts ─► [your video generator] ─► ingest ─► qc ─► edit ─► caption
                                                                                   │
                         analytics ◄── publish (Graph API) ◄── approve (human) ◄───┘
```

## Features
| Module | What it does | Cost |
|---|---|---|
| Character profiles | One YAML file holds identity, outfits, locations, movements, voice and hashtags | Free |
| Planner | Turns the content mix (for example yoga 30%, gym 25%) into a day-by-day plan with varied outfits and locations | Free |
| Prompt generator | Writes structured image-to-video prompts (Grok Imagine, Veo, Kling, Runway...) with identity and anatomy rules | Free |
| Quality check | Checks resolution, 9:16 ratio and length, and creates a human review checklist | Free |
| Editor (FFmpeg) | Fits clips to 1080×1920, trims them, and mixes in royalty-free audio with fades | Free |
| Captions | Writes a hook, a call to action and hashtags, and always adds the AI disclosure. Can use any OpenAI-compatible LLM (for example Grok) | Free or your API |
| Queue | SQLite workflow that blocks skipped steps | Free |
| Publisher | Publishes Reels through the official Instagram Graph API, only after a human approves | Free |
| Analytics | Pulls views, reach, saves and shares for each Reel | Free |

## Quick start
```bash
git clone https://github.com/<you>/elena-ai-studio.git
cd elena-ai-studio
python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -e ".[dev]"                               # also install FFmpeg
ai-studio init

# 1. Validation phase: 6-7 test videos, each a different category, outfit and location
ai-studio plan --days 7 --validation
ai-studio prompt 1           # paste into Grok Imagine together with Elena's reference image

# 2. Bring the generated video back in and run it through the pipeline
ai-studio ingest 1 ~/Downloads/grok_video.mp4
ai-studio qc 1               # then read workspace/reviews/0001.md and watch the video
ai-studio edit 1 --audio workspace/audio/royalty_free.mp3
ai-studio caption 1
ai-studio approve 1          # a human signs off
ai-studio publish 1 --video-url https://your-host/0001.mp4 --dry-run
ai-studio status
```

## Daily schedule (IST, starting point)
| Time | Step |
|---|---|
| 07:00 | `ai-studio trends`: turn your trend notes into ideas |
| 08:00 | `ai-studio plan --days 1` |
| 09:00 | Generate the video from the exported prompt |
| 10:00 | `ai-studio qc <id>` and the human checklist |
| 12:00 | `ai-studio edit` and `ai-studio caption` |
| 18:00 | Final review, then `ai-studio approve <id>` |
| 19:30 / 22:00 | `ai-studio publish <id> --video-url ...` |
| Next day | `ai-studio analytics` |

Test these time slots against your own audience analytics.

## Honest limitations
- **Video generation is not automated in v0.1.** Free tiers and app-only tools such as
  Grok Imagine have no stable free API, so the studio exports prompts and you bring the
  video back with `ingest`. Provider plugins are welcome.
- **Trending music:** the Graph API can't add Instagram library songs. Use royalty-free
  audio in `edit`, or add the sound in the app and post manually.
- **No scraping.** Trend research uses your own notes, which keeps your account within
  Instagram's terms.
- **Identity consistency** still needs a human eye. Automatic face-similarity scoring is on the roadmap.
- **Publishing** needs a public Professional account and a Meta app. See [docs/INSTAGRAM_SETUP.md](docs/INSTAGRAM_SETUP.md).

## Responsible use
Every character must be a fictional adult and labeled as AI, and every post needs human approval.
Read [docs/RESPONSIBLE_USE.md](docs/RESPONSIBLE_USE.md) before you publish.

## Roadmap
- [ ] Video provider plugins (Veo, Kling, Runway, local models)
- [ ] Face-similarity identity check
- [ ] Web dashboard
- [ ] Scheduler service (`ai-studio run-daily`)
- [ ] Brand collaboration tracker

## License
MIT. See [LICENSE](LICENSE).
