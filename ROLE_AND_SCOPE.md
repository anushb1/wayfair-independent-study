# Role and scope (read this first)

This file is the **single place** for who you are, who the customer is, and which cloud this repo assumes. Everything else (`README.md`, `STEP_BY_STEP.md`, `docs/CLOUD_ARCHITECTURE.md`) should match this.

---

## Who you are

| | |
|--|--|
| **Your role** | **External** **Google Cloud** **Solutions Engineer** (or Customer Engineer)—you work for **Google Cloud**, not for the retailer. |
| **Your job in this project** | Show **pre-sales** (discovery, architecture, pilot, risks) and **post-sales** (cutover, runbooks, operations, expansion) for a **data/analytics migration** story grounded in this dataset. |

You are **not**:

- An employee of the fictional home-goods retailer (“Wayfair-style” describes **their industry**, not your employer).
- A generic “cloud SE” picking between AWS and Azure in this repo—**this independent study is scoped to Google Cloud only.**

---

## Who the customer is

| | |
|--|--|
| **Customer** | A **fictional** large **home furnishings e-commerce** company (described as **“Wayfair-style”** only to mean **category**: bulky delivery, deep catalog). |
| **Their stakeholders (for role-play)** | Director of Analytics, data platform owner, IT lead—**they** push back on your GCP design; **you** respond as the Google SE. |

**“Wayfair-style”** = analogy for the business problem and data shape. It is **not** a claim that this is real Wayfair data or a real Wayfair engagement.

---

## Pre-sales vs post-sales (how you enact them here)

| Phase | When | What you produce in this folder |
|--------|------|----------------------------------|
| **Pre-sales** | Before the customer commits to a pilot or contract | Discovery notes, **`docs/CLOUD_ARCHITECTURE.md`**, diagrams, SQL proof on the star schema, pilot scope (e.g. 90 days), risks/mitigations. Optional: Cursor as **client** (see `README.md`). |
| **Post-sales** | After sign / “implementation phase” (your narrative) | Cutover checklist, lineage validation story, runbooks, SLA/freshness checks, who owns on-call, what you verify week 1 and week 4—written in the same doc or an appendix. |

---

## Technical scope (cloud)

| | |
|--|--|
| **Cloud** | **Google Cloud Platform (GCP) only** for the written architecture: e.g. Cloud Storage landing, Cloud SQL for MySQL (pilot), Dataflow / Composer / Workflows as appropriate, **BigQuery** as the credible “later” warehouse, IAM, VPC-SC concepts as needed. |
| **Local lab** | **Docker MySQL** on your laptop models the **pilot database**; same DDL/SQL can target **Cloud SQL for MySQL** in a real design. |

Do **not** split your main write-up between AWS and GCP—use **one** consistent GCP reference architecture.

---

## File map

| File | Purpose |
|------|--------|
| `README.md` | **Overview** + doc map (short) |
| `EXPLORATION.md` | **Scenario, [A] answers, data/SQL reference, links** — long-form exploration |
| `STEP_BY_STEP.md` | **Lab steps only** — Docker → load → SQL → architecture doc |
| `docs/CLOUD_ARCHITECTURE.md` | Template to fill in (**Google Cloud**) |
| `Questions` | Original notes; top line points here for locked scope |
