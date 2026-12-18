# Triage memo: Customer email reply assistant

Source: `data\proposals\01_customer_email_triage.md` | Path: **triaged** | Gate: allow (none)

## Brief
**Problem:** Customer service agents spend an average of 6 minutes per email answering about 3,000 customer emails per month regarding order status, returns, and product questions.
**AI role:** The AI reads incoming emails, retrieves order information from the order system via a read-only API, identifies the relevant return policy, and drafts a reply for the agent.
**Users:** Customer service agents
**Human oversight:** Customer service agents review, edit, and send every drafted reply; no emails are sent automatically.
**Personal data:** yes

**Open questions**
- How much time (in minutes) does the AI save per case compared to the current 6-minute average?
- What is the expected accuracy or acceptance rate of the AI-drafted replies?

## Board recommendation: REFINE AND RESUBMIT
The proposal is technically feasible and presents minimal regulatory risk, but the value case is currently unquantifiable because the core metric (minutes saved per case) is missing. The feasibility review confirms that an AI agent is appropriate for this task, but requires a pilot to measure actual savings and acceptance rates before full commitment. The responsible AI review identifies specific security and data protection risks (prompt injection, GDPR) that have clear mitigations, but these must be implemented. Because the business case cannot be verified without the missing data, the proposal must be refined to include pilot results and specific risk mitigations before proceeding.

**Conditions**
- Conduct a 2-4 week pilot on a sample of the 3,000 monthly emails to measure actual minutes saved per case and agent acceptance/edit rate.
- Assemble an evaluation set of past emails with approved replies to establish a quality threshold for draft accuracy.
- Confirm an approved read-only API connector with per-agent data-scoping permissions and adequate latency.
- Implement version control for return policy documents and ensure drafts include citations to the retrieved policy text.
- Establish GDPR compliance measures including a Data Processing Agreement (DPA) with the model vendor, data retention limits, and redaction of personal data where feasible.
- Implement prompt-injection hardening by treating inbound email content strictly as data, separate from system instructions, and constrain outputs to a defined schema.
- Name an accountable owner for post-launch monitoring of draft quality, error tracking, and model drift.

**Disagreements between reviewers**
- The value review states that annual value and payback cannot be computed due to missing data, while the feasibility review provides a plausible economic estimate (4-5 month payback) based on an assumed 3-minute saving, highlighting a gap between theoretical feasibility and verified value.
- The responsible AI review classifies the risk tier as 'minimal' under the EU AI Act, whereas the feasibility review emphasizes significant operational and security obstacles (prompt injection, unquantified benefit) that require substantial pre-build conditions, suggesting a difference in focus between regulatory compliance and operational readiness.

**Next steps**
- Proposer to supply the 'minutes_saved_per_case' figure and expected acceptance rate based on pilot data.
- Proposer to submit a detailed pilot plan including sample size, duration, and success criteria (kill criterion for break-even).
- Legal/Compliance team to review the proposed GDPR processor arrangements and customer-facing transparency wording.
- Engineering team to validate the read-only API integration and implement the required security controls (prompt injection defense, output sanitization).
- Resubmit the proposal with pilot results, quantified value metrics, and confirmed implementation of the listed conditions.

### Value review
```json
{
  "verdict": "insufficient_data",
  "annual_value_eur": null,
  "payback_months": null,
  "assumptions": [
    "minutes_saved_per_case is null in the brief and is the core value driver; per policy I did not guess it or model an illustrative scenario, so annual value and payback cannot be computed.",
    "hourly_cost_eur = 42.0 was taken from the brief (not the 50 EUR default).",
    "monthly_cases = 3000 was taken from the brief.",
    "implementation_cost_eur = 25000.0 and monthly_running_cost_eur = 400.0 were taken from the brief and are non-null.",
    "adoption_rate 0.7 (default) was used for the sanity check, but it does not affect the verdict since the savings figure is missing.",
    "The brief's '6 minutes' is the current total handling time per email, NOT the time saved; it cannot be used as minutes_saved_per_case."
  ],
  "summary": "The use case is well-specified on volume (3,000 emails/month), cost inputs (hourly cost 42 EUR, 25,000 EUR build, 400 EUR/month running), and oversight (agents review every draft), but it is missing the single figure that determines value: minutes_saved_per_case. The brief explicitly states the 6-minute figure is the current total handling time, not the AI's saving, and lists the actual per-case saving and the AI draft acceptance/accuracy rate as open questions. Because I cannot model value without a savings figure, I set verdict to insufficient_data and left annual_value_eur and payback_months null. A sanity check with a zero-savings placeholder confirms there is no computable value and payback is undefined (running costs alone would create a net negative). Figures the proposer must supply: (1) minutes_saved_per_case (the realistic reduction from the current 6-minute baseline, e.g. how many minutes the agent still spends reviewing/editing/sending a draft), and (2) the expected acceptance/accuracy rate of AI-drafted replies, which drives the effective adoption rate. Once those are provided, value can be computed against the 25,000 EUR build and 400 EUR/month running cost. Non-time benefits worth noting qualitatively (not quantified here): faster and more consistent replies, better adherence to return policy (risk/compliance reduction), reduced agent cognitive load, and improved customer experience from quicker responses. Note also that personal data is involved, so privacy/GDPR review is warranted regardless of the value outcome."
}
```

### Feasibility review
```json
{
  "verdict": "feasible_with_conditions",
  "agent_needed": "yes",
  "simpler_alternative": "",
  "main_obstacles": [
    "Benefit is unquantified: minutes_saved_per_case is null, so ROI at 3,000 cases/month against EUR 25,000 build and EUR 400/month run cost cannot be verified; an acceptance-rate/time-savings pilot is required before committing.",
    "No evaluation data described: no set of past emails with approved 'correct' replies, so draft quality and policy-citation accuracy cannot be tested pre-launch.",
    "Return policy retrieval must be versioned and authoritative; stale or mis-cited policy text in customer replies is the main quality risk.",
    "Integration dependency on the order system's read-only API: needs approved connector, per-agent data-scoping permissions, and latency adequate for agent workflow.",
    "Personal data (customer emails, order details) processed in the drafting pipeline: needs lawful basis/DPA with the model vendor, retention rules, and prompt-injection handling for untrusted inbound email content.",
    "Ownership and monitoring not named: no accountable owner for draft quality, error tracking, or drift once live."
  ],
  "sources": [
    "delivery_feasibility.md",
    "owasp_llm_top10.md",
    "nist_ai_rmf.md"
  ],
  "summary": "The design is well-scoped and matches the guidance: the task needs language understanding of unstructured emails plus judgement over policy text, so it is not a fixed-rule automation job, and an AI agent is the right tool. Feasibility is helped by read-only-only integration (no write access to a system of record) and by human review of every draft before sending, which satisfies least-privilege and human-approval expectations. Conditions before build: (1) run a 2-4 week pilot on a sample of the 3,000 monthly emails to measure actual minutes saved and agent acceptance/edit rate, since the brief's own open questions leave the benefit unquantified; (2) assemble an evaluation set of past emails with approved replies and a quality threshold; (3) confirm an approved read-only API with scoped permissions and low latency; (4) put policy documents under version control with citation in drafts; (5) cover personal-data processing (DPA, retention, EU AI Act Article 50 transparency where a customer could mistake a draft for a human reply) and prompt-injection hardening for inbound email; (6) name an owner for post-launch monitoring. At 3,000 cases/month, even a modest 3-minute saving at EUR 42/hour (~EUR 6,300/month) repays the EUR 25,000 build in about 4-5 months, so the economics are plausible but must be measured rather than assumed."
}
```

### Responsible Ai review
```json
{
  "risk_tier": "minimal",
  "regulatory_flags": [
    "EU AI Act: minimal-risk productivity/drafting tool with human review; no Annex III area and no Article 5 practice",
    "EU AI Act Article 50 transparency: consider informing customers that a draft-assisted reply process is used, if agents' emails could mislead",
    "GDPR: customer emails and order data are personal data; processing needs a lawful basis (contract/legitimate interests) and a purpose assessment if used for model tuning",
    "GDPR Article 25: minimise/redact personal data sent to the model; set retention limits for prompts, drafts and logs",
    "GDPR: no DPIA trigger identified (no employee monitoring, no significant-effect profiling, no large-scale special-category processing), but inbound emails may contain special-category content that should be filtered"
  ],
  "risks": [
    {
      "risk": "Indirect prompt injection: malicious instructions embedded in inbound customer emails (or in retrieved policy/order text) could steer the model to disclose another customer's data, promise refunds outside policy, or abuse the order-system API.",
      "mitigation": "Treat email and retrieved content strictly as data, separated from system instructions; keep the order API read-only with least privilege and per-case scoping (only the requesting customer's order); constrain outputs to a schema; run adversarial injection tests before and after deployment; agents review every reply before sending."
    },
    {
      "risk": "Improper output handling: drafted text inserted into the email client or internal tools without sanitisation could carry broken HTML, scripts or links (LLM05), and system-prompt content (e.g. internal policy or credentials) could leak to customers (LLM07).",
      "mitigation": "Validate/encode drafts for the email target (plain-text or sanitised HTML), strip injected markup; never place credentials or access rules in prompts, enforce them in code; log drafts for audit."
    },
    {
      "risk": "Hallucinated or incorrect policy/order statements (wrong return window, wrong order status) sent to customers, creating contractual, consumer-law and complaint exposure.",
      "mitigation": "Ground replies in retrieved policy/order snippets with citations shown to the agent; block sending when retrieval confidence is low; track edit/acceptance rates and error sampling; keep the agent as mandatory approver (already planned) and give them time and authority to overrule."
    },
    {
      "risk": "GDPR exposure: customer emails may contain special-category data (e.g. health reasons for a return) or third-party data; sending prompts to an external model provider is a new processing purpose needing assessment and an appropriate processor agreement.",
      "mitigation": "Redact/pseudonymise personal data before it reaches the model where feasible; choose an EU/adequate provider with a DPA and no training on inputs; set retention limits for prompts, drafts and logs; update the privacy notice and record processing purposes."
    },
    {
      "risk": "Feasibility/value uncertainty: time saved per case is unknown, so the business case (EUR 25,000 build + EUR 400/month vs 3,000 emails at EUR 42/h) cannot be verified; a low acceptance rate could make the tool net-negative.",
      "mitigation": "Pilot on a sample of emails, measure minutes saved, edit distance and acceptance rate before full rollout; define a kill criterion if savings fall below break-even."
    }
  ],
  "dpia_likely": false,
  "sources": [
    "eu_ai_act.md",
    "owasp_llm_top10.md",
    "gdpr.md",
    "delivery_feasibility.md"
  ],
  "summary": "Draft-only email assistant with mandatory human review sits outside Annex III and Article 5, so under the EU AI Act it is minimal risk (with optional Article 50 transparency courtesy to customers). Main concerns are security and data protection rather than AI-Act tier: indirect prompt injection via inbound emails, unsafe output handling, hallucinated policy statements, and GDPR handling of customer (possibly special-category) content in prompts. Mitigations: least-privilege read-only API scoped per customer, data-as-content separation and schema-constrained outputs, adversarial testing, redaction plus a processor DPA and retention limits, and a measured pilot to confirm the unquantified time savings. This is a triage opinion, not a legal assessment; confirm the GDPR processor arrangements and any customer-facing transparency wording with a lawyer."
}
```

## Human sign-off
Decision: **defer**, final: **PENDING HUMAN DECISION** by human-reviewer. Non-interactive run: waiting for a human decision.

## Run facts
| agent | model | ms | tokens in/out | tools | attempts | warnings |
|---|---|---|---|---|---|---|
| gatekeeper | gpt-oss-safeguard-20b | 3708 | 530/190 | - | 1 | - |
| intake_analyst | Qwen3.8-Flash-Next-NVFP4 | 6549 | 1180/367 | - | 1 | - |
| value_reviewer | Qwen3.8-Flash-Next-NVFP4 | 16567 | 3363/943 | estimate_value | 1 | - |
| feasibility_reviewer | Qwen3.8-Flash-Next-NVFP4 | 14538 | 5545/771 | search_guidance, search_guidance, search_guidance | 1 | - |
| responsible_ai_reviewer | Qwen3.8-Flash-Next-NVFP4 | 20781 | 5986/1162 | search_guidance, search_guidance, search_guidance | 1 | - |
| triage_chair | Qwen3.8-27B | 11807 | 3163/608 | - | 1 | - |
