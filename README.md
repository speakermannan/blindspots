# Blindspots - Unified Strategy Suite

A governance-first strategic intelligence suite for game monetization, addressing three critical blind spots in game studio decision-making.

## The Story

Most game studios operate with three blind spots in their monetization strategy:

1. **Strategy Ownership (Blind Spot 3)** - "What should our monetization posture be?"
2. **System Intelligence (Blind Spot 2)** - "What is actually happening across our games?"
3. **Decision Ownership (Blind Spot 1)** - "How do we execute per-player decisions safely?"

This suite surfaces each blind spot with **deterministic analysis**, **clear governance**, and **optional AI explanation layers**.

## Quick Start

```bash
# Install dependencies
pip install -r requirements.txt

# Run the unified suite
streamlit run app.py
```

Open `http://localhost:8501` in your browser.

## Architecture

```
blindspots/
├── app.py                    # Unified entry point
├── shared/                   # Shared UI components & theme
│   ├── theme.py             # Design system & CSS
│   └── components.py        # Reusable UI components
├── blindspot1/               # Decision Ownership module
│   ├── app.py               # Per-player decision engine
│   ├── rule_engine.py       # Dynamic rule evaluation
│   └── sample.csv           # Sample player data
├── blindspot2/               # System Intelligence module
│   ├── app/main.py          # Analytics dashboard
│   ├── analytics/           # Deterministic analytics engine
│   └── ai/                  # AI insight layer
├── blindspot3/               # Strategy Ownership module
│   ├── streamlit_app.py     # Strategy evaluation UI
│   └── src/strategy_engine/ # Core evaluation engine
└── samples/                  # Sample data library
    ├── bs1/                 # Player decision samples
    ├── bs2/                 # Analytics datasets
    └── bs3/                 # Strategy snapshots
```

## Non-Negotiable Principles

| Principle | Description |
|-----------|-------------|
| **Deterministic Truth First** | Every output is reproducible. Same inputs always produce same outputs. |
| **AI is Amplification Only** | AI explains and synthesizes, but never replaces deterministic logic. |
| **Human Judgment Always** | Recommendations require approval. No auto-write to production. |
| **Full Auditability** | Every evaluation has an ID, versioned ruleset, and explanation trace. |
| **Clear Separation** | Execution, insight, and strategy are distinct concerns with hard boundaries. |

## Module Overview

### Blind Spot 3: Strategy Ownership

**Purpose:** Evaluate monetization strategy posture and generate bounded recommendations.

- Evaluates current posture against anti-patterns
- Detects trust threshold violations
- Generates strategic recommendations (requires human approval)
- Full audit trail with versioned rulesets

**Key features:**
- Game archetype classification (hypercasual → hardcore)
- Lifecycle stage awareness (soft launch → decline)
- Trust posture evaluation (conservative → aggressive)
- Anti-pattern detection (whale dependency, friction escalation, etc.)

**It does NOT:** Execute changes, push to production, or replace human strategy decisions.

### Blind Spot 2: System Intelligence

**Purpose:** Provide read-only analytics and insights across cohorts, time windows, and decision types.

- Aggregated metrics with confidence intervals
- Cohort comparisons and peer benchmarking
- Anomaly detection with Z-score thresholds
- Pattern discovery via clustering
- AI-synthesized narratives (grounded in metrics)

**Key features:**
- Decision success rate tracking
- Retention impact analysis
- Revenue cohort breakdowns
- Weekly trend visualization

**It does NOT:** Make decisions, target players, or modify any system state.

### Blind Spot 1: Decision Ownership

**Purpose:** Execute per-player monetization decisions with governance guardrails.

- Dynamic rule-based decision engine
- Fairness guardrails and spending velocity checks
- Confidence scoring per decision
- Shadow mode for simulation
- Full audit logging

**Key features:**
- Visual rule builder interface
- Custom rule creation without code changes
- ML-enhanced confidence scoring (optional)
- Per-player recommendation generation

**It does NOT:** Auto-deploy without review, circumvent guardrails, or hide its reasoning.

## Governance Framework

Every module surfaces consistent governance information:

| Element | Description |
|---------|-------------|
| **Ruleset Version** | Semantic version of the rules being applied |
| **Evaluation ID** | Unique identifier for audit trail |
| **Confidence Score** | Deterministic confidence based on data completeness |
| **AI Status** | `disabled`, `generated`, `failed_validation` |
| **Audit Trail** | Collapsible section with full decision trace |

## Sample Data Library

The `samples/` directory contains ready-to-use test data:

### BS3 Strategy Snapshots

| File | Scenario |
|------|----------|
| `snapshot_healthy_casual.json` | Healthy casual game in maturity |
| `snapshot_predatory_f2p.json` | Aggressive F2P with warning signs |
| `snapshot_whale_dependent.json` | High whale concentration risk |

### BS1 Player Decisions

| File | Description |
|------|-------------|
| `player_decisions.csv` | 50 sample players with decision signals |

### BS2 Analytics Data

Analytics data is generated at runtime via the data generator module.

## UX/Navigation Rationale

The suite uses a **tab-based navigation** with a clear story flow:

1. **Overview** - Explains the suite and the journey
2. **Strategy Ownership** - Start here to understand posture
3. **System Intelligence** - Validate with data
4. **Decision Ownership** - Execute when ready

This order reflects the recommended workflow:
- Set strategy posture and guardrails first
- Validate system outcomes with analytics
- Execute per-player decisions with confidence

## Module Isolation

Each blind spot maintains strict boundaries:

- **No cross-imports** between BS1, BS2, and BS3 core logic
- **No shared god module** - each module is self-contained
- **Shared code is limited to:**
  - UI components/styles (`shared/`)
  - Common schemas (where identical)
  - Logging/audit utilities (generic)
  - Configuration management

If schemas differ between modules, they remain separate.

## Development

### Running individual modules

```bash
# Strategy Ownership (BS3)
cd blindspot3 && streamlit run streamlit_app.py

# System Intelligence (BS2)
cd blindspot2 && python run.py

# Decision Ownership (BS1)
cd blindspot1 && streamlit run app.py
```

### Running tests

```bash
pytest tests/
```

## Configuration

### Environment Variables

| Variable | Description | Required |
|----------|-------------|----------|
| `OPENAI_API_KEY` | OpenAI API key for AI narratives | No (mock available) |

### AI Layer

The AI layer is optional and always labeled clearly:
- AI narratives are marked as "Explanation Only"
- AI never affects deterministic outputs
- Mock provider available for testing

## License

Internal use only. Not for redistribution.

---

Built with restraint. Deterministic truth first. Human judgment always.
