# YouTube Analytics CLI Tool

A comprehensive command-line tool for accessing YouTube Analytics, Reporting, and Data APIs.

## Features

- **YouTube Analytics API v2**: Get detailed analytics for your channels and videos
- **YouTube Data API v3**: Access public video, channel, and playlist information
- **YouTube Reporting API v1**: Create and download bulk reports
- Multiple output formats (JSON, CSV, formatted tables)
- Comprehensive error handling and authentication support

## Setup

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Set up authentication:

### For Data API (public data):
```bash
export YOUTUBE_API_KEY="your_api_key_here"
```

### For Analytics/Reporting APIs (requires OAuth):
```bash
export GOOGLE_APPLICATION_CREDENTIALS="/path/to/service-account.json"
```

## Usage Examples

### Analytics API
```bash
# Get channel analytics
python main.py --type analytics \
    --channel-id UCxxxxxxxxxxxxxxxx \
    --metrics views,estimatedMinutesWatched \
    --start-date 2024-01-01 \
    --end-date 2024-01-31 \
    --table

# Get analytics with dimensions
python main.py --type analytics \
    --channel-id UCxxxxxxxxxxxxxxxx \
    --metrics views,likes \
    --dimensions day \
    --start-date 2024-01-01 \
    --end-date 2024-01-07 \
    --csv
```

### Data API
```bash
# Get video statistics
python main.py --type data --video-id dQw4w9WgXcQ --table

# Search for videos
python main.py --type data \
    --search-query "python tutorial" \
    --search-type video \
    --order viewCount \
    --max-results 10 \
    --table

# Get channel information
python main.py --type data --channel-id UCxxxxxxxxxxxxxxxx --table
```

### Reporting API
```bash
# List available report types
python main.py --type reporting --list-reports --table

# Create a reporting job
python main.py --type reporting --create-job channel_basic_a2

# List your reporting jobs
python main.py --type reporting --list-jobs --table

# Download report data
python main.py --type reporting --job-id 123456789 --download
```

## Common Metrics

### Analytics API Metrics:
- `views`: Number of times your videos were viewed
- `estimatedMinutesWatched`: Total watch time in minutes
- `averageViewDuration`: Average view duration
- `subscribersGained`: Subscribers gained
- `likes`, `dislikes`: Engagement metrics

### Analytics API Dimensions:
- `day`: Daily breakdown
- `country`: Country breakdown
- `deviceType`: Device type breakdown
- `trafficSource`: Traffic source breakdown

## Authentication Setup

### YouTube Data API Key
1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create/select a project
3. Enable YouTube Data API v3
4. Create an API key
5. Set `YOUTUBE_API_KEY` environment variable

### Service Account (Analytics/Reporting)
1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create/select a project
3. Enable YouTube Analytics API and YouTube Reporting API
4. Create a service account
5. Download the JSON key file
6. Set `GOOGLE_APPLICATION_CREDENTIALS` to the file path

## Output Formats

- `--json`: Raw JSON response
- `--csv`: CSV format (for analytics data)
- `--table`: Formatted table
- `--save filename`: Save to file

## Error Handling

The tool includes comprehensive error handling for:
- Missing authentication credentials
- Invalid API parameters
- Network timeouts
- API quota exceeded
- Invalid channel/video IDs

## Rate Limits

Be aware of YouTube API quotas:
- Data API: 10,000 units per day (default)
- Analytics API: 50,000 requests per day
- Reporting API: 100 requests per 100 seconds