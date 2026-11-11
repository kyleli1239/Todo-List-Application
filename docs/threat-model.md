# Todo List Threat Model

## 1. Purpose and scope

This document describes the initial threat model for the Todo List application.

## 2. System overview

Application consists of: 

- React frontend (User interaction through a web browser)
- Flask backend

## 3. Assumptions and exclusions

Assumptions:

**A1. Developers use trusted and adequately secured development workstations.**

If this assumption is false, then source code, credentials, or project artefacts may be compromised.

**A2. Access to the GitLab repository is restricted to authorised project members.**

If this assumption is false, then unauthorised code or documentation changes may be introduced.

**A3. Users access the application through supported and reasonably up-to-date web browsers.**

If this assumption is false, then security controls or application functionality may not behave as expected.

**A4. Communication between the frontend and backend occurs on a trusted development network.**

If this assumption is false, then requests or responses could be intercepted or modified.

**A5. The application's task data is stored only in approved storage locations.**

If this assumption is false, then task information could be lost, modified or exposed.

Exclusions:

- Jenkins
- SonarQube
- Production deployment 

## 4. Assets and security objectives

| Asset | Owner / Stakeholder | Primary Security Objective |
 |--------|---------------------|----------------------------|
 | Task data | Application users | Integrity |
 | Source code  | Developer | Integrity |
 | Application configuration files | Developer | Integrity |
 | Backend API service | Application owner | Availability |
 | User-submitted input | Application users | Integrity |
 | Project documentation | Developer | Integrity |

Security Objectives:

- Confidentiality of stored data 
- Integrity of task data
- Availability of application services
- Input sanitisation and protection from malicious user input


## 5. Actors and entry points

Actors: 

- Legitimate application user
- Developer
- Browser
- Potential hostile attacker

Entry points:

- Web browser interface
- Form field submissions
- HTTP requests
- Backend API endpoints



## 6. Data-flow diagram

WIP (starting mermaid structure given in Week 2 SSD lab)

```mermaid
flowchart LR
U[Application user]
subgraph B1[Browser trust context]
R[React user interface]
end
subgraph B2[Backend trust context]
A[Flask API]
D[(SQLite database)]
end
U-->|task input and actions| R
R-->|HTTP requests with JSON| A
A-->|HTTP responses with JSON| R
A-->|queries and updates| D
D-->|stored task records| A
```

## 7. Threat register

WIP


## 8. Security requirements and BDD scenarios

WIP

## 9. Review triggers

Should be reviewed when:

- Addition of login, roles or other identity functionality
- Addition of new task fields or sensitive data
- Creation or modification of API endpoints
- Introduction of a new database, external service or third-party package
- A significant vulnerability, incident or test finding
- A change to assumptions about users, network exposure or hosting.

## 10. Framework mapping and references

WIP