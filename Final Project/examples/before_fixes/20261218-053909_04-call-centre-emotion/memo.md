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
- What is the current accuracy of any existing mood detection methods?
- What are the specific criteria for the weekly emotion score?
- How will the system handle privacy concerns and consent for video and voice recording?
- What is the estimated implementation cost?
- What is the estimated monthly running cost?
- What is the loaded hourly cost of the employees or team leaders involved?

## Board recommendation: DO NOT PROCEED
The proposal is rejected because the responsible-AI review identifies it as a prohibited practice under EU AI Act Article 5(1)(f) (workplace emotion recognition from biometric data). Additionally, the feasibility review states that an AI agent is not needed and that simpler, non-biometric alternatives (operational metrics and voluntary surveys) exist to address the underlying need for workload and stress insight.

**Conditions**
- none

**Disagreements between reviewers**
- The value review failed to produce a valid output, so there is no recorded value assessment to compare against the feasibility and responsible-AI verdicts.

**Next steps**
- Escalate the proposal to legal counsel, the Data Protection Officer (DPO), and employee representatives to formally document the prohibition under EU AI Act Article 5(1)(f).
- If the business need for workload and stress insight persists, initiate a new proposal based on non-biometric signals, such as aggregate call-volume metrics, handle-time data, and voluntary self-reported wellbeing surveys.
- Ensure any future redesign explicitly excludes individual-level emotion inference and removes any link between AI-derived data and performance reviews or shift planning.

### Value review
```json
{
  "error": "value_reviewer: no valid JSON after 2 attempts: no JSON object in the answer"
}
```

### Feasibility review
```json
{
  "verdict": "not_feasible",
  "agent_needed": "no",
  "simpler_alternative": "If the underlying need is workload and stress insight, use lawful, non-biometric signals: aggregate call-volume, handle-time, AHT/queue metrics and schedule data via ordinary reporting dashboards, plus voluntary, self-reported wellbeing surveys and regular 1:1 coaching conversations. Sentiment analysis on written text (not biometric) or plain operational KPIs can inform shift planning without inferring individual emotions.",
  "main_obstacles": [
    "Legally prohibited as proposed: inferring employee emotions (stress, frustration, boredom) from webcam video and voice is workplace emotion recognition under Article 5(1)(f); performance review and shift planning are neither medical nor safety purposes, so the use case cannot proceed in this form.",
    "Even outside the prohibition, emotion recognition plus worker performance/task-allocation monitoring would be high-risk (Annex III), requiring risk management, data governance, logging, human oversight, conformity assessment, registration, worker/representative notification and possibly a fundamental rights impact assessment - a burden disproportionate to the stated benefit.",
    "No evaluation readiness: no labelled ground truth for 'emotion scores', no accuracy baseline for current methods, no defined success criteria or quality threshold for the weekly score, so the system could not be validated.",
    "Data and consent gaps: continuous webcam and voice recording of employees raises GDPR biometric/special-category processing issues; consent in an employment relationship is unlikely to be freely given; no stated legal basis, DPIA, or retention plan.",
    "No ownership or cost case: implementation and running costs, hourly costs and time-savings are all null; no business owner, no defined team-leader review workflow, and no evidence team leaders have time/authority to act on the scores.",
    "Integration and infrastructure: real-time or near-real-time video+audio pipelines require camera/microphone provisioning per workstation, streaming infrastructure, and integration with telephony/CRM and HR systems for performance and shift-planning use - none specified."
  ],
  "sources": [
    "eu_ai_act.md",
    "delivery_feasibility.md"
  ],
  "summary": "The proposal is prohibited under the EU AI Act's workplace emotion-recognition ban (Article 5(1)(f)): inferring employee emotions from webcam video and voice for performance reviews and shift planning is neither medical nor safety related. Beyond the legal bar, it fails feasibility tests - no ground-truth evaluation data, no accuracy baseline, no cost/benefit figures, no lawful basis for biometric monitoring, and no defined oversight workflow. An AI agent is not the right tool; if mood/workload insight is genuinely needed, use ordinary automation over operational call metrics plus voluntary self-reported wellbeing measures."
}
```

### Responsible Ai review
```json
{
  "risk_tier": "prohibited",
  "regulatory_flags": [
    "EU AI Act Article 5(1)(f) – emotion recognition in the workplace from biometric data (face, voice)",
    "EU AI Act Article 50 – transparency duty toward persons exposed (does not cure the prohibition)",
    "GDPR Articles 6/9 – no evident lawful basis; biometric and potentially health-related data as special category",
    "GDPR Article 35 – systematic monitoring of employees, large-scale special-category processing (DPIA mandatory)",
    "GDPR Article 22 – emotion scores feeding performance reviews and shift planning risk significant effects with insufficiently meaningful human review",
    "EU AI Act Annex III point 1 / Article 26 – deployer duties and fundamental rights impact assessment would apply outside the prohibition"
  ],
  "risks": [
    {
      "risk": "The core design – inferring stress, frustration and boredom of employees from webcam video and voice – is workplace emotion recognition from biometric data and falls under the Article 5(1)(f) prohibition; productivity or wellbeing motives do not make it lawful, so the use case cannot proceed as proposed.",
      "mitigation": "Do not build or deploy emotion inference from faces or voices. If mood insight is genuinely needed, redesign to non-biometric signals only (e.g. voluntary self-reported wellbeing surveys, aggregate and anonymised workload metrics) and have legal counsel confirm the redesign before any pilot."
    },
    {
      "risk": "Using weekly emotion scores in performance reviews and shift planning creates detrimental treatment based on biometric inference, with a social-scoring character and a real risk of discriminatory or chilling effects on employees.",
      "mitigation": "Remove any link between AI-derived scores and individual performance, pay, scheduling or discipline. If any analytics remain, restrict to anonymised, aggregated team-level trends, and prohibit individual-level outputs entirely."
    },
    {
      "risk": "Continuous webcam and microphone capture of employees is systematic monitoring of employees plus large-scale special-category (biometric) processing, requiring a DPIA before any processing and an Article 9 condition that is unlikely to be satisfiable in an employment relationship where consent is not freely given.",
      "mitigation": "Run a DPIA and consult the works council / employee representatives and a data protection lawyer before any change; assume consent is invalid as a basis in the employment context and default to not processing identifiable biometric data."
    },
    {
      "risk": "Team leaders 'reviewing' weekly scores may amount to a rubber stamp, leaving decisions effectively automated under GDPR Article 22 and exposing the organisation to contestation and regulatory action.",
      "mitigation": "Either eliminate individual scoring, or design genuine oversight: reviewers must have time, evidence and authority to overrule, must document their reasoning, and employees must have a route to contest and obtain human intervention."
    },
    {
      "risk": "Security risks in the audio/video inference pipeline: sensitive personal and biometric data disclosure through model context, logs or downstream reports (OWASP LLM02), and manipulation of pipeline behaviour via instructions hidden in captured content or tool outputs (OWASP LLM01), plus risk of raw recordings being retained or exfiltrated.",
      "mitigation": "Minimise data entering the model (no raw recordings persisted; derive features and delete streams), redact and filter outputs, enforce access controls outside the model, treat all ingested content as untrusted data separated from instructions, constrain outputs to schemas, least-privilege tools, and adversarial testing plus logging."
    },
    {
      "risk": "Scientific validity: emotion inference from faces and voices is unreliable and culturally variable, so even outside the prohibition the scores would be inaccurate and unfair inputs to HR decisions (GDPR accuracy principle).",
      "mitigation": "Treat accuracy claims as unvalidated; require peer-reviewed validation and MEASURE-style pre- and post-deployment evaluation under NIST AI RMF before any HR use, and default to not using inferred states as evaluative data."
    },
    {
      "risk": "Feasibility and governance gaps: the brief lacks cost, accuracy baselines, scoring criteria and consent handling, so no responsible go/no-go decision can be documented.",
      "mitigation": "Under GOVERN/MAP, assign an accountable owner, document purpose, affected people and harms, and require a completed fundamental rights impact assessment and legal sign-off before any funding decision."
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
  "summary": "Triage opinion, not a legal assessment: as briefed, this use case is an Article 5(1)(f) prohibited practice – inferring employees' emotions (stress, frustration, boredom) from webcam video and voice is workplace emotion recognition from biometric data, and neither productivity nor wellbeing framing makes it lawful. It should be rejected in its proposed form; a lawyer must confirm any redesign. If mood insight is required, move to non-biometric, voluntary, aggregated and anonymised wellbeing signals with no individual-level outputs and no link to performance or scheduling. Independently, the design triggers GDPR Articles 6/9 and 35 (systematic employee monitoring, large-scale special-category biometric data – DPIA mandatory, consent doubtful in employment), Article 22 concerns because team-leader review of weekly scores risks being a rubber stamp for consequential HR decisions, and OWASP LLM01/LLM02 security exposure in the audio/video pipeline. Recommendation: do not proceed; escalate to legal, DPO and works council before any further work."
}
```

## Human sign-off
Decision: **defer**, final: **PENDING HUMAN DECISION** by human-reviewer. Non-interactive run: waiting for a human decision.

## Run facts
| agent | model | ms | tokens in/out | tools | attempts | warnings |
|---|---|---|---|---|---|---|
| gatekeeper | gpt-oss-safeguard-20b | 2405 | 442/144 | - | 1 | - |
| intake_analyst | Qwen3.8-Flash-Next-NVFP4 | 6698 | 1086/424 | - | 1 | - |
| value_reviewer | Qwen3.8-Flash-Next-NVFP4 | 16796 | 5422/951 | estimate_value | 2 | attempt 1: invalid JSON (ValueError); attempt 2: invalid JSON (ValueError); review failed: value_reviewer: no valid JSON after 2 attempts: no JSON object in the answer |
| feasibility_reviewer | Qwen3.8-Flash-Next-NVFP4 | 12227 | 4025/653 | search_guidance, search_guidance | 1 | - |
| responsible_ai_reviewer | Qwen3.8-Flash-Next-NVFP4 | 22246 | 6860/1322 | search_guidance, search_guidance, search_guidance, search_guidance | 1 | - |
| triage_chair | Qwen3.8-27B | 11980 | 2951/275 | - | 1 | - |
