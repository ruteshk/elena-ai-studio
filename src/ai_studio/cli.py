"""Command-line interface: `ai-studio <command>`."""
from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

from . import captions, config, media, planner, trends
from .character import Character
from .queue import Queue, WorkflowError

DEFAULT_METRICS = ["views", "reach", "likes", "comments", "saved", "shares"]


def _ctx():
    config.load_env()
    cfg = config.load_config()
    ws = config.workspace(cfg)
    char = Character.load(cfg.get("character", "characters/elena.yaml"))
    return cfg, ws, char, Queue(ws / "studio.db")


def cmd_init(a):
    ws = config.init_project()
    print(f"Workspace ready at {ws}/ - edit config/studio.yaml and .env next.")


def cmd_plan(a):
    cfg, ws, char, q = _ctx()
    items = planner.plan(char, a.days, seed=a.seed, validation=a.validation)
    for it in items:
        item_id = q.add(**it.__dict__)
        path = ws / "prompts" / f"{item_id:04d}_{it.category}.txt"
        path.write_text(it.prompt, encoding="utf-8")
        print(f"#{item_id:<4} {it.day}  {it.category:<17} prompt -> {path}")
    print("\nNext: generate each video from its prompt + your reference image, "
          "then `ai-studio ingest <id> <video>`.")


def cmd_prompt(a):
    *_, q = _ctx()
    print(q.get(a.id)["prompt"])


def cmd_ingest(a):
    cfg, ws, char, q = _ctx()
    src = Path(a.video)
    if not src.exists():
        sys.exit(f"File not found: {src}")
    dst = ws / "inbox" / f"{a.id:04d}{src.suffix}"
    shutil.copy(src, dst)
    q.advance(a.id, "generated", video_path=str(dst))
    print(f"Stored {dst}. Next: ai-studio qc {a.id}")


def cmd_qc(a):
    cfg, ws, char, q = _ctx()
    row = q.get(a.id)
    v = cfg["video"]
    r = media.quality_check(row["video_path"], v.get("min_seconds", 5), v.get("max_seconds", 30))
    print(f"{r.width}x{r.height}, {r.duration:.1f}s, audio={'yes' if r.has_audio else 'no'}")
    for w in r.warnings:
        print("  warning:", w)
    for p in r.problems:
        print("  PROBLEM:", p)
    review = ws / "reviews" / f"{a.id:04d}.md"
    review.write_text(media.REVIEW_CHECKLIST.format(id=a.id), encoding="utf-8")
    if r.passed:
        q.advance(a.id, "qc_passed")
        print(f"Technical QC passed. Human checklist: {review}")
    else:
        print("QC failed - regenerate the video and ingest again.")


def cmd_edit(a):
    cfg, ws, char, q = _ctx()
    row = q.get(a.id)
    v = cfg["video"]
    out = media.edit_reel(row["video_path"], ws / "edited" / f"{a.id:04d}.mp4",
                          v.get("width", 1080), v.get("height", 1920), v.get("max_seconds", 30),
                          audio=a.audio, crf=v.get("crf", 23))
    q.advance(a.id, "edited", edited_path=str(out), audio_path=a.audio)
    print(f"Edited Reel: {out}")


def cmd_caption(a):
    cfg, ws, char, q = _ctx()
    row = q.get(a.id)
    text = captions.make_caption(char, row["category"], row["movement"], seed=a.id)
    q.advance(a.id, "captioned", caption=text)
    print(text)


def cmd_approve(a):
    cfg, ws, char, q = _ctx()
    row = q.get(a.id)
    if char.ai_disclosure_line not in (row["caption"] or ""):
        sys.exit("Caption is missing the AI disclosure line - cannot approve.")
    q.advance(a.id, "approved")
    print(f"Item {a.id} approved by a human reviewer.")


def cmd_reject(a):
    *_, q = _ctx()
    q.advance(a.id, "rejected", notes=a.reason)
    print(f"Item {a.id} rejected.")


def cmd_publish(a):
    cfg, ws, char, q = _ctx()
    row = q.get(a.id)
    if row["status"] != "approved":
        sys.exit(f"Item {a.id} is '{row['status']}'. Only human-approved items can be published.")
    caption = captions.ensure_disclosure(row["caption"], char)
    if a.dry_run:
        print(f"[dry run] would publish {a.video_url}\n---\n{caption}")
        return
    from .publisher.instagram import InstagramClient
    client = InstagramClient(version=cfg["publishing"].get("graph_api_version", "v21.0"))
    media_id = client.publish_reel(a.video_url, caption)
    q.advance(a.id, "published", ig_media_id=media_id)
    print(f"Published! Instagram media id {media_id}. "
          "Also turn on the 'AI info' label in the app if your account offers it.")


def cmd_analytics(a):
    cfg, ws, char, q = _ctx()
    from .publisher.instagram import InstagramClient
    client = InstagramClient(version=cfg["publishing"].get("graph_api_version", "v21.0"))
    for row in q.all("published"):
        stats = client.insights(row["ig_media_id"], a.metrics.split(","))
        for k, val in stats.items():
            q.record_insight(row["id"], k, val)
        print(f"#{row['id']} {row['category']:<17} " + "  ".join(f"{k}={v}" for k, v in stats.items()))


def cmd_trends(a):
    cfg, ws, char, q = _ctx()
    print(trends.ideas(char, ws))


def cmd_status(a):
    *_, q = _ctx()
    rows = q.all()
    if not rows:
        print("Queue is empty. Try: ai-studio plan --days 7 --validation")
    for r in rows:
        print(f"#{r['id']:<4} {r['day']}  {r['category']:<17} {r['status']}")


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="ai-studio", description="AI Influencer Studio")
    sub = p.add_subparsers(dest="cmd", required=True)

    sub.add_parser("init", help="create config, .env and workspace").set_defaults(fn=cmd_init)
    s = sub.add_parser("plan", help="plan content and export video prompts")
    s.add_argument("--days", type=int, default=7)
    s.add_argument("--seed", type=int)
    s.add_argument("--validation", action="store_true", help="one of each category (test phase)")
    s.set_defaults(fn=cmd_plan)
    for name, fn, hlp in [("prompt", cmd_prompt, "print an item's video prompt"),
                          ("qc", cmd_qc, "technical quality check + review checklist"),
                          ("caption", cmd_caption, "write caption + hashtags"),
                          ("approve", cmd_approve, "human approval (required to publish)")]:
        s = sub.add_parser(name, help=hlp)
        s.add_argument("id", type=int)
        s.set_defaults(fn=fn)
    s = sub.add_parser("ingest", help="attach a generated video to an item")
    s.add_argument("id", type=int); s.add_argument("video")
    s.set_defaults(fn=cmd_ingest)
    s = sub.add_parser("edit", help="fit to 9:16, trim, optional royalty-free audio")
    s.add_argument("id", type=int); s.add_argument("--audio")
    s.set_defaults(fn=cmd_edit)
    s = sub.add_parser("reject", help="reject an item")
    s.add_argument("id", type=int); s.add_argument("--reason", default="")
    s.set_defaults(fn=cmd_reject)
    s = sub.add_parser("publish", help="publish an approved Reel via the Graph API")
    s.add_argument("id", type=int)
    s.add_argument("--video-url", required=True, help="public https URL of the edited mp4")
    s.add_argument("--dry-run", action="store_true")
    s.set_defaults(fn=cmd_publish)
    s = sub.add_parser("analytics", help="pull insights for published Reels")
    s.add_argument("--metrics", default=",".join(DEFAULT_METRICS))
    s.set_defaults(fn=cmd_analytics)
    sub.add_parser("trends", help="turn your trend notes into ideas").set_defaults(fn=cmd_trends)
    sub.add_parser("status", help="show the content queue").set_defaults(fn=cmd_status)
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        args.fn(args)
    except WorkflowError as e:
        sys.exit(f"Workflow error: {e}")


if __name__ == "__main__":
    main()
