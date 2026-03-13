"""Platform-specific cron compatibility definitions."""

PLATFORMS = {
    "linux": {
        "fields": 5,
        "dow_range": (0, 7),
        "dow_sunday": [0, 7],
        "notes": "Standard crontab",
    },
    "aws_eventbridge": {
        "fields": 6,
        "dow_range": (1, 7),
        "dow_sunday": [1],
        "notes": "Uses ? for day fields, 1=Sun",
    },
    "github_actions": {
        "fields": 5,
        "dow_range": (0, 6),
        "dow_sunday": [0],
        "notes": "0=Sun, no 7",
    },
    "kubernetes": {
        "fields": 5,
        "dow_range": (0, 7),
        "dow_sunday": [0, 7],
        "notes": "Standard cron",
    },
    "quartz": {
        "fields": [6, 7],
        "dow_range": (1, 7),
        "dow_sunday": [1],
        "notes": "Seconds field, 1=Sun, supports L/W/#",
    },
}
