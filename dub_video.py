"""Dub the demo video into Indian languages, with the Dubbing API behind Sarvam's Content Studio.

    python dub_video.py demo.mp4 --language hi ta bn

Only the narrator should be heard in the video: mute the app's own voice first, or it gets dubbed as if you said it.
It keeps the sound of the speaker's own voice, so only use a video of yourself or of someone who agreed to it, and say in
the post that the voice is AI-dubbed. It costs about 40 rupees for each minute of video in each language. The videos are
saved in videos/, which doesn't go to GitHub.
"""
import argparse
import sys
import time
from pathlib import Path

import httpx

from languages import LANGUAGES
from voice import HERE, connect


SPELLED = {"od": "or"}  # the Dubbing API writes Odia as or-IN, the voice APIs as od-IN


def short_code(language: str) -> str:
    """or-IN, or-in or Odia -> od"""
    first = language.split("-")[0].lower()
    named = {v["name"].lower(): code for code, v in LANGUAGES.items()} | {v: k for k, v in SPELLED.items()}
    return named.get(first, first)


def dub(video: Path, languages: list, client, folder: Path, wait: float = 10, show=print, fetch=httpx.get) -> list:
    job = client.dubbing.create(source_language_code="en-IN", target_language_codes=[f"{SPELLED.get(code, code)}-IN" for code in languages], export_options=["video"],
                                voice_cloning=True, num_speakers=1, job_name=video.name).data
    client.dubbing.upload(job.upload_url, video)
    client.dubbing.start(job_id=job.job_id)
    status, saved, failed = None, {}, set()
    for _ in range(int(3600 / max(wait, 1))):
        if status not in ("completed", "partial_failure"):
            now = client.dubbing.get_live_status(job.job_id).data
            if now.status == "failed":
                raise RuntimeError(f"The dub failed: {now.error_message} (job {job.job_id})")
            if now.status != status or status == "in_progress":
                show(f"{now.status} {now.progress}%")
            status = now.status
        else:  # finished, but each language can still be rendering
            for item in client.dubbing.get_export_status(job.job_id, limit=100).data.exports:
                code = short_code(item.target_language)
                if item.status == "failed":
                    failed.add(code)
                elif item.status == "completed" and item.download_url and code not in saved:
                    folder.mkdir(exist_ok=True)
                    saved[code] = folder / f"{video.stem}_{code}.mp4"
                    saved[code].write_bytes(fetch(item.download_url, timeout=600, follow_redirects=True).raise_for_status().content)
                    show(f"Saved {saved[code]}")
            if len(saved) + len(failed) >= len(languages):
                break
        time.sleep(wait)
    missing = [LANGUAGES[c]["name"] for c in languages if c not in saved]
    if missing:
        show(f"Not finished: {', '.join(missing)}. Look for job {job.job_id} in Content Studio.")
    return list(saved.values())


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("video", type=Path)
    ap.add_argument("--language", nargs="+", choices=[c for c in LANGUAGES if c != "en"], required=True, metavar="LANGUAGE")
    args = ap.parse_args()
    if not args.video.is_file():
        raise SystemExit(f"{args.video} isn't there.")
    if input(f"About ₹40 a minute for each of {len(args.language)} languages. Is this your own voice, and is the cost fine? (y/n) ").strip().lower() != "y":
        raise SystemExit("Stopped. Nothing was sent.")
    dub(args.video, args.language, connect(), HERE / "videos")


if __name__ == "__main__":
    main()
