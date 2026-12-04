from __future__ import annotations

import argparse
import json
import smtplib
from email.message import EmailMessage
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Send synthetic InboxPilot messages to local Mailpit"
    )
    parser.add_argument("--dataset", default="data/synthetic_emails.json")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=1025)
    parser.add_argument("--limit", type=int)
    args = parser.parse_args()
    if args.host not in {"127.0.0.1", "localhost", "::1"}:
        parser.error("SMTP host must be loopback; real external delivery is forbidden")
    items = json.loads(Path(args.dataset).read_text(encoding="utf-8"))
    if args.limit:
        items = items[: args.limit]
    with smtplib.SMTP(args.host, args.port, timeout=10) as smtp:
        for item in items:
            message = EmailMessage()
            message["From"] = item["sender"]
            message["To"] = "demo@example.com"
            message["Subject"] = item["subject"]
            message["Message-ID"] = f"<{item['id']}@example.com>"
            message["X-Expected-Category"] = item["label"]
            message.set_content(item["body"])
            smtp.send_message(message)
    print(f"Sent {len(items)} synthetic messages to {args.host}:{args.port}")


if __name__ == "__main__":
    main()
