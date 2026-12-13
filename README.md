# LLM Rubric Evaluator

An automated Python evaluation pipeline designed to audit Large Language Model (LLM) responses against structured multi-criteria quality rubrics. Built to streamline AI output benchmarking, constraint verification, and diagnostic reporting.

## Key Features
- **Multi-Criteria Rubric Scoring:** Evaluates model outputs across completeness, constraint adherence, formatting compliance, and tone clarity.
- **Automated Anomaly & Boilerplate Detection:** Uses regular expressions (`re`) to flag repetitive filler, refusals, or formatting violations.
- **Schema & Structure Validation:** Verifies JSON and structured list outputs against expected schemas.
- **Diagnostic Reporting:** Exports structured evaluation results and pass/fail flags into clean **JSON** and **CSV** reports for rapid review.

## Repository Structure
- `evaluator.py` — Core Python script for parsing model responses, running rubric checks, and generating scored output reports.
- `sample_responses.json` — Sample dataset of prompts and LLM responses used for testing and benchmarking evaluation rules.

## Quick Start

1. **Clone the repository:**
   ```bash
   git clone https://github.com/justonefrankie/llm-rubric-evaluator.git
   cd llm-rubric-evaluator
2. **Run the evaluator:**
   ```bash
   python evaluator.py
   
