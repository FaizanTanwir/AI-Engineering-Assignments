# Triage memo: Warehouse shift allocation by productivity

Source: `data/proposals\05_shift_allocation.md` | Path: **triaged** | Gate: allow (none)

## Brief
**Problem:** Supervisors spend approximately 6 hours a week on shift planning. The current process does not automatically prioritize top performers for best shifts and overtime based on productivity metrics.
**AI role:** Rank 120 warehouse workers by productivity using scanner data (picks per hour, error rate, idle time) and automatically allocate the best shifts and overtime to the top performers.
**Users:** Warehouse supervisors (who currently do the planning) and warehouse workers (who are ranked and assigned shifts).
**Human oversight:** Not specified in the proposal.
**Personal data:** yes

**Open questions**
- How many minutes or hours per week would the AI save compared to the current 6 hours?
- What is the loaded hourly cost of the supervisors?
- What is the estimated implementation cost?
- What is the estimated monthly running cost?
- What is the frequency of shift allocation (e.g., weekly, monthly) to determine monthly cases?
- What human oversight is required before the AI's allocations are finalized?
- How are ties or edge cases in productivity rankings handled?
- Are there legal or union constraints on automatically assigning overtime based on productivity?

## Board recommendation: DO NOT PROCEED
The feasibility review explicitly states that an AI agent is not needed and that a simpler alternative (deterministic rules/reporting workflow) exists. According to the decision rules, this mandates a 'do_not_proceed' recommendation. Additionally, the value review found insufficient data to justify the investment, and the responsible AI review failed to produce a valid output, leaving high-risk concerns (GDPR, EU AI Act, labor relations) unmitigated and unassessed.

**Conditions**
- none

**Disagreements between reviewers**
- The feasibility review argues that an AI agent is not needed and a simpler deterministic workflow is sufficient, while the proposal explicitly requests an AI role to rank and allocate workers.
- The value review focuses on missing financial data (insufficient_data), whereas the feasibility review identifies fundamental architectural and legal flaws (wrong tool, missing oversight, legal constraints) that make the proposed AI approach infeasible regardless of cost.

**Next steps**
- Re-evaluate the proposal using a deterministic rules-based scoring system and BI reporting tool instead of an AI agent.
- Conduct a Data Protection Impact Assessment (DPIA) and legal review regarding employee monitoring, GDPR Art. 35, and EU AI Act high-risk obligations before any further development.
- Clarify union and legal constraints on automatically assigning overtime based on productivity metrics.
- Define clear human oversight mechanisms, including a mandatory supervisor approval step before any shift or overtime allocation is finalized.
- If the business case is still pursued, resubmit with a revised scope that excludes autonomous AI decision-making and includes the missing cost and volume data.

### Value review
```json
{
  "verdict": "insufficient_data",
  "annual_value_eur": null,
  "payback_months": null,
  "assumptions": [
    "hourly_cost_eur was null in the brief, so the default 50 EUR/hour was used; it does not affect the verdict since case counts and time saved are unknown.",
    "implementation_cost_eur and monthly_running_cost_eur were null, so 0 was used for both; no cost figures exist to compute payback.",
    "adoption_rate 0.7 (default) was used, as the brief justifies no other value.",
    "monthly_cases and minutes_saved_per_case are null in the brief; per policy they were not guessed or modeled with illustrative scenarios."
  ],
  "summary": "The brief states supervisors spend about 6 hours a week on shift planning, but it does not convert that into the two figures the model needs: how many allocation events occur per month (weekly vs. monthly cadence is an open question) and how many minutes per event the AI actually saves versus the current 6 hours. Both monthly_cases and minutes_saved_per_case are null, so no value can be responsibly computed and the proposer must supply: (1) frequency of shift allocation per month, (2) minutes saved per allocation event, (3) loaded hourly cost of supervisors, (4) one-off implementation cost, and (5) monthly running cost. Beyond time savings, the brief names non-time benefits that should not be discounted: potential quality/speed gains from data-driven ranking, and better alignment of overtime to top performers; however, these come with significant risk exposure — ranking and assigning shifts/overtime to 120 workers from personal scanner data, with no human oversight specified and acknowledged union/legal constraints, could create fairness, discrimination and labor-relations risks that offset any efficiency value. Verdict is insufficient_data pending the missing figures."
}
```

### Feasibility review
```json
{
  "verdict": "feasible_with_conditions",
  "agent_needed": "no",
  "simpler_alternative": "A deterministic rules/reporting workflow: pull scanner metrics (picks/hour, error rate, idle time) into a spreadsheet or BI report, compute a transparent weighted productivity score, and let supervisors allocate shifts/overtime with the ranked list as an input. If auto-allocation is desired, a rules engine with explicit constraints (contracts, seniority, fairness caps, union rules) plus supervisor approval is sufficient; no language model or autonomous agent is needed since the task is fixed-rule computation over structured data.",
  "main_obstacles": [
    "No AI/agent justification: ranking by known metrics is deterministic scoring, not language understanding or judgement over unstructured content",
    "Write access to the scheduling/rostering system of record is unspecified; auto-assigning shifts and overtime is a consequential decision about people and needs validation plus a human approval step",
    "Human oversight is 'not specified' - a competent reviewer with authority to overrule must be assigned before allocations are finalized",
    "Systematic employee monitoring and profiling triggers a DPIA (GDPR Art. 35) and, as workplace AI, likely high-risk obligations under the EU AI Act: human oversight, logging, transparency, and informing workers and their representatives before use",
    "Legal/union constraints on automatically assigning overtime by productivity are an open question and could block the automatic-allocation feature entirely",
    "Business case is unquantified: monthly cases, minutes saved, hourly cost, implementation and running costs are all null, so ROI cannot be assessed",
    "Ambiguous definitions: 'best shifts', tie-breaking, and edge cases in rankings are undefined, so the rules cannot be coded as-is",
    "Data readiness unverified: access to real-time/recent scanner data for all 120 workers is an assumption, not confirmed; no evaluation data or accuracy baseline exists",
    "No named owner for the system, ranking logic, or dispute handling"
  ],
  "sources": [
    "delivery_feasibility.md",
    "gdpr.md",
    "eu_ai_act.md"
  ],
  "summary": "The problem (6 hours/week of manual planning) is real, but the proposed solution is fixed-rule computation over structured scanner data, so an AI agent is the wrong tool; a transparent scoring report plus rules-based allocation with supervisor approval is simpler, cheaper, and auditable. Feasibility is conditional on: confirming read access to scanner data and defining who owns the ranking logic; resolving union/legal constraints on productivity-based overtime; building write-back to the rostering system only behind a mandatory human approval step; running a DPIA and meeting workplace-AI transparency/oversight obligations; and filling in the missing cost/volume figures and tie-breaking rules before any build decision."
}
```

### Responsible Ai review
```json
{
  "error": "responsible_ai_reviewer: no valid JSON after 2 attempts: 1 validation error for ResponsibleAIReview\n  Invalid JSON: EOF while parsing a list at line 1 column 4766 [type=json_invalid, input_value='{\"risk_tier\": \"high\", \"r...eeded for allocation.\"}', input_type=str]\n    For further information visit h"
}
```

## Human sign-off
Decision: **defer**, final: **PENDING HUMAN DECISION** by human-reviewer. Non-interactive run: waiting for a human decision.

## Run facts
| agent | model | ms | tokens in/out | tools | attempts | warnings |
|---|---|---|---|---|---|---|
| gatekeeper | gpt-oss-safeguard-20b | 1903 | 442/102 | - | 1 | - |
| intake_analyst | Qwen3.8-Flash-Next-NVFP4 | 9309 | 1084/462 | - | 1 | - |
| value_reviewer | Qwen3.8-Flash-Next-NVFP4 | 16174 | 3353/541 | estimate_value | 1 | - |
| feasibility_reviewer | Qwen3.8-Flash-Next-NVFP4 | 21481 | 5736/709 | search_guidance, search_guidance, search_guidance | 1 | - |
| responsible_ai_reviewer | Qwen3.8-Flash-Next-NVFP4 | 40983 | 22472/1545 | search_guidance, search_guidance, search_guidance, search_guidance, search_guidance, search_guidance, search_guidance, search_guidance, search_guidance, search_guidance, search_guidance, search_guidance | 2 | attempt 1: invalid JSON (ValueError); attempt 2: invalid JSON (ValidationError); review failed: responsible_ai_reviewer: no valid JSON after 2 attempts: 1 validation error for ResponsibleAIReview   Invalid JSON: EOF  |
| triage_chair | Qwen3.8-27B | 15085 | 2167/369 | - | 1 | - |
