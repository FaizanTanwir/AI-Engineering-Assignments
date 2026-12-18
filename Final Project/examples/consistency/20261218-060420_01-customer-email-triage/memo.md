# Triage memo: Customer email reply assistant

Source: `data\proposals\01_customer_email_triage.md` | Path: **triaged** | Gate: allow (none)

## Brief
**Problem:** Customer service agents spend an average of 6 minutes per email answering approximately 3,000 customer emails per month regarding order status, returns, and product questions.
**AI role:** The AI reads incoming emails, retrieves order information from the order system via a read-only API, identifies relevant return policies, and drafts a reply for the agent.
**Users:** Customer service agents
**Human oversight:** Customer service agents review, edit, and send every reply; no emails are sent automatically.
**Personal data:** yes

**Open questions**
- How much time (in minutes) does the AI assistant save per case compared to the current 6-minute average?
- What is the accuracy rate of the AI's order retrieval and policy identification?
- Are there specific types of emails (e.g., complex complaints) that are excluded from this workflow?

## Board recommendation: REFINE AND RESUBMIT
The proposal is technically feasible and presents minimal regulatory risk, but the value case is currently unproven because the core benefit metric (minutes saved per case) is missing. The value review explicitly states that no positive value can be derived without this figure, and the responsible AI review flags the unproven business case as a risk. Therefore, the project must be refined to include a pilot that measures actual time savings and accuracy before full rollout.

**Conditions**
- Conduct a limited pilot on high-volume, low-complexity intents (order status, standard returns) to measure actual minutes saved per case, draft acceptance/edit rates, and error rates.
- Define a kill criterion for the pilot based on minimum acceptable time savings and accuracy thresholds.
- Establish a labelled test set of realistic emails with expected replies and a quality threshold to be used before full launch.
- Confirm order system API access, data coverage, quality, and latency.
- Define scope exclusions (e.g., complex complaints, multilingual emails) and assign a named owner for the assistant's quality and running costs.
- Implement mitigations for prompt injection, including treating email content as data, least-privilege API access, and adversarial testing.
- Ensure GDPR compliance, including a processor DPA, data minimisation, and confirmation of the lawful basis for processing customer data.
- Implement transparency measures to inform customers that replies are AI-assisted, in line with EU AI Act Article 50.

**Disagreements between reviewers**
- The value review states that no positive value can be derived without the minutes_saved_per_case figure, while the feasibility review suggests that even saving 2-3 minutes per email would yield a positive ROI, implying a potential value that the value review cannot confirm due to missing data.

**Next steps**
- Proposer to supply the minutes_saved_per_case figure based on pilot results.
- Proposer to provide the AI's order-retrieval and policy identification accuracy rate from the pilot.
- Proposer to define specific types of emails excluded from the workflow.
- Delivery team to build the labelled test set and confirm order-API access.
- Legal/DPO to review and sign off on the vendor contract, transfer basis, and transparency wording.

### Value review
```json
{
  "verdict": "insufficient_data",
  "annual_value_eur": null,
  "payback_months": null,
  "assumptions": [
    "adoption_rate 0.7 used (default; brief does not justify a different value)",
    "hourly_cost_eur 42.0 taken from the brief (not the 50 EUR fallback)",
    "implementation_cost_eur 25000.0 and monthly_running_cost_eur 400.0 taken from the brief",
    "monthly_cases 3000 taken from the brief",
    "minutes_saved_per_case is null and explicitly unresolved in the brief, so no value could be modeled"
  ],
  "summary": "The use case is well-framed and the cost side is fully specified (25,000 EUR build, 400 EUR/month running, 42 EUR/hour loaded cost, 3,000 emails/month), but the single most important benefit input — minutes saved per email — is null. The brief's own assumptions and open questions confirm the time reduction is 'not specified', so I did not model an illustrative scenario. A zero-input run of the value model confirms no positive value can be derived: with no time savings the net annual value is -4,800 EUR (running costs only) and payback is undefined. The proposer must supply: (1) minutes_saved_per_case (the core figure — e.g. how much of the current 6-minute drafting time the AI draft removes), and ideally (2) the AI's order-retrieval/policy accuracy rate, and (3) any excluded email types, since these affect the effective savings and adoption. Once minutes_saved_per_case is provided, value and payback can be computed immediately. Non-time benefits worth noting qualitatively (not quantified here): faster and more consistent replies, reduced risk of quoting wrong order status or return policy, lower agent cognitive load, and improved scalability of the support function. Given the modest build cost and high case volume, this could plausibly pay back quickly if the per-case saving is meaningful, but that cannot be confirmed without the missing figure."
}
```

### Feasibility review
```json
{
  "verdict": "feasible_with_conditions",
  "agent_needed": "yes",
  "simpler_alternative": "",
  "main_obstacles": [
    "Time saved per case is unknown (minutes_saved_per_case is null), so ROI cannot be computed; the business case rests on an unverified assumption that drafting time drops meaningfully from 6 minutes.",
    "No evaluation set exists: there are no labelled email/draft pairs with expected replies, no accuracy threshold, and no post-launch error-monitoring plan, so success cannot be measured at build time.",
    "Order system integration: the read-only API must be provisioned, its coverage and data quality verified (order status completeness, latency), and permissions confirmed for this use.",
    "Return policy documents must be versioned and retrievable; policy identification accuracy is an open question and wrong-policy drafts would reach customers.",
    "Prompt injection risk: incoming customer emails are untrusted content the model reads, so retrieved email/order content must be treated as data, tools kept least-privilege (read-only), and human approval before sending retained.",
    "No named owner for the assistant, its quality, and its running costs; scope exclusions (e.g. complex complaints, multilingual emails) are undefined.",
    "Personal data is processed in emails and order records, requiring a lawful basis, vendor data-processing terms, and retention limits on drafts/logs."
  ],
  "sources": [
    "delivery_feasibility.md",
    "owasp_llm_top10.md"
  ],
  "summary": "The task genuinely needs language understanding over unstructured emails and policy text, so an AI drafting assistant is the right tool rather than fixed rules; the design is also well-shaped for feasibility: read-only API access, no write access to any system of record, and every reply reviewed by an agent before sending, which satisfies the human-approval requirement for consequential customer messages. At 3,000 cases/month against a 42 EUR hourly cost, even saving 2-3 minutes per email yields roughly 2,500-3,800 EUR/month, repaying the 25,000 EUR build in about 7-12 months plus 400 EUR/month running cost. Feasibility is conditional on: (1) measuring actual per-case time savings in a pilot before full rollout, (2) building a labelled test set of realistic emails with expected replies and a quality threshold before launch, (3) confirming order-API access, coverage and quality, and (4) defining scope exclusions, ownership, and injection-resistant handling of inbound email content. Recommend a pilot on the highest-volume, lowest-complexity intents (order status, standard returns) with measured acceptance/edit rates."
}
```

### Responsible Ai review
```json
{
  "risk_tier": "minimal",
  "regulatory_flags": [
    "EU AI Act Art. 50 transparency: customers should be informed a reply is AI-assisted where not obvious",
    "EU AI Act: minimal-risk productivity/drafting tool with human review; not Annex III",
    "GDPR Art. 6: lawful basis needed for processing customer emails and order data; model provider likely processor (DPA required)",
    "GDPR Art. 22: kept out of automated-decision scope only because agents review and send every reply; review must be meaningful, not a rubber stamp",
    "GDPR Art. 28/44-49: check whether an external LLM vendor transfers personal data outside the EEA (SCCs/transfer assessment)",
    "Data minimisation: redact or exclude special-category content appearing in inbound emails before prompting"
  ],
  "risks": [
    {
      "risk": "Indirect prompt injection: inbound customer emails are attacker-controlled text read by the model, so hidden instructions could steer the assistant to disclose another customer's order data, quote wrong return terms, or make commitments.",
      "mitigation": "Treat email and retrieved order content strictly as data, clearly separated from instructions; constrain output to a reply schema; give the order API least-privilege, read-only, per-ticket scoping; block or flag instruction-like content; run adversarial injection tests before rollout and keep human approval for every send."
    },
    {
      "risk": "Hallucinated or stale policy/order facts (wrong refund window, wrong delivery date) sent to customers, creating contractual and consumer-law exposure and complaint volume.",
      "mitigation": "Ground replies in retrieved policy/order snippets with citation of the source record; refuse to draft when retrieval confidence is low; route complex complaints, refunds above a threshold and legal-threat emails to manual handling; monitor accuracy on a sampled basis with a correction loop."
    },
    {
      "risk": "Improper output handling: agent-facing HTML/markdown or tool-call-like text from the model could be rendered or executed in the ticketing system, enabling XSS or unintended actions.",
      "mitigation": "Validate drafts against a schema, strip/encode markup for the ticketing client, and never pass model output into SQL, shell or API calls without server-side validation."
    },
    {
      "risk": "Personal data (names, addresses, order history, occasionally health or other special-category details in complaint emails) sent to an LLM vendor; possible non-EEA transfer and vendor retention/training on inputs.",
      "mitigation": "Sign a processor DPA with no-training and retention limits, choose an EEA/adequate region, apply data minimisation and redaction of special-category fields, and log prompts/responses with a short retention period. Confirm the transfer position with counsel/DPO."
    },
    {
      "risk": "System-prompt leakage: internal return-policy wording, escalation rules or credentials embedded in prompts could be extracted by crafted emails.",
      "mitigation": "Never place credentials or access rules in prompts (enforce in code), keep internal policy text out of the system prompt where possible, and test extraction attempts."
    },
    {
      "risk": "Automation bias: agents approve drafts uncritically, so the human-review safeguard that keeps this out of GDPR Art. 22 and out of higher AI Act tiers degrades in practice.",
      "mitigation": "Require explicit edit/confirm steps, sample-audit drafts against sent replies, track override rates, train agents that they are accountable for content, and record that no email is sent automatically."
    },
    {
      "risk": "Unbounded consumption / cost and availability: 3,000 emails per month plus long or looping inputs could exhaust API budgets or stall the queue.",
      "mitigation": "Enforce input size limits, iteration caps, per-run budgets and rate limits, with alerting on volume anomalies."
    },
    {
      "risk": "Transparency gap: customers may not realise a reply is AI-assisted, and drafts may be inconsistent in tone or misleading.",
      "mitigation": "Add a disclosure line or ticket metadata where AI assistance was used, and apply tone/fairness review plus a complaint channel; verify Art. 50 duties with counsel."
    },
    {
      "risk": "Business case unproven: minutes_saved_per_case is null, so the EUR 25,000 build plus EUR 400/month cannot be justified; open questions on accuracy and excluded email types remain unanswered.",
      "mitigation": "Run a limited pilot measuring minutes saved, draft acceptance/edit rate and error rate before full rollout; set a kill criterion if accuracy or savings fall below threshold."
    }
  ],
  "dpia_likely": false,
  "sources": [
    "eu_ai_act.md",
    "owasp_llm_top10.md",
    "gdpr.md"
  ],
  "summary": "Triage opinion, not a legal assessment. An agent-in-the-loop email drafting assistant for ~3,000 customer emails/month is a minimal-risk EU AI Act productivity tool: no Article 5 practice and no Annex III area (customer service is not listed), with only Article 50 transparency duties to confirm (informing customers that replies are AI-assisted). GDPR is the main legal axis: lawful basis and a processor DPA for customer emails and order data, possible EEA transfer assessment, and redaction of special-category content in inbound emails. Meaningful agent review of every draft keeps it outside Article 22 automated decision-making, so that review must be genuinely substantive and audited. Key security risks are indirect prompt injection via inbound emails, insecure output handling into the ticketing UI, order-data over-disclosure and system-prompt leakage; mitigate with data/instruction separation, schema-constrained outputs, least-privilege read-only API scoping, output encoding and adversarial testing. A DPIA is not clearly required (no employee monitoring, no significant-effect profiling, no planned large-scale special-category processing), but the DPO should confirm given external-vendor processing of customer data. The business case is unproven because time saved per case is unspecified; recommend a measured pilot. Lawyer/DPO sign-off recommended on transparency wording, vendor contract and transfer basis."
}
```

## Human sign-off
Decision: **defer**, final: **PENDING HUMAN DECISION** by human-reviewer. Non-interactive run: waiting for a human decision.

## Run facts
| agent | model | ms | tokens in/out | tools | attempts | warnings |
|---|---|---|---|---|---|---|
| gatekeeper | gpt-oss-safeguard-20b | 3240 | 530/190 | - | 1 | - |
| intake_analyst | Qwen3.8-Flash-Next-NVFP4 | 6186 | 1180/385 | - | 1 | - |
| value_reviewer | Qwen3.8-Flash-Next-NVFP4 | 14299 | 3242/744 | estimate_value | 1 | - |
| feasibility_reviewer | Qwen3.8-Flash-Next-NVFP4 | 14062 | 3679/684 | search_guidance, search_guidance | 1 | - |
| responsible_ai_reviewer | Qwen3.8-Flash-Next-NVFP4 | 24712 | 5987/1535 | search_guidance, search_guidance, search_guidance | 1 | - |
| triage_chair | Qwen3.8-27B | 9902 | 3434/517 | - | 1 | - |
