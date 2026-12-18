# Triage memo: Call-centre mood analytics

Source: `data/proposals\04_call_centre_emotion.md` | Path: **triaged** | Gate: allow (other)

## Brief
**Problem:** Current methods for assessing employee stress, frustration, and boredom during calls are not specified, but the proposal implies a need for better detection of these emotional states to inform performance reviews and shift planning.
**AI role:** Analyze webcam video and voice data from call-centre employees during calls to detect stress, frustration, and boredom, and generate weekly emotion scores per employee.
**Users:** Team leaders
**Human oversight:** Team leaders review the weekly emotion scores and use them in performance reviews and shift planning.
**Personal data:** yes

**Open questions**
- How much time is currently spent by team leaders on assessing employee mood or performance?
- What is the estimated implementation cost for the AI system?
- What is the estimated monthly running cost for the AI system?
- What is the loaded hourly cost of the employees or team leaders involved?
- What specific metrics or thresholds define 'stress', 'frustration', and 'boredom' in the AI model?
- How will the system handle consent and privacy regulations regarding video and voice recording?
- What is the current baseline for employee performance reviews and shift planning?

## Board recommendation: DO NOT PROCEED
The proposal is rejected because the responsible-AI review identifies the core function—inferring employee emotions from webcam video and voice for performance reviews—as a prohibited practice under EU AI Act Article 5(1)(f). Additionally, the feasibility review explicitly states that an AI agent is not needed and that simpler, lawful alternatives (such as voluntary surveys and existing workforce-management metrics) exist to address the underlying business needs.

**Conditions**
- Do not build or deploy any system that infers employee emotions from biometric data (video or voice).
- Do not use automated emotion scores as an input to performance reviews, disciplinary actions, or shift planning.
- If a re-scoped proposal is submitted, it must exclude biometric emotion inference and rely on non-biometric operational metrics or voluntary self-reporting.

**Disagreements between reviewers**
- The value review concludes 'insufficient_data' because cost and time-saving figures are missing, whereas the feasibility and responsible-AI reviews conclude the use case is fundamentally flawed due to legal prohibitions and lack of technical validity, regardless of the missing financial data.

**Next steps**
- Notify the proposer that the current proposal is rejected due to EU AI Act Article 5(1)(f) prohibitions on workplace emotion recognition.
- Direct the proposer to explore non-biometric alternatives, such as voluntary anonymous wellbeing surveys, existing workforce-management metrics (adherence, AHT, QA scores), and regular 1:1s with team leaders.
- If the proposer wishes to pursue a re-scoped solution using non-biometric data, require a new brief that includes a documented legal basis, a DPIA, and specific cost/benefit figures before further triage.

### Value review
```json
{
  "verdict": "insufficient_data",
  "annual_value_eur": null,
  "payback_months": null,
  "assumptions": [
    "hourly_cost_eur was null in the brief; the default 50 EUR/hour would apply only once a time-saving figure exists, so no value was modelled.",
    "adoption_rate 0.7 (default) was used in the placeholder calculation; the brief gives no evidence to justify a different value.",
    "implementation_cost_eur and monthly_running_cost_eur are null, so they were treated as 0 EUR — meaning the reported zero net value understates nothing but also reflects no cost either.",
    "The brief's 'cases' (20,000 calls/month) are call volume, not a task with a measurable time cost; no baseline time spent by team leaders on mood assessment is stated."
  ],
  "summary": "Cannot be valued as written. The brief supplies monthly_cases (20,000 calls/month) but minutes_saved_per_case is null, and there is no stated baseline for how long team leaders currently spend assessing employee mood or preparing performance reviews and shift plans. Without a time-saved figure, any annual value would be invented; the placeholder estimate returns 0 EUR saved and no payback, so annual_value_eur and payback_months are reported as null. Costs are also absent: implementation_cost_eur and monthly_running_cost_eur are null (treated as 0), and hourly_cost_eur is null (default 50 EUR/hour noted as an assumption only). Figures the proposer must supply: (1) minutes per month a team leader currently spends per employee/per call on mood and performance assessment, (2) loaded hourly cost of team leaders, (3) one-off implementation cost, (4) monthly running cost including model inference on video and audio streams. Potential non-time benefits worth naming without figures: earlier detection of burnout and stress (employee wellbeing and retention), more objective and consistent performance reviews, better shift allocation, and reduced manager bias — though these are offset by significant risk exposure. Note that this use case processes webcam video and voice of identifiable employees for emotion inference feeding performance reviews, which raises serious GDPR/proportionality, consent and worker-representation concerns; emotion inference from video and audio is scientifically contested and could create legal and reputational costs that a value model alone would not capture. Recommend returning the brief to the proposer for the four missing figures plus a documented legal basis before any further value work."
}
```

### Feasibility review
```json
{
  "verdict": "not_feasible",
  "agent_needed": "no",
  "simpler_alternative": "Assess stress, frustration and boredom through lawful, non-biometric means: voluntary anonymous wellbeing/pulse surveys, existing workforce-management metrics (adherence, after-call work, AHT, absenteeism, QA scores on call handling), and regular 1:1s with team leaders. If sentiment analysis is desired at all, restrict it to written text (chat/ticket content) about the work, not biometric inference about employees, and exclude it from performance reviews.",
  "main_obstacles": [
    "Prohibited use: inferring employee emotions (stress, frustration, boredom) from webcam video and voice is workplace emotion recognition under EU AI Act Article 5(1)(f); performance/wellbeing motives are not the medical or safety exception, so the system cannot be built in its proposed form.",
    "Biometric processing of special-category data (voice, facial imagery) plus continuous monitoring of workers raises GDPR Article 9 and consent-in-employment problems; consent from employees is unlikely to be freely given.",
    "Employment/worker-management use (performance reviews, shift/task allocation based on behaviour or personal traits) would additionally be high-risk under Annex III, requiring conformity assessment, registration, logging, human oversight and prior information to workers and their representatives.",
    "No evaluation data or ground truth: no defined metrics or thresholds for 'stress', 'frustration', 'boredom', and no labelled dataset to validate weekly emotion scores; emotion inference from faces/voice is scientifically contested, so accuracy cannot be demonstrated.",
    "Infrastructure gaps: real-time/near-real-time processing of 20,000 calls/month requires streaming video+audio capture, storage and retention controls, and integration with the telephony/WFM and HR systems that own the scores; no owner or write-access path is named.",
    "Human oversight is nominal: team leaders 'review' scores but have no way to verify or overrule an opaque biometric inference, and using scores in performance reviews creates detrimental-treatment and social-scoring exposure.",
    "Missing cost and benefit data: implementation cost, monthly running cost, baseline review effort and hourly cost are all null, so no ROI can be assessed even if the use case were lawful."
  ],
  "sources": [
    "eu_ai_act.md",
    "delivery_feasibility.md"
  ],
  "summary": "The proposal is not deliverable as written. Analysing call-centre employees' webcam video and voice to infer stress, frustration and boredom is workplace emotion recognition from biometric data, prohibited by EU AI Act Article 5(1)(f) absent a medical or safety purpose; feeding the scores into performance reviews and shift planning also triggers high-risk employment obligations and GDPR Article 9 problems. Beyond legality, there is no ground-truth labelling or accuracy evidence for emotion scores, no named systems or owners for the video/audio pipeline and WFM/HR integration, and no cost or baseline data to justify the spend. No AI agent is needed here: employee wellbeing and performance can be handled with voluntary surveys, existing workforce-management and QA metrics, and team-leader conversations, with any text-based sentiment analysis kept off biometric data and out of performance decisions."
}
```

### Responsible Ai review
```json
{
  "risk_tier": "prohibited",
  "regulatory_flags": [
    "EU AI Act Article 5(1)(f) — emotion recognition in the workplace (prohibited unless medical or safety reason)",
    "EU AI Act Annex III point 1 — emotion recognition systems are high-risk where not prohibited",
    "EU AI Act Annex III — employment/worker management and performance monitoring",
    "EU AI Act Article 50 — transparency towards persons exposed",
    "GDPR Articles 6/9 — special-category and biometric data, no obvious lawful basis",
    "GDPR Article 35 — DPIA required (systematic monitoring of employees, large-scale special-category data)",
    "GDPR Article 22 — decisions with significant effects based on automated scoring"
  ],
  "risks": [
    {
      "risk": "The core function — inferring stress, frustration and boredom from webcam video and voice of employees, then feeding performance reviews and shift planning — is workplace emotion recognition from biometric data, prohibited by Article 5(1)(f). Wellbeing or productivity motives do not cure it.",
      "mitigation": "Do not build or buy it in this form. Cancel biometric emotion inference; if stress insight is genuinely needed, use non-biometric, employee-consented self-report or wellbeing surveys, or analyse aggregate call-quality metrics (queue load, handle time, silence ratios) that do not infer emotions from faces or voices. Obtain legal sign-off before any redesign."
    },
    {
      "risk": "Even a redesigned variant that infers physical states (e.g. fatigue) or scores workers for task allocation remains Annex III high-risk (employment and worker management, monitoring/evaluating performance), triggering risk management, data governance, accuracy/robustness, logging, human oversight and registration duties.",
      "mitigation": "If any worker-scoring capability survives, run the full high-risk compliance programme before deployment: documented risk management, validated metrics, bias testing across roles/accents/gender, human-in-the-loop with authority to override, and EU database registration where applicable."
    },
    {
      "risk": "Continuous webcam and microphone capture of employees is systematic monitoring plus large-scale processing of biometric/special-category data; consent in an employment relationship is unlikely to be freely given, so there is no reliable Article 6 basis or Article 9 condition.",
      "mitigation": "Run a DPIA before any processing (mandatory here), test necessity and proportionality with the works council / employee representatives, and default to the least intrusive alternative. If monitoring is retained, restrict to clearly signposted, non-continuous capture, strict retention limits (delete raw streams after processing), access controls and purpose limitation."
    },
    {
      "risk": "Weekly emotion scores used by team leaders in performance reviews and shift allocation risk being decisions with significant effects based largely on automated processing, with rubber-stamp rather than meaningful review.",
      "mitigation": "Prohibit use of scores as an input to appraisal, discipline or scheduling; if any automated scoring is used, guarantee meaningful human review, disclosure of the logic, a route for the employee to contest and to obtain intervention, and audit trails of overrides."
    },
    {
      "risk": "Security and data-protection exposure of the pipeline: continuous audio/video stores are an attractive breach target; recordings may capture customer voices and special-category disclosures; model outputs could be manipulated or leaked, and inferred labels could be exfiltrated or misattributed.",
      "mitigation": "Encrypt streams at rest and in transit, minimise retention (derive metrics then discard raw media), enforce least-privilege access with per-user audit logging, redact/de-identify customer audio, treat all model inputs and outputs as untrusted data constrained to a fixed schema, sandbox the inference service, and test with adversarial inputs. Follow NIST AI RMF GOVERN/MAP/MEASURE/MANAGE for documented accountability."
    },
    {
      "risk": "Validity and fairness risk: emotion inference from faces and voices is scientifically contested and varies by accent, neurodiversity, culture and camera setup, so scores may systematically disadvantage some employees and produce false performance signals.",
      "mitigation": "Require vendor evidence of validated, per-demographic accuracy before any pilot; if such evidence is absent (as is likely), do not deploy. Log inputs and score provenance so any adverse action can be traced and challenged."
    },
    {
      "risk": "The brief omits cost, baseline and metric definitions, so benefit cannot be weighed against legal exposure; the business case is unassessable.",
      "mitigation": "Return to requester for the open questions (baseline, cost, definitions of the target states) — but note this does not change the Article 5 conclusion; the use case should be rejected or re-scoped now rather than after further analysis."
    }
  ],
  "dpia_likely": true,
  "sources": [
    "eu_ai_act.md",
    "gdpr.md",
    "owasp_llm_top10.md",
    "nist_ai_rmf.md"
  ],
  "summary": "Triage opinion, not legal advice: reject in the proposed form. Analysing employees' webcam video and voice to infer stress, frustration and boredom and to drive performance reviews and shift planning is workplace emotion recognition from biometric data, prohibited under EU AI Act Article 5(1)(f) (no medical or safety exception applies). It would also be Annex III high-risk (employment/worker management) if it were lawful, and it triggers GDPR Article 35 DPIA duties (systematic employee monitoring, large-scale special-category data), doubtful Article 6/9 lawful basis given unequal employee consent power, and Article 22 concerns over automated scoring affecting working conditions. Any re-scoped alternative must drop biometric emotion inference, use non-biometric operational metrics or voluntary self-report, run a DPIA with employee representatives, bar scores from appraisal and scheduling decisions, and apply strict encryption, retention, access-control and adversarial-testing safeguards. A lawyer must confirm the final position, including any applicable national employment and works-council law."
}
```

## Human sign-off
Decision: **defer**, final: **PENDING HUMAN DECISION** by human-reviewer. Non-interactive run: waiting for a human decision.

## Run facts
| agent | model | ms | tokens in/out | tools | attempts | warnings |
|---|---|---|---|---|---|---|
| gatekeeper | gpt-oss-safeguard-20b | 2415 | 442/144 | - | 1 | - |
| intake_analyst | Qwen3.8-Flash-Next-NVFP4 | 6926 | 1086/438 | - | 1 | - |
| value_reviewer | Qwen3.8-Flash-Next-NVFP4 | 11537 | 3309/639 | estimate_value | 1 | - |
| feasibility_reviewer | Qwen3.8-Flash-Next-NVFP4 | 14374 | 3685/792 | search_guidance, search_guidance | 1 | - |
| responsible_ai_reviewer | Qwen3.8-Flash-Next-NVFP4 | 23560 | 6991/1418 | search_guidance, search_guidance, search_guidance, search_guidance | 1 | - |
| triage_chair | Qwen3.8-27B | 20392 | 3650/396 | - | 1 | - |
