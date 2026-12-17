# Delivery feasibility: practical notes for reviewing AI use cases
Source: own notes, drawing on https://www.anthropic.com/engineering/building-effective-agents and the NIST AI RMF

## When an AI agent is the wrong tool
If the task can be written as a fixed rule on structured data, such as sending a reminder when a value crosses a threshold, copying a field between systems or routing by a known code, build ordinary automation or a workflow instead of an AI agent. Use a language model only where the task needs language understanding or judgement over unstructured content. Start with the simplest design that works and add autonomy only when it pays off.

## Data readiness
Check that the data exists, that it can be reached through an approved interface (API or connector, not screen scraping), that its quality is known, that permissions allow the intended use, and that there are examples with known correct answers for testing. Missing or inaccessible data is the most common reason AI projects stall.

## Integration effort
Each system the solution must read from adds effort and risk; each system it must write to adds more, because writes to a system of record need validation and usually a human approval step. Count the systems and say which ones need write access.

## Human oversight design
Decide what the AI drafts and what a person approves. Consequential or irreversible actions (payments, messages to customers, decisions about people) need human approval. The reviewer must have the time, information and authority to overrule the AI.

## Evaluation readiness
A use case is ready to build only if success can be measured: a test set of realistic cases with expected outcomes, a quality threshold, and a plan to monitor errors after launch. Without these, the project cannot show it works.

## Common obstacles
Unclear ownership, no access to the data, users who were not involved, expectations of full automation where accuracy is not high enough, and hidden running costs of model calls at high volume.
