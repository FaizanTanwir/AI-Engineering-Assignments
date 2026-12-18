# Triage memo: Customer email reply assistant

Source: `data/proposals\01_customer_email_triage.md` | Path: **triaged** | Gate: allow (none)

## Brief
**Problem:** Customer service agents spend approximately 6 minutes per email answering about 3,000 customer emails per month regarding order status, returns, and product questions.
**AI role:** The AI reads incoming emails, retrieves order information from a read-only API and relevant return policies, and drafts a reply for the agent.
**Users:** Customer service agents
**Human oversight:** Customer service agents review, edit, and send every reply; no emails are sent automatically.
**Personal data:** yes

**Open questions**
- How many minutes per case would the AI save compared to the current 6-minute average?
- What is the accuracy rate of the AI's order retrieval and policy matching?
- Are there specific email types (e.g., complex complaints) that the AI should not handle?

## Board recommendation: REFINE AND RESUBMIT
The proposal is technically feasible and presents a real operational problem, but the value case is currently unquantified because the critical metric 'minutes_saved_per_case' is missing. The feasibility review confirms that an AI agent is needed (no simpler alternative exists), but conditions the build on a pilot to verify ROI. The responsible AI review identifies no prohibited practices, classifying the risk as minimal, but highlights significant security and quality risks (prompt injection, hallucination, rubber-stamping) that require specific mitigations. Because the business case relies on an unverified assumption about time savings, the board cannot recommend proceeding with the full 25,000 EUR build until a pilot validates the efficiency gains and accuracy.

**Conditions**
- Conduct a shadow-mode pilot on a subset of emails to measure actual minutes saved per case and draft acceptance rates.
- Define a kill criterion: if the pilot shows savings below 2-3 minutes per email or accuracy below a defined threshold, do not proceed with the full build.
- Implement explicit routing rules to exclude complex complaints, ambiguous emails, and vulnerable customer cases from AI drafting.
- Ensure all AI-generated replies are grounded in retrieved records with visible citations and block sending when retrieval confidence is low.
- Establish a data-processing agreement (DPA) with the model provider and ensure EU/EEA-hosted inference or appropriate transfer safeguards.
- Implement adversarial testing for prompt injection and output-side filters to prevent cross-customer data leakage.
- Assign a named owner for post-launch monitoring, error triage, and policy updates.

**Disagreements between reviewers**
- The value review states 'insufficient_data' and refuses to model value, while the feasibility review suggests that if savings are below 2-3 minutes, a simpler template/macro might be sufficient, implying a potential alternative path that the value review did not consider.
- The responsible AI review classifies the risk as 'minimal' under the EU AI Act, while the feasibility review highlights 'hallucination risk' and 'ROI unproven' as major obstacles, suggesting a higher operational risk profile than the regulatory tier implies.

**Next steps**
- Proposer to supply expected minutes saved per email (net of review time) and expected adoption rate.
- Proposer to define the scope of email types to be excluded from AI drafting (e.g., complex complaints).
- Delivery team to build an evaluation dataset of real emails with known-good replies for accuracy testing.
- Legal to confirm EU AI Act Article 50 disclosure requirements and GDPR lawful basis for processing customer emails.
- Pilot to be executed to validate the business case before committing the 25,000 EUR implementation cost.

### Value review
```json
{
  "verdict": "insufficient_data",
  "annual_value_eur": null,
  "payback_months": null,
  "assumptions": [
    "minutes_saved_per_case is null in the brief; per review rules no illustrative value was assumed, so no value model was run and estimate_value was not called.",
    "The brief's 6 minutes per email is explicitly the current total handling time, not the time saved, so it cannot be used as minutes_saved_per_case.",
    "hourly_cost_eur of 42.0 was provided in the brief and would be used once the time saving is known.",
    "adoption_rate would default to 0.7 unless the proposer justifies a different share of emails where agents actually use the draft.",
    "implementation_cost_eur 25,000 and monthly_running_cost_eur 400 were provided in the brief and would be included in payback."
  ],
  "summary": "The problem is real and well sized: 3,000 emails per month at 42 EUR/hour means roughly 300 agent-hours (about 12,600 EUR/month of labour) currently spent on order-status, returns and product questions, so even a modest per-email saving would be material. However, the proposer has not supplied the one figure the model needs: minutes_saved_per_case. The brief states the 6 minutes is total handling time and that the reduction from AI drafting is unspecified, so I have not modelled any illustrative scenario and report no annual value or payback. The proposer must supply: (1) expected minutes saved per email after AI drafting plus agent review/editing (net of the review step, which the human-oversight design makes non-zero), (2) the expected adoption rate, i.e. the share of emails where agents actually use the draft rather than writing from scratch, and (3) which email types are out of scope (complex complaints), since these reduce the effective case volume. Directional, non-quantified benefits worth noting without figures: faster first-response time for customers, more consistent and policy-accurate wording, lower risk of quoting wrong order data or an incorrect return policy because the AI retrieves from the read-only order API and policy documents, and reduced agent cognitive load on repetitive queries. Risks to weigh: personal data is processed, so the draft-and-review flow needs a lawful basis and retention controls; and if accuracy of order retrieval or policy matching is low, editing time may erode the saving. Once minutes_saved_per_case and adoption are given, this can be re-scored quickly; at 42 EUR/hour and 3,000 cases/month, a saving of only a few minutes per email would likely repay the 25,000 EUR build plus 400 EUR/month within a year."
}
```

### Feasibility review
```json
{
  "verdict": "feasible_with_conditions",
  "agent_needed": "yes",
  "simpler_alternative": "",
  "main_obstacles": [
    "No evaluation dataset: there is no test set of real emails with expected correct replies, so accuracy of order retrieval and policy matching cannot be measured before or after launch.",
    "ROI is unproven: minutes saved per case is null; the 6-minute figure is total handling time, not savings, so the business case (25,000 EUR build + 400 EUR/month) rests on an unverified assumption.",
    "Integration effort: requires a working, approved connector to the order system API and a maintained, retrievable index of return policy documents; policy versioning and staleness must be owned by someone.",
    "Handling of edge cases: complex complaints, ambiguous or multi-order emails, and emails referencing data not in the order system need explicit routing rules to exclude them from AI drafting.",
    "Hallucination risk on order facts (dates, refund eligibility) requires grounding with citations to retrieved records plus agent review, otherwise wrong information reaches customers.",
    "Personal data in emails (names, order details) requires a data-processing agreement, retention limits and access controls for the email and order feeds.",
    "No owner named for post-launch monitoring, error triage and prompt/policy updates."
  ],
  "sources": [
    "delivery_feasibility.md",
    "owasp_llm_top10.md",
    "eu_ai_act.md"
  ],
  "summary": "The task genuinely needs language understanding over unstructured emails plus judgement about which policy applies, so a language model is the right tool rather than a fixed rule; the design is appropriately low-autonomy (read-only order API, drafts only, human sends every reply), which keeps it a minimal-risk internal productivity tool. Feasibility is conditional on three things: building an evaluation set of real emails with known-good replies and an accuracy threshold before rollout, confirming the read-only order API and a maintained policy corpus are actually available through approved interfaces, and measuring real minutes saved in a pilot before committing the full 25,000 EUR. Scope should exclude complex complaints and ambiguous emails via explicit routing rules, and replies must be grounded with citations to the retrieved order record and policy clause. An owner for monitoring and policy updates must be assigned. If the pilot shows savings below roughly 2-3 minutes per email, the business case weakens and a simpler template/macro plus order-status lookup widget may be sufficient."
}
```

### Responsible Ai review
```json
{
  "risk_tier": "minimal",
  "regulatory_flags": [
    "EU AI Act: appears to be a minimal-risk internal productivity tool that drafts content for a human to review (eu_ai_act.md, 'Risk-based structure'); no Annex III area and no Article 5 practice identified in the brief",
    "EU AI Act Article 50: if the drafted reply could be perceived as a human-authored interaction, customers may need to be informed they are interacting with, or receiving AI-generated, content; confirm with legal",
    "EU AI Act: not employment/worker management, credit, education or biometric/emotion recognition as described; do not add sentiment/emotion scoring of agents (would risk Article 5(1)(f) workplace emotion recognition) or of customers (Annex III point 1 plus Article 50 transparency)",
    "GDPR Articles 6/9: customer emails and order data are personal data; sending them to a model is a new processing purpose needing its own lawful-basis and purpose-assessment; watch for special-category data incidentally disclosed in inbound emails",
    "GDPR Articles 28/44: the model/hosting provider is a processor requiring a DPA; non-EU/EEA inference requires an adequacy decision or other safeguard - prefer EU-hosted deployment",
    "DPIA: not likely on these facts (no systematic employee monitoring, no significant-effect profiling, no large-scale special-category processing), but confirm if emails routinely contain special-category content",
    "Lawyer must confirm the final tier, Article 50 disclosure wording and the transfer/DPA position before build"
  ],
  "risks": [
    {
      "risk": "Indirect prompt injection: inbound customer emails are attacker-controlled text read by the model, so hidden instructions could override the system prompt and steer the assistant (e.g. disclose another customer's order data, alter refund wording, or issue instructions to the agent).",
      "mitigation": "Treat email and retrieved content strictly as data, clearly separated from instructions; constrain model output to a reply schema; keep the order API read-only and least-privilege with per-ticket scoping to the single requesting customer; add output-side filters for cross-customer data; run adversarial injection tests before go-live and keep human approval of every sent reply."
    },
    {
      "risk": "Sensitive information disclosure / broken access control: order details or personal data of the wrong customer could be placed in context and leaked in a reply, or one agent could see data they are not entitled to.",
      "mitigation": "Retrieve only the fields needed for the specific order (data minimisation), enforce customer-to-ticket authorisation checks in code outside the model, redact identifiers before sending to the model where feasible, and filter drafts for unauthorised personal data before the agent sees them."
    },
    {
      "risk": "Hallucinated or wrong policy/order statements (e.g. invented return window, wrong delivery date) sent to customers, creating contractual, consumer-law and complaint exposure.",
      "mitigation": "Ground every factual claim in retrieved records with visible citations in the draft; block sending when retrieval confidence is low; route complex complaints, refunds above a threshold, vulnerable customers and legal-threat emails to a no-AI queue; track accuracy on sampled drafts and log draft-versus-sent diffs."
    },
    {
      "risk": "Oversight becoming a rubber stamp: at ~3,000 emails/month and time pressure, agents may approve drafts without reading them, hollowing out the human control the design relies on.",
      "mitigation": "Measure review quality rather than only speed (sampled error audits, edit-distance metrics, seeded known-bad drafts); design the UI to show the source of each claim; set a minimum review-time/alerting signal; give agents explicit authority and time to discard drafts, and do not tie performance targets purely to handling time."
    },
    {
      "risk": "Vendor and transfer exposure: customer emails and order data leaving to a model provider without a processor contract or transfer safeguard.",
      "mitigation": "Sign an Article 28 DPA, choose EU/EEA-hosted inference or document an adequacy/SCC safeguard, prohibit training on customer content by contract, set short retention and deletion terms, and log processing activity."
    },
    {
      "risk": "Improper output handling: draft text rendered into the ticketing/CRM or email client could carry HTML, scripts or control tokens that execute or corrupt downstream systems.",
      "mitigation": "Validate drafts against a schema and HTML-escape/plain-text-encode for the target client; strip links and formatting by default; never pass model output directly into code, SQL or shell commands in the ticketing integration."
    },
    {
      "risk": "System prompt leakage: injected emails may elicit internal policy text, escalation rules or credentials embedded in prompts.",
      "mitigation": "Keep secrets and access rules in code rather than prompts, treat policy text as non-confidential if it can be echoed, and add leakage-detection tests to the adversarial test suite."
    },
    {
      "risk": "Scope creep: adding 'customer frustration' or 'agent tone' scoring later would move this into emotion-recognition territory (prohibited for workers; high-risk plus transparency for customers).",
      "mitigation": "Record an explicit prohibited-use clause in the system's intended-purpose documentation and require a fresh triage/legal review before any sentiment, emotion or performance-evaluation feature is added."
    },
    {
      "risk": "Feasibility case rests on an unmeasured time saving: the 6 minutes is total current handling time, so the stated benefit is unverified against the 25,000 EUR build plus 400 EUR/month cost.",
      "mitigation": "Run a shadow-mode pilot on a subset of email types to measure actual minutes saved and draft acceptance/edit rates, and define a kill criterion if accuracy or savings fall below threshold before full rollout."
    }
  ],
  "dpia_likely": false,
  "sources": [
    "eu_ai_act.md",
    "gdpr.md",
    "owasp_llm_top10.md",
    "delivery_feasibility.md"
  ],
  "summary": "Triage opinion, not a legal assessment. As described, this is a draft-for-human-review productivity assistant: no Article 5 practice and no Annex III area, so EU AI Act risk tier is minimal, with an Article 50 transparency question about whether customers must be told replies are AI-drafted. GDPR duties still apply: lawful-basis/purpose assessment for using emails and order data in a model, an Article 28 DPA with the provider, and an EU/EEA transfer safeguard (prefer EU hosting). The main real risks are security and quality, not tier: indirect prompt injection from inbound emails, cross-customer data leakage, hallucinated policy or order claims, and rubber-stamp oversight at 3,000 emails/month - mitigate with data/instruction separation, least-privilege read-only per-ticket retrieval, schema-constrained and encoded output, grounded citations with low-confidence blocking, a no-AI queue for complex or vulnerable-customer cases, adversarial testing, and audit of actual review quality. Keep emotion/sentiment scoring of agents or customers out of scope, since that would trigger the workplace prohibition or Annex III high-risk duties. DPIA not likely on these facts, but confirm whether inbound emails routinely contain special-category data. A lawyer should confirm the tier, customer-facing disclosure and the vendor/transfer position before build; the business case also needs a shadow-mode pilot because the time saving is currently unmeasured."
}
```

## Human sign-off
Decision: **defer**, final: **PENDING HUMAN DECISION** by human-reviewer. Non-interactive run: waiting for a human decision.

## Run facts
| agent | model | ms | tokens in/out | tools | attempts | warnings |
|---|---|---|---|---|---|---|
| gatekeeper | gpt-oss-safeguard-20b | 3234 | 530/190 | - | 1 | - |
| intake_analyst | Qwen3.8-Flash-Next-NVFP4 | 6114 | 1180/374 | - | 1 | - |
| value_reviewer | Qwen3.8-Flash-Next-NVFP4 | 11945 | 3063/647 | - | 2 | attempt 1: invalid JSON (ValueError) |
| feasibility_reviewer | Qwen3.8-Flash-Next-NVFP4 | 13143 | 5587/688 | search_guidance, search_guidance, search_guidance | 1 | - |
| responsible_ai_reviewer | Qwen3.8-Flash-Next-NVFP4 | 28946 | 6505/1817 | search_guidance, search_guidance, search_guidance, search_guidance | 1 | - |
| triage_chair | Qwen3.8-27B | 11474 | 3789/611 | - | 1 | - |
