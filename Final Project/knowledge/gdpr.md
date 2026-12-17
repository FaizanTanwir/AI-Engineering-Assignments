# GDPR: study notes for AI use cases, not legal advice
Source: https://eur-lex.europa.eu/eli/reg/2016/679/oj

## Principles (Article 5)
Personal data must be processed lawfully, fairly and transparently; collected for specified purposes and not reused for incompatible ones (purpose limitation); limited to what is necessary (data minimisation); accurate; kept no longer than needed (storage limitation); protected with appropriate security (integrity and confidentiality). The controller must be able to demonstrate compliance (accountability).

## Lawful basis and special categories (Articles 6 and 9)
Every processing operation needs a lawful basis such as contract, legal obligation or legitimate interests. Special categories (health, genetic data, biometric data used to identify a person, racial or ethnic origin, political opinions, religious or philosophical beliefs, trade union membership, sex life or sexual orientation) are prohibited unless an Article 9 condition applies. Using customer or employee data to train or prompt a model is a new purpose that needs its own assessment.

## Automated decisions (Article 22)
People have the right not to be subject to a decision based solely on automated processing that produces legal or similarly significant effects, such as refusing credit or rejecting a job applicant. Where such decisions are allowed, safeguards include the right to obtain human intervention, to express a point of view and to contest the decision. A meaningful human review, not a rubber stamp, keeps a system out of this category.

## Data protection impact assessment (Article 35)
A DPIA is required when processing is likely to result in a high risk: systematic and extensive evaluation or profiling with significant effects, large-scale processing of special categories, systematic monitoring of public areas, and typically systematic monitoring of employees or innovative technology applied to personal data. Run the DPIA before processing starts.

## Vendors and transfers (Articles 28 and 44 onwards)
A model or cloud provider that processes personal data for the organisation is a processor and needs a data processing agreement. Sending personal data to a provider outside the EU/EEA is an international transfer that needs an adequacy decision or other safeguard. Prefer EU-hosted model deployments for personal data.

## Data protection by design (Article 25)
Build minimisation in: redact or pseudonymise personal data before it reaches a model, restrict who can see outputs, and set retention limits for prompts, outputs and logs.
