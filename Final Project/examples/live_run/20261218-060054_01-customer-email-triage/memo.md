# Triage memo: Customer email reply assistant

Source: `data/proposals\01_customer_email_triage.md` | Path: **triaged** | Gate: allow (none)

## Brief
**Problem:** Customer service agents spend approximately 6 minutes per email answering about 3,000 customer emails per month regarding order status, returns, and product questions.
**AI role:** The AI reads incoming emails, retrieves order information from the order system via a read-only API, identifies the relevant return policy, and drafts a reply for the agent.
**Users:** Customer service agents
**Human oversight:** Customer service agents review, edit, and send every reply; no emails are sent automatically.
**Personal data:** yes

**Open questions**
- How many minutes per case would the AI save compared to the current 6-minute average?
- What is the accuracy rate of the AI's order retrieval and policy identification?
- How does the AI handle complex or ambiguous customer queries that do not fit standard templates?

## Board recommendation: REFINE AND RESUBMIT
The proposal is technically feasible and presents minimal regulatory risk, but the value case is currently unproven. The brief explicitly states that the 6-minute handling time is the total current time, not the time saved by the AI, and the 'minutes_saved_per_case' field is null. Without this figure, the value review cannot calculate ROI or payback period, resulting in an 'insufficient_data' verdict. Additionally, the feasibility review highlights that the business case is unproven and requires a pilot to measure actual time reduction and accuracy before committing to the €25,000 build cost. Therefore, the proposal must be refined with concrete savings data and a pilot plan before proceeding.

**Conditions**
- Provide a defensible estimate of minutes saved per case compared to the current 6-minute baseline, or commit to a pilot that measures this metric before full build.
- Define an accuracy threshold for order retrieval and policy identification, and create an evaluation set of real emails to test against this threshold.
- Implement a confidence-based routing rule that sends complex or ambiguous queries to a full manual handling queue, bypassing the AI draft.
- Establish a data-processing agreement (DPA) with the model vendor, ensuring EU-hosted deployment and no-training contractual terms for customer data.
- Implement technical controls to prevent prompt injection, including treating email content strictly as data, schema-constrained output, and least-privilege read-only API access scoped to the verified sender.

**Disagreements between reviewers**
- The value review concludes the case is 'insufficient_data' and cannot be modeled, while the feasibility review deems the project 'feasible_with_conditions' and the responsible AI review rates it 'minimal' risk, indicating a gap between technical viability and business justification.
- The feasibility review suggests downgrading to a simpler 'canned-reply macro library' if the pilot shows only marginal time savings, whereas the value review focuses on re-running the model with a credible minutes-saved figure to determine payback for the full agent build.

**Next steps**
- Conduct a pilot on a subset of emails to measure the actual handle-time delta (minutes saved per case) and retrieval accuracy.
- Build an evaluation dataset of real customer emails with expected order lookups, correct policy citations, and reference replies.
- Engage legal counsel to confirm the EU AI Act risk tier, GDPR lawful basis for processing, and any specific disclosure duties for AI-drafted replies.
- Define a kill-switch threshold for the pilot (e.g., minimum minutes saved or maximum error rate) to determine whether to proceed with the full build or downgrade to a simpler alternative.

### Value review
```json
{
  "verdict": "insufficient_data",
  "annual_value_eur": null,
  "payback_months": null,
  "assumptions": [
    "minutes_saved_per_case is null in the brief; the stated 6 minutes per email is current total handling time, not time saved, so it cannot be used as the savings figure",
    "hourly_cost_eur = 42.0 was provided in the brief and used directly (no default needed)",
    "monthly_cases = 3000 was provided and used",
    "adoption_rate = 0.7 (default, no brief-specific justification available)",
    "implementation_cost_eur = 25000 and monthly_running_cost_eur = 400 were provided and would be used once savings are known"
  ],
  "summary": "The proposer must supply the minutes saved per case before value can be assessed. The brief explicitly notes that 6 minutes per email is the current total handling time, not the AI's time savings, and the exact reduction is unspecified. I could not model this responsibly: with no defensible savings figure, the value model yields zero hours saved and a net annual value of -4,800 EUR (running costs only), so no payback exists. Figures the proposer must provide: (1) minutes saved per email versus the current 6-minute baseline, (2) AI accuracy on order retrieval and policy identification, and (3) how complex/ambiguous queries are handled, since these affect the realistic adoption rate. Non-time benefits worth noting qualitatively (not quantified here): faster response times to customers, more consistent and accurate replies against the return policy, reduced agent cognitive load and research effort, and lower risk of incorrect order/policy information being sent, mitigated by the human-in-the-loop review of every draft. Once a credible minutes-saved figure is provided, this use case can be re-run against the 25,000 EUR build cost and 400 EUR/month running cost to determine payback."
}
```

### Feasibility review
```json
{
  "verdict": "feasible_with_conditions",
  "agent_needed": "yes",
  "simpler_alternative": "",
  "main_obstacles": [
    "Business case unproven: minutes saved per case is unknown; the 6 minutes is total handling time, so ROI cannot be computed until a pilot measures actual time reduction (break-even needs roughly 1.2 min saved per email at EUR 42/h for 3,000 emails, but the value claim rests on a much larger assumed saving).",
    "No evaluation data mentioned: need a test set of real emails with expected order lookups, correct policy citations, and reference replies, plus an accuracy threshold, before build.",
    "Return policy documents are unstructured and versioned; policy identification accuracy is an open question and stale policy retrieval would produce wrong drafts at scale.",
    "Handling of complex/ambiguous queries is undefined; needs routing to full manual handling so low-confidence cases are not force-fitted into templates.",
    "Personal data flows through the model context (customer emails, order data); redaction/minimisation and a data-processing agreement with the model vendor are required.",
    "Ownership and monitoring: an owning team must monitor draft quality and error rates after launch; agents must have time and authority to overrule drafts (oversight design is otherwise sound since nothing is sent automatically)."
  ],
  "sources": [
    "delivery_feasibility.md",
    "owasp_llm_top10.md"
  ],
  "summary": "An AI drafting assistant is the right tool here: input is unstructured email text requiring language understanding and judgement over policy documents, which cannot be reduced to fixed rules, and the read-only order API plus human review-and-send design keeps integration risk low (no write access to a system of record). Feasibility is conditional on: (1) a pilot that measures actual minutes saved per case, since the brief's own assumptions admit the saving is unspecified and the ROI is otherwise unproven; (2) building an evaluation set of real emails with expected order data, correct policy, and reference replies, with an accuracy threshold and post-launch monitoring; (3) a confidence-based routing rule sending ambiguous cases to full manual handling; and (4) personal-data minimisation/redaction controls. If the pilot shows only marginal time savings, downgrade to a simpler design (canned-reply macro library plus order-status snippet) rather than a full retrieval-and-draft agent."
}
```

### Responsible Ai review
```json
{
  "risk_tier": "minimal",
  "regulatory_flags": [
    "EU AI Act: minimal-risk productivity/drafting tool with human review; no Annex III area and no Article 5 practice",
    "EU AI Act Article 50 transparency: customers may need to know an email was AI-drafted only if the organisation chooses to disclose; verify whether any member-state or sectoral rule applies",
    "GDPR Art. 28: model/cloud vendor processing customer emails and order data is a processor — DPA required",
    "GDPR Arts. 44-49: international transfer safeguards if the model provider is outside the EU/EEA; prefer EU-hosted deployment",
    "GDPR Art. 6: confirm lawful basis for processing customer email content; using emails/orders to train or fine-tune the model is a new purpose needing its own assessment",
    "GDPR Art. 22 not engaged: no automated decision — agents review and send every reply",
    "Special-category risk: inbound emails may contain health or other Article 9 data (e.g. medical return reasons) needing an Article 9 condition if processed"
  ],
  "risks": [
    {
      "risk": "Indirect prompt injection: a malicious customer email (or retrieved order note/policy text) contains instructions that override the assistant's system prompt, causing it to disclose another customer's order data, promise refunds outside policy, or send abusive content that an agent then forwards.",
      "mitigation": "Treat email and retrieved content strictly as data with clear delimitation from instructions; constrain output to a reply schema; keep the order API read-only and least-privilege with per-agent scoping to the requesting customer's record only; run adversarial injection tests before go-live and keep agent approval as the final gate; log and monitor anomalous drafts."
    },
    {
      "risk": "Sensitive information disclosure / cross-customer leakage: order data and PII from the order system or conversation history leak into a reply intended for a different customer, or PII is sent to a model vendor beyond need.",
      "mitigation": "Enforce access control outside the model (retrieve only the single order matching the verified sender), minimise and redact context before the model call, filter outbound drafts for identifiers not belonging to the recipient, and host the model in-EU with a signed Art. 28 DPA and data-retention limits."
    },
    {
      "risk": "Insecure output handling: drafted reply text is inserted unescaped into the email client/CRM, enabling HTML/script injection or template-variable abuse that could phish other agents or customers.",
      "mitigation": "Validate drafts against a schema and HTML-encode/strip formatting for the mail client; never pipe model output directly into shell, SQL or internal APIs; sandbox any tool calls."
    },
    {
      "risk": "Over-reliance / automation bias: agents rubber-stamp drafts, so hallucinated order status, wrong return eligibility or invented policy terms reach customers and create contractual or consumer-law exposure.",
      "mitigation": "Show the retrieved order fields and the exact policy clause cited next to the draft so the agent can verify against sources; require the agent to confirm key facts (order ID, refund amount, deadline) rather than free-edit; track draft-edit and complaint rates per agent; suppress the draft entirely for complex/ambiguous queries and route to a human-only queue."
    },
    {
      "risk": "Inbound emails may contain special-category data (health-related return reasons, bereavement, minors' data) that is processed and possibly retained by the model provider.",
      "mitigation": "Detect and strip/quarantine special-category content before the model call, set short retention and no-training contractual terms, and document an Article 9 handling rule; lawyer should confirm the basis."
    },
    {
      "risk": "Using accumulated email/order data to fine-tune or improve the assistant is a new processing purpose for both customers and agents.",
      "mitigation": "Keep training use out of scope by default; if pursued, run a purpose-compatibility assessment, obtain/verify notice, and use pseudonymised or synthetic data only."
    },
    {
      "risk": "Data and model poisoning of the retrieval index: an edited or fabricated return-policy document (or injected knowledge-base article) changes assistant behaviour at scale.",
      "mitigation": "Restrict write access to the policy index, use provenance/version checks and controlled ingestion, and monitor for drift in policy citations."
    },
    {
      "risk": "System-prompt leakage: internal refund thresholds or escalation rules embedded in the prompt could be coaxed out and sent to customers.",
      "mitigation": "Never place credentials, thresholds or access rules in prompts; enforce them in code; test for extraction and filter outbound drafts for internal policy text."
    },
    {
      "risk": "Feasibility/oversight gap: the brief does not quantify minutes saved or retrieval accuracy, so the 6-minute baseline and EUR 25,000 build may not pay back, and agents may lack time to verify drafts properly.",
      "mitigation": "Pilot on a subset with measured handle-time delta, retrieval accuracy and edit rate; define a kill-switch threshold; confirm agents have time and authority to reject drafts before scaling."
    }
  ],
  "dpia_likely": false,
  "sources": [
    "eu_ai_act.md",
    "gdpr.md",
    "owasp_llm_top10.md",
    "delivery_feasibility.md"
  ],
  "summary": "Triage opinion, not a legal assessment. The assistant drafts replies for order status, returns and product questions; agents review, edit and send every email, so there is no automated decision-making and no Annex III area (it is not employment, credit, education or a listed high-risk use). Under the EU AI Act this looks like a minimal-risk internal productivity tool that drafts content for a human to review, with at most light transparency considerations about disclosing AI-drafted replies to customers — a lawyer should confirm the tier and any disclosure duty. The real risk is security and GDPR hygiene: customer emails are untrusted input, so indirect prompt injection is the top threat, followed by cross-customer PII leakage from the order API, insecure output handling in the mail client, and disclosure of special-category content that arrives in inbound mail. Mitigations: least-privilege read-only API scoped to the verified sender, data/instruction separation and schema-constrained output, redaction and outbound PII filtering, EU-hosted model with an Article 28 DPA and transfer safeguards, no-training contractual terms, provenance-controlled policy index, and a UI that surfaces the cited order fields and policy clause to combat automation bias. A DPIA is not clearly required (no systematic employee monitoring, no significant profiling, no apparent large-scale special-category processing), but the special-category content in inbound mail and any future fine-tuning would trigger one — recommend a documented screening and a lawyer's confirmation. Business case is unproven: the 6-minute figure is total handling time, not savings, so pilot and measure handle-time delta and retrieval accuracy before committing the EUR 25,000 build."
}
```

## Human sign-off
Decision: **defer**, final: **PENDING HUMAN DECISION** by human-reviewer. Non-interactive run: waiting for a human decision.

## Run facts
| agent | model | ms | tokens in/out | tools | attempts | warnings |
|---|---|---|---|---|---|---|
| gatekeeper | gpt-oss-safeguard-20b | 3441 | 530/190 | - | 1 | - |
| intake_analyst | Qwen3.8-Flash-Next-NVFP4 | 6163 | 1180/378 | - | 1 | - |
| value_reviewer | Qwen3.8-Flash-Next-NVFP4 | 10899 | 3236/580 | estimate_value | 1 | - |
| feasibility_reviewer | Qwen3.8-Flash-Next-NVFP4 | 12075 | 5647/624 | search_guidance, search_guidance, search_guidance | 1 | - |
| responsible_ai_reviewer | Qwen3.8-Flash-Next-NVFP4 | 26275 | 6396/1607 | search_guidance, search_guidance, search_guidance | 1 | - |
| triage_chair | Qwen3.8-27B | 27835 | 3526/593 | - | 1 | - |
