#!/usr/bin/env python3
"""
Scrape YouTube videos where creators claim they built a business
with a tiny team (1-3 people) and AI. Fetches English transcripts for analysis.

Two modes:
  1. Uses a curated list of known relevant video IDs (always available)
  2. Optionally searches YouTube for more via scrapetube (if installed + internet)

Requirements:
  pip install youtube-transcript-api scrapetube

Usage:
  python scrape_youtube_ai_business.py                # curated + search
  python scrape_youtube_ai_business.py --curated-only  # curated list only
"""

import argparse
import json
import time
import datetime

try:
    import scrapetube
    HAS_SCRAPETUBE = True
except ImportError:
    HAS_SCRAPETUBE = False

from youtube_transcript_api import YouTubeTranscriptApi

# ── Curated video list (discovered via web research) ──────────────────────
CURATED_VIDEOS = [
    {
        "video_id": "BjxS-AQaDkE",
        "title": "3 $1M+ AI startup ideas to build in 2025 (and how to grow them)",
        "channel": "Greg Isenberg",
        "description": "AI agents replacing teams; building businesses around AI agents",
    },
    {
        "video_id": "5MseF3lv69k",
        "title": "7 $1M+ AI startup ideas you can launch tomorrow with $0",
        "channel": "Greg Isenberg",
        "description": "Solopreneur AI startup ideas, no team needed",
    },
    {
        "video_id": "QMInAfhIuTQ",
        "title": "I run a $180M+ company...here's how I'm using AI on a daily basis",
        "channel": "Unknown",
        "description": "CEO using AI daily, not hiring roles AI can fill. Describes AI as 'a new continent with 10 billion geniuses willing to work for free'",
    },
    {
        "video_id": "G4nsGvL4Fo0",
        "title": "I Make $15K/Month With 2 AI Apps",
        "channel": "Unknown",
        "description": "Solopreneur with no employees or co-founders making $15K/mo with 90%+ margins, working 4 hours/day",
    },
    {
        "video_id": "Hm0DZtiKUI8",
        "title": "How To Build a Startup Team of AI Agents (n8n, OpenAI, FeedHive)",
        "channel": "Unknown",
        "description": "Startup went from 9 people to 4 by replacing half the team with AI agents",
    },
    {
        "video_id": "WctFUP4w0sc",
        "title": "I Built A $1M SaaS In 87 Days",
        "channel": "Unknown",
        "description": "Built a million-dollar SaaS rapidly, solopreneur focus",
    },
    {
        "video_id": "w0H1-b044KY",
        "title": "How to Build & Sell AI Agents: Ultimate Beginner's Guide",
        "channel": "Unknown",
        "description": "AI agents as digital employees for businesses",
    },
    {
        "video_id": "XVO3zsHdvio",
        "title": "Build Everything with AI Agents: Here's How",
        "channel": "Unknown",
        "description": "2025 the year of AI agents, building without large teams",
    },
    {
        "video_id": "-D3gAufSf1s",
        "title": "How to Print Money with AI (3 Stupidly Simple Side Hustles)",
        "channel": "Unknown",
        "description": "No code, no audience, no money needed to start AI business",
    },
    {
        "video_id": "irEi7DVBHdA",
        "title": "Meet The Kid Who Made $1M with ChatGPT",
        "channel": "Unknown",
        "description": "20-year-old made $1M+ in one year selling AI-generated products as a solo operator",
    },
    {
        "video_id": "ibzSgp8B2Hw",
        "title": "How I find $130K/month AI SaaS Opportunities hiding in plain sight",
        "channel": "Unknown",
        "description": "Finding AI SaaS opportunities; every manual task is an LLM opportunity",
    },
    {
        "video_id": "dCfjog4Np4A",
        "title": "How I Made a Faceless YouTube Channel Using AI ($10K/month)",
        "channel": "Unknown",
        "description": "One-person AI-powered faceless YouTube channel generating $10K/month",
    },
    {
        "video_id": "omw1MEvMCo0",
        "title": "I Built a Personal Assistant AI Agent with No Code in n8n",
        "channel": "Unknown",
        "description": "AI agent as 24/7 personal assistant at a fraction of hiring a human",
    },
    {
        "video_id": "2GZ2SNXWK-c",
        "title": "N8N FULL COURSE 6 HOURS (Build & Sell AI Automations + Agents)",
        "channel": "Unknown",
        "description": "Comprehensive course on building and selling AI automations as a business",
    },
]

# ── YouTube search queries for discovering more videos ────────────────────
SEARCH_QUERIES = [
    # Hustle/money clickbait (the biggest category)
    "how I make money with AI",
    "make money with ChatGPT",
    "AI side hustle 2024",
    "AI side hustle 2025",
    "make $10k with AI",
    "passive income AI",
    "quit my job AI business",
    "AI millionaire",
    # Agency/freelance grift
    "AI automation agency",
    "AI agency SMMA",
    "sell AI services to businesses",
    "AI freelancing make money",
    "start AI agency no experience",
    # No-code SaaS bros
    "build AI SaaS no coding",
    "AI business no code",
    "launch AI app no coding",
    # Replace workers / solopreneur
    "fire your employees AI",
    "replace workers with AI",
    "solopreneur AI tools",
    "one person business AI",
    "run business alone with AI",
    # Content/dropshipping grift
    "AI dropshipping business",
    "AI content creation business",
    "faceless YouTube channel AI",
    "make money AI generated content",
    # Generic get-rich clickbait
    "best AI business ideas 2025",
    "AI business ideas for beginners",
    "ChatGPT business ideas",
    "how to get rich with AI",
]

OUTPUT_FILE = "youtube_ai_business_videos.json"


def search_videos_online(query, max_results=15):
    """Search YouTube for videos matching query via scrapetube."""
    if not HAS_SCRAPETUBE:
        return []
    print(f"  Searching: {query}")
    videos = []
    try:
        for i, video in enumerate(scrapetube.get_search(query)):
            if i >= max_results:
                break
            vid = {
                "video_id": video.get("videoId"),
                "title": video.get("title", {}).get("runs", [{}])[0].get("text", ""),
                "channel": video.get("ownerText", {}).get("runs", [{}])[0].get("text", ""),
                "view_count": video.get("viewCountText", {}).get("simpleText", ""),
                "published": video.get("publishedTimeText", {}).get("simpleText", ""),
                "length": video.get("lengthText", {}).get("simpleText", ""),
                "description": "",
            }
            title_lower = vid["title"].lower()
            relevant_keywords = [
                "ai", "artificial intelligence", "chatgpt", "gpt",
                "claude", "automation", "agent", "no employee",
                "solopreneur", "one person", "solo", "replaced",
            ]
            if any(kw in title_lower for kw in relevant_keywords):
                videos.append(vid)
    except Exception as e:
        print(f"    Search failed: {e}")
    return videos


def get_transcript(video_id):
    """Fetch English transcript for a video."""
    try:
        ytt_api = YouTubeTranscriptApi()
        transcript = ytt_api.fetch(video_id, languages=["en"])
        full_text = " ".join(snippet.text for snippet in transcript.snippets)
        timestamped = [
            {"start": round(s.start, 1), "text": s.text}
            for s in transcript.snippets
        ]
        return {"full_text": full_text, "timestamped": timestamped}
    except Exception as e:
        return {"error": str(e)}


def main():
    parser = argparse.ArgumentParser(
        description="Scrape YouTube videos about building businesses with AI + tiny teams"
    )
    parser.add_argument(
        "--curated-only", action="store_true",
        help="Only use curated video list, skip YouTube search"
    )
    parser.add_argument(
        "--output", "-o", default=OUTPUT_FILE,
        help=f"Output JSON file (default: {OUTPUT_FILE})"
    )
    args = parser.parse_args()

    print("=== YouTube AI Business Video Scraper ===")
    print("Topic: People claiming to build businesses with AI and tiny/no teams\n")

    # Start with curated video list
    all_videos = {}
    print(f"Loading {len(CURATED_VIDEOS)} curated videos...")
    for v in CURATED_VIDEOS:
        v["url"] = f"https://www.youtube.com/watch?v={v['video_id']}"
        v["source"] = "curated"
        all_videos[v["video_id"]] = v

    # Try to discover more via YouTube search
    if not args.curated_only and HAS_SCRAPETUBE:
        print("\nSearching YouTube for additional videos...")
        for query in SEARCH_QUERIES:
            videos = search_videos_online(query)
            new_count = 0
            for v in videos:
                vid_id = v["video_id"]
                if vid_id and vid_id not in all_videos:
                    v["url"] = f"https://www.youtube.com/watch?v={vid_id}"
                    v["source"] = f"search:{query}"
                    all_videos[vid_id] = v
                    new_count += 1
            if new_count:
                print(f"    Found {new_count} new videos")
            time.sleep(1)
    elif not args.curated_only and not HAS_SCRAPETUBE:
        print("(scrapetube not installed, using curated list only)")
        print("  Install with: pip install scrapetube")

    print(f"\nTotal unique videos: {len(all_videos)}")
    print(f"Fetching English transcripts...\n")

    # Fetch transcripts
    results = []
    for i, (vid_id, video) in enumerate(all_videos.items()):
        title_short = video["title"][:65]
        print(f"  [{i+1}/{len(all_videos)}] {title_short}...")
        transcript = get_transcript(vid_id)
        video["transcript"] = transcript
        has_transcript = "full_text" in transcript
        video["has_transcript"] = has_transcript
        results.append(video)
        if has_transcript:
            word_count = len(transcript["full_text"].split())
            print(f"    -> OK ({word_count:,} words)")
        else:
            print(f"    -> No transcript: {transcript.get('error', 'unknown')}")
        time.sleep(0.3)

    # Split results
    with_transcripts = [v for v in results if v["has_transcript"]]
    without_transcripts = [v for v in results if not v["has_transcript"]]

    output = {
        "scraped_at": datetime.datetime.now().isoformat(),
        "topic": "YouTube videos about building businesses with AI and small/no teams",
        "search_queries_used": SEARCH_QUERIES if not args.curated_only else [],
        "total_found": len(results),
        "with_transcripts": len(with_transcripts),
        "without_transcripts": len(without_transcripts),
        "videos": with_transcripts,
        "no_transcript_videos": [
            {"video_id": v["video_id"], "title": v["title"], "url": v["url"]}
            for v in without_transcripts
        ],
    }

    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(output, f, indent=2, ensure_ascii=False)

    print(f"\n{'='*60}")
    print(f"Done! Saved to {args.output}")
    print(f"  Videos with transcripts: {len(with_transcripts)}")
    print(f"  Videos without transcripts: {len(without_transcripts)}")
    if with_transcripts:
        total_words = sum(
            len(v["transcript"]["full_text"].split()) for v in with_transcripts
        )
        print(f"  Total transcript words: {total_words:,}")


if __name__ == "__main__":
    main()
