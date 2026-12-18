# Triage memo: Call-centre mood analytics

Source: `data\proposals\04_call_centre_emotion.md` | Path: **triaged** | Gate: allow (other)

## Brief
**Problem:** Current methods for assessing employee stress, frustration, and boredom during calls are not specified, but the proposal implies a need for better detection of these emotional states to inform performance reviews and shift planning.
**AI role:** Analyze webcam video and voice data from call-centre employees during calls to detect stress, frustration, and boredom, and generate weekly emotion scores per employee.
**Users:** Team leaders
**Human oversight:** Team leaders use the weekly emotion scores in performance reviews and shift planning.
**Personal data:** yes

**Open questions**
- How much time is currently spent by team leaders assessing employee mood or performance?
- What is the estimated implementation cost for the AI system?
- What is the estimated monthly running cost for the AI system?
- What is the loaded hourly cost of the employees or team leaders involved?
- What specific metrics or thresholds define 'stress', 'frustration', and 'boredom' in the AI model?
- How will the system handle consent and privacy regulations regarding video and voice recording?
- What is the current baseline for employee performance and mood assessment?

## Board recommendation: DO NOT PROCEED
The proposal is rejected because the responsible-AI review identifies the core design as a prohibited practice under Article 5(1)(f) of the EU AI Act (workplace emotion recognition from biometric data). Additionally, the feasibility review explicitly states that an AI agent is not needed and that a simpler, lawful alternative exists (using aggregate telephony/CRM metrics and voluntary surveys). Both of these conditions independently trigger a 'do_not_proceed' decision.

**Conditions**
- Do not build or deploy any system that infers employee emotions from webcam video or voice data.
- Do not use biometric data for performance reviews or shift planning.
- Any future proposal must use non-biometric, aggregated signals (e.g., call duration, hold time, voluntary surveys).
- Legal counsel must confirm the compliance of any redesigned system before procurement or pilot.

**Disagreements between reviewers**
- The value review classified the case as 'insufficient_data' due to missing cost and time-saving figures, whereas the feasibility and responsible-AI reviews identified fundamental legal and technical blockers that make the case non-viable regardless of the missing financial data.

**Next steps**
- Notify the proposer that the current proposal is rejected due to legal prohibitions and lack of feasibility.
- If the business need for team-leader insight persists, request a new proposal based on non-biometric alternatives such as aggregate call-quality metrics, voluntary employee wellbeing surveys, and regular coaching conversations.
- Ensure any new proposal includes a clear business case with defined metrics, costs, and a compliance plan including a DPIA and works-council consultation.

### Value review
```json
{
  "verdict": "insufficient_data",
  "annual_value_eur": null,
  "payback_months": null,
  "assumptions": [
    "hourly_cost_eur was null; the default 50 EUR/hour would apply only once a time-saving figure exists, but no value can be computed without minutes_saved_per_case.",
    "adoption_rate 0.7 was used (default; the brief does not justify a different value).",
    "implementation_cost_eur and monthly_running_cost_eur are both null, so they were treated as 0; this means no build or running cost is reflected and payback cannot be computed.",
    "monthly_cases (20000 calls/month) is stated, but minutes_saved_per_case is null, so no time-saving model can be built without guessing."
  ],
  "summary": "The brief cannot be valued as written. It supplies monthly_cases (20000 calls/month) but leaves minutes_saved_per_case null, so there is no basis to quantify hours saved; I did not invent an illustrative figure. It also leaves hourly_cost_eur, implementation_cost_eur and monthly_running_cost_eur null (treated as 0), so payback is undefined. The proposer must supply: (1) minutes saved per call/case by team leaders (or the equivalent time currently spent on mood/performance assessment), (2) the loaded hourly cost of the team leaders whose time is saved, (3) the one-off implementation cost, and (4) the monthly running cost (model, hosting, support). Beyond time savings, the use case could deliver non-time benefits worth naming without figures: faster/earlier detection of stress and frustration, more consistent and data-informed performance reviews and shift planning, and potential risk reduction from burnout or attrition. However, these are qualitative and must not be double-counted with time savings. Note also that this is an employee-surveillance use case processing webcam video and voice (personal_data: yes) feeding performance reviews, which raises significant consent, privacy/GDPR and employee-trust risks that a value case alone does not offset; those open questions should be resolved before any build decision."
}
```

### Feasibility review
```json
{
  "verdict": "not_feasible",
  "agent_needed": "no",
  "simpler_alternative": "Because inferring employee emotions from webcam video and voice is prohibited in the EU workplace, no compliant version of this system can be built as proposed. If the underlying need is team-leader insight into workload and stress, use lawful, non-biometric alternatives: aggregate call-quality metrics already in the telephony/CRM systems (call duration, hold time, abandoned-call rate, after-call-work time, escalation and complaint rates), periodic voluntary employee wellbeing surveys, and regular one-to-one coaching conversations, surfaced through an ordinary dashboard or scheduled report rather than an AI agent.",
  "main_obstacles": [
    "Legal prohibition: Article 5(1)(f) of the EU AI Act bans emotion recognition from biometric data (faces, voices, body signals) in the workplace except for medical or safety reasons; performance reviews and shift planning are neither, so the proposed webcam/voice emotion scoring cannot go ahead in any form.",
    "Even setting aside the prohibition, using AI to monitor and evaluate worker performance and to allocate tasks would be a high-risk Annex III system requiring risk management, data governance, technical documentation, logging, human oversight, conformity assessment, registration, and a fundamental rights impact assessment for many deployers.",
    "GDPR: systematic monitoring of employees with special-category-adjacent biometric data requires a DPIA before processing, plus a lawful basis that is essentially unavailable in an employment power imbalance; consent from employees is unlikely to be freely given.",
    "No evaluation data or ground truth exists: the brief does not define metrics or thresholds for 'stress', 'frustration' or 'boredom', and there is no labelled dataset to validate weekly emotion scores, so accuracy could not be demonstrated.",
    "Missing cost and benefit baseline: implementation cost, running cost, current time spent by team leaders, and hourly cost are all null, so no ROI case can be constructed.",
    "Technical integration and ownership gaps: continuous webcam and voice capture requires camera/microphone provisioning on every workstation, streaming infrastructure for 20,000 calls/month, and an owner for the resulting scores; no system of record for performance reviews is named and no team leader time is budgeted to review or challenge scores.",
    "Worker representation: high-risk workplace AI requires informing and consulting workers and their representatives before use, which is a likely blocker for covert mood scoring."
  ],
  "sources": [
    "eu_ai_act.md",
    "gdpr.md",
    "delivery_feasibility.md"
  ],
  "summary": "The proposal is not deliverable: inferring stress, frustration and boredom from employees' webcam video and voice is workplace emotion recognition from biometric data, prohibited by Article 5(1)(f) of the EU AI Act because the purpose is performance management rather than medical or safety. Layered on top are GDPR DPIA and lawful-basis problems for systematic employee monitoring, no defined ground truth or evaluation data for the emotion scores, no cost or baseline figures, and unnamed integration and ownership. An AI agent is not the right tool; the underlying management need can be met with ordinary telephony/CRM metrics, voluntary wellbeing surveys and coaching conversations presented in a standard dashboard."
}
```

### Responsible Ai review
```json
{
  "risk_tier": "prohibited",
  "regulatory_flags": [
    "EU AI Act Article 5(1)(f) – emotion recognition in the workplace from biometric data (face, voice, body signals)",
    "EU AI Act Annex III point 1 – emotion recognition systems are high-risk where not prohibited",
    "EU AI Act Article 50 – transparency duty towards persons exposed (does not cure the prohibition)",
    "EU AI Act Annex III – employment/worker management: monitoring and evaluating performance, task allocation based on behaviour or traits",
    "GDPR Articles 6/9 – biometric and potentially health-related special-category data; consent unreliable in an employment relationship",
    "GDPR Article 22 – automated scores feeding performance reviews and shift planning with significant effects",
    "GDPR Article 35 – DPIA required (systematic employee monitoring, large scale, special categories)"
  ],
  "risks": [
    {
      "risk": "Core design is a prohibited Article 5 practice: inferring stress, frustration and boredom from webcam video and voice of employees, for performance reviews and shift planning. Wellbeing or productivity motives do not make it lawful, so the use case cannot proceed as proposed.",
      "mitigation": "Do not build or deploy emotion inference on employee video/audio. If a business need remains, redesign to non-biometric signals (e.g. aggregate call-handling metrics, workload and queue statistics, voluntary self-reported wellbeing surveys) and have counsel confirm the redesign before any procurement or pilot."
    },
    {
      "risk": "Even if re-scoped, using inferred states for performance evaluation and shift/task allocation falls in the employment high-risk area (Annex III), triggering risk management, data governance, accuracy, logging, human oversight and registration duties, plus deployer transparency duties.",
      "mitigation": "Route the redesigned system through the full high-risk compliance path (risk management system, documented accuracy/robustness testing, human-in-the-loop with real authority to overrule, conformity/registration steps) and obtain legal sign-off before deployment."
    },
    {
      "risk": "GDPR exposure: continuous webcam and voice capture is systematic monitoring of employees on special-category-adjacent biometric data; consent is not a freely given basis in an employment relationship, and 20,000 calls per month is large scale.",
      "mitigation": "Run a DPIA before any processing starts, document a valid lawful basis and necessity/proportionality, minimise data (no continuous recording, immediate feature extraction with no raw retention, short retention windows, strict access control), and consult the DPO plus works council/employee representatives."
    },
    {
      "risk": "Scores used by team leaders in performance reviews risk becoming de facto automated decisions with significant effects on pay, scheduling and discipline, with only rubber-stamp review.",
      "mitigation": "Prohibit use of the metric as a sole or determinative input to reviews, scheduling or disciplinary action; require documented human review with access to the underlying evidence, a contest/appeal channel, and an explanation of how each score was derived."
    },
    {
      "risk": "Security and data-leak risks in the audio/video pipeline: unsecured media streams and model endpoints can expose identifiable employee recordings; if any LLM component summarises transcripts or scores, hidden instructions in call content (prompt injection, OWASP LLM LLM01) could manipulate outputs, and system-prompt secrets could leak (LLM07).",
      "mitigation": "Encrypt media in transit and at rest, least-privilege access with per-user audit logging, treat all transcript/call content as untrusted data separated from instructions, constrain model outputs to schemas, keep credentials and access rules in code rather than prompts, and run adversarial/red-team testing before release."
    },
    {
      "risk": "Validity and fairness risk: emotion inference from faces and voices is scientifically contested and likely biased across gender, accent, neurodiversity and culture, producing false 'boredom' or 'stress' labels that damage trust and expose the employer to discrimination claims.",
      "mitigation": "Do not rely on unvalidated inference; if any affect-related analytics are pursued, require independent bias and accuracy validation, per-segment error measurement, published thresholds, and a kill-switch plus periodic re-audit."
    },
    {
      "risk": "Feasibility and governance gaps: cost, baseline, metric definitions and consent handling are all unknown, so benefit cannot be weighed against legal exposure.",
      "mitigation": "Halt the triage pending a documented business case, DPO/work-council opinion and legal opinion; apply NIST AI RMF GOVERN/MAP/MANAGE steps (named owner, documented context and affected people, harm measurement, treatment decisions) before any further spend."
    }
  ],
  "dpia_likely": true,
  "sources": [
    "eu_ai_act.md",
    "gdpr.md",
    "owasp_llm_top10.md",
    "nist_ai_rmf.md",
    "delivery_feasibility.md"
  ],
  "summary": "Triage opinion, not a legal assessment: as written this use case is a prohibited EU AI Act practice. Inferring employee emotions (stress, frustration, boredom) from webcam video and voice is workplace emotion recognition under Article 5(1)(f), and neither productivity nor wellbeing motives create an exception; a lawyer must confirm the final position. The proposal should be rejected in its current form and, if the underlying need persists, re-scoped to non-biometric, aggregated signals with a DPIA (clearly required here: systematic employee monitoring, large scale, biometric data), valid lawful basis, works-council/employee-representative consultation, no automated use of scores in reviews or scheduling, meaningful human review with a contest route, and hardened media/model pipelines against stream exposure, prompt injection and prompt leakage. Expect high-risk employment-area obligations for any lawful successor system."
}
```

## Human sign-off
Decision: **defer**, final: **PENDING HUMAN DECISION** by human-reviewer. Non-interactive run: waiting for a human decision.

## Run facts
| agent | model | ms | tokens in/out | tools | attempts | warnings |
|---|---|---|---|---|---|---|
| gatekeeper | gpt-oss-safeguard-20b | 2391 | 442/144 | - | 1 | - |
| intake_analyst | Qwen3.8-Flash-Next-NVFP4 | 6879 | 1086/437 | - | 1 | - |
| value_reviewer | Qwen3.8-Flash-Next-NVFP4 | 11722 | 3351/627 | estimate_value | 1 | - |
| feasibility_reviewer | Qwen3.8-Flash-Next-NVFP4 | 13929 | 4071/750 | search_guidance, search_guidance | 1 | - |
| responsible_ai_reviewer | Qwen3.8-Flash-Next-NVFP4 | 22761 | 7552/1365 | search_guidance, search_guidance, search_guidance | 1 | - |
| triage_chair | Qwen3.8-27B | 24933 | 3528/377 | - | 1 | - |
