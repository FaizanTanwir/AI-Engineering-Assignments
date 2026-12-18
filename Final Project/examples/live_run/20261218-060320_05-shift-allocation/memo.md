# Triage memo: AI-driven warehouse shift allocation

Source: `data/proposals\05_shift_allocation.md` | Path: **triaged** | Gate: allow (none)

## Brief
**Problem:** Supervisors currently spend approximately 6 hours per week manually planning shifts and allocating overtime.
**AI role:** Rank 120 warehouse workers by productivity metrics (picks per hour, error rate, idle time) and automatically allocate the best shifts and overtime to top performers.
**Users:** Warehouse supervisors and warehouse workers
**Human oversight:** Not specified in the proposal.
**Personal data:** yes

**Open questions**
- How many minutes or hours per week would the AI save compared to the current 6 hours?
- What is the loaded hourly cost of the supervisors performing this task?
- What are the estimated implementation and monthly running costs?
- What is the volume of shift allocation decisions (cases) per month?
- What human oversight or approval process is required before shifts are finalized?
- How are ties or edge cases in productivity rankings handled?

## Board recommendation: DO NOT PROCEED
The feasibility review explicitly states that an AI agent is not needed and that a simpler, deterministic rules-based alternative exists for ranking workers and allocating shifts. This triggers the 'do_not_proceed' decision rule. Additionally, the responsible AI review identifies the use case as high-risk under the EU AI Act and GDPR, with critical missing mitigations such as human oversight and a DPIA, which would independently warrant a 'refine_and_resubmit' if the feasibility rule did not apply.

**Conditions**
- none

**Disagreements between reviewers**
- The value review suggests the proposal should be returned for missing data and design, implying a path to proceed if data is provided, whereas the feasibility review concludes the proposed AI approach is fundamentally the wrong tool and should not proceed as an AI agent.
- The responsible AI review focuses on high-risk regulatory compliance and mitigation requirements, while the feasibility review focuses on the technical inappropriateness of using an AI agent for a deterministic task.

**Next steps**
- Re-scope the project to a deterministic rules-based shift and overtime allocation tool that ranks workers using transparent scoring formulas and applies hard constraints.
- Ensure the new design includes a mandatory human approval step where a named supervisor reviews and signs off on the weekly roster before publication.
- Conduct a Data Protection Impact Assessment (DPIA) and consult with works council/union representatives regarding the use of scanner telemetry for performance evaluation and task allocation.
- Define fairness metrics and guardrails to prevent discrimination against workers with disabilities, caring responsibilities, or part-time status, and to mitigate gaming of productivity metrics.

### Value review
```json
{
  "verdict": "insufficient_data",
  "annual_value_eur": null,
  "payback_months": null,
  "assumptions": [
    "hourly_cost_eur was null in the brief, so the default 50 EUR/hour was used for an illustrative sizing only",
    "monthly_cases and minutes_saved_per_case are null in the brief; an illustrative run (4 weekly planning cycles/month, full 360 minutes saved per cycle) yields ~10,080 EUR/year gross at 0.7 adoption, but this is not a basis for a verdict",
    "adoption_rate 0.7 used (default; brief gives no adoption evidence)",
    "implementation_cost_eur and monthly_running_cost_eur are null, so they were treated as 0 and payback cannot be computed",
    "The brief's '6 hours per week' is total current effort, not the minutes saved per case, which is what the model requires"
  ],
  "summary": "Verdict is insufficient_data: the brief leaves monthly_cases, minutes_saved_per_case, hourly_cost_eur, implementation_cost_eur and monthly_running_cost_eur all null, so no defensible value or payback can be reported. The proposer must supply: (1) how many shift/overtime allocation decisions occur per month (or how many supervisors/sites plan weekly), (2) minutes actually saved per planning cycle versus the current 6 hours, (3) the loaded hourly cost of the supervisors, (4) one-off implementation cost, and (5) monthly running cost (model, hosting, support, integration with scanner data and the WFM/scheduling system). For scale only, an illustrative calculation at 4 weekly cycles/month, 360 minutes saved per cycle, 50 EUR/hour and 0.70 adoption gives about 16.8 hours saved per month and roughly 10,080 EUR of gross annual value, with payback not computable because build and running costs are unknown; treat this as a placeholder, not a recommendation. Non-time benefits worth naming without figures: faster and more consistent shift/overtime allocation, reduced supervisor bias and disputes over overtime fairness, better matching of high performers to peak demand (throughput and error-rate improvements), and audit-trail/risk-reduction benefits from documented allocation rules. Significant caveats that affect value and feasibility: the system processes personal performance data of 120 named workers and ranks them, which raises GDPR proportionality, transparency and works-council/consultation obligations; no human oversight or approval step is specified, yet final shift sign-off is legally and operationally required; and ranking-driven overtime allocation risks morale, gaming of scanner metrics and discrimination claims, which could erode or negate the modelled savings. Recommend returning the brief for the missing figures plus an oversight and data-protection design before re-scoring."
}
```

### Feasibility review
```json
{
  "verdict": "not_feasible",
  "agent_needed": "no",
  "simpler_alternative": "A deterministic rules-based shift and overtime allocation tool: rank workers by the existing scanner metrics with a transparent, agreed scoring formula, apply hard constraints (contracts, availability, rest rules, seniority/union agreements, fairness caps), and present a ranked shortlist for supervisor approval inside the existing WFM/scheduling system. No language model or autonomous agent is needed — the task is fixed-rule ranking and constraint satisfaction over structured data.",
  "main_obstacles": [
    "No AI/agent capability is required: ranking 120 workers on three numeric fields and applying scheduling rules is ordinary automation on structured data.",
    "Write access to the scheduling/workforce-management system of record is unspecified; publishing shifts and overtime needs validation plus a human approval step, and no integration or ownership is named.",
    "Data readiness unproven: scanner logs are assumed to exist via an approved API/connector, but quality, coverage (roles, absences, part-time contracts, cross-training) and permissions for using them for allocation decisions are unknown; scanner productivity data may be covered by works-council/monitoring restrictions.",
    "No evaluation data or success metric: no test set of past weeks with known-good rosters, no accuracy or fairness threshold, and no defined tie-break/edge-case handling.",
    "Business case is empty: monthly cases, minutes saved, loaded hourly cost, implementation and running costs are all null, so the 6 hours/week saving cannot be turned into a value estimate against build and run cost.",
    "Human oversight is 'not specified' while the system allocates tasks and rewards (overtime) to monitored workers — a workplace worker-management/monitoring use that requires assigned competent oversight, worker/representative information and a reviewable approval step before shifts are finalised.",
    "Single-metric ranking risks perverse incentives (error rate vs speed trade-offs, gaming idle-time measures) and discrimination/fairness disputes; no owner is named to arbitrate the scoring formula or appeals."
  ],
  "sources": [
    "delivery_feasibility.md",
    "eu_ai_act.md",
    "owasp_llm_top10.md"
  ],
  "summary": "The pain point is real (about 6 supervisor hours per week) but the proposed job — rank 120 workers on three numeric scanner metrics and assign shifts and overtime — is deterministic ranking plus constraint solving, so an AI agent is the wrong tool; a rules-based scheduler with supervisor approval is the right build. Feasibility as scoped is not established: no scheduling-system write access or owner is identified, data access/quality and permitted-use of monitoring data are unverified, there is no evaluation set or tie-break logic, all cost and volume fields are null, and human oversight is undefined for a worker-monitoring and task-allocation system that carries workplace obligations (competent oversight, worker/representative information, logging). Recommended path: descope to a transparent scoring-and-shortlist tool with mandatory supervisor sign-off, confirm WFM integration and works-council approval, and define measurable success criteria before any build."
}
```

### Responsible Ai review
```json
{
  "risk_tier": "high",
  "regulatory_flags": [
    "EU AI Act Annex III (employment and workers management: monitoring/evaluating worker performance, allocating tasks based on behaviour or performance)",
    "EU AI Act Art. 6(3) derogation unlikely: system profiles natural persons and replaces human assessment",
    "EU AI Act high-risk deployer duties: human oversight, logging, monitoring, prior information to workers and their representatives, possible fundamental rights impact assessment",
    "GDPR Art. 22 (solely automated decisions with significant effects on shifts/overtime income)",
    "GDPR Art. 35 DPIA (systematic monitoring of employees plus evaluation/profiling)",
    "GDPR lawful basis, purpose limitation, data minimisation and transparency for scanner telemetry",
    "EU AI Act Art. 50 transparency where any interaction/disclosure duties arise"
  ],
  "risks": [
    {
      "risk": "Ranking and automatically allocating shifts and overtime based on scanner-derived productivity metrics is worker monitoring and evaluation plus task allocation, making the system high-risk under Annex III (employment/workers management); profiling means the Art. 6(3) carve-out does not apply.",
      "mitigation": "Register and run the full high-risk control set before go-live: documented risk management, data governance, technical documentation, automatic logging, accuracy/robustness testing, conformity/registration checks, and a pre-deployment briefing to workers and their union/works council representatives."
    },
    {
      "risk": "Fully automatic allocation with no specified oversight risks GDPR Art. 22 solely-automated decisions affecting workers' income and working conditions, with no route to contest.",
      "mitigation": "Make the AI a recommender only: a named supervisor with authority and time must review and approve every weekly roster before publication, with a documented override log, a worker appeal route, and a stated right to human intervention and to express a point of view."
    },
    {
      "risk": "Continuous scanner telemetry (picks/hour, error rate, idle time) is systematic monitoring and extensive evaluation of employees, triggering a mandatory DPIA and likely lawful-basis and proportionality problems (performance data used for scheduling rewards).",
      "mitigation": "Run a DPIA before processing starts; define retention limits and aggregation (e.g. weekly team-level averages rather than raw per-person traces), document necessity and proportionality, and confirm the legal basis with employment-law and data-protection counsel."
    },
    {
      "risk": "Metric bias and proxy discrimination: picks/hour and idle time disadvantage workers with disabilities, caring responsibilities, part-time or restricted-duty status, and workers on slower zones or equipment, entrenching existing inequity in shift and overtime access.",
      "mitigation": "Run a fairness/disparate-impact test on the ranking by protected characteristic and contract type before deployment, normalise metrics by zone/equipment/tenure, add reasonable-adjustment exclusions, and monitor outcome distributions quarterly with worker-representative review."
    },
    {
      "risk": "Feedback loop and gaming: overtime concentrated on top performers inflates their measured productivity, while error-rate and idle-time pressure encourages unsafe pace, speed-over-quality behaviour and stress-related harm.",
      "mitigation": "Include safety and quality guardrails (error-rate floors, maximum consecutive overtime, rest-period enforcement), cap how much past ranking drives future allocation, and monitor health-and-safety indicators alongside productivity."
    },
    {
      "risk": "Opacity of the ranking plus missing oversight and edge-case handling (open questions) means workers cannot understand or challenge why they received fewer shifts, and supervisors may rubber-stamp output.",
      "mitigation": "Publish per-worker explanation of the inputs and weights used, provide a per-decision audit trail, define tie-break and edge-case rules explicitly, and train supervisors on failure modes with an explicit instruction that approval requires checking the underlying data."
    },
    {
      "risk": "If an LLM component generates roster text, justifications or answers to worker queries, it is exposed to prompt injection via free-text inputs (absence notes, shift-swap requests, ticket comments) and to insecure output handling into the rostering/WFM system.",
      "mitigation": "Treat all retrieved and free-text content as data separated from instructions, constrain outputs to a validated schema encoded for the rostering system, give the integration least-privilege write access, require human approval for any change to a published roster, and test with adversarial inputs; never place credentials or access rules in prompts."
    },
    {
      "risk": "Misinformation/hallucination risk if the model narrates reasons or numbers (e.g. invented productivity figures) that supervisors accept as fact.",
      "mitigation": "Compute all metrics deterministically from scanner data, have the model only summarise checked values with citations to the underlying records, and require human review of any generated justification before it reaches a worker."
    }
  ],
  "dpia_likely": true,
  "sources": [
    "eu_ai_act.md",
    "gdpr.md",
    "owasp_llm_top10.md",
    "delivery_feasibility.md"
  ],
  "summary": "This is a high-risk use case under the EU AI Act: ranking 120 warehouse workers on scanner-derived productivity and automatically allocating shifts and overtime is worker performance monitoring/evaluation and task allocation in the employment area (Annex III), and because it profiles natural persons the Art. 6(3) narrow-task exemption is unavailable. Combined with no specified human oversight, it also raises GDPR Art. 22 concerns (automated decisions affecting income and working conditions) and makes a DPIA effectively mandatory given systematic monitoring of employees. Feasibility aside, the proposal is not deployable as written: it needs human approval of every roster with real authority to override, worker and representative notification, logging, an appeal route, fairness testing for disability/caring/part-time proxies, safety guardrails against pace pressure, deterministic metric computation, and prompt-injection/schema hardening for any LLM layer. Feasibility data (cases per month, time saved, costs) is missing, so the value case cannot be assessed. This is a triage opinion, not a legal assessment: employment-law and data-protection counsel must confirm the tier, the lawful basis and the Art. 22 design before any build."
}
```

## Human sign-off
Decision: **defer**, final: **PENDING HUMAN DECISION** by human-reviewer. Non-interactive run: waiting for a human decision.

## Run facts
| agent | model | ms | tokens in/out | tools | attempts | warnings |
|---|---|---|---|---|---|---|
| gatekeeper | gpt-oss-safeguard-20b | 1800 | 442/91 | - | 1 | - |
| intake_analyst | Qwen3.8-Flash-Next-NVFP4 | 7828 | 1084/386 | - | 1 | - |
| value_reviewer | Qwen3.8-Flash-Next-NVFP4 | 12379 | 3157/670 | estimate_value | 1 | - |
| feasibility_reviewer | Qwen3.8-Flash-Next-NVFP4 | 15046 | 5721/809 | search_guidance, search_guidance, search_guidance | 1 | - |
| responsible_ai_reviewer | Qwen3.8-Flash-Next-NVFP4 | 25578 | 6540/1545 | search_guidance, search_guidance, search_guidance, search_guidance | 1 | - |
| triage_chair | Qwen3.8-27B | 7797 | 3679/364 | - | 1 | - |
