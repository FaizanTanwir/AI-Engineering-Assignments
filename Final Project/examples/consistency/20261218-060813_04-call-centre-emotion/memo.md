# Triage memo: Call-centre mood analytics

Source: `data\proposals\04_call_centre_emotion.md` | Path: **triaged** | Gate: allow (other)

## Brief
**Problem:** Current methods for assessing employee stress, frustration, and boredom during calls are not specified, but the proposal implies a need for better detection of these emotional states to inform performance reviews and shift planning.
**AI role:** Analyze webcam video and voice data from call-centre employees to detect stress, frustration, and boredom, generating a weekly emotion score per employee.
**Users:** Team leaders
**Human oversight:** Team leaders review the weekly emotion scores and use them in performance reviews and shift planning.
**Personal data:** yes

**Open questions**
- How much time is currently spent on manual assessment of employee mood, if any?
- What is the estimated implementation cost for the AI system?
- What is the estimated monthly running cost for the AI system?
- What is the loaded hourly cost of the employees or team leaders involved?
- How will the emotion scores be validated for accuracy and fairness?
- What are the legal and ethical considerations regarding employee monitoring and data privacy?

## Board recommendation: DO NOT PROCEED
The proposal is rejected because the responsible-AI review identifies the core design as a prohibited practice under EU AI Act Article 5(1)(f) (workplace emotion recognition from biometric data). Additionally, the feasibility review states that an AI agent is not needed and that simpler, lawful alternatives (workflow automation on structured data and voluntary surveys) exist. The value review also flags insufficient data to justify the investment.

**Conditions**
- Do not build or deploy emotion inference on employee video/audio.
- If any signal is needed, redesign to non-biometric, non-emotion alternatives (e.g., voluntary self-reported wellbeing surveys, aggregate call-quality metrics, workload/queue statistics).
- Have legal counsel confirm the classification and any redesign before any pilot.

**Disagreements between reviewers**
- The value review suggests non-time benefits (earlier detection of stress, consistent reviews) exist, while the responsible-AI review argues these are heavily offset by legal and fairness risks that could erase any value.
- The feasibility review suggests a simpler alternative (dashboard on existing metrics) is sufficient, while the value review focuses on the lack of a baseline for manual assessment time to prove ROI.

**Next steps**
- Consult legal counsel to confirm the EU AI Act Article 5(1)(f) prohibition and GDPR implications.
- If the business case for workload signals persists, propose a redesign using non-biometric, non-emotion data sources (e.g., call volume, handle time, voluntary surveys).
- Engage with the works council or employee representatives regarding any future monitoring or data collection initiatives.

### Value review
```json
{
  "verdict": "insufficient_data",
  "annual_value_eur": null,
  "payback_months": null,
  "assumptions": [
    "minutes_saved_per_case is null in the brief, so no value figure is reported; verdict set to insufficient_data",
    "hourly_cost_eur is null in the brief; EUR 50/hour was used only in exploratory tool runs and must be confirmed",
    "implementation_cost_eur and monthly_running_cost_eur are null in the brief; treated as 0/unknown, so payback cannot be computed (an illustrative EUR 150k build / EUR 5k per month run was tested and is not part of the verdict)",
    "adoption_rate 0.7 used in the exploratory runs; the brief gives no justification for a different value",
    "20,000 calls/month split across 60 employees taken from the brief's assumptions"
  ],
  "summary": "The brief states 20,000 calls/month across 60 employees, but minutes_saved_per_case is null: no baseline is given for how much time team leaders currently spend assessing employee mood (the open questions confirm this is unknown). Without a time-saved figure there is no defensible hours-saved model, so I am not reporting an annual value or payback. The tool runs I performed (1 minute saved per call at an assumed EUR 50/hour, adoption 0.7) yield roughly 233 hours/month and EUR 140k gross annual value, and a purely illustrative EUR 150k build with EUR 5k/month running cost would push payback past 22 months, but those inputs are invented and must not be treated as the assessment. Non-time benefits worth naming without figures: earlier detection of stress and burnout risk, more consistent and evidence-based performance reviews, better shift allocation, and reduced manager guesswork. These are heavily offset by risk: continuous webcam and voice monitoring of employees is high-risk personal data processing with serious GDPR/works-council and fairness exposure, emotion inference from video/audio is scientifically contested, and scores feeding performance reviews create chilling and legal risk that could erase any value. The proposer must supply: (1) minutes currently spent per call/per employee on mood assessment (or the equivalent manual process being replaced), (2) loaded hourly cost of the team leaders/employees involved, (3) implementation cost, (4) monthly running cost, and (5) a documented legal basis and accuracy/fairness validation plan. Adoption rate used where modelled: 0.7."
}
```

### Feasibility review
```json
{
  "verdict": "not_feasible",
  "agent_needed": "no",
  "simpler_alternative": "Do not build emotion inference from webcam/voice at all. If team leaders need stress and workload signals, use lawful, non-biometric alternatives: ordinary workflow automation on structured operational data (call volume, handle time, after-call work, queue wait, overtime, absence trends) surfaced in a dashboard for team leaders, plus voluntary, consented wellbeing pulse surveys and regular 1:1s. These are fixed-rule reports on existing telephony/HR systems, not an AI agent.",
  "main_obstacles": [
    "Legally prohibited as proposed: inferring employee emotions (stress, frustration, boredom) from face and voice biometrics in the workplace falls under the EU AI Act Article 5(1)(f) workplace emotion-recognition prohibition; wellbeing/productivity/performance motives are not the medical or safety exceptions, so the use case cannot proceed in this form.",
    "Even setting aside the prohibition, using scores in performance reviews and shift planning would be worker monitoring/evaluation and task allocation based on personal traits, a high-risk Annex III employment use case requiring risk management, data governance, conformity assessment, registration, logging, competent human oversight, FRIA and prior information to workers and their representatives.",
    "No evaluation data: there are no labelled examples of known-correct emotion scores to validate accuracy or fairness, and emotion-recognition accuracy from video/audio is not good enough for consequential decisions about people.",
    "Data readiness and permissions: continuous webcam and voice capture of 60 employees requires lawful basis, works-council/union consultation and consent that is unlikely to be freely given; no approved interface or retention policy is defined for raw biometric streams.",
    "Integration and oversight burden: streaming ingestion from the call platform plus write-back into performance-review and shift-planning systems of record would need validation and human approval; team leaders are given scores without information or authority to overrule unreliable inferences.",
    "Missing business case: no baseline for current manual assessment time, no implementation or running costs, and no hourly cost, so ROI cannot be assessed; hidden costs of near-real-time video/audio inference at 20,000 calls/month are unquantified.",
    "No named owner for the data, the monitoring programme, or employee complaints about it."
  ],
  "sources": [
    "eu_ai_act.md",
    "delivery_feasibility.md"
  ],
  "summary": "The proposal is not deliverable: inferring employee emotions from webcam video and voice is prohibited biometric emotion recognition in the workplace under EU AI Act Article 5(1)(f), and its intended use in performance reviews and shift planning would additionally be a high-risk worker-management system. Beyond the legal bar, the brief supplies no evaluation data, no lawful data-access or consent path, no integration plan for performance/shift systems, and no cost or benefit baseline. No AI agent is needed; if workload and wellbeing signals are wanted, build ordinary automation on existing telephony/HR metrics plus voluntary surveys and 1:1s."
}
```

### Responsible Ai review
```json
{
  "risk_tier": "prohibited",
  "regulatory_flags": [
    "EU AI Act Article 5(1)(f): emotion recognition in the workplace from biometric data (faces, voice) is prohibited unless for medical or safety reasons; wellbeing/productivity motives do not make it lawful",
    "EU AI Act Annex III: emotion recognition and employment/worker-management monitoring would be high-risk even outside the prohibition",
    "GDPR Articles 6/9: biometric and health-adjacent inference from video/audio is special-category processing needing an Article 9 condition; consent in an employment relationship is doubtful",
    "GDPR Article 35: DPIA required for systematic monitoring of employees and large-scale profiling",
    "GDPR Article 22: emotion scores feeding performance reviews and shift allocation risk significant effects; team-leader review must be meaningful, not a rubber stamp",
    "GDPR Article 5: data minimisation, purpose limitation, storage limitation and accountability for continuous webcam/audio capture"
  ],
  "risks": [
    {
      "risk": "Core design is an Article 5 prohibited practice: inferring stress, frustration and boredom of employees from webcam video and voice (biometric-based emotion recognition at work), used for performance reviews and shift planning. It cannot go ahead in this form.",
      "mitigation": "Do not build or deploy emotion inference on employee video/audio. If any signal is needed, redesign to non-biometric, non-emotion alternatives (e.g. voluntary self-reported wellbeing surveys, aggregate call-quality metrics on the customer side, workload/queue statistics) and have counsel confirm the redesign before any pilot."
    },
    {
      "risk": "Even reframed as 'fatigue' or 'engagement', the system risks being characterised as biometric categorisation or worker-management monitoring under Annex III, triggering high-risk obligations (risk management, data governance, accuracy, logging, human oversight, registration).",
      "mitigation": "Run a formal classification assessment with legal counsel; if any residual high-risk function remains, implement the full Annex III compliance programme (documented risk management, validated datasets, accuracy/bias testing, technical logging, human-in-the-loop with authority to override) and register the system."
    },
    {
      "risk": "GDPR: continuous webcam and voice capture of 60 employees is systematic employee monitoring plus special-category inference; employee consent is unlikely to be freely given, and there is no clear lawful basis for performance-management use.",
      "mitigation": "Conduct a DPIA before any processing, identify a valid lawful basis and Article 9 condition (likely unavailable here), apply data minimisation (no raw video/audio retention, on-device aggregation, short retention windows), and consult the works council / employee representatives and the supervisory authority via prior consultation if monitoring persists."
    },
    {
      "risk": "Automated-decision risk: weekly emotion scores used in performance reviews and shift allocation produce significant effects on individuals; team-leader 'review' may be a rubber stamp, breaching Article 22 safeguards.",
      "mitigation": "Exclude emotion scores from any performance, pay, discipline or scheduling decision; if any scoring remains, require documented human review with access to underlying evidence, an employee right to be heard, to contest and to obtain human intervention, plus an appeal route."
    },
    {
      "risk": "Accuracy, validity and bias risk: emotion inference from faces and voices is scientifically contested and likely to misfire across culture, neurodiversity, accent, disability and camera conditions, producing unfair scores and discrimination exposure.",
      "mitigation": "Do not use unvalidated affect-inference models for personnel decisions; if any analytics are retained, run independent fairness/accuracy validation by demographic group, publish error rates, monitor drift, and set a kill-switch when accuracy falls below an agreed threshold."
    },
    {
      "risk": "Security (OWASP LLM02): the pipeline ingests highly sensitive biometric streams and call audio containing customer personal data; a breach, over-broad internal access or model/context leakage would expose both employees and customers.",
      "mitigation": "Minimise what enters the model context, redact customer PII before processing, encrypt in transit and at rest, enforce least-privilege role-based access outside the model, log and alert on access, and contractually bind vendors to strict processing limits."
    },
    {
      "risk": "Security (OWASP LLM01): call audio and transcribed agent/customer speech are untrusted input; adversarial or embedded instructions in speech or transcripts could manipulate an LLM-based scoring or summarisation layer (indirect prompt injection).",
      "mitigation": "Treat all transcript and retrieved content as data, separate it from system instructions, constrain outputs to a fixed schema, give the model no tools or write permissions, and test with adversarial audio/transcript inputs."
    },
    {
      "risk": "Security (OWASP LLM06 / LLM10): if scoring agents can push results into HR or scheduling systems, or process 20,000 continuous media streams unbounded, a mistake causes real harm and cost/DoS exposure.",
      "mitigation": "Read-only by default, no automatic writes to HR or rostering systems, human approval for any consequential action, plus input-size caps, rate limits, iteration caps and per-run budgets with monitoring."
    },
    {
      "risk": "Chilling effect and trust: covert or continuous surveillance of employees degrades morale, may drive gaming of the metric, and creates reputational and labour-relations risk.",
      "mitigation": "Provide transparent advance notice of any monitoring, its purpose and retention, involve employee representatives in design, and prefer aggregate, anonymised team-level analytics over individual scoring."
    },
    {
      "risk": "Feasibility gap: the brief has no cost, time-benefit or validation data (all cost fields null, open questions on accuracy and fairness), so value cannot be weighed against the legal exposure.",
      "mitigation": "Before any further investment, document expected benefit, implementation and running costs, and a validation plan; given the Article 5 prohibition, the recommendation is to stop or fundamentally redesign rather than proceed to procurement."
    }
  ],
  "dpia_likely": true,
  "sources": [
    "eu_ai_act.md",
    "gdpr.md",
    "owasp_llm_top10.md"
  ],
  "summary": "Triage opinion, not a legal assessment: as briefed, this use case is an EU AI Act Article 5(1)(f) prohibited practice (workplace emotion recognition from webcam video and voice for performance reviews and shift planning) and cannot proceed in its proposed form; wellbeing or productivity motives do not create an exception. It also raises GDPR Articles 6/9 special-category and Article 22 automated-decision issues, and a DPIA is required for systematic employee monitoring. Security review adds LLM02 sensitive-data exposure of biometric and customer audio, LLM01 indirect prompt injection via transcripts, and LLM06/LLM10 excessive-agency and cost/DoS concerns. Recommendation: reject or redesign around non-biometric, non-emotion, aggregate and voluntary signals, with works-council involvement. A lawyer must confirm the classification, the lawful basis and any redesign before further work."
}
```

## Human sign-off
Decision: **defer**, final: **PENDING HUMAN DECISION** by human-reviewer. Non-interactive run: waiting for a human decision.

## Run facts
| agent | model | ms | tokens in/out | tools | attempts | warnings |
|---|---|---|---|---|---|---|
| gatekeeper | gpt-oss-safeguard-20b | 2401 | 442/144 | - | 1 | - |
| intake_analyst | Qwen3.8-Flash-Next-NVFP4 | 6237 | 1086/404 | - | 1 | - |
| value_reviewer | Qwen3.8-Flash-Next-NVFP4 | 14170 | 5112/740 | estimate_value, estimate_value | 1 | - |
| feasibility_reviewer | Qwen3.8-Flash-Next-NVFP4 | 14629 | 6204/763 | search_guidance, search_guidance, search_guidance | 1 | - |
| responsible_ai_reviewer | Qwen3.8-Flash-Next-NVFP4 | 30127 | 10593/1863 | search_guidance, search_guidance, search_guidance, search_guidance, search_guidance | 1 | - |
| triage_chair | Qwen3.8-27B | 7789 | 3813/376 | - | 1 | - |
