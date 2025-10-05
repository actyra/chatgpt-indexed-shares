#!/usr/bin/env python3
"""
Statistics Analysis Tool

Analyzes verification results and generates statistical reports.
"""

import sys
import io
import argparse
import json
from typing import Dict
from datetime import datetime
from pathlib import Path
from collections import Counter

# Windows UTF-8 fix
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

class StatsAnalyzer:
    """Analyzes verification statistics"""

    def __init__(self, results_file: str):
        with open(results_file, 'r', encoding='utf-8') as f:
            self.data = json.load(f)

        self.stats = self.data.get('stats', {})
        self.results = self.data.get('results', {})

    def generate_report(self) -> str:
        """Generate markdown report"""
        report = []

        # Header
        report.append("# ChatGPT Share Archive Analysis Report\n")
        report.append(f"**Generated**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        report.append("---\n")

        # Overview
        report.append("## Overview\n")
        total = self.stats.get('total_checked', 0)
        accessible = self.stats.get('accessible', 0)
        deleted = self.stats.get('deleted', 0)
        not_found = self.stats.get('not_found', 0)
        errors = self.stats.get('error', 0)

        report.append(f"- **Total URLs Checked**: {total:,}")
        report.append(f"- **Analysis Period**: {self.stats.get('start_time', 'N/A')} to {self.stats.get('end_time', 'N/A')}")
        report.append("")

        # Results Breakdown
        report.append("## Results Breakdown\n")
        report.append("| Category | Count | Percentage |")
        report.append("|----------|-------|------------|")

        if total > 0:
            report.append(f"| ✅ Accessible | {accessible:,} | {accessible/total*100:.2f}% |")
            report.append(f"| 🗑️ Deleted | {deleted:,} | {deleted/total*100:.2f}% |")
            report.append(f"| ❌ Not Found | {not_found:,} | {not_found/total*100:.2f}% |")
            report.append(f"| ⚠️ Errors | {errors:,} | {errors/total*100:.2f}% |")
        report.append("")

        # Accessible Shares
        if self.results.get('accessible'):
            report.append("## Accessible Shares\n")
            report.append(f"Found **{len(self.results['accessible'])}** shares still accessible:\n")
            report.append("```")
            for item in self.results['accessible'][:10]:  # Show first 10
                report.append(f"{item['guid']} - {item['url']}")
            if len(self.results['accessible']) > 10:
                report.append(f"... and {len(self.results['accessible']) - 10} more")
            report.append("```\n")

        # Deleted Shares Analysis
        if self.results.get('deleted'):
            report.append("## Deleted Shares Analysis\n")
            report.append(f"**{len(self.results['deleted'])}** shares return 200 OK but show deletion message.\n")
            report.append("These URLs exist in the namespace but content has been removed.\n")

        # GUID Pattern Analysis
        report.append("## GUID Pattern Analysis\n")
        all_guids = []
        for category in ['accessible', 'deleted', 'not_found']:
            if category in self.results:
                all_guids.extend([r['guid'] for r in self.results[category] if r.get('guid')])

        if all_guids:
            # Analyze section 3 (UUID version)
            section3_first = [guid.split('-')[2][0] for guid in all_guids if len(guid.split('-')) >= 3]
            section3_counter = Counter(section3_first)

            report.append("**UUID Version Distribution** (Section 3, first character):\n")
            report.append("| Version | Count | Percentage |")
            report.append("|---------|-------|------------|")
            for char, count in section3_counter.most_common():
                version_name = "v8" if char == '8' else f"v{char}" if char in '1234' else "unknown"
                report.append(f"| {char} ({version_name}) | {count:,} | {count/len(section3_first)*100:.2f}% |")
            report.append("")

        # Recommendations
        report.append("## Recommendations\n")
        if accessible > 0:
            report.append(f"⚠️  **{accessible} shares are still publicly accessible**. Consider:")
            report.append("1. Reviewing content for sensitive information")
            report.append("2. Deleting shares if no longer needed")
            report.append("3. Requesting archive removal from Wayback Machine\n")

        if deleted > 0:
            report.append(f"🗑️  **{deleted} deleted shares persist in archives**.")
            report.append("- Content may still be accessible via Wayback Machine")
            report.append("- Consider requesting removal: https://archive.org/about/exclude.php\n")

        # Privacy Notes
        report.append("## Privacy Impact\n")
        total_indexed = accessible + deleted
        report.append(f"- **{total_indexed:,} shares** ({total_indexed/total*100:.2f}%) were successfully indexed by web archives")
        report.append(f"- **{accessible} shares** ({accessible/total*100:.2f}%) remain accessible with content")
        report.append(f"- **{deleted} shares** ({deleted/total*100:.2f}%) are deleted but archived")
        report.append("")

        report.append("**Conclusion**: Even deleted shares may persist in web archives indefinitely.")

        return "\n".join(report)

    def print_summary(self) -> None:
        """Print summary to console"""
        total = self.stats.get('total_checked', 0)
        accessible = self.stats.get('accessible', 0)
        deleted = self.stats.get('deleted', 0)
        not_found = self.stats.get('not_found', 0)
        errors = self.stats.get('error', 0)

        print("\n📊 Analysis Summary\n")
        print(f"Total Checked:     {total:,}")
        print(f"✅ Accessible:     {accessible:,} ({accessible/total*100:.2f}%)" if total > 0 else "✅ Accessible: 0")
        print(f"🗑️  Deleted:        {deleted:,} ({deleted/total*100:.2f}%)" if total > 0 else "🗑️  Deleted: 0")
        print(f"❌ Not Found:      {not_found:,} ({not_found/total*100:.2f}%)" if total > 0 else "❌ Not Found: 0")
        print(f"⚠️  Errors:         {errors:,} ({errors/total*100:.2f}%)" if total > 0 else "⚠️  Errors: 0")

        # Key insight
        if total > 0:
            indexed_rate = (accessible + deleted) / total * 100
            print(f"\n🔍 Key Finding: {indexed_rate:.1f}% of shares were successfully indexed by archives")

def main():
    parser = argparse.ArgumentParser(
        description="Analyze ChatGPT share verification statistics",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Generate console summary
  python analyze_stats.py --input verification_results.json

  # Generate markdown report
  python analyze_stats.py --input verification_results.json --report stats_report.md

  # Both summary and report
  python analyze_stats.py --input verification_results.json --report report.md --summary
        """
    )

    parser.add_argument(
        '--input',
        required=True,
        help='Input JSON file with verification results'
    )

    parser.add_argument(
        '--report',
        help='Output markdown report file'
    )

    parser.add_argument(
        '--summary',
        action='store_true',
        help='Print summary to console (default if no --report)'
    )

    args = parser.parse_args()

    # Load and analyze
    analyzer = StatsAnalyzer(args.input)

    # Generate report if requested
    if args.report:
        report = analyzer.generate_report()
        with open(args.report, 'w', encoding='utf-8') as f:
            f.write(report)
        print(f"📄 Report saved to {args.report}")

    # Print summary if requested or if no report
    if args.summary or not args.report:
        analyzer.print_summary()

if __name__ == '__main__':
    main()
