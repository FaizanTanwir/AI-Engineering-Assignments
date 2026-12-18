# Triage memo: Customer email reply assistant

Source: `data\proposals\01_customer_email_triage.md` | Path: **triaged** | Gate: allow (none)

## Brief
**Problem:** Customer service agents spend approximately 6 minutes per email answering about 3,000 customer emails per month regarding order status, returns, and product questions.
**AI role:** The AI reads incoming emails, retrieves order information from a read-only API and relevant return policies, and drafts a reply for the agent.
**Users:** Customer service agents
**Human oversight:** Customer service agents review, edit, and send every drafted reply; no emails are sent automatically.
**Personal data:** yes

**Open questions**
- What is the estimated time saved per case by using the AI draft?
- What is the accuracy rate of the AI's retrieval of order details and policies?
- How will the AI handle complex or ambiguous customer queries?
- What is the expected timeline for implementation and training?

## Board recommendation: REFINE AND RESUBMIT
The proposal is feasible and has moderate value, but it cannot proceed because critical facts are missing. Specifically, the 'minutes saved per case' is null, making the ROI and payback period speculative (the value review relies on an illustrative 50% reduction assumption). Additionally, the feasibility review highlights the absence of an evaluation dataset and accuracy thresholds, which are prerequisites for a safe build. While the responsible AI review identifies the risk as 'minimal' and provides mitigations, the lack of quantified time savings and technical validation data means the business case is unproven and the delivery path lacks the necessary quality gates.

**Conditions**
- Provide a measured or well-substantiated estimate for 'minutes saved per case' to validate the ROI model.
- Define an evaluation set of realistic emails with expected replies and establish a minimum accuracy threshold for the AI drafts.
- Confirm the order system API provides sufficient data coverage for the target query types and that the return policy documents are structured for reliable retrieval.
- Define an explicit escalation or fallback path for complex or ambiguous customer queries to prevent agent slowdown.
- Assign a named owner for the policy corpus, system integration, and post-launch error monitoring.
- Implement and document GDPR compliance measures, including a Data Processing Agreement (DPA) with the model vendor, EU/EEA hosting, and data minimization/redaction protocols for personal and special-category data.
- Implement safeguards against prompt injection, such as treating email content strictly as data and constraining tool use to least-privilege read-only access.
- Include a customer-facing disclosure mechanism to comply with EU AI Act Article 50 transparency requirements.

**Disagreements between reviewers**
- The value review rates the case as 'moderate' based on an assumed 50% time reduction, while the feasibility review notes that without the actual time-saved figure, the business case is 'unproven'.
- The responsible AI review classifies the risk tier as 'minimal', whereas the feasibility review lists 'personal data flows through the model' and 'no evaluation data' as main obstacles, implying a higher operational risk profile until mitigations are verified.

**Next steps**
- Conduct a pilot to measure actual per-email handling time with and without AI drafts to determine the true 'minutes saved per case'.
- Develop a test set of 50-100 representative customer emails with ground-truth replies to establish baseline accuracy metrics.
- Engage legal counsel to confirm the EU AI Act Article 50 classification and GDPR lawful bases for processing customer data.
- Finalize the technical architecture, including the read-only API integration and policy retrieval mechanism, and assign project ownership.
- Resubmit the proposal with the measured time savings, evaluation results, and confirmed technical/legal compliance.

### Value review
```json
{
  "verdict": "moderate",
  "annual_value_eur": 52920.0,
  "payback_months": 6.8,
  "assumptions": [
    "minutes_saved_per_case is null in the brief; I modeled 3 minutes saved of the ~6 minutes currently spent per email (a 50% reduction) as an illustrative scenario, not a brief-provided figure. Confirm the real figure before committing budget.",
    "hourly_cost_eur 42.0 taken from the brief (loaded cost of customer service agents).",
    "monthly_cases 3000 taken from the brief.",
    "adoption_rate 0.7 used (default): every reply is human-reviewed and sent, so some drafts will be discarded or rewritten for complex/ambiguous queries.",
    "implementation_cost_eur 30,000 assumed for a moderate build (email integration, read-only order API, policy retrieval, agent review UI); no build cost was given in the brief, so payback is scenario-based. At 60,000 the payback stretches to ~13.6 months and the verdict would fall to weak/moderate.",
    "monthly_running_cost_eur assumed 0 (not stated); model tokens, hosting and support will reduce net value."
  ],
  "summary": "High-volume, repetitive workload: 3,000 emails/month at ~6 minutes each is roughly 300 agent-hours a month, so even a partial reduction is material. On the modeled scenario (3 minutes saved per email, 70% adoption, 42 EUR/hour) the assistant saves ~105 hours/month and ~52,900 EUR/year of agent time; against an assumed 30,000 EUR build that pays back in ~6.8 months, which supports a moderate-to-strong case. The verdict is capped at moderate because the single most important input, minutes saved per case, is unknown and explicitly an open question, and no implementation or running cost is provided; the case only pays back within a year if the build stays near or below ~44,000 EUR. Non-time benefits worth noting (not monetized here): faster and more consistent replies on order status and returns, lower risk of policy misstatements because answers are grounded in retrieved return-policy text, reduced agent effort and churn on repetitive tickets, and better handling of peak volumes. Human-in-the-loop review of every draft is a good control for the personal-data exposure, but it also caps the achievable time saving and must be reflected in the final minutes-saved estimate. Next step: measure real per-email handling time with and without drafts on a pilot before funding full build."
}
```

### Feasibility review
```json
{
  "verdict": "feasible_with_conditions",
  "agent_needed": "yes",
  "simpler_alternative": "",
  "main_obstacles": [
    "No evaluation data yet: a test set of realistic emails with expected replies and an accuracy threshold is needed before build (evaluation readiness).",
    "Time saved per case is unspecified, so ROI at 3,000 emails/month and EUR 42/hour cannot be confirmed; hidden model-call costs at this volume must be estimated.",
    "Order system API must be confirmed as an approved, permission-aware interface with sufficient coverage of order-status queries; policy documents must be structured enough for reliable retrieval.",
    "Handling of complex/ambiguous queries is undefined — needs an explicit escalation/fallback path so agents are not slowed by bad drafts.",
    "Personal data flows through the model: context minimisation, redaction and output filtering are required; retrieval must respect permissions.",
    "No named owner for the policy corpus, the integration, or post-launch error monitoring."
  ],
  "sources": [
    "delivery_feasibility.md",
    "owasp_llm_top10.md"
  ],
  "summary": "The task genuinely needs language understanding over unstructured emails plus retrieval of order data and policies, so an AI drafting assistant is the right tool rather than fixed rules — and the design is well-scoped: read-only order API, no write access to any system of record, and every reply reviewed and sent by a human agent, which matches least-privilege and human-approval guidance. Feasibility is conditional on: (1) building an evaluation set of real emails with expected replies and a quality threshold, (2) confirming API coverage and policy structure, (3) quantifying minutes saved per case to validate ROI and model-call costs at 3,000/month, (4) defining an escalation path for ambiguous queries, and (5) assigning ownership and privacy controls for personal data. Without the time-saved estimate and evaluation data, the business case is unproven but the build path is clear."
}
```

### Responsible Ai review
```json
{
  "risk_tier": "minimal",
  "regulatory_flags": [
    "EU AI Act: likely minimal-risk productivity/drafting tool with human review; not an Annex III high-risk use case",
    "EU AI Act Article 50: customers may need to be informed when a reply is AI-drafted unless obvious",
    "GDPR Art. 5/6: personal data in emails and order records requires lawful basis, purpose limitation and data minimisation",
    "GDPR Art. 9: customer emails may contain special-category data (e.g. health-related product issues) needing an Article 9 condition",
    "GDPR Art. 28/44: model vendor is a processor (DPA required); EU/EEA hosting or transfer safeguard needed",
    "Not a DPIA trigger on current facts (no employee monitoring, no significant-effect profiling, no known large-scale special-category processing)"
  ],
  "risks": [
    {
      "risk": "Indirect prompt injection: malicious instructions embedded in incoming customer emails could steer the assistant (e.g. to leak other customers' order data or issue false return promises), since the model reads untrusted external content.",
      "mitigation": "Treat email bodies and retrieved documents strictly as data, separate from system instructions; constrain tool use to a least-privilege read-only order API; constrain outputs to a schema; block consequential actions (refunds, address changes) to agent-only; run adversarial injection tests before and after deployment."
    },
    {
      "risk": "Sensitive information disclosure (OWASP LLM02): drafts could leak another customer's personal data, internal notes or order details into a reply, or expose personal data to the model provider.",
      "mitigation": "Scope API retrieval to the single customer tied to the email thread; redact/filter before sending; use an EU-hosted model deployment with a GDPR Art. 28 DPA, no training on customer data, and short retention; log and spot-audit outgoing drafts."
    },
    {
      "risk": "Inaccurate or hallucinated order status / return-policy statements sent to customers, creating contractual and consumer-law exposure; retrieval accuracy is an open question.",
      "mitigation": "Ground every factual claim in retrieved fields with citations to the order record or policy section; measure retrieval/answer accuracy in a pilot with acceptance thresholds; flag low-confidence or ambiguous queries for full manual handling; monitor error rates continuously."
    },
    {
      "risk": "Over-reliance on drafts ('automation bias') where agents rubber-stamp replies, weakening the human oversight the design relies on.",
      "mitigation": "Keep send authority with the agent; require explicit edits/confirmations rather than one-click send; sample QA review of sent drafts with feedback loops; track edit-distance metrics as an oversight-quality indicator."
    },
    {
      "risk": "Transparency gap: customers are not told a reply was AI-drafted, which may breach Article 50 transparency expectations and erode trust.",
      "mitigation": "Add a standard disclosure line or template marker indicating agent-assisted drafting, and document the Article 50 assessment for this channel."
    },
    {
      "risk": "Special-category data (e.g. health details in complaint emails) flowing into model prompts without an Article 9 condition, and unbounded email lengths driving cost/DoS (OWASP LLM10).",
      "mitigation": "Detect and redact or strip special-category content before prompting; set input-size limits, rate limits and per-run budgets; define retention and deletion schedules for email inputs and drafts."
    }
  ],
  "dpia_likely": false,
  "sources": [
    "eu_ai_act.md",
    "owasp_llm_top10.md",
    "gdpr.md"
  ],
  "summary": "This is an agent-assisted drafting tool with human review of every reply: under the EU AI Act it most likely sits in the minimal-risk category (internal productivity drafting), with a possible Article 50 transparency duty toward customers. It is not Annex III high-risk on these facts. Main concerns are GDPR handling of customer personal data (lawful basis, minimisation, Art. 28 DPA, EU hosting, possible special-category content), indirect prompt injection via inbound emails, sensitive-data leakage, and draft accuracy/automation bias. Concrete mitigations: least-privilege read-only tools, injection testing, output filtering and per-customer data scoping, EU-hosted model with DPA, accuracy thresholds and QA sampling, and customer-facing disclosure. DPIA is not clearly triggered on current facts, but should be revisited if special-category data appears at scale or the design changes (e.g. auto-sending). This is a triage opinion, not a legal assessment; a lawyer should confirm the Article 50 classification, lawful bases and vendor transfer safeguards."
}
```

## Human sign-off
Decision: **accept**, final: **REFINE AND RESUBMIT** by Faizan. 

## Run facts
| agent | model | ms | tokens in/out | tools | attempts | warnings |
|---|---|---|---|---|---|---|
| gatekeeper | gpt-oss-safeguard-20b | 3804 | 530/208 | - | 1 | - |
| intake_analyst | Qwen3.8-Flash-Next-NVFP4 | 5842 | 1021/361 | - | 1 | - |
| value_reviewer | Qwen3.8-Flash-Next-NVFP4 | 16402 | 6913/880 | estimate_value, estimate_value, estimate_value | 1 | - |
| feasibility_reviewer | Qwen3.8-Flash-Next-NVFP4 | 11868 | 3570/532 | search_guidance, search_guidance | 1 | - |
| responsible_ai_reviewer | Qwen3.8-Flash-Next-NVFP4 | 21035 | 6007/1222 | search_guidance, search_guidance, search_guidance | 1 | - |
| triage_chair | Qwen3.8-27B | 12159 | 3060/631 | - | 1 | - |
