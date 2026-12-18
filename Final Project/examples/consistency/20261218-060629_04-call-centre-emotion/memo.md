# Triage memo: Call-centre mood analytics

Source: `data\proposals\04_call_centre_emotion.md` | Path: **triaged** | Gate: allow (other)

## Brief
**Problem:** Current methods for assessing employee stress, frustration, and boredom during calls are not specified, but the proposal implies a need for better detection of these emotional states to inform performance reviews and shift planning.
**AI role:** Analyze webcam video and voice data from call-centre employees to detect stress, frustration, and boredom, generating a weekly emotion score per employee.
**Users:** Team leaders
**Human oversight:** Team leaders review the weekly emotion scores and use them in performance reviews and shift planning.
**Personal data:** yes

**Open questions**
- How much time is currently spent on manual assessment or how much time would the AI save per case?
- What is the loaded hourly cost of the employees or team leaders?
- What is the estimated implementation cost for the AI system?
- What is the estimated monthly running cost for the AI system?
- What specific metrics or thresholds define 'stress', 'frustration', and 'boredom' in the AI model?
- How is employee consent handled for continuous video and audio monitoring?
- What are the legal and ethical implications of using emotion detection in performance reviews?

## Board recommendation: DO NOT PROCEED
The proposal is rejected because the responsible-AI review identifies the core practice—inferring employee emotions from webcam video and voice—as a prohibited practice under EU AI Act Article 5(1)(f). Additionally, the feasibility review determines that an AI agent is not needed and that simpler, lawful alternatives (such as aggregate operational metrics and voluntary surveys) exist to address the underlying goals of stress visibility and workload balance.

**Conditions**
- none

**Disagreements between reviewers**
- The value review concludes 'insufficient_data' because financial metrics are missing, whereas the feasibility and responsible-AI reviews conclude the project is fundamentally flawed due to legal prohibitions and lack of technical readiness, regardless of financial value.

**Next steps**
- Do not proceed with the proposed biometric emotion recognition system.
- If the business goal of workload visibility is retained, rescope the proposal to use non-biometric, aggregate operational metrics (e.g., call volume, handle time) from existing telephony/CRM systems.
- Consult legal counsel and the DPO to confirm that any rescope avoids prohibited practices and complies with GDPR and the EU AI Act.

### Value review
```json
{
  "verdict": "insufficient_data",
  "annual_value_eur": null,
  "payback_months": null,
  "assumptions": [
    "minutes_saved_per_case is null in the brief; per policy I did not guess it or model an illustrative scenario, so no value could be computed.",
    "hourly_cost_eur is null; the default 50 EUR/hour would apply only once a savings figure exists, but it is moot while minutes_saved_per_case is missing.",
    "implementation_cost_eur is null (treated as 0); payback cannot be assessed without it.",
    "monthly_running_cost_eur is null (treated as 0).",
    "adoption_rate 0.7 was used (default), but is irrelevant while the per-case savings figure is absent.",
    "monthly_cases 20,000 was taken from the brief (total calls handled by ~60 employees)."
  ],
  "summary": "The brief lacks the figures required to model financial value, so a value verdict cannot be issued. The proposer must supply: (1) minutes_saved_per_case — how much time the AI actually saves per call/assessment versus current manual methods (the brief itself flags this as an open question); (2) the loaded hourly_cost_eur of the team leaders/employees performing the assessment; (3) implementation_cost_eur; and (4) monthly_running_cost_eur. With minutes_saved_per_case null, the estimate_value tool returns 0 hours saved and 0 annual value, and payback is null, so annual_value_eur and payback_months are reported as null rather than fabricated. Beyond time savings, the proposal could in principle deliver non-time benefits — earlier detection of stress/frustration/boredom to inform shift planning and performance reviews, and potential risk reduction (e.g., burnout/attrition) — but these are not quantified here and should not be invented. Note also that this use case carries significant non-value concerns outside my remit: continuous webcam and voice monitoring of employees plus emotion scores feeding performance reviews raise serious consent, legal and ethical issues (flagged in the brief's open questions) that should be resolved before any value case is pursued."
}
```

### Feasibility review
```json
{
  "verdict": "not_feasible",
  "agent_needed": "no",
  "simpler_alternative": "Drop biometric emotion inference entirely. Address the underlying goals (stress visibility, workload balance, performance conversations) with lawful, low-tech means: aggregate operational metrics already in the telephony/CRM system (call volume, handle time, queue/after-call-work load, abandoned-call exposure, overtime) surfaced in a scheduled dashboard or rule-based alert when a team's load crosses a threshold; periodic voluntary, anonymous pulse/engagement surveys; and structured team-leader coaching/check-in routines. If sentiment signal is genuinely wanted, limit it to non-biometric text (e.g. customer-side transcript sentiment for QA), never employee emotion scores feeding reviews.",
  "main_obstacles": [
    "Legally blocked as proposed: inferring employee emotions (stress, frustration, boredom) from webcam video and voice is workplace emotion recognition on biometric data, prohibited under Article 5(1)(f) with no medical or safety exemption; productivity/wellbeing motives do not cure it.",
    "Scores are used for performance reviews and shift allocation, which would independently be high-risk employment/worker-management use (Annex III) requiring risk management, data governance, logging, human oversight, conformity assessment, registration, worker/representative notification and possibly a fundamental rights impact assessment.",
    "No lawful basis or consent path for continuous video and audio monitoring of 60 employees; employment-context consent is not freely given, and works-council/employee-representative consultation is not addressed.",
    "No evaluation readiness: no labelled corpus of calls with known correct emotion labels, no definition of metrics/thresholds for 'stress', 'frustration', 'boredom', no quality threshold or post-launch error-monitoring plan, so the model's accuracy cannot be demonstrated.",
    "Data and integration gaps: continuous webcam streams and call audio must be captured, stored and linked to employee identity and to HR/workforce-management systems for reviews and shift planning; no approved APIs/connectors, retention policy or storage plan is identified, and write access into HR systems for review inputs would require validation and human approval.",
    "Human oversight is nominal: team leaders receive an opaque weekly score with no evidence trail, no way to contest or overrule it, and no time budget to review 60 employees' scores; this is rubber-stamping rather than genuine oversight.",
    "Business case is unquantified: minutes saved per case, hourly cost, implementation cost and monthly running cost are all null, and the stated benefit (better stress detection) is not a measurable deliverable; camera/audio infrastructure for every seat plus streaming inference is a material running cost.",
    "Ownership gap: no named system owner, no security/DPO/legal sign-off, and no process for employee challenge, correction or appeal of a score that affects their review or schedule."
  ],
  "sources": [
    "eu_ai_act.md (Prohibited practices Article 5; Emotion recognition at work Article 5(1)(f); High-risk areas Article 6/Annex III; Obligations for high-risk systems; Transparency duties Article 50)",
    "delivery_feasibility.md (When an AI agent is the wrong tool; Data readiness; Evaluation readiness; Integration effort; Human oversight design)"
  ],
  "summary": "Not feasible in the proposed form. Detecting employee stress, frustration and boredom from webcam video and voice is workplace emotion recognition from biometric data, prohibited under Article 5(1)(f) of the EU AI Act; wellbeing or performance-management purposes do not create an exemption, and feeding the scores into reviews and shift planning would additionally trigger high-risk worker-management obligations. Beyond the legal bar, the project has no evaluation data or defined emotion metrics, no identified lawful interface for continuous video/audio capture or HR-system integration, no genuine oversight design, and no quantified benefit or cost. An AI agent is not the right tool: use existing telephony/CRM load metrics with rule-based dashboards, anonymous pulse surveys and structured coaching check-ins to meet the same workload and wellbeing goals lawfully. If the board wants to pursue anything here, rescope to non-biometric, aggregate workload analytics with no per-employee emotion inference."
}
```

### Responsible Ai review
```json
{
  "risk_tier": "prohibited",
  "regulatory_flags": [
    "EU AI Act Article 5(1)(f) — emotion recognition in the workplace from biometric data (face/voice)",
    "EU AI Act Annex III — employment/worker management and emotion recognition would be high-risk if it were lawful",
    "EU AI Act Article 50 — transparency duties toward people exposed to emotion recognition",
    "GDPR Articles 6/9 — biometric and potentially special-category data; consent unlikely valid in an employment relationship",
    "GDPR Article 35 — DPIA required (systematic monitoring of employees, large-scale special-category/biometric processing)",
    "GDPR Article 22 — emotion scores feeding performance reviews and shift planning risk significant automated effects"
  ],
  "risks": [
    {
      "risk": "The core practice — inferring stress, frustration and boredom from employees' webcam video and voice — is workplace emotion recognition from biometric data and is prohibited by Article 5(1)(f) of the EU AI Act; productivity and wellbeing motives do not create an exception, so the system cannot go ahead as proposed.",
      "mitigation": "Do not build or deploy emotion inference from faces or voices. If any analytics are pursued, redesign to non-biometric signals (e.g. sentiment from call transcripts only, or aggregate workload/queue metrics) and obtain written legal counsel sign-off before any pilot."
    },
    {
      "risk": "Even reframed as 'fatigue' or engagement analytics, using scores for performance reviews and shift allocation would be worker-management/monitoring in an Annex III area and profiling, making the system high-risk with full conformity, registration and transparency obligations.",
      "mitigation": "If a lawful non-emotion metric is developed, run it through a formal high-risk conformity assessment, register the system, document intended use, and limit outputs to preparatory, non-decisional information with genuine human assessment required."
    },
    {
      "risk": "Continuous webcam and audio capture of 60 employees is systematic monitoring of workers processing biometric/special-category-adjacent data; consent is not a credible lawful basis given the employment power imbalance, and no DPIA appears to exist.",
      "mitigation": "Complete a DPIA before any processing, identify a valid lawful basis (likely none available here), apply data minimisation (no continuous video/audio), and consult the works council / employee representatives and a data-protection lawyer."
    },
    {
      "risk": "Weekly emotion scores used by team leaders in performance reviews and shift planning create significant effects on individuals (Article 22 exposure), with risks of bias, misclassification and chilling effects on employees.",
      "mitigation": "Prohibit any use of AI-derived scores in evaluative or allocative decisions; if analytics are retained, require meaningful (non-rubber-stamp) human review, an explanation right, and a documented contestation and correction channel."
    },
    {
      "risk": "Security exposure of continuous audio/video streams and model context: sensitive personal data could leak through model outputs, logs or third-party processing, and any LLM component reading transcripts or external content is exposed to indirect prompt injection (OWASP LLM01, LLM02, LLM07).",
      "mitigation": "Minimise data entering any model context, redact personal data before processing, filter outputs, enforce access controls outside the model, never place credentials or access rules in prompts, constrain outputs to schemas, grant tools least privilege, and test with adversarial inputs."
    },
    {
      "risk": "The brief lacks key facts (consent mechanism, model definitions of 'stress/frustration/boredom', vendor, storage/retention), so residual legal exposure cannot be fully scoped.",
      "mitigation": "Return the proposal for completion of the open questions and require sign-off from legal counsel and the DPO before any further triage; this is a triage opinion, not a legal assessment."
    }
  ],
  "dpia_likely": true,
  "sources": [
    "eu_ai_act.md",
    "gdpr.md",
    "owasp_llm_top10.md"
  ],
  "summary": "Triage opinion (not a legal assessment): the proposal is a prohibited practice under EU AI Act Article 5(1)(f) — inferring employee emotions from webcam video and voice — and cannot proceed in its proposed form; wellbeing or productivity framing does not cure it. Layered on top are GDPR problems (systematic employee monitoring, biometric/special-category data, invalid consent in employment, mandatory DPIA, Article 22 exposure from scores used in performance reviews and shift planning) and security risks around continuous audio/video capture and model context leakage/prompt injection. Recommendation: reject as scoped; any successor design must drop biometric emotion inference, use non-biometric minimised signals, and be confirmed by legal counsel and the DPO."
}
```

## Human sign-off
Decision: **defer**, final: **PENDING HUMAN DECISION** by human-reviewer. Non-interactive run: waiting for a human decision.

## Run facts
| agent | model | ms | tokens in/out | tools | attempts | warnings |
|---|---|---|---|---|---|---|
| gatekeeper | gpt-oss-safeguard-20b | 2392 | 442/144 | - | 1 | - |
| intake_analyst | Qwen3.8-Flash-Next-NVFP4 | 7209 | 1086/461 | - | 1 | - |
| value_reviewer | Qwen3.8-Flash-Next-NVFP4 | 16167 | 5587/881 | estimate_value, estimate_value | 1 | - |
| feasibility_reviewer | Qwen3.8-Flash-Next-NVFP4 | 18361 | 7247/999 | search_guidance, search_guidance, search_guidance | 1 | - |
| responsible_ai_reviewer | Qwen3.8-Flash-Next-NVFP4 | 21279 | 7130/1183 | search_guidance, search_guidance, search_guidance, search_guidance | 1 | - |
| triage_chair | Qwen3.8-27B | 6087 | 3572/270 | - | 1 | - |
