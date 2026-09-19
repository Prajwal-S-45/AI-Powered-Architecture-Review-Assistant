# AI-Powered Architecture Review Assistant - Architecture & AWS Deployment Guide

## 📌 Executive Summary

The **AI-Powered Architecture Review Assistant** is an AWS-native software architecture review platform designed to automatically analyze engineering artifacts (Requirements, Architecture Diagrams, AUTOSAR ARXML files, and Source Code repositories). It establishes a connected engineering chain:

```text
Requirements (PDF/MD)
         ↓
Architecture Diagram (JSON/PNG)
         ↓
AUTOSAR ARXML (Xml schema)
         ↓
Source Code (C/C++/Python)
         ↓
Amazon Bedrock RAG Engine
         ↓
Actionable Findings (CPU/RAM/Security/Traceability)
```

---

## 🎨 Glassmorphic Interface & UX Features

- **Dark Cyberpunk Palette**: Built with modern HSL color tokens (`hsl(222, 47%, 11%)`), glowing neon borders, backdrop blur filters (`backdrop-blur-md`), and high contrast typography.
- **Interactive Component Views**:
  1. **Dashboard**: Health index gauge (0-100), severity distribution pie chart, domain category bar chart, and critical issue alerts.
  2. **Upload Center**: Drag-and-drop artifact uploader with file type auto-detection and 1-click **Automotive Brake Control System (ABCS)** sample dataset loader.
  3. **Requirement Analysis**: Filterable requirement grid with priority badges and constraint extractions (`max_latency_ms: 50`).
  4. **Architecture Topology**: Visual ECU connectivity graph (Wheel Speed Sensor ECU, Security Gateway, Brake Control ECU) with trust boundary cross highlights.
  5. **AUTOSAR ARXML Explorer**: Tree view of software component types (`BrakeControllerSWC`), runnables (`CalculateBrakeForce`), P/R ports, and timing triggers.
  6. **Code & CPU/RAM Optimizer**: Multi-file source code viewer with inline $O(N^2)$ loop detection, dynamic heap allocation warnings, memory leak detection, and side-by-side refactored code output.
  7. **Traceability Matrix**: Grid mapping Requirements $\rightarrow$ ECUs $\rightarrow$ ARXML Entities $\rightarrow$ Source Function Symbols with compliance status (`IMPLEMENTED`, `PARTIALLY_IMPLEMENTED`, `NOT_IMPLEMENTED`).
  8. **Security & Scalability Audit**: ISO 26262 ASIL-D & OWASP security verification cards.
  9. **Amazon Bedrock AI Reviewer**: Chat assistant grounded in project RAG context, and **Self-Architecture Audit** mode reviewing its own AWS infrastructure.
  10. **Evidence-Based Report Generator**: Exportable PDF/HTML audit document.

---

## ☁️ AWS Cloud Architecture

```text
User → Amazon CloudFront + AWS WAF
             ↓
    Amazon API Gateway
             ↓
     AWS Lambda / FastAPI
             ↓
┌────────────┼────────────┐
│            │            │
▼            ▼            ▼
Amazon S3  PostgreSQL   SQS Queue
             │            │
             ▼            ▼
     pgvector        Step Functions
                          │
                   ECS Fargate Workers
                          │
                          ▼
                  Amazon Bedrock
                          │
                          ▼
                   AI Findings
```

---

## 🚀 How to Run Locally

### 1. Run Python Backend
```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

### 2. Run React Glassmorphic Frontend
```bash
cd frontend
npm install
npm run dev
```

Visit `http://localhost:3000` to interact with the application!
