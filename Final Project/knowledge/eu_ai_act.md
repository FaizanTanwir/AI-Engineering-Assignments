# EU AI Act (Regulation (EU) 2024/1689): study notes for triage, not legal advice
Source: https://eur-lex.europa.eu/eli/reg/2024/1689/oj

## Risk-based structure
The Act sorts AI systems into four groups: prohibited practices (Article 5), high-risk systems (Article 6 with Annexes I and III), systems with transparency duties (Article 50), and minimal-risk systems with no specific obligations. Most internal productivity tools that draft, summarise or classify content for a person to review are minimal risk. Obligations and application dates are phased; check the current timeline before relying on a date.

## Prohibited practices (Article 5)
Not allowed in the EU: manipulative or deceptive techniques that materially distort behaviour and cause significant harm; exploiting vulnerabilities due to age, disability or social or economic situation; social scoring that leads to detrimental treatment; predicting the risk that a person commits a crime based solely on profiling or personality traits; untargeted scraping of facial images to build facial recognition databases; emotion recognition in the workplace and in education institutions, except for medical or safety reasons; biometric categorisation that infers race, political opinions, trade union membership, religious beliefs or sexual orientation; real-time remote biometric identification in public spaces for law enforcement, apart from narrow exceptions. A use case in this group cannot go ahead in its proposed form.

## Emotion recognition at work
Inferring the emotions or intentions of employees, such as anger, sadness, satisfaction or embarrassment, from biometric data such as faces, voices or body signals falls under the workplace emotion-recognition prohibition (Article 5(1)(f)), unless the purpose is medical or safety related. Analysing the voices of call-centre agents for emotions is therefore prohibited, and wellbeing or productivity motives do not make it lawful. Outside the prohibition, but not free of rules: physical states such as fatigue or pain are not emotions; sentiment inferred from written text alone is not biometric; and analysing customers' emotions is not workplace emotion recognition, although emotion recognition systems are high-risk (Annex III point 1) and need transparency towards the people exposed (Article 50).

## High-risk areas (Article 6 and Annex III)
High-risk when used for: remote biometric identification, biometric categorisation and emotion recognition; safety components of critical infrastructure; education (admission, grading, proctoring); employment and workers management (recruitment and CV screening, promotion and termination decisions, allocating tasks based on behaviour or personal traits, monitoring and evaluating worker performance); access to essential private and public services (creditworthiness of natural persons, eligibility for public benefits, life and health insurance pricing, emergency call triage); law enforcement; migration and border control; administration of justice and democratic processes.

## When an Annex III system is not high-risk (Article 6(3))
A system in an Annex III area may fall outside the high-risk group when it only performs a narrow procedural task, improves the result of a completed human activity, detects patterns without replacing human assessment, or performs a preparatory task. A system that profiles natural persons is always high-risk.

## Obligations for high-risk systems
Providers need risk management, data governance, technical documentation, automatic logging, transparency towards deployers, human oversight, and accuracy, robustness and cybersecurity measures, followed by conformity assessment and registration. Deployers must use the system as instructed, assign competent human oversight, monitor operation, keep logs, and inform workers and their representatives before using a high-risk system at the workplace. Some deployers must carry out a fundamental rights impact assessment.

## Transparency duties (Article 50)
People must be told when they interact with an AI system, unless it is obvious. AI-generated or manipulated content such as deepfakes must be disclosed or marked. Deployers of emotion recognition or biometric categorisation systems must inform the people exposed to them.
