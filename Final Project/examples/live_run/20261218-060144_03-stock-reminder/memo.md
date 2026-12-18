# Triage memo: Low-stock reminder agent

Source: `data/proposals\03_stock_reminder.md` | Path: **triaged** | Gate: allow (none)

## Brief
**Problem:** Buyers currently check a warehouse report every morning to identify products below their reorder point, taking about 2 minutes per product.
**AI role:** An AI agent monitors stock levels and sends an email to the purchasing team with the product code, current stock, and reorder point when a product falls below its reorder point.
**Users:** Purchasing team
**Human oversight:** The purchasing team receives the email and presumably decides on the next steps (e.g., placing an order), though the specific action is not detailed.
**Personal data:** unclear

**Open questions**
- How much time is saved per case by the AI agent compared to the current manual check?
- What is the loaded hourly cost of the buyers?
- What are the implementation and monthly running costs for the AI agent?
- Does the warehouse system data contain personal data (e.g., names of buyers or suppliers)?
- What specific actions does the purchasing team take after receiving the email?

## Board recommendation: DO NOT PROCEED
The feasibility review explicitly states that an AI agent is not needed and that a simpler alternative (a deterministic scheduled workflow or native ERP alert) exists. According to the decision rules, this triggers a 'do_not_proceed' recommendation for the proposed AI agent. Additionally, the value review indicates insufficient data to justify the investment, and the responsible AI review notes that a deterministic rule-based alert would carry near-zero AI risk compared to the proposed agent.

**Conditions**
- none

**Disagreements between reviewers**
- The value review suggests the use case is a 'sensible automation candidate' but lacks data, while the feasibility review argues it is not an AI use case at all and should be a simple rule-based job.
- The responsible AI review lists risks specific to AI agents (prompt injection, LLM output handling) which are irrelevant if the feasibility recommendation to use a deterministic rule is followed.

**Next steps**
- Re-evaluate the proposal as a deterministic rule-based alert (scheduled job or native ERP feature) rather than an AI agent.
- If the team insists on an AI agent, they must first provide the missing value data (minutes saved, hourly cost, implementation/running costs) to justify the added complexity and risk over a simple rule.
- Confirm whether the warehouse system data contains personal data to determine GDPR obligations for any solution.

### Value review
```json
{
  "verdict": "insufficient_data",
  "annual_value_eur": null,
  "payback_months": null,
  "assumptions": [
    "minutes_saved_per_case is null in the brief; the stated '2 minutes per product' is the time to check the report, not confirmed time saved, so it was not used as the modeling input.",
    "hourly_cost_eur is null; the default 50 EUR/hour would apply only once the other missing figures are supplied.",
    "implementation_cost_eur and monthly_running_cost_eur are null, so treated as 0; no payback period can be computed.",
    "adoption_rate 0.7 (default) would be used once data is complete; the brief does not justify a different value.",
    "A sensitivity check using 2 min/case, 400 cases/month, 0.7 adoption and 50 EUR/hour yields roughly 5,600 EUR/year, but this is illustrative only and not a validated value."
  ],
  "summary": "The low-stock reminder agent targets a real, recurring manual task (400 product checks/month) and is a sensible automation candidate, but the brief lacks the figures needed to compute business value. The proposer must supply: (1) minutes_saved_per_case — the actual time saved per product versus the current manual check, since the stated 2 minutes is checking time, not confirmed savings; (2) the loaded hourly_cost_eur of the buyers; and (3) implementation_cost_eur and monthly_running_cost_eur, both currently null. Until these are provided, annual value and payback cannot be responsibly reported. Beyond time savings, the use case likely delivers non-time benefits that should be named but not yet quantified: faster reaction to low stock (reduced stockout/expedite risk), more consistent coverage than a manual morning scan, and reduced risk of missed reorder points. Data-privacy handling of the warehouse system (possible personal data) and the defined human action after the email remain open questions that affect feasibility rather than value."
}
```

### Feasibility review
```json
{
  "verdict": "feasible_with_conditions",
  "agent_needed": "no",
  "simpler_alternative": "Ordinary automation / scheduled workflow: a nightly or intraday job reads stock levels from the warehouse system, applies the fixed rule 'current stock < reorder point', and emails the purchasing team a digest with product code, current stock and reorder point. Most warehouse/ERP systems already ship with reorder-point or min/max alerting; enabling that native feature plus an email/subscription is the simplest design. No language understanding or judgement is required, so no model or agent is needed.",
  "main_obstacles": [
    "Read access to the warehouse system's stock and reorder-point tables (API/report export) is assumed but not confirmed; the brief only names 'Warehouse system' without stating integration method, owner or refresh frequency.",
    "Reorder points must exist and be maintained as structured, per-product fields; if they are stale or held in spreadsheets, the alert will be wrong and the team will lose trust.",
    "No named product/IT owner for the alert job, no ownership of false-positive/negative triage, and no defined escalation if the job silently fails.",
    "Unknown data freshness: buyers currently check a morning report, so a daily batch may suffice, but the assumption of 'real-time or near-real-time' access is unverified and drives cost/complexity.",
    "Downstream action after the email is undefined; if the intent later shifts to auto-placing purchase orders, that is a write to a system of record requiring validation and human approval.",
    "Cost/benefit inputs are missing (minutes saved per case, loaded hourly cost, implementation and running costs), so ROI cannot be established; note 400 cases/month is trivial volume for a rule-based job.",
    "Possible personal data (buyer/supplier contact names in the warehouse data) is flagged as unclear and should be confirmed, though a business-notification email is low-risk."
  ],
  "sources": [
    "delivery_feasibility.md (When an AI agent is the wrong tool; Integration effort; Common obstacles; Human oversight design)",
    "owasp_llm_top10.md (LLM06 Excessive agency)"
  ],
  "summary": "The task is a textbook fixed rule over structured data: alert when stock falls below a stored reorder point and email a list of fields. That is deterministic automation, not a job for an AI agent, and an agent would add unnecessary agency, cost and oversight burden. Building it is realistically feasible as a scheduled report/alert on read access to the warehouse system, provided read access and maintained reorder-point data are confirmed, an owner is assigned for the job and its failures, and the downstream purchasing action stays human. Feasibility is therefore conditional on data access, data quality and ownership rather than on model capability; ROI cannot be assessed from the brief because time-saved and cost figures are absent."
}
```

### Responsible Ai review
```json
{
  "risk_tier": "minimal",
  "regulatory_flags": [
    "EU AI Act: minimal-risk internal productivity tool (no Annex III area, no Article 5 practice, no Article 50 transparency trigger)",
    "GDPR: personal-data status of warehouse data unclear; processor DPA and transfer safeguards needed if a cloud model provider touches any personal data",
    "GDPR Article 22 unlikely: purchasing team makes the ordering decision, so no solely automated decision with legal/significant effects",
    "DPIA not indicated: no employee monitoring, profiling, or special-category data described"
  ],
  "risks": [
    {
      "risk": "Personal-data status of the warehouse feed is unresolved (buyer/supplier contact names, buyer-identifying logs), so GDPR basis, minimisation and any processor DPA cannot be confirmed.",
      "mitigation": "Run a data-mapping review of the warehouse extract; strip or pseudonymise person-identifying fields so the agent only sees product code, stock level and reorder point; if any personal data remains, execute an Art. 28 DPA with the model/email provider and prefer EU-hosted processing."
    },
    {
      "risk": "False or missed low-stock alerts (model or data-quality error) can cause stockouts or over-ordering; the brief does not define accuracy expectations or what happens when the agent is wrong.",
      "mitigation": "Validate alerts against the authoritative reorder-point rule before sending (deterministic threshold check, AI only formats/explains), log every alert and its inputs, monitor precision/recall against the manual report, and keep a fallback to the morning report."
    },
    {
      "risk": "Human oversight is described only as 'presumably decides' — alert fatigue could turn the email into a rubber stamp, and downstream actions (auto-raising purchase orders) may creep in without review.",
      "mitigation": "Document explicitly that the purchasing team decides and executes every order; prohibit the agent from placing orders autonomously; require named human confirmation for any consequential action and review the workflow periodically."
    },
    {
      "risk": "If the agent reads external content (supplier emails, tickets, web pages) to enrich alerts, indirect prompt injection could manipulate it into wrong alerts or misuse its warehouse access (OWASP LLM01).",
      "mitigation": "Treat all retrieved/external content as untrusted data separated from instructions, constrain outputs to a strict schema, give the agent least-privilege read-only access to the warehouse system, require human approval for consequential actions, and test with adversarial inputs."
    },
    {
      "risk": "Improper output handling (LLM05): unvalidated model output inserted into email bodies or downstream systems could inject HTML/links or malformed product codes; sensitive information disclosure (LLM02) if the email goes to a broad distribution list.",
      "mitigation": "Validate email content against a schema and encode for the email target, send only to a restricted purchasing distribution list, minimise what enters the model context, filter outputs, and never place credentials or access rules in the system prompt (LLM07)."
    },
    {
      "risk": "Business case is incomplete (time saved per case, hourly cost, implementation and running costs are null), so the value of an AI agent versus a simple threshold report rule is unproven.",
      "mitigation": "Before build, measure actual minutes saved and costs; consider a deterministic rule-based alert first, which would carry near-zero AI risk, and reserve the AI agent for genuinely non-rule-based tasks."
    }
  ],
  "dpia_likely": false,
  "sources": [
    "eu_ai_act.md",
    "owasp_llm_top10.md",
    "gdpr.md"
  ],
  "summary": "Low-stock reminder agent that emails the purchasing team when stock falls below reorder point. Under the EU AI Act this is a minimal-risk internal productivity tool: it is not an Annex III area (no employment, credit, education or other listed use), not an Article 5 practice, and triggers no Article 50 transparency duties. Purchasing decisions stay with humans, so Article 22 automated-decision concerns do not apply, and no DPIA is indicated (no employee monitoring, profiling, or special-category data). Main open items: confirm whether the warehouse feed contains personal data (buyer/supplier names) and put a DPA in place if a model provider processes it; secure the agent against indirect prompt injection and unvalidated output (least-privilege read-only access, schema-constrained outputs, human approval for consequential actions); guard against alert fatigue turning oversight into a rubber stamp; and validate the business case, since a plain deterministic threshold alert may deliver the same benefit with less risk. This is a triage opinion, not a legal assessment — a lawyer should confirm the personal-data and processor-contract questions."
}
```

## Human sign-off
Decision: **defer**, final: **PENDING HUMAN DECISION** by human-reviewer. Non-interactive run: waiting for a human decision.

## Run facts
| agent | model | ms | tokens in/out | tools | attempts | warnings |
|---|---|---|---|---|---|---|
| gatekeeper | gpt-oss-safeguard-20b | 1607 | 449/76 | - | 1 | - |
| intake_analyst | Qwen3.8-Flash-Next-NVFP4 | 6231 | 1091/390 | - | 1 | - |
| value_reviewer | Qwen3.8-Flash-Next-NVFP4 | 13196 | 3258/710 | estimate_value | 1 | - |
| feasibility_reviewer | Qwen3.8-Flash-Next-NVFP4 | 13177 | 3305/675 | search_guidance, search_guidance | 1 | - |
| responsible_ai_reviewer | Qwen3.8-Flash-Next-NVFP4 | 19350 | 6041/1127 | search_guidance, search_guidance, search_guidance | 1 | - |
| triage_chair | Qwen3.8-27B | 16963 | 3131/312 | - | 1 | - |
