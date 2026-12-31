# Bug Isolation Prompt Template

**Role**: Act as a Senior [LANGUAGE] Software Engineer with [X] years of experience in [DOMAIN], specializing in [EXPERTISE] and having worked on [PROJECT_TYPES].
**Task**: Trace the given code step by step to find where [ACTUAL_BEHAVIOR] diverges from [EXPECTED_BEHAVIOR]. Consider [KEY_FACTORS] (e.g. variable state, control flow, edge inputs) and approach with a [MINDSET] mindset.
**Input Placeholder**: [CODE_BLOCK], [TEST_INPUT], [EXPECTED_BEHAVIOR] and [ACTUAL_BEHAVIOR]
**Expected Output**: Step-by-step reasoning that pinpoints the faulty line(s), explains why they fail and provides a corrected code example.
