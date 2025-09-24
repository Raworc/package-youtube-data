#!/usr/bin/env python3
"""
YouTube Analytics, Reporting, and Data API CLI Tool

Instructions:
  Use this tool to access YouTube channel analytics, reporting data, and video statistics.
  Supports YouTube Analytics API v2, YouTube Reporting API v1, and YouTube Data API v3.

Usage:
  # Get channel analytics
  python youtube_analytics/main.py --type analytics --channel-id UC123... --metrics views,estimatedMinutesWatched --start-date 2024-01-01 --end-date 2024-01-31

  # Get video statistics
  python youtube_analytics/main.py --type data --video-id abc123 --metrics statistics

  # List available reports
  python youtube_analytics/main.py --type reporting --list-reports

  # Download report
  python youtube_analytics/main.py --type reporting --job-id 123456789 --download

Environment Variables:
  YOUTUBE_API_KEY: API key for YouTube Data API v3 (public data)
  GOOGLE_APPLICATION_CREDENTIALS: Path to service account JSON for Analytics/Reporting APIs

Setup:
  python3 -m venv venv
  source venv/bin/activate
  pip install google-api-python-client google-auth google-auth-oauthlib requests
"""

import argparse
import os
import sys
import json
import csv
import tempfile
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Union
from io import StringIO

try:
    from googleapiclient.discovery import build
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from google.oauth2 import service_account
    from google_auth_oauthlib.oauth2session import OAuth2Session
    import requests
except ImportError as e:
    print(f"Missing required dependencies. Install with: pip install google-api-python-client google-auth google-auth-oauthlib requests", file=sys.stderr)
    sys.exit(1)

# API Configuration
YOUTUBE_DATA_API_SERVICE_NAME = "youtube"
YOUTUBE_DATA_API_VERSION = "v3"
YOUTUBE_ANALYTICS_API_SERVICE_NAME = "youtubeAnalytics"
YOUTUBE_ANALYTICS_API_VERSION = "v2"
YOUTUBE_REPORTING_API_SERVICE_NAME = "youtubereporting"
YOUTUBE_REPORTING_API_VERSION = "v1"

# OAuth 2.0 scopes
SCOPES = [
    "https://www.googleapis.com/auth/youtube.readonly",
    "https://www.googleapis.com/auth/yt-analytics.readonly",
    "https://www.googleapis.com/auth/yt-analytics-monetary.readonly"
]

def parse_args():
    parser = argparse.ArgumentParser(description="YouTube Analytics, Reporting, and Data API CLI")

    # Main operation type
    parser.add_argument("--type", choices=["analytics", "data", "reporting"], required=True,
                       help="API type to use: analytics, data, or reporting")

    # Common parameters
    parser.add_argument("--channel-id", help="YouTube channel ID")
    parser.add_argument("--video-id", help="YouTube video ID")
    parser.add_argument("--playlist-id", help="YouTube playlist ID")

    # Analytics API parameters
    parser.add_argument("--metrics", help="Comma-separated metrics (e.g., views,likes,dislikes)")
    parser.add_argument("--dimensions", help="Comma-separated dimensions (e.g., day,country)")
    parser.add_argument("--start-date", help="Start date (YYYY-MM-DD)")
    parser.add_argument("--end-date", help="End date (YYYY-MM-DD)")
    parser.add_argument("--filters", help="Filters for analytics query")
    parser.add_argument("--sort", help="Sort parameters")
    parser.add_argument("--max-results", type=int, default=200, help="Maximum results to return")

    # Data API parameters
    parser.add_argument("--part", help="Comma-separated parts for Data API (e.g., snippet,statistics)")
    parser.add_argument("--search-query", help="Search query for videos")
    parser.add_argument("--search-type", choices=["video", "channel", "playlist"], help="Search result type")
    parser.add_argument("--order", choices=["date", "rating", "relevance", "title", "videoCount", "viewCount"],
                       help="Search result order")

    # Reporting API parameters
    parser.add_argument("--list-reports", action="store_true", help="List available report types")
    parser.add_argument("--create-job", help="Create reporting job for report type ID")
    parser.add_argument("--list-jobs", action="store_true", help="List created reporting jobs")
    parser.add_argument("--job-id", help="Reporting job ID")
    parser.add_argument("--download", action="store_true", help="Download report data")

    # Output options
    parser.add_argument("--json", action="store_true", help="Output raw JSON response")
    parser.add_argument("--csv", action="store_true", help="Output as CSV")
    parser.add_argument("--table", action="store_true", help="Output as formatted table")
    parser.add_argument("--save", help="Save output to file")
    parser.add_argument("--timeout", type=float, default=30.0, help="Request timeout in seconds")

    return parser.parse_args()

def get_authenticated_service(api_name: str, api_version: str, use_service_account: bool = False):
    """Get authenticated YouTube API service"""

    if use_service_account:
        # Use service account for Analytics/Reporting APIs
        credentials_file = os.getenv("GOOGLE_APPLICATION_CREDENTIALS")
        if not credentials_file or not os.path.exists(credentials_file):
            raise ValueError("GOOGLE_APPLICATION_CREDENTIALS must point to a valid service account JSON file")

        credentials = service_account.Credentials.from_service_account_file(
            credentials_file, scopes=SCOPES)

        return build(api_name, api_version, credentials=credentials)

    else:
        # Use API key for Data API (public data only)
        api_key = os.getenv("YOUTUBE_API_KEY")
        if not api_key:
            raise ValueError("YOUTUBE_API_KEY environment variable must be set")

        return build(api_name, api_version, developerKey=api_key)

def analytics_query(args) -> Dict[str, Any]:
    """Execute YouTube Analytics API query"""

    service = get_authenticated_service(YOUTUBE_ANALYTICS_API_SERVICE_NAME,
                                      YOUTUBE_ANALYTICS_API_VERSION,
                                      use_service_account=True)

    # Build query parameters
    query_params = {
        "ids": f"channel=={args.channel_id}" if args.channel_id else None,
        "metrics": args.metrics,
        "startDate": args.start_date,
        "endDate": args.end_date,
        "maxResults": args.max_results
    }

    if args.dimensions:
        query_params["dimensions"] = args.dimensions
    if args.filters:
        query_params["filters"] = args.filters
    if args.sort:
        query_params["sort"] = args.sort

    # Remove None values
    query_params = {k: v for k, v in query_params.items() if v is not None}

    try:
        response = service.reports().query(**query_params).execute()
        return response
    except Exception as e:
        raise Exception(f"Analytics API error: {e}")

def data_api_query(args) -> Dict[str, Any]:
    """Execute YouTube Data API query"""

    service = get_authenticated_service(YOUTUBE_DATA_API_SERVICE_NAME,
                                      YOUTUBE_DATA_API_VERSION)

    try:
        if args.video_id:
            # Get video details
            response = service.videos().list(
                part=args.part or "snippet,statistics",
                id=args.video_id
            ).execute()

        elif args.channel_id:
            # Get channel details
            response = service.channels().list(
                part=args.part or "snippet,statistics",
                id=args.channel_id
            ).execute()

        elif args.playlist_id:
            # Get playlist details
            response = service.playlists().list(
                part=args.part or "snippet",
                id=args.playlist_id
            ).execute()

        elif args.search_query:
            # Search for content
            search_params = {
                "part": "snippet",
                "q": args.search_query,
                "maxResults": args.max_results
            }

            if args.search_type:
                search_params["type"] = args.search_type
            if args.order:
                search_params["order"] = args.order

            response = service.search().list(**search_params).execute()

        else:
            raise ValueError("Must specify video-id, channel-id, playlist-id, or search-query")

        return response

    except Exception as e:
        raise Exception(f"Data API error: {e}")

def reporting_api_query(args) -> Dict[str, Any]:
    """Execute YouTube Reporting API operations"""

    service = get_authenticated_service(YOUTUBE_REPORTING_API_SERVICE_NAME,
                                      YOUTUBE_REPORTING_API_VERSION,
                                      use_service_account=True)

    try:
        if args.list_reports:
            # List available report types
            response = service.reportTypes().list().execute()

        elif args.create_job:
            # Create a new reporting job
            response = service.jobs().create(
                body={
                    "reportTypeId": args.create_job,
                    "name": f"Job for {args.create_job} - {datetime.now().isoformat()}"
                }
            ).execute()

        elif args.list_jobs:
            # List created jobs
            response = service.jobs().list().execute()

        elif args.job_id and args.download:
            # Download report data
            reports_response = service.jobs().reports().list(jobId=args.job_id).execute()

            if not reports_response.get("reports"):
                return {"error": "No reports available for this job"}

            # Get the most recent report
            latest_report = sorted(reports_response["reports"],
                                 key=lambda x: x["createTime"], reverse=True)[0]

            download_url = latest_report["downloadUrl"]

            # Download the report data
            import urllib.request
            with urllib.request.urlopen(download_url) as response:
                data = response.read().decode('utf-8')

            return {
                "reportId": latest_report["id"],
                "createTime": latest_report["createTime"],
                "downloadUrl": download_url,
                "data": data[:1000] + "..." if len(data) > 1000 else data  # Truncate for display
            }

        else:
            raise ValueError("Must specify a reporting operation")

        return response

    except Exception as e:
        raise Exception(f"Reporting API error: {e}")

def format_analytics_table(data: Dict[str, Any]) -> str:
    """Format analytics data as a table"""
    if not data.get("rows"):
        return "No data available"

    headers = [col["name"] for col in data.get("columnHeaders", [])]
    rows = data["rows"]

    # Create table
    lines = []

    # Header
    header_line = " | ".join(f"{h:<15}" for h in headers)
    lines.append(header_line)
    lines.append("-" * len(header_line))

    # Data rows
    for row in rows[:50]:  # Limit to 50 rows for display
        row_line = " | ".join(f"{str(cell):<15}" for cell in row)
        lines.append(row_line)

    if len(rows) > 50:
        lines.append(f"... and {len(rows) - 50} more rows")

    return "\n".join(lines)

def format_data_table(data: Dict[str, Any]) -> str:
    """Format data API response as a table"""
    items = data.get("items", [])
    if not items:
        return "No items found"

    lines = []
    for i, item in enumerate(items, 1):
        snippet = item.get("snippet", {})
        statistics = item.get("statistics", {})

        lines.append(f"{i}. {snippet.get('title', 'No title')}")
        lines.append(f"   ID: {item.get('id', 'N/A')}")

        if statistics:
            lines.append(f"   Views: {statistics.get('viewCount', 'N/A')}")
            lines.append(f"   Likes: {statistics.get('likeCount', 'N/A')}")

        lines.append("")

    return "\n".join(lines)

def save_data(data: Any, filepath: str, format_type: str = "json"):
    """Save data to file"""
    with open(filepath, 'w', encoding='utf-8') as f:
        if format_type == "json":
            json.dump(data, f, ensure_ascii=False, indent=2)
        elif format_type == "csv" and isinstance(data, dict):
            # Handle CSV output for analytics data
            if data.get("rows"):
                writer = csv.writer(f)
                headers = [col["name"] for col in data.get("columnHeaders", [])]
                writer.writerow(headers)
                writer.writerows(data["rows"])

def main():
    args = parse_args()

    try:
        # Execute the appropriate API call
        if args.type == "analytics":
            if not args.channel_id or not args.metrics or not args.start_date or not args.end_date:
                print("Analytics requires: --channel-id, --metrics, --start-date, --end-date", file=sys.stderr)
                sys.exit(1)
            data = analytics_query(args)

        elif args.type == "data":
            data = data_api_query(args)

        elif args.type == "reporting":
            data = reporting_api_query(args)

        # Save data if requested
        if args.save:
            format_type = "csv" if args.csv else "json"
            save_data(data, args.save, format_type)

        # Output data
        if args.json:
            print(json.dumps(data, ensure_ascii=False, indent=2))

        elif args.csv and args.type == "analytics":
            if data.get("rows"):
                writer = csv.writer(sys.stdout)
                headers = [col["name"] for col in data.get("columnHeaders", [])]
                writer.writerow(headers)
                writer.writerows(data["rows"])

        elif args.table:
            if args.type == "analytics":
                print(format_analytics_table(data))
            elif args.type == "data":
                print(format_data_table(data))
            else:
                print(json.dumps(data, ensure_ascii=False, indent=2))

        else:
            # Default to JSON output
            print(json.dumps(data, ensure_ascii=False, indent=2))

    except ValueError as e:
        print(f"Configuration error: {e}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"API request failed: {e}", file=sys.stderr)
        sys.exit(2)

if __name__ == "__main__":
    main()