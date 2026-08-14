# Prompt Template: reaction_analysis_prompt

Draft Section "4. Reaction / Adverse Event Analysis" using the evidence packet below.

EVIDENCE PACKET:
{evidence_json}

INSTRUCTIONS:
- Present analysis of adverse reactions reported at the MedDRA Preferred Term (PT) level.
- Include Markdown tables for:
  1) Most Frequently Reported Preferred Terms (overall count)
  2) Top Serious Preferred Terms
  3) Summary of Reported Reaction Outcomes
- Note that System Organ Class (SOC) level grouping was not provided in the dataset and report at the Preferred Term level.
