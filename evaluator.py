import csv
import json
import re
import statistics
from datetime import datetime, timezone
from pathlib import Path


class RubricEvaluator:
    """Evaluates LLM outputs against structured quality rubrics."""

    REFUSAL_PATTERNS = [
        r"\bas an ai\b",
        r"\bi cannot fulfill this request\b",
        r"\bi don't have access to real-time\b",
    ]

    HEDGING_PATTERNS = [
        r"\bit is important to note that\b",
        r"\bin conclusion,\b",
        r"\bdelve into\b",
    ]

    def __init__(self, min_words: int = 20, max_words: int = 250):
        self.min_words = min_words
        self.max_words = max_words
        self.results = []

    def evaluate_item(self, item: dict) -> dict:
        item_id = item.get("id", "unknown")
        prompt = item.get("prompt", "")
        response = item.get("response", "").strip()
        required_keywords = item.get("required_keywords", [])
        forbidden_phrases = item.get("forbidden_phrases", [])
        expected_format = item.get("expected_format", "prose")

        flags = []
        scores = {}

        # 1. Completeness & Length Adherence (0 - 5)
        words = response.split()
        word_count = len(words)
        if word_count == 0:
            scores["completeness"] = 0
            flags.append("Empty response")
        elif word_count < self.min_words:
            scores["completeness"] = 2
            flags.append(f"Under minimum length ({word_count} < {self.min_words} words)")
        elif word_count > self.max_words:
            scores["completeness"] = 3
            flags.append(f"Exceeded maximum length ({word_count} > {self.max_words} words)")
        else:
            scores["completeness"] = 5

        # 2. Keyword & Constraint Grounding (0 - 5)
        response_lower = response.lower()
        missing_kw = [
            kw for kw in required_keywords if kw.lower() not in response_lower
        ]
        found_forbidden = [
            fp for fp in forbidden_phrases if fp.lower() in response_lower
        ]

        if not required_keywords and not found_forbidden:
            scores["constraint_adherence"] = 5
        else:
            kw_ratio = (
                (len(required_keywords) - len(missing_kw)) / len(required_keywords)
                if required_keywords
                else 1.0
            )
            penalty = len(found_forbidden) * 2
            raw_constraint = round((kw_ratio * 5) - penalty)
            scores["constraint_adherence"] = max(0, min(5, raw_constraint))

        if missing_kw:
            flags.append(f"Missing required keywords: {', '.join(missing_kw)}")
        if found_forbidden:
            flags.append(f"Included forbidden phrases: {', '.join(found_forbidden)}")

        # 3. Formatting Compliance (0 - 5)
        scores["formatting"] = self._check_format(response, expected_format, flags)

        # 4. Tone & Boilerplate Check (0 - 5)
        boilerplate_hits = 0
        for pattern in self.REFUSAL_PATTERNS + self.HEDGING_PATTERNS:
            if re.search(pattern, response_lower):
                boilerplate_hits += 1
                flags.append(f"Detected boilerplate/hedging pattern: '{pattern}'")

        scores["tone_clarity"] = max(1, 5 - (boilerplate_hits * 2))

        # Calculate overall weighted score (out of 5.0)
        overall_score = round(statistics.mean(scores.values()), 2)
        verdict = "PASS" if overall_score >= 4.0 and not found_forbidden else "NEEDS_REVIEW"

        return {
            "id": item_id,
            "prompt": prompt,
            "word_count": word_count,
            "scores": scores,
            "overall_score": overall_score,
            "verdict": verdict,
            "flags": flags,
        }

    def _check_format(self, response: str, expected_format: str, flags: list) -> int:
        if expected_format == "json":
            try:
                json.loads(response)
                return 5
            except json.JSONDecodeError:
                flags.append("Invalid JSON output")
                return 1
        elif expected_format == "bullet_list":
            lines = [line.strip() for line in response.splitlines() if line.strip()]
            bullet_lines = [l for l in lines if l.startswith(("- ", "* ", "• "))]
            if len(bullet_lines) >= 2:
                return 5
            flags.append("Expected bulleted list format not followed")
            return 2
        return 5

    def evaluate_dataset(self, input_path: str, json_out: str, csv_out: str):
        path = Path(input_path)
        if not path.exists():
            raise FileNotFoundError(f"Dataset not found: {input_path}")

        with path.open(mode="r", encoding="utf-8") as f:
            dataset = json.load(f)

        self.results = [self.evaluate_item(item) for item in dataset]
        self._export_reports(json_out, csv_out)

    def _export_reports(self, json_out: str, csv_out: str):
        all_scores = [r["overall_score"] for r in self.results]
        pass_count = sum(1 for r in self.results if r["verdict"] == "PASS")

        summary = {
            "evaluated_at": datetime.now(timezone.utc).isoformat(),
            "total_evaluated": len(self.results),
            "passed": pass_count,
            "needs_review": len(self.results) - pass_count,
            "average_score": round(statistics.mean(all_scores), 2) if all_scores else 0,
        }

        with open(json_out, mode="w", encoding="utf-8") as f:
            json.dump({"summary": summary, "evaluations": self.results}, f, indent=2)

        with open(csv_out, mode="w", encoding="utf-8", newline="") as f:
            fieldnames = [
                "id",
                "verdict",
                "overall_score",
                "completeness",
                "constraint_adherence",
                "formatting",
                "tone_clarity",
                "word_count",
                "flags",
            ]
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            for r in self.results:
                writer.writerow(
                    {
                        "id": r["id"],
                        "verdict": r["verdict"],
                        "overall_score": r["overall_score"],
                        "completeness": r["scores"]["completeness"],
                        "constraint_adherence": r["scores"]["constraint_adherence"],
                        "formatting": r["scores"]["formatting"],
                        "tone_clarity": r["scores"]["tone_clarity"],
                        "word_count": r["word_count"],
                        "flags": " | ".join(r["flags"]) if r["flags"] else "None",
                    }
                )

        print(f"Evaluation Complete: {pass_count}/{len(self.results)} passed.")
        print(f"Average Rubric Score: {summary['average_score']} / 5.0")


if __name__ == "__main__":
    evaluator = RubricEvaluator(min_words=15, max_words=200)
    evaluator.evaluate_dataset(
        input_path="sample_responses.json",
        json_out="evaluation_report.json",
        csv_out="evaluation_summary.csv",
    )