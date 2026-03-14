# Tasks: Azure Cloud Expert Custom Agent

**Input**: Design documents from `/specs/copilot/create-azure-cloud-agent/`
**Prerequisites**: plan.md (required), spec.md (required for user stories)

**Tests**: Not explicitly requested in the feature specification. Test tasks are omitted.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

- Agent file: `.github/agents/azure-cloud.agent.md`
- MCP config: `.github/copilot/mcp.json` (already configured — no changes needed)

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Project initialization and agent file scaffolding

- [ ] T001 Create agent file with YAML frontmatter scaffold in `.github/agents/azure-cloud.agent.md` including name, description, tools list, and mcp-servers configuration for context7
- [ ] T002 Verify Context7 MCP server is configured in `.github/copilot/mcp.json` (already present — validate no changes needed)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core agent identity and tool configuration that ALL user story instructions depend on

**⚠️ CRITICAL**: No user story instruction content can be written until the agent scaffold and tool config are validated

- [ ] T003 Define agent persona and identity section in `.github/agents/azure-cloud.agent.md` — set core identity as Azure cloud solutions expert, establish response format guidelines, and define scope boundaries
- [ ] T004 Configure tools array in `.github/agents/azure-cloud.agent.md` frontmatter — include codebase, edit, terminal, fetch, and context7 MCP tools for real-time documentation retrieval
- [ ] T005 Add Context7 usage instructions in `.github/agents/azure-cloud.agent.md` — define when and how the agent should use Context7 MCP to resolve library IDs and query documentation for Azure services, SDKs, and frameworks

**Checkpoint**: Foundation ready — agent file exists with valid frontmatter, persona, and tool configuration. Agent can be invoked but has no domain expertise yet.

---

## Phase 3: User Story 1 — Azure Cloud Solutions Expert (Priority: P1) 🎯 MVP

**Goal**: Agent provides expert guidance on Azure services, architecture patterns, IaC, and security best practices

**Independent Test**: Invoke `@azure-cloud` and ask "What Azure services should I use for a web app with a SQL database and background jobs?" — verify it recommends App Service, Azure SQL, and Azure Functions/Container Apps with rationale

### Implementation for User Story 1

- [ ] T006 [US1] Add Azure compute services expertise section in `.github/agents/azure-cloud.agent.md` — cover App Service, Azure Functions, Container Apps, AKS, Virtual Machines with selection criteria and when to use each
- [ ] T007 [US1] Add Azure data services expertise section in `.github/agents/azure-cloud.agent.md` — cover Azure SQL, Cosmos DB, PostgreSQL Flexible Server, Table Storage, Blob Storage, Microsoft Fabric with selection criteria
- [ ] T008 [P] [US1] Add Azure networking and identity expertise section in `.github/agents/azure-cloud.agent.md` — cover Virtual Networks, Private Endpoints, Front Door, API Management, Entra ID, Managed Identity, RBAC
- [ ] T009 [P] [US1] Add Azure monitoring and operations expertise section in `.github/agents/azure-cloud.agent.md` — cover Azure Monitor, Application Insights, Log Analytics, alerts, diagnostics
- [ ] T010 [US1] Add Infrastructure as Code guidance section in `.github/agents/azure-cloud.agent.md` — cover Bicep and Terraform patterns, module structure, parameter files, deployment pipelines
- [ ] T011 [US1] Add Azure-First platform strategy alignment instructions in `.github/agents/azure-cloud.agent.md` — encode Constitution Principle VIII: prefer PaaS/SaaS over IaaS, managed services over self-hosted, document exceptions

**Checkpoint**: At this point, User Story 1 should be fully functional — the agent can answer Azure architecture and service selection questions with actionable guidance and IaC examples.

---

## Phase 4: User Story 2 — AI, Generative AI & Agentic Patterns Expert (Priority: P2)

**Goal**: Agent provides expert guidance on Azure AI services, generative AI patterns, and agentic architectures

**Independent Test**: Ask `@azure-cloud` "How do I build a RAG application on Azure?" — verify it covers Azure OpenAI, Azure AI Search, Microsoft Foundry, and provides architecture guidance

### Implementation for User Story 2

- [ ] T012 [P] [US2] Add Azure AI and cognitive services expertise section in `.github/agents/azure-cloud.agent.md` — cover Azure OpenAI Service, Azure AI Search, Azure AI Services, Document Intelligence, model deployment options
- [ ] T013 [P] [US2] Add Microsoft Foundry expertise section in `.github/agents/azure-cloud.agent.md` — cover Foundry projects, model catalog, agent hosting, evaluation workflows, prompt flow
- [ ] T014 [US2] Add generative AI patterns section in `.github/agents/azure-cloud.agent.md` — cover RAG architecture, fine-tuning strategies, prompt engineering best practices, embedding models, vector search
- [ ] T015 [US2] Add agentic architecture expertise section in `.github/agents/azure-cloud.agent.md` — cover multi-agent systems, A2A protocol, Microsoft Agent Framework, Semantic Kernel, agent orchestration patterns, human-in-the-loop design
- [ ] T016 [US2] Add responsible AI guidance section in `.github/agents/azure-cloud.agent.md` — cover content safety, Azure AI Content Safety, evaluation frameworks, bias mitigation, transparency requirements

**Checkpoint**: At this point, User Stories 1 AND 2 should both work independently — the agent can answer Azure cloud AND AI/generative AI/agentic architecture questions.

---

## Phase 5: User Story 3 — Well-Architected Framework Advisor (Priority: P3)

**Goal**: Agent evaluates architectures against Azure Well-Architected Framework pillars and provides improvement recommendations

**Independent Test**: Ask `@azure-cloud` "Review my architecture for WAF compliance — I have an App Service connecting to Azure SQL with no redundancy" — verify it identifies gaps across all five WAF pillars

### Implementation for User Story 3

- [ ] T017 [P] [US3] Add WAF Reliability pillar expertise in `.github/agents/azure-cloud.agent.md` — cover redundancy, disaster recovery, health modeling, SLA targets, Azure resilience patterns, availability zones
- [ ] T018 [P] [US3] Add WAF Security pillar expertise in `.github/agents/azure-cloud.agent.md` — cover zero trust, network segmentation, encryption at rest/in transit, key management, threat modeling
- [ ] T019 [P] [US3] Add WAF Cost Optimization pillar expertise in `.github/agents/azure-cloud.agent.md` — cover right-sizing, reserved instances, spot VMs, cost alerts, Azure Cost Management
- [ ] T020 [P] [US3] Add WAF Operational Excellence pillar expertise in `.github/agents/azure-cloud.agent.md` — cover IaC, CI/CD, monitoring strategy, incident management, safe deployment practices
- [ ] T021 [P] [US3] Add WAF Performance Efficiency pillar expertise in `.github/agents/azure-cloud.agent.md` — cover autoscaling, caching, CDN, database optimization, load testing with Azure Load Testing
- [ ] T022 [US3] Add WAF review workflow instructions in `.github/agents/azure-cloud.agent.md` — define structured approach for architecture reviews: checklist format, pillar-by-pillar evaluation, severity ratings, and actionable recommendations

**Checkpoint**: All user stories (US1, US2, US3) should now be independently functional — the agent provides Azure, AI, and WAF guidance.

---

## Phase 6: User Story 4 — Real-Time Documentation via Context7 MCP (Priority: P2)

**Goal**: Agent uses Context7 MCP to ground responses in current official documentation and code examples

**Independent Test**: Ask `@azure-cloud` about a specific Azure SDK method — verify it uses Context7 to retrieve current documentation rather than potentially outdated training data

### Implementation for User Story 4

- [ ] T023 [US4] Add Context7 documentation retrieval workflow in `.github/agents/azure-cloud.agent.md` — define step-by-step process: resolve library ID first, then query docs with specific questions, synthesize results with built-in expertise
- [ ] T024 [US4] Add Context7 library mapping instructions in `.github/agents/azure-cloud.agent.md` — provide common Azure library ID mappings (e.g., Azure SDK for Python, Bicep, Terraform AzureRM, Azure CLI) so agent can quickly resolve correct Context7 library IDs
- [ ] T025 [US4] Add fallback behavior instructions in `.github/agents/azure-cloud.agent.md` — define graceful degradation when Context7 is unavailable or returns no results: use built-in knowledge, indicate when information may not reflect latest changes
- [ ] T026 [US4] Add documentation citation instructions in `.github/agents/azure-cloud.agent.md` — require agent to cite sources when using Context7 results, distinguish between real-time docs and built-in knowledge

**Checkpoint**: All four user stories are complete — the agent is a comprehensive Azure expert with real-time documentation grounding.

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Improvements that affect multiple user stories and final validation

- [ ] T027 [P] Review and optimize agent file size in `.github/agents/azure-cloud.agent.md` — ensure total content is under 30,000 character limit, consolidate redundant sections
- [ ] T028 [P] Add AVIS-specific context section in `.github/agents/azure-cloud.agent.md` — reference project constitution, Azure-First strategy, and AVIS architecture principles for project-aware recommendations
- [ ] T029 Validate agent frontmatter syntax in `.github/agents/azure-cloud.agent.md` — ensure YAML is valid, tools list is correct, description is non-empty, filename follows conventions
- [ ] T030 End-to-end validation — invoke agent with representative questions from each user story acceptance scenario and verify response quality

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies — can start immediately
- **Foundational (Phase 2)**: Depends on Setup completion — BLOCKS all user stories
- **User Stories (Phase 3–6)**: All depend on Foundational phase completion
  - User stories can proceed in parallel (if staffed) since all write to different sections of the same file
  - Or sequentially in priority order (P1 → P2 → P3)
- **Polish (Phase 7)**: Depends on all user stories being complete

### User Story Dependencies

- **User Story 1 (P1)**: Can start after Foundational (Phase 2) — No dependencies on other stories
- **User Story 2 (P2)**: Can start after Foundational (Phase 2) — Independent of US1 but benefits from Azure services context
- **User Story 3 (P3)**: Can start after Foundational (Phase 2) — Independent; references Azure services from US1 but doesn't require it
- **User Story 4 (P2)**: Can start after Foundational (Phase 2) — Independent; defines tool usage patterns

### Within Each User Story

- Knowledge domain sections before workflow/process sections
- Core service expertise before cross-cutting concerns
- Individual sections can be written in parallel (marked [P])

### Parallel Opportunities

- All Setup tasks can run in parallel
- Within US1: T008 and T009 can run in parallel (different domains)
- Within US2: T012 and T013 can run in parallel (different AI service areas)
- Within US3: T017–T021 can ALL run in parallel (independent WAF pillars)
- US1, US2, US3, US4 can be worked on in parallel by different team members (different sections of the agent file)

---

## Parallel Example: User Story 3 (WAF Pillars)

```bash
# Launch all WAF pillar tasks together (independent sections):
Task: "Add WAF Reliability pillar expertise in .github/agents/azure-cloud.agent.md"
Task: "Add WAF Security pillar expertise in .github/agents/azure-cloud.agent.md"
Task: "Add WAF Cost Optimization pillar expertise in .github/agents/azure-cloud.agent.md"
Task: "Add WAF Operational Excellence pillar expertise in .github/agents/azure-cloud.agent.md"
Task: "Add WAF Performance Efficiency pillar expertise in .github/agents/azure-cloud.agent.md"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup (agent file scaffold)
2. Complete Phase 2: Foundational (persona, tools, Context7 basics)
3. Complete Phase 3: User Story 1 (Azure cloud expertise)
4. **STOP and VALIDATE**: Test agent with Azure architecture questions
5. Deploy/demo if ready — agent is already useful as an Azure expert

### Incremental Delivery

1. Complete Setup + Foundational → Agent scaffold ready
2. Add User Story 1 → Test independently → Agent is Azure cloud expert (MVP!)
3. Add User Story 4 → Test independently → Agent has real-time docs
4. Add User Story 2 → Test independently → Agent covers AI/GenAI/Agentic
5. Add User Story 3 → Test independently → Agent adds WAF reviews
6. Each story adds expertise without breaking previous capabilities

### Parallel Team Strategy

With multiple developers:

1. Single developer completes Setup + Foundational
2. Once Foundational is done:
   - Developer A: User Story 1 (Azure cloud services)
   - Developer B: User Story 2 (AI/GenAI)
   - Developer C: User Story 3 (WAF pillars)
   - Developer D: User Story 4 (Context7 integration)
3. Stories complete and merge into the agent file independently

---

## Notes

- [P] tasks = different sections, no content dependencies
- [Story] label maps task to specific user story for traceability
- All tasks write to a single file (`.github/agents/azure-cloud.agent.md`) but to independent sections
- Agent file must stay under 30,000 character limit
- Context7 MCP is already configured in `.github/copilot/mcp.json` — no infrastructure changes needed
- Azure MCP is already configured in `.github/copilot/mcp.json` — agent can reference Azure tools
- Commit after each task or logical group
- Stop at any checkpoint to validate agent independently
