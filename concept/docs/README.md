# AVIS Asia — Agricultural Voice Intelligence System

> AI-powered voice advisory platform for smallholder rice farmers in Southeast Asia

[![Deploy Infrastructure](https://img.shields.io/badge/IaC-Bicep-blue)](docs/DEPLOYMENT.md)
[![Azure](https://img.shields.io/badge/Cloud-Azure-0078D4)](docs/ARCHITECTURE.md)
[![Status](https://img.shields.io/badge/Status-Prototype-orange)](#mvp-scope)

## What is AVIS Asia?

AVIS Asia is a **voice-first AI advisory system** that connects smallholder rice farmers in Vietnam's Mekong Delta with climate risk intelligence and market access — entirely through phone calls in Vietnamese. The system uses a multi-agent AI architecture where specialized agents collaborate to provide personalized farming advice, weather alerts, and buyer-seller matching.

**Why voice?** Target farmers often lack smartphones, reliable internet, or digital literacy. Voice interaction in their native language removes the primary adoption barrier.

### Key Capabilities

| Capability | Description |
|-----------|-------------|
| 🗣️ **Vietnamese Voice Interaction** | Speech-to-text and text-to-speech in `vi-VN` with speaker verification |
| 🌦️ **Climate Risk Alerts** | Severity-assessed weather alerts with remediation guidance from FAO/IRRI knowledge |
| 🏪 **Buyer-Seller Matching** | Privacy-gated consent flow connecting farmers to commodity buyers |
| 🤖 **Multi-Agent Orchestration** | Specialized AI agents coordinated by a central orchestrator |
| 📊 **Operations Dashboard** | Real-time system health, alert management, and orchestration flow visualization |

## Quick Start

### Prerequisites

- Azure subscription with **Owner** or **Contributor + User Access Administrator** role
- [Azure CLI](https://learn.microsoft.com/en-us/cli/azure/install-azure-cli) ≥ 2.61
- [Bicep CLI](https://learn.microsoft.com/en-us/azure/azure-resource-manager/bicep/install) ≥ 0.28
- [Docker](https://docs.docker.com/get-docker/) for local development
- [Python 3.12+](https://www.python.org/downloads/) for agent development
- [Node.js 20+](https://nodejs.org/) for dashboard frontend

### Deploy Infrastructure (All Stages)

```bash
# Login to Azure
az login
az account set --subscription "<your-subscription-id>"

# Deploy stages sequentially (each stage references outputs from prior stages)
cd concept/infra

# Stage 1: Foundation (resource groups, identity, monitoring, key vault)
./stages/01-foundation/deploy.sh

# Stage 2: Data Storage (Cosmos DB, AI Search)
./stages/02-data-storage/deploy.sh

# Stage 3: AI Platform (AI Foundry, Speech Services)
./stages/03-ai-platform/deploy.sh

# ... continue through all stages
# See docs/DEPLOYMENT.md for the full runbook