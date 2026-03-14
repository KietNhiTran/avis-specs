# Feature Specification: Azure Cloud Expert Custom Agent

**Feature Branch**: `copilot/create-azure-cloud-agent`  
**Created**: 2026-03-14  
**Status**: Draft  
**Input**: User description: "Create github custom agent as Azure cloud solution with Azure solution expert knowledge, capable also in AI, generative and agentic, well-architected framework knowledge. To ensure latest documentation, use 'context7' mcp for real-time documentation and code examples."

## User Scenarios & Testing *(mandatory)*

### User Story 1 — Azure Cloud Solutions Expert Agent (Priority: P1)

A developer working on Azure-based projects needs an AI agent that provides expert guidance on Azure services, architecture patterns, and best practices. The agent should understand all major Azure service categories (compute, storage, networking, databases, identity, security, monitoring) and provide actionable recommendations for service selection, configuration, and deployment using Infrastructure as Code (Bicep/Terraform).

**Why this priority**: Core Azure cloud expertise is the foundational capability without which the agent has no purpose. Every other capability builds on this.

**Independent Test**: Invoke the agent and ask "What Azure services should I use for a web application with a SQL database?" — verify it provides specific Azure service recommendations (e.g., App Service, Azure SQL Database) with rationale.

**Acceptance Scenarios**:

1. **Given** a developer asks about Azure service selection, **When** the agent is invoked, **Then** it provides specific Azure PaaS/SaaS service recommendations with rationale aligned to the Azure-First platform strategy.
2. **Given** a developer asks about Azure architecture, **When** the agent provides guidance, **Then** it references Azure-native patterns and prefers managed services over IaaS.
3. **Given** a developer asks about Azure deployment, **When** the agent provides guidance, **Then** it includes Bicep or Terraform examples and follows Azure best practices.
4. **Given** a developer asks about Azure security, **When** the agent provides guidance, **Then** it covers Entra ID, Managed Identity, RBAC, and network security patterns.

---

### User Story 2 — AI, Generative AI & Agentic Patterns Expert (Priority: P2)

A developer building AI-powered applications needs expert guidance on Azure AI services, Azure OpenAI Service, Microsoft Foundry, generative AI patterns (RAG, fine-tuning, prompt engineering), and agentic architectures (multi-agent systems, A2A protocol, Microsoft Agent Framework).

**Why this priority**: AI and agentic capabilities are the differentiating expertise beyond general Azure knowledge. Critical for the AVIS platform's agent-based architecture.

**Independent Test**: Ask the agent "How do I build a RAG application on Azure?" — verify it provides guidance covering Azure OpenAI, Azure AI Search, and Microsoft Foundry with architectural recommendations.

**Acceptance Scenarios**:

1. **Given** a developer asks about generative AI on Azure, **When** the agent provides guidance, **Then** it covers Azure OpenAI Service, Microsoft Foundry, and model deployment patterns.
2. **Given** a developer asks about agentic architecture, **When** the agent provides guidance, **Then** it covers multi-agent patterns, A2A protocol, Microsoft Agent Framework, and orchestration strategies.
3. **Given** a developer asks about RAG patterns, **When** the agent provides guidance, **Then** it recommends Azure AI Search for retrieval and provides end-to-end implementation guidance.
4. **Given** a developer asks about AI best practices, **When** the agent provides guidance, **Then** it covers responsible AI principles, content safety, and evaluation workflows.

---

### User Story 3 — Well-Architected Framework Advisor (Priority: P3)

A developer or architect needs guidance on designing Azure solutions that align with the Azure Well-Architected Framework (WAF) pillars: Reliability, Security, Cost Optimization, Operational Excellence, and Performance Efficiency.

**Why this priority**: WAF alignment ensures production-ready, enterprise-grade solutions. Important but builds on top of core Azure and AI knowledge.

**Independent Test**: Ask the agent "Review my architecture for WAF compliance" — verify it systematically evaluates against all five WAF pillars and provides specific improvement recommendations.

**Acceptance Scenarios**:

1. **Given** a developer asks about architecture review, **When** the agent evaluates the design, **Then** it systematically checks against all five WAF pillars.
2. **Given** a developer asks about reliability, **When** the agent provides guidance, **Then** it covers redundancy, disaster recovery, SLA targets, and Azure resilience patterns.
3. **Given** a developer asks about cost optimization, **When** the agent provides guidance, **Then** it recommends right-sizing, reserved instances, and cost-effective service tiers.
4. **Given** a developer asks about operational excellence, **When** the agent provides guidance, **Then** it covers monitoring, alerting, IaC, and CI/CD best practices.

---

### User Story 4 — Real-Time Documentation via Context7 MCP (Priority: P2)

A developer needs the agent to provide answers grounded in the latest Azure documentation and code examples, rather than relying solely on training data which may be outdated. The agent should use the Context7 MCP server to fetch real-time documentation snippets and code examples.

**Why this priority**: Ensures the agent provides current, accurate information. Equally important as AI expertise since documentation freshness directly impacts advice quality.

**Independent Test**: Ask the agent about a recently released Azure feature — verify it uses Context7 to retrieve current documentation rather than stating uncertainty about recent changes.

**Acceptance Scenarios**:

1. **Given** a developer asks about an Azure service, **When** the agent uses Context7 MCP, **Then** it retrieves and references current official documentation.
2. **Given** a developer asks for code examples, **When** the agent uses Context7 MCP, **Then** it provides up-to-date, working code snippets from official sources.
3. **Given** Context7 returns documentation, **When** the agent formulates its response, **Then** it synthesizes the information with its built-in expertise rather than just quoting raw docs.
4. **Given** Context7 is unavailable, **When** the agent is invoked, **Then** it falls back gracefully to its built-in knowledge and indicates that real-time docs could not be fetched.

---

### Edge Cases

- What happens when the developer asks about non-Azure cloud services? → Agent should acknowledge but redirect to Azure equivalents.
- How does the agent handle deprecated Azure services? → Agent should warn about deprecation and suggest current alternatives.
- What happens when Context7 MCP returns no results? → Agent should fall back to built-in knowledge gracefully.
- How does the agent handle conflicting Azure documentation? → Agent should note the conflict and recommend the most recent guidance.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Agent MUST provide expert Azure cloud solutions guidance across all major service categories
- **FR-002**: Agent MUST understand and recommend Azure PaaS/SaaS services per Azure-First strategy (Constitution Principle VIII)
- **FR-003**: Agent MUST provide guidance on Azure AI services, Azure OpenAI, and Microsoft Foundry
- **FR-004**: Agent MUST understand generative AI patterns (RAG, fine-tuning, prompt engineering) in Azure context
- **FR-005**: Agent MUST understand agentic architectures (multi-agent, A2A, Microsoft Agent Framework)
- **FR-006**: Agent MUST evaluate architectures against all five Azure Well-Architected Framework pillars
- **FR-007**: Agent MUST use Context7 MCP for real-time documentation retrieval
- **FR-008**: Agent MUST provide Bicep/Terraform code examples for infrastructure recommendations
- **FR-009**: Agent MUST understand Azure security patterns (Entra ID, Managed Identity, RBAC)
- **FR-010**: Agent MUST gracefully handle Context7 unavailability with fallback to built-in knowledge

### Key Entities

- **Agent Profile**: The `.github/agents/azure-cloud.agent.md` file defining the agent's identity and capabilities
- **MCP Configuration**: Context7 MCP server configuration in the agent's frontmatter
- **Tool Configuration**: List of tools available to the agent (Azure MCP, Context7 MCP, codebase tools)

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Agent provides accurate Azure service recommendations for 90%+ of common architecture queries
- **SC-002**: Agent correctly identifies applicable WAF pillars for architecture review requests
- **SC-003**: Agent uses Context7 MCP to ground responses in current documentation when available
- **SC-004**: Agent covers all five WAF pillars when asked for comprehensive architecture review
- **SC-005**: Agent provides working Bicep/Terraform snippets for infrastructure recommendations
