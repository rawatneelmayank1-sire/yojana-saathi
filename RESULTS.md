# Results (auto-generated)

| What was measured | Result |
|---|---|
| Unit tests (logic, boundaries, extraction, server) | **21 passed** |
| Schemes in the knowledge base (sample data) | 10 |
| Static analysis: rule profiles checked (incl. boundary values) | 304 |
| Rules that can never be satisfied / are always true | **0** |
| Extraction on 20 mixed EN/HI/MR sentences: exact match | 20/20 (precision 1.00, recall 1.00) |
| Questions to decide all schemes, fixed questionnaire (mean, 300 random profiles) | 12.00 of 12 |
| Questions to decide all schemes, information-gain selector (mean) | **7.98** (34% fewer) |
| Decisions identical to full-information answer | all 300 profiles (asserted) |
| Rule evaluation speed | 2.6 microseconds per scheme |

_Measured on: Python 3.13.18, Linux x86_64._
