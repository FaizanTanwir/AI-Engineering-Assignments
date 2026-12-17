# OWASP Top 10 for LLM Applications (2025): study notes
Source: https://genai.owasp.org/llm-top-10/

## LLM01 Prompt injection
Instructions hidden in user input or in content the model reads (web pages, emails, documents, tool results) override the system's instructions. Indirect injection is the main risk for agents that read external content. Mitigations: treat retrieved and user content as data, separate it clearly from instructions, constrain outputs to schemas, give tools least privilege, require human approval for consequential actions, and test with adversarial inputs.

## LLM02 Sensitive information disclosure
The model reveals personal data, credentials or confidential business data from its context, training data or tools. Mitigations: minimise what enters the context, redact before sending, filter outputs, and enforce access control outside the model.

## LLM03 Supply chain
Compromised models, packages, plugins, MCP servers or datasets. Mitigations: pin versions, use trusted sources, review third-party components.

## LLM04 Data and model poisoning
Manipulated training, fine-tuning or retrieval data changes behaviour or plants backdoors. Mitigations: provenance checks on documents added to retrieval indexes, controlled ingestion, monitoring for anomalies.

## LLM05 Improper output handling
Model output passed unchecked into code, SQL, HTML or shell commands. Mitigations: validate outputs against schemas and encode them for the target system.

## LLM06 Excessive agency
An agent has more tools, permissions or autonomy than its task needs, so a mistake or an injection causes real damage. Mitigations: least-privilege tools, read-only by default, human approval before irreversible actions.

## LLM07 System prompt leakage
Instructions or secrets placed in the system prompt are revealed. Never put credentials or access rules in prompts; enforce them in code.

## LLM08 Vector and embedding weaknesses
Retrieval indexes that ignore permissions, mix tenants, or can be poisoned. Mitigations: permission-aware retrieval and controlled ingestion.

## LLM09 Misinformation
Hallucinated facts, citations or numbers presented with confidence. Mitigations: grounding in retrieved sources, citations that are checked, deterministic tools for calculations, human review.

## LLM10 Unbounded consumption
Uncontrolled input size, loops or call volume cause cost and denial of service. Mitigations: input limits, iteration caps, rate limits, budgets per run.
