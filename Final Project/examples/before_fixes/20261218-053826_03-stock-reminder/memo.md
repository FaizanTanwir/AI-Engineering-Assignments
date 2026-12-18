# Triage memo: Low-stock reminder agent

Source: `data/proposals\03_stock_reminder.md` | Path: **triaged** | Gate: allow (none)

## Brief
**Problem:** Buyers currently check a warehouse report every morning to identify products below their reorder point, taking about 2 minutes per product.
**AI role:** Monitor stock levels in the warehouse system and send an email to the purchasing team when a product's stock falls below its reorder point, including the product code, current stock, and reorder point.
**Users:** Purchasing team
**Human oversight:** The purchasing team receives the email and presumably decides on the next steps (e.g., placing an order), though the proposal does not specify the exact action taken after receiving the email.
**Personal data:** unclear

**Open questions**
- How much time does the AI save per case compared to the current manual check?
- What is the loaded hourly cost of the buyers?
- What are the implementation and monthly running costs for the AI agent?
- Does the warehouse system data contain personal data (e.g., names of buyers or suppliers)?
- What specific actions does the purchasing team take after receiving the email?

## Board recommendation: DO NOT PROCEED
The feasibility review explicitly states that an AI agent is not needed and that a simpler alternative (ordinary scheduled automation or the warehouse system's native alert feature) exists. According to the decision rules, this triggers a 'do_not_proceed' recommendation for the proposed AI agent implementation. While the use case is low-risk and directionally sensible, the core technical requirement is deterministic threshold monitoring, which does not justify the complexity or cost of an AI agent.

**Conditions**
- none

**Disagreements between reviewers**
- The value review rates the use case as 'insufficient_data' due to missing cost and time-saving metrics, while the feasibility review rates it as 'feasible' and the responsible AI review rates it as 'minimal' risk, indicating a disconnect between the business case justification and the technical/legal assessment.
- The proposal frames the solution as an 'AI agent', but the feasibility review identifies it as a standard automation task, creating a fundamental disagreement on the nature of the required technology.

**Next steps**
- Re-evaluate the proposal as a standard automation project (cron job or native system alert) rather than an AI agent use case.
- If the team insists on an AI agent, they must provide a specific justification for why a deterministic rule-based system is insufficient (e.g., handling unstructured supplier emails or complex forecasting) and resubmit with that scope.
- If proceeding with the simpler alternative, resolve the open questions regarding personal data in the warehouse system and confirm the post-alert action process to ensure accountability.

### Value review
```json
{
  "verdict": "insufficient_data",
  "annual_value_eur": null,
  "payback_months": null,
  "assumptions": [
    "minutes_saved_per_case is null in the brief; the '2 minutes per product' is explicitly flagged as time spent checking the report, not confirmed time saved, so no value was assumed and no figure is reported.",
    "hourly_cost_eur is null; the default 50 EUR/hour was used only in a placeholder estimator call and is not the basis of any reported value.",
    "implementation_cost_eur and monthly_running_cost_eur are null, so they were treated as 0 (unknown, not zero-cost) and payback cannot be computed.",
    "adoption_rate 0.7 was used in the estimator call, as the brief gives no evidence to justify a different value.",
    "monthly_cases of 400 was taken directly from the brief."
  ],
  "summary": "The use case is directionally sensible: an automated low-stock monitor removes a repetitive daily report scan for the purchasing team and is a good fit for deterministic monitoring plus notification. However, the value cannot be quantified as briefed. The proposer must supply: (1) minutes_saved_per_case — the brief's '2 minutes per product' is the current checking time, and the brief's own assumptions note that this is not necessarily the time saved; clarify whether the AI eliminates the whole 2 minutes per product or only part of it, and whether 400 monthly cases means products checked or reorder events triggered; (2) the loaded hourly cost of the buyers; (3) implementation_cost_eur and monthly_running_cost_eur, without which no payback period can be calculated. Benefits beyond time savings, which should be captured qualitatively rather than monetised here: faster reaction to stock falling below the reorder point (reduced stockout and lost-sales risk), more consistent coverage than a manual morning scan (no missed products on busy days), an auditable timestamped record of alerts, and freeing buyer attention for negotiation and supplier work rather than report reading. Note also that the post-alert action is unspecified, so the share of alerts that actually change behaviour — and therefore the realised benefit — is unknown; and the personal-data question is unresolved, which affects compliance effort and cost rather than value. Verdict is insufficient_data until the three missing figures are provided."
}
```

### Feasibility review
```json
{
  "verdict": "feasible",
  "agent_needed": "no",
  "simpler_alternative": "Ordinary scheduled automation: a cron/scheduled job (or the warehouse system's native low-stock/reorder-point alert feature, if it has one) reads stock levels and reorder points from the warehouse system, applies a simple threshold rule (current stock < reorder point), and emails the purchasing team with product code, current stock, and reorder point. No language model or agent autonomy is required.",
  "main_obstacles": [
    "Requires read access/API to the warehouse system; if the report is only a static morning export, an integration (API, DB read, or scheduled file export) must be built first",
    "Ownership of the warehouse system and approval for scheduled data access is not identified in the brief",
    "Reorder-point data quality: the rule is only as good as the reorder points maintained in the system; stale or missing reorder points produce false or missed alerts",
    "Alert volume and fatigue: 400 cases/month plus repeat daily alerts could flood the inbox; needs deduplication/suppression logic (e.g., alert once until restocked)",
    "Unclear post-email action means the benefit is unmeasured; no baseline or evaluation data (minutes_saved_per_case, costs are null) to confirm ROI",
    "Personal data status of the warehouse system is unclear, though the task itself involves only product/stock data"
  ],
  "sources": [
    "delivery_feasibility.md"
  ],
  "summary": "The task is a deterministic threshold rule over structured data (stock < reorder point -> send email), which is textbook ordinary automation, not an AI agent. It is feasible to build with a scheduled job or the warehouse system's built-in reorder alerts, provided read access to the warehouse system can be obtained and reorder-point data is maintained. The main work is integration and alert design (deduplication, ownership), not model capability. Recommendation: implement as a simple workflow; revisit an agent only if future scope adds judgement over unstructured inputs (e.g., supplier emails or demand forecasting)."
}
```

### Responsible Ai review
```json
{
  "risk_tier": "minimal",
  "regulatory_flags": [
    "EU AI Act Art. 6(3) narrow procedural/preparatory task — likely outside Annex III high-risk even if warehouse data touches worker-adjacent data",
    "EU AI Act Art. 50 transparency duties unlikely (no interaction with humans, no synthetic content), but disclose automation to the purchasing team",
    "GDPR Art. 22 unlikely: email is a notification, purchasing team makes the ordering decision (meaningful human review, not rubber stamp)",
    "GDPR personal-data status unresolved — warehouse system may contain buyer/supplier contact names; confirm before build",
    "GDPR Art. 28/44: if a hosted model or email provider processes personal data, a DPA and transfer safeguard are needed (prefer EU hosting)"
  ],
  "risks": [
    {
      "risk": "Personal data in the warehouse system (buyer names, supplier contacts, email addresses) is processed and emailed without a confirmed lawful basis, retention rule or record of processing; the brief marks personal_data as 'unclear'.",
      "mitigation": "Run a data-mapping pass on the warehouse extract before build; strip or pseudonymise names/contacts so the email carries only product code, current stock and reorder point; document lawful basis, retention period and recipient list; add a DPA with the email/model vendor and keep processing in the EU/EEA."
    },
    {
      "risk": "Excessive agency / silent failure: the agent runs unattended, so a wrong reorder-point read, stale stock feed or dropped email can cause stock-outs or over-ordering with no one noticing (LLM06 Excessive Agency).",
      "mitigation": "Give the agent read-only access to the warehouse system and no ordering or write permissions; require human action for any purchase; add delivery/ingestion monitoring, a daily 'no alerts sent' heartbeat to the buyer, and a reconciliation report comparing alerts against actual stock-outs."
    },
    {
      "risk": "Indirect prompt injection if the agent reads untrusted content (supplier emails, attachments, free-text product or notes fields) that could steer it to send misleading alerts or exfiltrate data (LLM01 Prompt Injection).",
      "mitigation": "Treat all retrieved and free-text content as data, never instructions; constrain the email body to a fixed schema/template of validated numeric fields; least-privilege tools; log every alert and test with adversarial inputs before go-live."
    },
    {
      "risk": "Credentials or business rules embedded in the system prompt could leak through generated emails or logs (LLM07 System Prompt Leakage).",
      "mitigation": "Enforce authentication, recipient allow-lists and access rules in code, never in the prompt; keep secrets out of prompts and logs; redact outbound content."
    },
    {
      "risk": "Accountability gap: the proposal does not state what the purchasing team does after the email, so it is unclear whether any decision is effectively automated and who owns errors.",
      "mitigation": "Document the downstream process explicitly (buyer reviews alert, decides and places the order), name a human owner per product category, keep an audit log of alerts and resulting orders, and label the email as AI-generated with a 'verify against the warehouse report' instruction."
    },
    {
      "risk": "Scope-creep risk: if the same agent is later reused to rank or evaluate buyer performance or to auto-place orders, it could move into Annex III (worker monitoring/evaluation) and Art. 22 territory.",
      "mitigation": "Freeze the approved scope in the use-case register, require a new triage review before adding performance analytics, auto-ordering or worker-behaviour signals, and prohibit use of alert data in performance evaluation."
    }
  ],
  "dpia_likely": false,
  "sources": [
    "eu_ai_act.md",
    "gdpr.md",
    "owasp_llm_top10.md"
  ],
  "summary": "A read-only stock-monitoring agent that emails the purchasing team when stock falls below the reorder point is a narrow, procedural, preparatory task: no Annex III use case, no Article 5 practice, no Article 50 transparency trigger, so EU AI Act risk is minimal and most obligations are voluntary good practice. Human review is preserved because buyers decide whether to order, so Article 22 automated-decision concerns do not apply as designed. The real open items are (1) unresolved personal data in the warehouse feed — resolve before build, and a DPIA is not currently likely (no employee monitoring, no significant-effect profiling, no large-scale special-category data), and (2) security design: keep the agent read-only, least-privilege, schema-constrained and injection-tested, with delivery monitoring so silent failures do not cause stock-outs. This is a triage opinion, not a legal assessment; confirm the personal-data question and any later scope change with counsel or the DPO."
}
```

## Human sign-off
Decision: **defer**, final: **PENDING HUMAN DECISION** by human-reviewer. Non-interactive run: waiting for a human decision.

## Run facts
| agent | model | ms | tokens in/out | tools | attempts | warnings |
|---|---|---|---|---|---|---|
| gatekeeper | gpt-oss-safeguard-20b | 1765 | 449/76 | - | 1 | - |
| intake_analyst | Qwen3.8-Flash-Next-NVFP4 | 6449 | 1091/396 | - | 1 | - |
| value_reviewer | Qwen3.8-Flash-Next-NVFP4 | 12621 | 3277/697 | estimate_value | 1 | - |
| feasibility_reviewer | Qwen3.8-Flash-Next-NVFP4 | 10132 | 3265/513 | search_guidance, search_guidance | 1 | - |
| responsible_ai_reviewer | Qwen3.8-Flash-Next-NVFP4 | 19430 | 6189/1159 | search_guidance, search_guidance, search_guidance | 1 | - |
| triage_chair | Qwen3.8-27B | 15840 | 3079/349 | - | 1 | - |
