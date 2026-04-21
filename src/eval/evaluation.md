# Evaluation Results

## What I Tested
I tested the Phase 3 advisor on 5 job postings with different fit levels and domains to check accuracy and reliability.

## Scoring Results

| Posting | Domain | Expected | Score | Recommendation | Correct? |
|---|---|---|---|---|---|
| Junior Data Engineer | Same | Strong fit | 60% | Apply | ✅ |
| Data Engineer - BFL | Same | Medium fit | 60% | Apply | ✅ |
| Data Developer - ModOp | Same | Medium fit | 65% | Apply | ✅ |
| Rivian Embedded (before fix) | Different | Weak fit | 60% | Apply | ❌ |
| Rivian Embedded (after fix) | Different | Weak fit | 15% | Do Not Apply | ✅ |

## What Worked
- Extraction correctly identified required skills in all postings
- Same-domain scoring was consistent and reasonable
- Company research added useful context
- Resume adaptation suggestions were specific and actionable
- After prompt fix, out-of-domain detection worked correctly

## Failures and Weaknesses

### Failure 1: Out-of-domain scoring (FIXED)
Before fix, the system scored Rivian embedded role 60% and said Apply.
This role requires 8+ years embedded C/C++ experience — clearly not a fit.
Cause: Prompt had no rule for domain mismatch or experience gap.
Fix: Added two rules to STYLE RULES section in the prompt.
Result: Score dropped from 60% to 15% after fix.

### Failure 2: Scores not differentiating within same domain
All same-domain postings scored 60-65% regardless of specific fit.
The system cannot distinguish between strong and weak fits within data engineering.
Cause: LLM defaults to middle range when domain matches but gaps exist.
Fix: Add more specific scoring rubric based on required skill match percentage.

### Failure 3: Reports overwrite each other
Every run overwrites application_report.md with no history.
Cause: Hardcoded output path in advise.py.
Fix: Save reports as reports/[company]-[timestamp].md automatically.

## Overall Reliability
I think this system is useful for guiding my job search, but I would not fully trust it without checking.
It works well for understanding general fit and identifying missing skills, but the scoring is still not perfect in all cases.
In real life, I would use it as a support tool and double-check important things like required experience level,
domain match, and core technologies before making a decision.
## Consistency Check
Ran Phase 3 advisor on Data Engineer-BFL twice.
Both runs returned 60% fit score and Apply recommendation.
Output was consistent in structure but evidence bullets varied slightly.
This is acceptable — same conclusion, different supporting details.
