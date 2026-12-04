from __future__ import annotations

import argparse

import httpx

from inboxpilot.mailpit import MailpitClient


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Ingest Mailpit messages through InboxPilot API"
    )
    parser.add_argument("--mailpit", default="http://127.0.0.1:8025")
    parser.add_argument("--api", default="http://127.0.0.1:8000")
    parser.add_argument("--limit", type=int, default=100)
    args = parser.parse_args()
    mailpit = MailpitClient(args.mailpit)
    created = duplicates = failed = 0
    with httpx.Client(timeout=60) as client:
        for summary in mailpit.list_messages(args.limit):
            message_id = summary.get("ID") or summary.get("id")
            try:
                payload = mailpit.to_ingest(mailpit.get_message(str(message_id)))
                response = client.post(
                    f"{args.api.rstrip('/')}/emails/ingest",
                    json=payload.model_dump(mode="json"),
                )
                response.raise_for_status()
                created += int(response.json()["created"])
                duplicates += int(not response.json()["created"])
            except Exception as exc:
                failed += 1
                print(f"Failed {message_id}: {exc}")
    print(f"Created={created} duplicate={duplicates} failed={failed}")


if __name__ == "__main__":
    main()
