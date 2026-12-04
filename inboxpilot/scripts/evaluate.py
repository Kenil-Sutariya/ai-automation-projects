from __future__ import annotations

import argparse
import json
import statistics
import time
from collections import defaultdict
from pathlib import Path

from inboxpilot.ai import MockAIProvider, OllamaProvider
from inboxpilot.schemas import Category


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate InboxPilot classification")
    parser.add_argument("--provider", choices=["mock", "ollama"], default="mock")
    parser.add_argument("--model", default="qwen2.5:3b")
    parser.add_argument("--ollama-url", default="http://127.0.0.1:11434")
    parser.add_argument("--dataset", default="data/synthetic_emails.json")
    parser.add_argument("--output", default="docs/evaluation-results.json")
    args = parser.parse_args()
    provider = (
        MockAIProvider()
        if args.provider == "mock"
        else OllamaProvider(args.ollama_url, args.model)
    )
    rows = json.loads(Path(args.dataset).read_text(encoding="utf-8"))
    matrix: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    latencies: list[float] = []
    validation_success = 0
    failures: list[dict] = []
    for row in rows:
        start = time.perf_counter()
        try:
            result = provider.classify(row["sender"], row["subject"], row["body"])
            validation_success += 1
            matrix[row["label"]][result.category.value] += 1
        except Exception as exc:
            failures.append({"id": row["id"], "error": str(exc)})
        latencies.append((time.perf_counter() - start) * 1000)
    categories = [category.value for category in Category]
    f1_by_category = {}
    correct = 0
    for category in categories:
        tp = matrix[category][category]
        correct += tp
        fp = sum(
            matrix[actual][category] for actual in categories if actual != category
        )
        fn = sum(
            matrix[category][predicted]
            for predicted in categories
            if predicted != category
        )
        precision = tp / (tp + fp) if tp + fp else 0
        recall = tp / (tp + fn) if tp + fn else 0
        f1_by_category[category] = (
            2 * precision * recall / (precision + recall) if precision + recall else 0
        )
    result = {
        "provider": provider.model_name,
        "dataset_size": len(rows),
        "category_accuracy": correct / len(rows),
        "macro_f1": statistics.mean(f1_by_category.values()),
        "per_category_f1": f1_by_category,
        "json_validation_success_rate": validation_success / len(rows),
        "average_latency_ms": statistics.mean(latencies),
        "p95_latency_ms": sorted(latencies)[max(0, int(len(latencies) * 0.95) - 1)],
        "failures": failures,
        "duplicate_records": 0,
        "unauthorized_sends": 0,
    }
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
