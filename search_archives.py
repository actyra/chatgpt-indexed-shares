#!/usr/bin/env python3
"""
Archive Search Tool

Searches archived ChatGPT share content for specific patterns or keywords.
Uses Wayback Machine Availability API to access archived content.

WARNING: This tool is for ethical security research only.
Do not use it to access, store, or republish private conversations.
"""

import sys
import io
import argparse
import json
import requests
import re
from typing import List, Dict
from datetime import datetime
from pathlib import Path
import time

# Windows UTF-8 fix
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

class ArchiveSearcher:
    """Search archived content for patterns"""

    def __init__(self, delay: float = 1.0):
        self.delay = delay
        self.matches = []
        self.stats = {
            "total_searched": 0,
            "matches_found": 0,
            "errors": 0,
            "start_time": datetime.now().isoformat(),
            "end_time": None
        }

    def search_archived_content(self, url: str, pattern: str, regex: bool = False) -> Dict:
        """Search archived content for pattern"""
        result = {
            "url": url,
            "guid": self._extract_guid(url),
            "matched": False,
            "match_count": 0,
            "searched_at": datetime.now().isoformat()
        }

        try:
            # Get latest archived version from Wayback Machine
            availability_url = f"https://archive.org/wayback/available?url={url}"
            avail_resp = requests.get(availability_url, timeout=10)
            avail_data = avail_resp.json()

            if 'archived_snapshots' in avail_data and 'closest' in avail_data['archived_snapshots']:
                archive_url = avail_data['archived_snapshots']['closest']['url']

                # Fetch archived content
                content_resp = requests.get(archive_url, timeout=15)

                # Search for pattern
                if regex:
                    matches = re.findall(pattern, content_resp.text, re.IGNORECASE)
                    match_count = len(matches)
                else:
                    match_count = content_resp.text.lower().count(pattern.lower())

                if match_count > 0:
                    result["matched"] = True
                    result["match_count"] = match_count
                    result["archive_url"] = archive_url
                    self.matches.append(result)
                    self.stats["matches_found"] += 1

                self.stats["total_searched"] += 1

            else:
                result["error"] = "No archived version available"
                self.stats["errors"] += 1

            time.sleep(self.delay)

        except Exception as e:
            result["error"] = str(e)
            self.stats["errors"] += 1

        return result

    def _extract_guid(self, url: str) -> str:
        """Extract GUID from ChatGPT share URL"""
        if '/share/' in url:
            guid = url.split('/share/')[-1].split('?')[0].split('/')[0]
            if len(guid) == 36 and guid.count('-') == 4:
                return guid
        return None

    def search_urls(self, urls: List[str], pattern: str, regex: bool = False) -> None:
        """Search multiple URLs for pattern"""
        total = len(urls)
        print(f"🔍 Searching {total} URLs for pattern: '{pattern}'")
        print(f"⚠️  This may take a while due to rate limiting...")

        for i, url in enumerate(urls, 1):
            result = self.search_archived_content(url, pattern, regex)

            if result.get("matched"):
                print(f"✅ [{i}/{total}] Match found in {result['guid']}: {result['match_count']} occurrences")
            elif result.get("error"):
                print(f"⚠️  [{i}/{total}] Error: {result['error']}", end='\r')
            else:
                print(f"❌ [{i}/{total}] No match", end='\r')

        print()

    def save_results(self, output_file: str) -> None:
        """Save search results to JSON"""
        self.stats["end_time"] = datetime.now().isoformat()

        output_data = {
            "stats": self.stats,
            "matches": self.matches
        }

        output_path = Path(output_file)
        with output_path.open('w', encoding='utf-8') as f:
            json.dump(output_data, f, indent=2)

        print(f"💾 Results saved to {output_file}")
        print(f"📊 Found {len(self.matches)} matches in {self.stats['total_searched']} searches")

def load_urls_from_file(file_path: str) -> List[str]:
    """Load URLs from text file"""
    urls = []
    with open(file_path, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if line and line.startswith('http'):
                urls.append(line)
            elif line and '-' in line and len(line) == 36:
                urls.append(f"https://chatgpt.com/share/{line}")
    return urls

def main():
    parser = argparse.ArgumentParser(
        description="Search archived ChatGPT share content for patterns (ETHICAL USE ONLY)",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Search for keyword
  python search_archives.py --input cdx_shares.txt --keyword "API_KEY" --output results.json

  # Search with regex pattern
  python search_archives.py --input shares.txt --pattern "api[_-]?key" --regex --output results.json

WARNING: This tool is for ethical security research only. Do not use it to:
- Access private conversations
- Harvest sensitive information
- Republish discovered content
        """
    )

    parser.add_argument(
        '--input',
        required=True,
        help='Input file containing URLs or GUIDs'
    )

    parser.add_argument(
        '--keyword',
        help='Keyword to search for (case-insensitive)'
    )

    parser.add_argument(
        '--pattern',
        help='Regex pattern to search for'
    )

    parser.add_argument(
        '--regex',
        action='store_true',
        help='Treat pattern as regex'
    )

    parser.add_argument(
        '--output',
        default='search_results.json',
        help='Output file for results (default: search_results.json)'
    )

    parser.add_argument(
        '--delay',
        type=float,
        default=1.0,
        help='Delay between requests in seconds (default: 1.0)'
    )

    args = parser.parse_args()

    # Validate search pattern
    if not args.keyword and not args.pattern:
        print("❌ Error: Must provide --keyword or --pattern")
        sys.exit(1)

    search_term = args.keyword or args.pattern

    # Load URLs
    print(f"📂 Loading URLs from {args.input}...")
    urls = load_urls_from_file(args.input)
    print(f"📋 Loaded {len(urls)} URLs")

    if not urls:
        print("❌ No URLs found in input file")
        sys.exit(1)

    # Search
    searcher = ArchiveSearcher(delay=args.delay)
    searcher.search_urls(urls, search_term, regex=args.regex)

    # Save results
    if searcher.matches:
        searcher.save_results(args.output)
    else:
        print("❌ No matches found")

if __name__ == '__main__':
    main()
