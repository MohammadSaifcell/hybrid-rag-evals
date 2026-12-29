"""Starter evaluation harness. Requires indexed docs and GEMINI_API_KEY.
Populate reference answers and retrieval contexts from your real 20-question benchmark
before publishing any scorecard; this script intentionally does not fabricate scores.
"""
import asyncio, json
from pathlib import Path
import httpx

API = "http://localhost:8000/api/v1/ask"

async def main():
    questions = json.loads(Path("evals/sample_questions.json").read_text())
    rows = []
    async with httpx.AsyncClient(timeout=120) as client:
        for item in questions:
            response = await client.post(API, json={"question": item["question"]})
            response.raise_for_status()
            data = response.json()
            rows.append({
                "question": item["question"],
                "answer": data["answer"],
                "contexts": [c["snippet"] for c in data["citations"]],
                "latency_ms": data["latency_ms"],
                "cache_status": data["cache_status"],
                "hybrid_score": data["hybrid_score"],
                "grounded": data["grounded"],
                "reference": item["ground_truth"]
            })
    Path("evals/results.json").write_text(json.dumps(rows, indent=2))
    avg_latency = sum(x["latency_ms"] for x in rows) / max(len(rows), 1)
    report = [
        "# RAG Evaluation Scorecard", "",
        f"- Questions executed: {len(rows)}",
        f"- Average latency: {avg_latency:.1f} ms",
        f"- Grounded responses: {sum(x['grounded'] for x in rows)}/{len(rows)}",
        "",
        "> Relevance, faithfulness and correctness require human-verified references and a configured RAGAS evaluator. They are not estimated here."
    ]
    Path("evals/scorecard.md").write_text("\n".join(report))
    print("Wrote evals/results.json and evals/scorecard.md")

if __name__ == "__main__":
    asyncio.run(main())
