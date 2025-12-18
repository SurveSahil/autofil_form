# ITAM & ITSM Knowledge Base

**Last Updated:** December 2025  
**Purpose:** RAG-optimized knowledge base for ITAM and ITSM chatbot assistance  
**Scope:** Generic best practices and process definitions applicable across IT service organizations

---

## Table of Contents

1. [ITAM Fundamentals](#itam-fundamentals)
2. [ITSM Fundamentals](#itsm-fundamentals)
3. [Asset Lifecycle Management](#asset-lifecycle-management)
4. [Incident Management](#incident-management)
5. [Change Management](#change-management)
6. [Problem Management](#problem-management)
7. [Service Request Management](#service-request-management)
8. [IT Support & Help Desk](#it-support--help-desk)
9. [Configuration Management](#configuration-management)
10. [Integration: ITAM & ITSM](#integration-itam--itsm)
11. [Common Templates & Forms](#common-templates--forms)
12. [Service Level Agreements (SLAs)](#service-level-agreements-slas)
13. [Policies & Best Practices](#policies--best-practices)

---

## ITAM Fundamentals

### What is IT Asset Management (ITAM)?

**Definition:**  
IT Asset Management (ITAM) is the discipline of planning, procuring, deploying, maintaining, utilizing, and disposing of hardware and software assets throughout their entire lifecycle. ITAM ensures optimal use of IT investments, compliance with licenses, risk mitigation, and cost control.

**Core Objectives:**
- **Cost optimization:** Reduce wasteful spending on redundant or unused assets
- **Compliance:** Ensure adherence to software licensing agreements and legal requirements
- **Risk mitigation:** Maintain accurate inventory to identify security vulnerabilities and outdated hardware
- **Vendor management:** Track vendor relationships, contracts, and renewal dates
- **Operational efficiency:** Enable quick asset allocation and redeployment

### Key ITAM Concepts

#### Asset (CI - Configuration Item)
**Definition:**  
Any component of IT infrastructure that needs to be tracked and managed. Assets have identifying characteristics (asset tag, serial number, MAC address) and are tracked through their entire lifecycle.

**Asset Categories:**
- **Hardware:** Desktops, laptops, servers, printers, network devices, storage systems, peripherals
- **Software:** Applications, operating systems, licenses, subscription services
- **Infrastructure:** Data centers, facilities, network segments, cloud resources
- **Digital assets:** Data, databases, intellectual property, configurations

#### Asset Tags & Serial Numbers
**Purpose:**  
Unique identifiers that enable rapid asset location, tracking, and reconciliation.

**Standards:**
- **Asset Tag:** Numerical identifier assigned by organization (e.g., `HW-2024-001234`)
- **Serial Number:** Manufacturer-provided unique identifier (e.g., `CN6821V8P7`)
- **MAC Address:** Network device identifier (e.g., `00:1A:2B:3C:4D:5E`)
- **Service Tag / Dell Tag / Model Number:** Manufacturer codes for warranty and support

#### Software License Types

| License Type | Definition | Tracking Requirement |
|---|---|---|
| **Perpetual** | One-time purchase with indefinite use rights | Track purchase date, cost, support expiration |
| **Subscription** | Annual or monthly recurring charge | Track renewal dates, active users, cost allocation |
| **Concurrent** | Limited number of simultaneous users | Monitor active users, enforce licensing limits |
| **Named User** | License tied to specific user | Assign to user, track through HR changes |
| **Volume** | Bulk licensing agreement with discounts | Track total purchased, used, available licenses |
| **Trial/Evaluation** | Limited-time free or reduced-cost access | Track expiration date, conversion date |

#### License Compliance
**Definition:**  
Ensuring that the number of deployed software instances does not exceed purchased licenses, and all usage aligns with licensing terms.

**Key Activities:**
- Conduct license audits quarterly
- Track license utilization vs. purchased quantity
- Identify unused or redundant licenses for reclocation or retirement
- Maintain license documentation (contracts, purchase orders, proof of license)
- Report on compliance status to management and auditors

### ITAM Governance

#### ITAM Roles & Responsibilities

| Role | Responsibilities |
|---|---|
| **ITAM Manager** | Overall strategy, process design, team leadership, vendor negotiations, reporting |
| **Asset Administrator** | Data entry, reconciliation, lifecycle transitions, database maintenance |
| **Compliance Officer** | License audits, compliance reporting, regulatory tracking, risk assessment |
| **Procurement Lead** | Purchase requisitions, vendor selection, contract negotiation, approval workflow |
| **IT Operations** | Physical asset deployment, move/add/change operations, physical audits, data sanitization |

---

## ITSM Fundamentals

### What is IT Service Management (ITSM)?

**Definition:**  
IT Service Management (ITSM) is the practice of designing, delivering, managing, and improving IT services to meet business requirements. ITSM aligns IT activities with business needs, focusing on customer satisfaction, cost efficiency, and service quality.

**Core Philosophy (ITIL Framework):**
- Services should deliver measurable business value
- Processes should be repeatable, documented, and continuously improved
- Incident response should prioritize business impact
- Changes should be controlled and validated before deployment

### The ITSM Service Lifecycle

**Stage 1: Service Strategy**  
Define service vision, business objectives, and value proposition. Identify target customers and market segments.

**Stage 2: Service Design**  
Design new services or improvements to existing services. Define service components, architecture, processes, and SLAs.

**Stage 3: Service Transition**  
Move services from design into operational environment. Include testing, deployment, training, and knowledge transfer.

**Stage 4: Service Operation**  
Deliver and manage services in production. Respond to incidents, fulfill requests, manage problems, and perform daily operations.

**Stage 5: Continual Service Improvement**  
Measure, analyze, and optimize service performance. Identify improvement opportunities and implement changes to increase value.

### Key ITSM Concepts

#### Incident vs. Problem vs. Change

| Aspect | Incident | Problem | Change |
|---|---|---|---|
| **Definition** | Unplanned interruption or degradation of service | Root cause of one or more incidents | Controlled modification to IT infrastructure |
| **Trigger** | Service failure reported by user or monitoring | Analysis of recurring incidents | Business need, improvement, or incident resolution |
| **Goal** | Restore service to normal as quickly as possible | Identify and eliminate root cause | Implement improvement with minimal risk |
| **Timeline** | Minutes to hours (urgent) | Hours to days (investigative) | Days to weeks (planned & controlled) |
| **Example** | User cannot access email; server down | Email service fails due to database corruption | Deploy database patching to prevent corruption |

#### Configuration Item (CI)
**Definition:**  
Any component of IT infrastructure that is important enough to be managed and tracked. CIs have unique identifiers and attributes that are recorded in the Configuration Management Database (CMDB).

**CI Examples:**
- Hardware: server, desktop, printer, switch, firewall
- Software: application, OS, database, middleware
- Infrastructure: network segment, data center, cloud instance
- Documentation: runbook, procedure, architecture diagram
- People: system owner, administrator, vendor contact

#### Service Level Agreement (SLA)
**Definition:**  
A binding commitment between IT service provider and business stakeholders, defining expected service levels, response times, and remedies for non-compliance.

**SLA Components:**
- Availability percentage (e.g., 99.5% uptime)
- Response time (e.g., critical incident: 15 minutes)
- Resolution time (e.g., high priority: 4 hours)
- Penalties or credits for breaches
- Measurement and reporting mechanisms

---

## Asset Lifecycle Management

### Asset Lifecycle Stages

#### Stage 1: Planning & Procurement

**Definition:**  
Identify business need for new assets and plan procurement.

**Key Activities:**
1. **Requirement gathering:** Determine asset specifications, quantity, and business justification
2. **Budget allocation:** Secure funding and create budget codes
3. **Vendor selection:** Evaluate vendors based on cost, quality, support, and contract terms
4. **Purchase requisition:** Create formal request in procurement system
5. **Contract negotiation:** For major acquisitions, negotiate payment terms, warranty, support, and license agreements
6. **Approval workflow:** Obtain business owner, IT manager, and CFO approval

**Chatbot Guidance Example:**  
> **Q:** How do I request 20 new laptops?  
> **A:** 1) Submit requisition with business justification, 2) Specify hardware configuration, 3) Get manager approval, 4) Finance approves budget, 5) IT Procurement team selects vendor and processes purchase order. Timeline: 2-4 weeks.

#### Stage 2: Receipt & Deployment

**Definition:**  
Receive assets, verify shipment, configure, and deploy to end users.

**Key Activities:**
1. **Goods receipt:** Verify physical shipment matches purchase order (quantity, model, serial numbers)
2. **Asset tagging:** Apply organization asset tag sticker and record asset tag in ITAM system
3. **Configuration:** Install OS, software, patches, and security tools
4. **User setup:** Create user account, configure email, assign to asset in system
5. **Documentation:** Record asset owner, location, hardware configuration, and license assignment
6. **Handover:** Deliver asset to end user with documentation
7. **Activation:** Confirm asset is powered on, connected to network, and operational

**Chatbot Guidance Example:**  
> **Q:** What happens when a new laptop arrives?  
> **A:** Receive → Verify shipment → Apply asset tag → Configure software → Assign to user → Record in system → Test connectivity → Deliver to user. Average time: 3-5 business days.

#### Stage 3: Active Use & Maintenance

**Definition:**  
Asset is in production use with ongoing maintenance, support, and monitoring.

**Key Activities:**
1. **Hardware maintenance:** Regular cleaning, BIOS updates, firmware upgrades, component replacements
2. **Software maintenance:** Install patches, OS updates, antivirus definitions, security updates (monthly/quarterly)
3. **User support:** Troubleshoot issues, provide training, manage user requests
4. **Performance monitoring:** Track asset performance, identify degradation, predict failures
5. **Asset moves:** Track location changes, facility transfers, equipment reallocations
6. **Warranty tracking:** Monitor warranty expiration dates; plan for expiration or extended coverage
7. **License management:** Renew software subscriptions, update license assignments based on user changes

**Maintenance Schedule Example:**

| Activity | Frequency | Owner |
|---|---|---|
| Security patches | Monthly | IT Operations |
| OS updates | Quarterly | IT Operations |
| Antivirus definition updates | Daily (automatic) | Security |
| Hardware diagnostics | Quarterly | IT Operations |
| Physical condition check | Annually | Asset Management |
| License renewal | Per contract terms | ITAM / Procurement |

**Chatbot Guidance Example:**  
> **Q:** What happens during the active use phase?  
> **A:** Assets receive regular maintenance (patches, updates), user support, performance monitoring, location tracking, and warranty management. Report any hardware issues to IT support immediately.

#### Stage 4: Refresh & Upgrade

**Definition:**  
Replace or upgrade assets nearing end-of-life to maintain performance, security, and support.

**Triggers for Refresh:**
- Hardware reaches end-of-support date (no longer receiving patches/drivers)
- Performance degrades below acceptable thresholds
- Repair costs exceed 30-40% of replacement cost
- Technology becomes obsolete or incompatible with new software
- User productivity is impacted by device speed/reliability
- Lease term expires

**Refresh Process:**
1. **Analysis:** Identify assets eligible for refresh based on age, performance, repair history
2. **Planning:** Create refresh schedule and budget request
3. **Procurement:** Follow procurement process (see Stage 1)
4. **Data migration:** Back up user data, transfer to new asset, verify completeness
5. **Asset swap:** Install replacement asset at user location
6. **Old asset disposition:** Prepare old asset for redeployment or retirement

**Chatbot Guidance Example:**  
> **Q:** How do I refresh an old desktop?  
> **A:** 1) IT identifies asset as refresh-eligible, 2) Request approved in refresh cycle, 3) New desktop procured, 4) User data migrated, 5) Old desktop replaced, 6) Old asset either redeployed to another user or retired. Timeline: 1-2 months.

#### Stage 5: Retirement & Disposal

**Definition:**  
End asset lifecycle through secure retirement, recycling, or disposal.

**Retirement Activities:**
1. **Service restoration:** If asset is operational, decommission gracefully without impacting service
2. **Data sanitization:** Securely erase all data from storage devices (multiple pass overwrite, cryptographic erase, or physical destruction)
3. **License deactivation:** Uninstall software, deactivate license, update license records
4. **Documentation update:** Remove asset from CMDB, mark as retired, record retirement date and method
5. **Disposition:**
   - **Redeployment:** Send to warehouse for future deployment to another user
   - **Donation:** Transfer to educational or charitable organizations
   - **Recycling:** Send to certified e-waste recycler for component recovery
   - **Destruction:** Physical destruction for sensitive hardware or unsalvageable assets
6. **Compliance:** Document disposal method, retain records for audit and compliance purposes

**Data Sanitization Methods:**

| Method | Security Level | Timeline | Cost |
|---|---|---|---|
| **OS Reinstall** | Low | 15 minutes | Free |
| **Disk Wipe (NIST-compliant)** | High | 30-60 minutes | Free |
| **Cryptographic Erase** | High | Immediate | Free |
| **Physical Destruction** | Very High | Same day | Moderate |

**Chatbot Guidance Example:**  
> **Q:** How is a retired asset handled?  
> **A:** 1) Service is decommissioned, 2) All data is securely erased per NIST standards, 3) Software licenses are deactivated, 4) Asset is marked as retired in system, 5) Asset is either redeployed to another user or sent to approved recycler. Records retained for 7 years per compliance policy.

---

## Incident Management

### Incident Management Overview

**Definition:**  
The process of responding to unplanned interruptions or degradation of IT services and restoring them to normal operation as quickly as possible.

**Primary Goal:**  
Minimize the duration and impact of service disruption by restoring service quickly.

**Secondary Goal:**  
Gather information and data to prevent recurrence (input to Problem Management).

### Incident Severity & Priority Matrix

**Severity:** Impact on business (how many users/systems affected, business impact)  
**Priority:** Urgency of response (how quickly response/resolution is needed)

| Priority | Severity | Impact | Response Time | Resolution Time | Example |
|---|---|---|---|---|---|
| **Critical (P1)** | High | Complete service outage for major user group or critical system | 15 minutes | 2 hours | Email system down for 500+ users |
| **High (P2)** | High | Significant degradation or partial outage affecting business operations | 30 minutes | 4 hours | Database performance severely degraded |
| **Medium (P3)** | Medium | Limited functionality or isolated user impact; workaround exists | 4 hours | 8 hours | Single user unable to access specific application |
| **Low (P4)** | Low | Minor issue; minimal business impact; cosmetic or convenience issue | 24 hours | 48 hours | UI display issue; non-critical feature unavailable |

**Note:** Response time = time to acknowledge and begin investigation. Resolution time = target time to restore full service.

### Incident Ticket Template & Form

**Incident Form Fields:**

```
INCIDENT TICKET

[SYSTEM GENERATED]
Incident ID:                [AUTO-GENERATED, e.g., INC-2025-001234]
Created Date/Time:          [SYSTEM TIMESTAMP]
Last Updated:               [SYSTEM TIMESTAMP]

[REPORTER INFORMATION]
Reported By:                [User name who reported issue]
Department:                 [Reporter's department]
Email:                      [Reporter's email]
Phone:                      [Reporter's phone]
Preferred Contact Method:   [Phone / Email / Chat]

[INCIDENT DESCRIPTION]
Summary:                    [Short title, 1-2 sentences; e.g., "Cannot connect to company VPN"]
Description:               [Detailed description of issue: what user was doing, error messages, affected systems, workarounds tried]
Affected Users:            [List names or "All users in Marketing" or "500+ users"]
Affected Systems/Services: [List CI names affected, e.g., "Email Exchange, ActiveDirectory"]
Business Impact:           [Describe impact on business: revenue loss, user productivity impact, SLA violation risk]
Screenshots/Attachments:   [Error messages, logs, screenshots]

[CLASSIFICATION]
Category:                  [Access / Performance / Availability / Data / Network / Hardware / Software / Other]
Service:                   [Main service affected]
Component:                 [Specific component or area]

[PRIORITY & ASSIGNMENT]
Priority:                  [Critical / High / Medium / Low]
Severity:                  [Severity assessment per matrix above]
Assignment Group:          [Initial routing team, e.g., "Desktop Support", "Database Team", "Network"]
Assigned To:               [Specific technician]

[RESOLUTION]
Root Cause:                [Underlying reason issue occurred]
Resolution Summary:        [Steps taken to resolve issue]
Resolution Date/Time:      [When service was fully restored]
Total Resolution Time:     [Duration from creation to resolution]

[FOLLOW-UP]
Change Ticket Created:     [Yes / No; link to change if applicable]
Problem Ticket Created:    [Yes / No; link to problem if applicable]
Knowledge Article:         [Yes / No; link if documented]
Lessons Learned:           [How to prevent recurrence]
```

### Incident Management Workflow

**Step 1: Detection & Reporting**
- Incident detected by: User report, monitoring alert, IT staff observation
- Report channel: Service portal, email, phone, chat
- System automatically creates incident ticket and assigns ID

**Step 2: Logging & Initial Assessment**
- Service desk agent logs incident details
- Assigns priority and severity based on impact and urgency
- Performs initial troubleshooting (restart, check status page, review recent changes)
- Routes to appropriate support group or escalates

**Step 3: Investigation & Diagnosis**
- Support team investigates root cause
- Uses monitoring tools, logs, and knowledge base
- Communicates status to user (especially for P1/P2 incidents)
- If resolution unclear, escalates to specialized team

**Step 4: Resolution & Workaround**
- **Immediate action:** Provide workaround if permanent fix is delayed
- **Permanent fix:** Apply solution (restart service, apply hotfix, replace hardware, etc.)
- **Verification:** Confirm service is restored and functioning normally
- **User notification:** Inform user that incident is resolved

**Step 5: Closure & Documentation**
- Document root cause, resolution, and total resolution time
- Identify if change management ticket is needed to prevent recurrence
- Close incident ticket and mark as resolved
- Trigger follow-up (Problem Management, Change Management, Knowledge article creation)

**Step 6: Review & Learning**
- Post-incident review for Critical/High priority incidents
- Document lessons learned
- Update knowledge base article
- Use data to drive continuous improvement

### Common Incident Categories & Resolution

| Category | Definition | Common Causes | Resolution Approach |
|---|---|---|---|
| **Access** | User cannot access resource/system | Expired password, disabled account, permission issue, network connectivity | Verify credentials, reset password, check group membership, check firewall rules |
| **Performance** | System is slow or unresponsive | High load, disk full, memory leak, network latency | Monitor resource utilization, identify processes consuming resources, scale resources, optimize queries |
| **Availability** | Service is offline or unreachable | Server down, network outage, service crashed | Restart service, check network connectivity, verify DNS resolution, review logs |
| **Data** | Data is missing, corrupted, or inaccessible | Storage failure, backup failure, accidental deletion, permissions | Restore from backup, verify storage health, check file permissions, investigate root cause |
| **Network** | Network connectivity issues | Cable unplugged, device offline, switch misconfigured, DNS issue | Check physical connections, restart network devices, verify network configuration, test DNS |
| **Hardware** | Physical device failure or malfunction | Power failure, disk failure, overheating, hardware defect | Run diagnostics, replace failed component, check logs, monitor temperatures |
| **Software** | Application crash or malfunction | Bug, memory leak, version conflict, missing dependency | Restart application, update to latest version, check error logs, reinstall if needed |

### Chatbot Guidance: How to Report an Incident

**Q: How do I report an IT incident?**  
**A:** 
1. Go to the Service Portal (link: serviceportal.company.com)
2. Click "Report an Incident"
3. Fill in:
   - **Summary:** Short description of the issue (e.g., "Cannot access email")
   - **Description:** What were you doing? What error did you see? Any troubleshooting already done?
   - **Affected service:** Which system/application is affected?
   - **Urgency:** Select based on business impact
4. Attach screenshots or error messages if possible
5. Click "Submit"
6. You'll receive a ticket number (e.g., INC-2025-001234) and confirmation email
7. Support team will investigate and contact you with updates

**For Critical Issues:**
- Email itsupport@company.com with subject line "URGENT: [Issue description]"
- Call IT Help Desk: +1-XXX-HELP (4357)
- Chat via Teams channel: #itsupport

---

## Change Management

### Change Management Overview

**Definition:**  
The process of planning, testing, approving, and deploying controlled changes to IT infrastructure to minimize risk and service disruption.

**Primary Goal:**  
Enable business value from IT changes while managing risk and maintaining service stability.

**Core Principle:**  
All changes to production infrastructure should be:
- **Planned:** Justified and scheduled in advance
- **Tested:** Validated in non-production environment before deployment
- **Approved:** Authorized by change authority and business stakeholders
- **Documented:** Recorded with implementation details and rollback plan
- **Monitored:** Observed during and after implementation to detect issues

### Change Categories

| Category | Definition | Examples | Approval Authority | Implementation Window |
|---|---|---|---|---|
| **Standard Change** | Pre-approved, low-risk change with documented procedure | Software patch, OS update, password reset, user provisioning | Delegated authority; CAB review not needed | Anytime during business hours |
| **Normal Change** | Regular change with moderate risk; follows formal process | Application update, hardware replacement, configuration change | Change Advisory Board (CAB) | Scheduled maintenance window |
| **Emergency Change** | Urgent change to restore service or mitigate critical risk | Emergency patch for security vulnerability, failover activation | Incident Commander + CAB emergency review | Immediate (out-of-window) |
| **Expedited Change** | Time-sensitive change requiring accelerated approval | Regulatory requirement, business deadline | CAB fast-track approval | Within 24-48 hours |

### Change Request Template & Form

**Change Request Form Fields:**

```
CHANGE REQUEST TICKET

[SYSTEM GENERATED]
Change ID:                  [AUTO-GENERATED, e.g., CHG-2025-001567]
Created Date:               [SYSTEM TIMESTAMP]
Implementation Date:        [Scheduled deployment date/time]
Category:                   [Standard / Normal / Emergency / Expedited]

[CHANGE SUMMARY]
Title:                      [Short title; e.g., "Deploy Database Patch KB12345"]
Description:               [Why is this change needed? What is the business driver?]
Business Justification:     [Business value, revenue impact, risk mitigation, compliance requirement]
Change Type:               [Software Update / Hardware Change / Configuration Change / Infrastructure / Other]

[SCOPE & IMPACT]
Affected Systems/CIs:       [List all systems/components affected]
Affected Users:             [Estimate number of users impacted; user groups affected]
Services Impacted:          [List services that may be affected]
Potential Impact:           [Describe potential disruption: service interruption, performance degradation, data unavailability, etc.]
Rollback Impact:            [Describe impact if change is rolled back]

[IMPLEMENTATION DETAILS]
Implementation Plan:        [Step-by-step procedure; technical details]
Rollback Plan:              [Steps to reverse change if issues occur; estimated rollback time]
Estimated Duration:         [Total time to implement change]
Downtime Required:          [Yes / No; estimated duration if applicable]
Test Results:               [Results from testing in non-prod environment]
Known Risks:                [Potential issues identified; mitigation strategies]

[DEPENDENCIES]
Related Changes:            [Other changes that must happen before/after this change]
Related Incidents:          [INC tickets related to this change]
Related Problems:           [PRB tickets that this change resolves]
Prerequisites:              [What must be true before this change: approvals, backups, etc.]

[APPROVAL & SCHEDULING]
Requestor:                  [Name of person requesting change]
CAB Approval:               [Yes / No; CAB review date]
Business Owner Approval:    [Name and date]
Change Manager:             [Name of change manager overseeing this change]
Implementation Owner:       [Name of person executing the change]

[EXECUTION & CLOSURE]
Start Date/Time:            [Actual implementation start]
End Date/Time:              [Actual implementation completion]
Status:                     [Pending / Approved / Scheduled / In Progress / Completed / Rolled Back]
Success Criteria Met:       [Yes / No; observed results]
Issues Encountered:         [Any problems during implementation]
Post-Implementation Review: [Date and summary of review]
Knowledge Article Link:     [Link to documentation for future reference]
```

### Change Management Workflow

**Stage 1: Initiation & Planning**
1. Identify need for change (new feature, patch, upgrade, fixing incident)
2. Document business justification and expected benefits
3. Assess scope, affected systems, and potential impact
4. Create change request ticket
5. Assign change owner and change manager

**Stage 2: Assessment & Planning**
1. Technical assessment: Determine implementation approach, dependencies, prerequisites
2. Risk assessment: Identify potential risks and mitigation strategies
3. Test planning: Define testing strategy and acceptance criteria
4. Impact assessment: Determine affected services and users
5. Communication planning: Define stakeholder notifications
6. Scheduling: Identify optimal implementation window

**Stage 3: Testing & Validation**
1. Prepare test environment (development/staging that mirrors production)
2. Execute implementation plan in test environment
3. Validate change produces expected results
4. Verify no negative side effects
5. Document test results and sign-off from business/technical stakeholders
6. If test fails, revise plan and retest

**Stage 4: Approval**
1. **Standard Change:** Delegated approval (may require minimal review)
2. **Normal Change:** Change Advisory Board (CAB) review and approval
3. **Emergency Change:** Incident commander and CAB emergency approval
4. Business owner approval confirming acceptance of risk
5. Obtain all required signatures/approvals before proceeding

**Stage 5: Communication & Preparation**
1. Notify affected users and stakeholders of upcoming change
2. Provide details: what is changing, when, expected duration, potential impact, contact info
3. Prepare runbooks and procedure documents
4. Brief implementation and support teams
5. Ensure rollback resources and decision criteria are in place
6. Create incident ticket if needed for monitoring during implementation

**Stage 6: Implementation**
1. **Pre-implementation:** Final verification (backups complete, rollback plan ready, teams assembled)
2. **Execution:** Follow documented implementation plan step-by-step
3. **Monitoring:** Actively monitor system during and immediately after change for issues
4. **Verification:** Confirm change is successful and meets acceptance criteria
5. **Success/Rollback decision:** If successful, move to closure. If not, execute rollback plan.

**Stage 7: Verification & Closure**
1. Confirm change is operating as expected
2. Monitor for 24-48 hours post-implementation for delayed issues
3. Collect feedback from users and support team
4. Document actual vs. planned implementation details
5. Close change request ticket
6. Communicate success to stakeholders

**Stage 8: Review & Learning**
1. Conduct post-implementation review for high-impact or problematic changes
2. Document lessons learned
3. Update knowledge base with change documentation
4. Identify improvements to change process
5. Archive change documentation for compliance and audit purposes

### Standard Change Examples

**Standard Change: Monthly Security Patch Deployment**
- **Procedure:** Review Microsoft/vendor security bulletins → Test patch in lab → Deploy to production servers → Verify systems healthy
- **Approval:** Pre-approved by IT Management; no CAB review needed
- **Schedule:** Second Tuesday of month, 2:00-3:00 AM
- **Rollback:** Uninstall patch using System Update history

**Standard Change: User Onboarding/Provisioning**
- **Procedure:** Create user account → Assign licenses → Configure email → Add to security groups → Deliver credentials
- **Approval:** Delegated to IT Admin; manager approval via email
- **Schedule:** Can be completed anytime
- **Rollback:** Disable account, remove licenses, restore group memberships

**Standard Change: Password Reset**
- **Procedure:** Verify identity → Reset password → Provide temporary password → User changes on first login
- **Approval:** Self-service or delegated to service desk
- **Schedule:** Immediate
- **Rollback:** Restore previous password if user locked out

### Emergency Change Process

**When to Invoke Emergency Change:**
- Critical production system down or critical data at risk
- Security vulnerability requiring immediate patch
- Business deadline or SLA violation imminent
- Regulatory compliance deadline
- Data loss or corruption risk

**Emergency Change Procedure:**
1. **Declare Emergency:** Incident commander declares emergency and initiates emergency change process
2. **Rapid Assessment:** Quick technical assessment of risk and solution
3. **CAB Emergency Review:** Brief CAB on situation, proposed solution, and risks
4. **Immediate Approval:** CAB authorizes emergency change
5. **Rapid Implementation:** Execute change immediately (don't wait for maintenance window)
6. **Close Monitoring:** Closely monitor for issues post-implementation
7. **Retrospective Review:** After service restored, conduct formal review and post-incident analysis

### Chatbot Guidance: How to Request a Change

**Q: How do I request a change to production systems?**  
**A:**
1. Go to Service Portal → "Request a Change"
2. Select change category (Standard / Normal / Emergency / Expedited)
3. Fill in:
   - **Title:** Clear description of what's changing (e.g., "Deploy Security Patch KB12345")
   - **Business justification:** Why is this change needed?
   - **Implementation plan:** Steps to implement (or attach procedure)
   - **Rollback plan:** How to undo if something goes wrong
   - **Affected systems:** List CIs and services impacted
   - **Test results:** Attach test results from non-prod environment
4. Submit request
5. For Standard changes: You'll get approval within 1 business day
6. For Normal changes: You'll go to CAB review (meets weekly on Thursdays)
7. For Emergency changes: Escalate immediately to Incident Commander
8. After approval, implementation is scheduled in maintenance window

---

## Problem Management

### Problem Management Overview

**Definition:**  
The process of identifying the root causes of incidents and implementing permanent solutions to prevent recurrence. Problem Management turns reactive incident response into proactive prevention.

**Distinction from Incident Management:**
- **Incident Management:** "Fix the immediate problem, restore service" (reactive, urgent)
- **Problem Management:** "Prevent this from happening again" (proactive, planned)

**Core Questions Problem Management Answers:**
- Why did the incident occur?
- How can we prevent it from happening again?
- Can we identify and fix similar issues before they cause incidents?

### Problem vs. Known Error

| Aspect | Problem | Known Error |
|---|---|---|
| **Definition** | Root cause of one or more incidents; underlying issue | Issue with a documented workaround, cause identified but permanent fix not yet deployed |
| **Status** | Under investigation; root cause not yet determined | Root cause identified; cause analysis complete |
| **Action** | Investigation, root cause analysis | Implement permanent fix; manage with workaround until fixed |
| **Lifecycle** | Create → Investigate → Diagnose → Resolve → Close | Created from Problem → Manage → Resolve (via Change) → Close |

### Problem Ticket Template & Form

**Problem Record Form Fields:**

```
PROBLEM TICKET

[SYSTEM GENERATED]
Problem ID:                 [AUTO-GENERATED, e.g., PRB-2025-002341]
Created Date:               [SYSTEM TIMESTAMP]
Related Incidents:          [List INC tickets that triggered this problem]

[PROBLEM SUMMARY]
Title:                      [Root cause description; e.g., "Database query timeout due to missing index"]
Description:               [Detailed description of problem and its symptoms]
Business Impact:            [Number of incidents caused, total downtime, users affected]
Symptom(s):                 [Observable symptoms users experience]

[ROOT CAUSE ANALYSIS]
Root Cause:                 [Underlying cause determined through investigation]
Contributing Factors:       [Other factors that contributed to the incident]
Trend Analysis:             [Frequency: isolated incident vs. recurring pattern?]
Investigation Summary:      [How root cause was identified; tools and logs used]
Evidence/References:        [Links to incident tickets, logs, monitoring data]

[RESOLUTION APPROACH]
Known Error:                [Yes / No; documented workaround available?]
Workaround:                 [Temporary workaround if permanent fix is delayed]
Permanent Solution:         [Description of permanent fix]
Required Changes:           [Link to change request that will implement fix]
Target Resolution Date:     [When permanent fix will be deployed]

[PRIORITY & ASSIGNMENT]
Priority:                   [Critical / High / Medium / Low]
Owner:                      [Name of problem manager/owner]
Assigned To:                [Technical team responsible for implementing fix]
Escalation Path:            [Who to contact if issue escalates]

[CLOSURE]
Resolution Date:            [Date permanent fix was deployed]
Closure Date:               [Date problem ticket closed]
Resolution Effectiveness:   [Monitor metrics post-fix to confirm effectiveness]
Follow-Up Knowledge Article: [Link to KB article documenting issue and fix]
Lessons Learned:            [How to improve prevention/detection processes]
```

### Problem Management Workflow

**Step 1: Problem Detection & Creation**
- **Triggers:** Recurring incidents, trend in incident data, user complaints about recurring issue, proactive monitoring alert
- **Detection methods:** Incident analysis, monitoring dashboards, user feedback, service reviews
- **Create problem ticket:** Formally log problem with initial information

**Step 2: Problem Analysis & Root Cause Investigation**
- **Incident clustering:** Group related incidents to identify patterns
- **Data collection:** Gather logs, monitoring data, change history, system configuration data
- **Investigation techniques:**
  - Timeline analysis: What happened step-by-step?
  - 5-Why analysis: Ask "why" five times to identify root cause
  - Fault tree analysis: Map dependencies and failure points
  - Interview relevant staff: Application owners, system admins, users
- **Root cause statement:** Document the underlying cause in clear, specific terms

**Step 3: Known Error Documentation**
- **Workaround:** If permanent fix will be delayed, document temporary workaround
- **Known Error Record:** Create entry in Known Error database for future reference
- **Communication:** Notify support staff and users of workaround
- **Self-healing:** Create automation or runbook for workaround so it can be applied quickly

**Step 4: Permanent Solution Design**
- **Solution design:** Plan permanent fix considering:
  - Does it eliminate root cause?
  - What systems/components must be changed?
  - Are there risks or side effects?
  - What is estimated cost and effort?
- **Change request:** Create Change Management ticket for permanent fix
- **Testing plan:** Define how fix will be tested before deployment
- **Implementation plan:** Document steps, rollback procedure, estimated timeline

**Step 5: Solution Implementation & Verification**
- **Change deployment:** Implement permanent fix through Change Management process
- **Verification:** Confirm fix resolves the problem
- **Monitoring:** Monitor metrics for 48-72 hours post-fix to confirm effectiveness
- **Update Known Error:** Mark Known Error as resolved once permanent fix deployed

**Step 6: Prevention & Continuous Improvement**
- **Pattern analysis:** Are there similar problems that could be fixed proactively?
- **Process improvement:** Identify improvements to detection, response, or prevention processes
- **Training:** Educate support staff and users on issue and how to recognize/report symptoms
- **Knowledge management:** Update knowledge base with problem details and resolution

**Step 7: Closure & Metrics**
- **Close problem ticket:** Mark as closed after solution verified effective
- **Metrics collection:**
  - Time to identify root cause
  - Number of incidents prevented by fix
  - Cost of incidents vs. cost of fix
  - ROI of problem resolution
- **Archive:** Maintain records for compliance and historical reference

### Root Cause Analysis Example: Database Performance Incident

**Symptom:**  
Email system degraded (slow response times) affecting 500+ users for 4 hours.

**Investigation Steps:**

1. **Incident Timeline:**
   - 9:00 AM: Users report email slow
   - 9:15 AM: Incident ticket created
   - 9:30 AM: Service desk notices Exchange CPU at 90%
   - 10:00 AM: Database team joins investigation
   - 10:30 AM: Root cause identified
   - 11:15 AM: Service restored

2. **First-Level Investigation:**
   - Check service status: Email service running but slow
   - Check resources: CPU 95%, Memory 88%, Disk I/O high
   - Check recent changes: None in last 24 hours
   - Restart email service: No improvement

3. **Second-Level Investigation:**
   - Database team reviews Exchange database queries
   - Identify slow query: "SELECT * FROM mailbox WHERE active=1"
   - Run query execution plan: Full table scan (inefficient)
   - Check indexes: No index on "active" column
   - Check database growth: Mailbox table grew 500% in 6 months

4. **Root Cause Identified:**
   - **Cause:** Missing database index on frequently-queried "active" column
   - **Contributing factors:** Table size grew large; inefficient query became bottleneck; no proactive index maintenance
   - **Trend:** Issue predictable given row count increase

5. **Known Error & Workaround:**
   - Create Known Error record: "Exchange slow due to missing mailbox index"
   - Workaround: Restart Exchange service every 4 hours (temporary relief)

6. **Permanent Solution:**
   - Create index on "mailbox.active" column
   - Create Change ticket for index deployment
   - Plan for off-hours deployment (low email traffic 2:00-3:00 AM)

7. **Verification:**
   - Pre-fix: Query takes 15 seconds
   - Post-fix: Query takes 0.2 seconds (75x improvement)
   - Monitor for 72 hours: No email slowness recurrence

8. **Prevention:**
   - Update database maintenance process to include index health checks monthly
   - Set up monitoring alert when query response times exceed threshold
   - Document index naming and creation standards
   - Add knowledge article: "Exchange Performance Tuning: Common Indexes"

### Chatbot Guidance: When to Create a Problem Ticket

**Q: When should I create a Problem ticket?**  
**A:**
- **Create a Problem ticket when:**
  - A Critical (P1) or High (P2) incident occurs (to investigate root cause)
  - The same incident happens multiple times (recurring/pattern)
  - An incident reveals a systemic issue (not just one-time occurrence)
  - You're seeing a trend (e.g., 3 similar incidents in 1 week)

- **Do NOT create a Problem ticket for:**
  - One-off incidents with clear external cause (user error, user accidentally deleted file)
  - Incidents already attributed to recent change (create Change/Incident only)
  - Incidents with obvious, quickly-fixed cause (restart service, reset password)

- **Example situations requiring Problem ticket:**
  - 5 users report they can't connect to file share → Problem: Shares not mounted at boot (recurring issue)
  - Database server crashes twice in 1 week → Problem: Memory leak in application
  - Users complain about network slowness 3 days/week → Problem: No load balancing during peak hours

---

## Service Request Management

### Service Request Overview

**Definition:**  
Service requests are standardized, pre-approved requests for IT services that do NOT require formal change management. They are typically low-risk, repetitive tasks like password resets, software installations, or device provisioning.

**Service Request vs. Incident vs. Change:**

| Aspect | Service Request | Incident | Change |
|---|---|---|---|
| **Definition** | Standardized request for IT service | Unplanned service disruption | Controlled modification to IT infrastructure |
| **Trigger** | User asks for service | Service fails unexpectedly | Need for improvement or incident fix |
| **Goal** | Fulfill user request | Restore service | Implement improvement |
| **Approval** | Pre-approved; minimal review needed | N/A (event, not request) | Formal change authority approval |
| **Timeline** | Hours to days (planned) | Minutes to hours (urgent) | Days to weeks (scheduled) |
| **CAB Review** | No | No | Yes (except standard changes) |
| **Examples** | New user provisioning, password reset, software install | Server down, email slow | Deploy patch, upgrade system |

### Common Service Request Categories

| Category | Description | Examples | Typical SLA |
|---|---|---|---|
| **Access & Permissions** | Grant or modify access to systems/data | Add user to distribution list, grant shared folder access, update security group membership | 4 business hours |
| **User Management** | Create, modify, or delete user accounts | New user onboarding, offboarding, role change | 1 business day |
| **Hardware** | Provide or modify hardware | Laptop refresh, monitor request, keyboard replacement | 2-3 business days |
| **Software** | Install or modify software | Install application, license renewal, software version upgrade | 1 business day |
| **Password Reset** | Reset user password | Forgotten password, account lockout, shared account password reset | 15 minutes (self-service) / 1 hour (assisted) |
| **Email & Collaboration** | Email/Teams management | Create mailbox, add calendar, Teams channel creation | 1 business day |
| **Report & Data** | Request reports or data extracts | Employee equipment list, license audit, project cost report | 2-3 business days |
| **Training & Documentation** | Request training or documentation | System training, procedure documentation, access to knowledge base | 1 week |

### Service Request Ticket Template

**Service Request Form Fields:**

```
SERVICE REQUEST TICKET

[SYSTEM GENERATED]
Request ID:                 [AUTO-GENERATED, e.g., REQ-2025-005123]
Created Date:               [SYSTEM TIMESTAMP]
Request Category:           [Category from list above]

[REQUESTOR INFORMATION]
Requested By:               [Name of person making request]
Department:                 [Department/cost center]
Manager:                    [Manager name/approval]

[REQUEST DETAILS]
Title:                      [Short description of request]
Description:               [Detailed description of what is needed and why]
Business Justification:     [Why is this request needed?]

[FULFILLMENT SPECIFICS]
For Access Requests:
  - System/Resource:         [What system or data being requested?]
  - Access Level:            [Read / Read-Write / Admin]
  - Justification:           [Why does user need this access?]
  - Duration:                [Permanent or temporary? If temporary, end date?]

For Hardware Requests:
  - Item:                    [Specific hardware model/configuration]
  - Quantity:                [Number of items requested]
  - Delivery Location:       [Where should be delivered]

For Software Requests:
  - Software Name:           [Specific software and version]
  - Number of Licenses:      [How many licenses needed]
  - Installation Location:   [Which systems/users]

[PRIORITY & ASSIGNMENT]
Urgency:                    [Standard / Urgent]
Requested Delivery Date:    [When is this needed?]
Assignment Group:           [Team that will fulfill request]
Assigned To:                [Specific technician]

[FULFILLMENT & CLOSURE]
Fulfillment Plan:           [Steps to fulfill request; any prerequisites]
Completed Date:             [Date request was fulfilled]
Delivered To:               [Confirmation requestor received what was requested]
Verification:               [Requestor confirms request fulfilled correctly]
Closure Date:               [Date ticket closed]
```

### Service Request Workflow

**Step 1: Request Submission**
1. User accesses Service Portal or calls service desk
2. Selects request category and fills in details
3. Provides business justification and preferred delivery date
4. Submits request
5. System generates request ID and sends confirmation

**Step 2: Validation & Triage**
1. Service desk reviews request for completeness and validity
2. Validates requestor has authority to make request (manager approval if needed)
3. Checks prerequisites (e.g., user account must exist before password reset)
4. Categorizes request and routes to appropriate team
5. Sets SLA based on category and priority

**Step 3: Fulfillment Planning**
1. Assigned technician reviews request details
2. Plans steps to fulfill request
3. Identifies any dependencies or prerequisites that must be met
4. Communicates any delays or issues to requestor
5. Schedules fulfillment if not immediate

**Step 4: Fulfillment Execution**
1. Execute planned steps to fulfill request
2. For access requests: Add user to groups, assign permissions, configure systems
3. For hardware requests: Order/retrieve hardware, configure, deliver to user
4. For software requests: Install software, assign licenses, configure for user
5. Test to confirm fulfillment is successful

**Step 5: Verification & Delivery**
1. Verify user/requestor receives what was requested
2. User confirms request fulfilled correctly
3. Document any issues or customizations made
4. Provide user with documentation or training if needed

**Step 6: Closure & Feedback**
1. Close request ticket
2. Ask user for satisfaction feedback (CSAT survey)
3. Update service request fulfillment metrics
4. Archive request for records and compliance

### Standard Service Request: New User Onboarding

**Process Overview:**

| Step | Owner | Timeline | Details |
|---|---|---|---|
| **1. Pre-boarding** | HR / Manager | Day 1 (before start date) | Gather user information, notify IT, prepare equipment |
| **2. Account Creation** | IT User Admin | Day 1 | Create user account, set initial password, send credentials |
| **3. License Assignment** | ITAM / Procurement | Day 1 | Assign required software licenses (Office, VPN, etc.) |
| **4. Hardware Provisioning** | IT Operations | Day 1-2 | Prepare laptop/desktop, install software, deliver to user |
| **5. Email Setup** | IT User Admin | Day 2 | Create mailbox, configure client, add to distribution lists |
| **6. Security Setup** | Security / IT Ops | Day 2 | Install AV/malware protection, enable MFA, configure firewall access |
| **7. Access Provisioning** | IT Access Mgmt | Day 2-3 | Add to security groups, shared folder access, system access |
| **8. Training & Handover** | Manager / IT | Day 3-5 | User training, IT orientation, system access verification |
| **9. Closure** | IT User Admin | Day 5 | Verify all systems working, close request ticket |

**New User Onboarding Checklist:**

```
☐ User account created in Active Directory
☐ User added to all required security groups
☐ Email mailbox created
☐ License assigned (Office, VPN, etc.)
☐ Laptop/Desktop provisioned and configured
☐ Business applications installed
☐ Antivirus and security tools installed
☐ User added to shared folders
☐ File storage quota allocated
☐ Printer access configured
☐ Phone/mobile device provisioned (if applicable)
☐ VPN access enabled
☐ MFA (multi-factor authentication) configured
☐ Initial password sent securely
☐ Backup configured
☐ User training completed
☐ First-day orientation completed
☐ Handover to user completed
☐ Verification: user can access all required systems
☐ Request ticket closed
```

### Chatbot Guidance: How to Submit a Service Request

**Q: How do I submit a service request?**  
**A:**
1. Go to Service Portal (serviceportal.company.com)
2. Click "Browse Services" or "Submit Service Request"
3. Select the request type from the list (Password Reset, Software Install, Access Request, Hardware Request, etc.)
4. Fill in the form with details specific to your request
5. Provide business justification (why you need this)
6. Click "Submit"
7. You'll receive a Request ID (e.g., REQ-2025-005123) and confirmation email
8. Support team will contact you with status updates
9. Once fulfilled, you'll be asked to verify the request was completed correctly

**Common Service Request Examples:**

- **Password Reset:** Takes 15 minutes (self-service) or 1 hour (assisted)
- **New User:** Takes 3-5 business days
- **Software Install:** Takes 1 business day (if pre-approved) or 5+ days (if requiring approval)
- **Access Grant:** Takes 4 hours to 1 business day
- **Hardware:** Takes 2-5 business days

---

## IT Support & Help Desk

### IT Support Overview

**Definition:**  
IT Support (Help Desk) provides frontline technical assistance to end users, resolving common IT issues, answering questions, and directing complex problems to specialized teams.

**Primary Functions:**
- Troubleshoot and resolve common technical issues
- Provide user education and guidance
- Log and track support requests
- Route complex issues to specialized teams
- Maintain first-call resolution rate where possible

**Support Channels:**
- **Phone:** +1-XXX-HELP (4357) | 7 AM - 6 PM business days
- **Email:** itsupport@company.com
- **Service Portal:** selfservice.company.com
- **Chat:** Teams channel #itsupport
- **Self-Service:** Knowledge base and FAQs

---

### WiFi Connectivity Issues

#### Common WiFi Problems & Troubleshooting

**Issue 1: Cannot Connect to WiFi Network**

**Symptoms:**
- WiFi network does not appear in list of available networks
- Cannot enter password even though network is visible
- Connection fails repeatedly with "Authentication Error" or "Cannot Connect"

**Possible Causes:**
- Device WiFi is disabled (airplane mode on, physical switch off)
- Device not in range of WiFi router
- Incorrect WiFi password entered
- WiFi network is broadcasting but not functioning
- Device WiFi driver outdated or corrupted
- Network security settings preventing connection

**Troubleshooting Steps (User):**

```
1. Check WiFi is enabled:
   - Windows: Check system tray for WiFi icon; click and toggle "WiFi" ON
   - Mac: Click WiFi icon in menu bar; select "Turn WiFi On"
   - Check for airplane mode: Click settings, turn airplane mode OFF
   - Check physical WiFi button on device: Press to enable (if has one)

2. Forget and reconnect to network:
   - Windows: Settings > Network > WiFi > Manage Networks > Click network > Forget > Refresh > Select network > Enter password
   - Mac: System Preferences > Network > WiFi > Advanced > Select network > minus (-) > Apply > select network > enter password

3. Verify WiFi password is correct:
   - Ask IT help desk for correct WiFi password
   - Try connecting from another device to verify network is working
   - Confirm CAPS LOCK is off (passwords are case-sensitive)

4. Move closer to router:
   - Walk towards WiFi router source
   - Remove physical obstacles between device and router
   - Check for metal objects or microwaves near device (may interfere)

5. Restart WiFi on device:
   - Toggle WiFi OFF, wait 10 seconds, toggle back ON
   - Restart computer completely
   - Wait 5-10 minutes for connection to stabilize

6. Update WiFi driver (Windows):
   - Right-click Start > Device Manager
   - Expand "Network adapters"
   - Right-click WiFi adapter > Update driver
   - Select "Search automatically for driver software"
   - Restart computer after update completes
```

**Troubleshooting Steps (IT Support):**

```
If user still cannot connect after above steps:

1. Verify network is functioning:
   - Check WiFi network is broadcasting
   - Verify DHCP server is issuing addresses
   - Check network security policies (is device MAC address whitelisted?)

2. Check user device:
   - Ask user to run command: ipconfig /all (Windows) or ifconfig (Mac)
   - Verify network adapter is present and has correct driver
   - Check for malware/virus (run antivirus scan)

3. Reset network settings (advanced):
   - Windows: netsh winsock reset catalog & ipconfig /release & ipconfig /renew
   - Mac: sudo dscacheutil -flushcache & sudo killall -HUP mDNSResponder
   
4. Verify WiFi security settings:
   - Confirm device supports required WiFi standard (802.11 a/b/g/n/ac)
   - Verify device supports required security type (WPA2, WPA3)
   - Check if device is on approved device list

5. If still not working:
   - Refer to specialized network team for further diagnosis
   - Create incident ticket for network team to investigate
```

**Issue 2: WiFi Connected But No Internet Access**

**Symptoms:**
- Device shows as connected to WiFi
- No websites load
- Cannot access email or applications
- "No Internet" message displayed

**Possible Causes:**
- Router not connected to internet
- DHCP not assigning IP addresses correctly
- DNS resolution not working
- Default gateway misconfigured
- Firewall blocking traffic
- ISP outage

**Troubleshooting Steps:**

```
1. Check internet status:
   - Ask other users: "Is WiFi working for you?"
   - Check company status page: status.company.com
   - If multiple users affected: Likely ISP outage or router issue

2. Verify IP address was assigned:
   - Windows: Open Command Prompt > type: ipconfig
   - Mac: System Preferences > Network > WiFi > Advanced > TCP/IP
   - Look for IPv4 address (should start with 10., 172., or 192.)
   - If shows 169.x.x.x: DHCP failed; restart WiFi connection

3. Test connectivity:
   - Ping router: ping 192.168.1.1 (or your router IP)
   - If ping fails: Router not responding; restart router
   - Ping external site: ping 8.8.8.8 (Google DNS)
   - If fails: Internet connection problem

4. Verify DNS working:
   - Ping domain name: ping google.com
   - If pings IP but not domain: DNS issue
   - Try different DNS: Settings > Network > DNS > Use 8.8.8.8 or 1.1.1.1

5. Restart router:
   - Power off router (unplug for 30 seconds)
   - Power back on
   - Wait 2-3 minutes for full boot
   - Test internet connection

6. If still no internet:
   - Contact IT support; escalate to Network team
   - Create incident ticket: "No internet despite WiFi connection"
```

**Issue 3: WiFi Drops or Disconnects Frequently**

**Symptoms:**
- Connection drops intermittently
- Need to reconnect repeatedly
- Connection unstable; frequent "reconnecting" messages
- Speed very slow

**Possible Causes:**
- Device too far from router
- WiFi signal interference (microwaves, cordless phones, other WiFi networks)
- Router memory full or overheating
- Device driver issue
- WiFi channel overcrowded
- Power saving settings disconnecting adapter

**Troubleshooting Steps:**

```
1. Check signal strength:
   - Windows: Right-click WiFi icon > "Open Network and Internet settings" > scroll to "Advanced network settings" > look for signal quality
   - Mac: Hold Option > Click WiFi icon > Look for RSSI and Channel
   - Strong signal: -30 to -50 dBm
   - Weak signal: -70 to -90 dBm (move closer to router)

2. Check for interference:
   - Move away from microwave ovens
   - Move away from cordless phones
   - Move away from baby monitors
   - Move closer to router/to open area

3. Disable power saving mode:
   - Windows: Device Manager > Network adapters > WiFi adapter > Properties > Power Management > Uncheck "Allow computer to turn off this device"
   - Mac: System Preferences > Energy Saver > Check "Prevent computer from sleeping"

4. Reduce number of connected devices:
   - If too many devices connected, WiFi can become unstable
   - Disconnect unnecessary devices
   - If company network: Contact IT to review device count

5. Update WiFi driver:
   - Windows: Device Manager > Network adapters > Right-click WiFi > Update driver
   - Mac: Update macOS to latest version (includes driver updates)

6. Change WiFi channel (if admin access):
   - Some channels less congested than others
   - Check which channels other networks use (WiFi Analyzer app)
   - Select less congested channel
   - Contact IT if need help

7. Restart router:
   - Power off for 30 seconds
   - Power back on
   - Monitor stability for 24 hours

8. If still unstable:
   - May require wired Ethernet connection as temporary workaround
   - Submit ticket to network team for WiFi assessment
```

---

### Laptop & Computer Issues

#### Common Hardware Problems

**Issue: Laptop Running Slow / Freezing**

**Symptoms:**
- Programs take long time to open
- Significant lag when typing or using mouse
- Entire system freezes or becomes unresponsive
- Fan is very loud (indicating high load)

**Possible Causes:**
- Disk full or corrupted
- Malware or virus infection
- Too many startup programs
- Outdated drivers
- Hardware failure (hard drive, RAM)
- Insufficient RAM for running applications

**Quick Troubleshooting:**

```
1. Check disk space:
   - Windows: Right-click C: drive > Properties > Look at "Used space"
   - Mac: Apple menu > About This Mac > Storage
   - If disk > 90% full: Delete unnecessary files or transfer to storage
   - If disk = 100% full: Cannot function; immediate action needed

2. Check running processes:
   - Windows: Ctrl+Shift+Esc > Task Manager > Look at CPU/Memory % usage
   - Mac: Applications > Utilities > Activity Monitor > Look at CPU/Memory %
   - If CPU consistently > 80%: Identify which process consuming resources
   - End unnecessary programs or contact IT

3. Restart computer:
   - Often solves temporary slowness issues
   - Saves and closes all applications
   - Clears temporary memory
   - Wait for full startup (can take 3-5 minutes)

4. Scan for malware:
   - Windows: Windows Security > Virus & threat protection > Scan options > Full scan
   - Mac: Run malware scanner (Malwarebytes, etc.)
   - If malware found: Remove and contact IT

5. Check Windows updates:
   - Windows: Settings > System > About > Check for updates
   - If pending: Restart computer to apply
   - Updates can cause temporary slowness while installing

6. Disable startup programs:
   - Windows: Task Manager > Startup tab > Disable unnecessary programs
   - Mac: System Preferences > General > Login Items > Remove unnecessary apps
   - Programs like chat apps, backup tools can slow startup

7. If still slow:
   - Restart in Safe Mode to check if issue persists
   - Contact IT support for deeper diagnostics
   - May require hard drive check or RAM upgrade
```

**Issue: Laptop Won't Turn On**

**Symptoms:**
- Press power button: Nothing happens
- No lights, fans, or sounds
- Screen remains black even after waiting

**Possible Causes:**
- Battery completely drained
- Power adapter faulty or disconnected
- Hardware failure
- Corrupted startup files

**Troubleshooting Steps:**

```
1. Check power adapter:
   - Verify adapter is plugged into wall outlet
   - Verify adapter connector is fully inserted into laptop
   - Check for visible damage to cable
   - Try different power outlet
   - Look for LED light on adapter (indicates power flowing)

2. Wait 30 seconds with charger connected:
   - Extremely discharged battery needs time to charge
   - LED on laptop may light up after 30-60 seconds
   - Try pressing power button again

3. Force restart:
   - Press and hold power button for 10-15 seconds
   - Some laptops have this as emergency reset

4. If laptop LED light is on but screen black:
   - Plug external monitor to HDMI/USB-C port
   - See if display appears on external monitor
   - If yes: Laptop display broken; still works but needs repair
   - If no: Laptop still not booting

5. If still not working:
   - Do NOT continue troubleshooting
   - Contact IT support immediately
   - May be battery failure, motherboard issue, or other hardware failure
```

**Issue: Overheating Laptop / Loud Fan Noise**

**Symptoms:**
- Laptop is very hot to touch
- Fan running constantly at high speed (very loud)
- Automatic shutdowns due to temperature
- Performance throttling (running slower)

**Possible Causes:**
- Dust buildup in vents
- Heavy application load (video rendering, gaming, etc.)
- Thermal paste dry or deteriorated
- Fan failure
- Insufficient airflow (blocked vents)

**Troubleshooting Steps:**

```
1. Check vents and clean:
   - Locate air vents (usually bottom and sides of laptop)
   - Use compressed air to blow out dust (do NOT use vacuum)
   - Can blow dust cans several times to get deep dust out
   - Never insert objects into vents
   - Let dust settle (1-2 minutes) before restarting

2. Improve airflow:
   - Use laptop on hard flat surface (not bed, pillow, or blanket)
   - Remove external devices if possible (USB, hubs)
   - Use laptop cooler pad (if available) to improve air circulation
   - Ensure bottom vents not blocked by hands or table

3. Close unnecessary applications:
   - Press Ctrl+Shift+Esc (Windows) or Cmd+Space+Activity Monitor (Mac)
   - Close applications not being used
   - Video/photo editing and gaming are CPU intensive

4. Check room temperature:
   - If room is very hot: Move to cooler area
   - Air conditioning helps
   - Ambient temperature affects laptop cooling

5. Update drivers and BIOS:
   - Check manufacturer website for BIOS/firmware update
   - Some updates improve thermal management
   - Restart required after update

6. If persistent despite above:
   - Laptop may need professional cleaning (fan/heatsink)
   - Contact IT support for service
   - Do NOT attempt to disassemble laptop yourself
```

---

### Password Reset & Login Issues

#### Password Reset Procedures

**Issue: Forgotten Password (Windows)**

**Self-Service Password Reset (if enabled):**

```
1. At login screen:
   - Click "Reset password" or "I forgot my password" link (may appear as question mark icon)
   - If available: Use security questions or email verification

2. If self-service reset not working:
   - Call IT Help Desk: +1-XXX-HELP
   - Verify identity (employee ID, hire date, security questions)
   - IT will reset password to temporary password
   - You'll need to change on next login
```

**Password Reset via Service Portal:**

```
1. Go to selfservice.company.com
2. Click "Password Reset" (available without login)
3. Enter employee ID or email
4. Verify identity using:
   - Email verification: Code sent to work email
   - Security questions: Answer 2-3 pre-set questions
5. Enter new password (must meet complexity requirements):
   - Minimum 12 characters
   - At least 1 uppercase letter (A-Z)
   - At least 1 number (0-9)
   - At least 1 special character (!@#$)
6. Confirm new password
7. Password updated immediately; can log in with new password

Password Requirements Example:
   ✓ MyCompany$2025Pass (valid)
   ✗ password123 (too simple, no special char)
   ✗ P@ssw0rd (too short, only 9 characters)
```

**Help Desk Assisted Password Reset:**

```
1. Call IT Help Desk: +1-XXX-HELP
2. Provide:
   - Employee ID
   - Employee name
   - Hire date
   - Last 4 of your phone number
   - Other security questions to verify identity

3. IT will:
   - Verify you are legitimate employee
   - Reset password to temporary password
   - Send temporary password to your email or read it to you
   - Explain how to change password on first login

4. First login:
   - Use temporary password
   - System will prompt to change password
   - Create new permanent password (must be unique; cannot reuse old)
   - You're now logged in with new password
```

**Issue: Account Locked Out**

**Symptoms:**
- Error message: "Account is locked out"
- Cannot log in even with correct password
- Message: "Too many login attempts"

**Causes:**
- Entered wrong password too many times (security measure)
- Automatic lockout after specific time period
- Account disabled by administrator

**Resolution:**

```
1. Wait 15-30 minutes:
   - Most accounts auto-unlock after temporary lockout period
   - Try logging in again

2. If still locked:
   - Call IT Help Desk immediately
   - Provide employee ID and verify identity
   - IT will unlock account
   - Account usually accessible within 5 minutes

3. To prevent future lockouts:
   - Use password manager to store password safely
   - Double-check CAPS LOCK is off before entering password
   - Be careful entering password (especially on unfamiliar keyboard)
```

**Issue: Cannot Log In - Wrong Password Error (even when sure password is correct)**

**Troubleshooting:**

```
1. Check CAPS LOCK:
   - Password is case-sensitive
   - Verify CAPS LOCK is OFF
   - Hint: Check CAPS LOCK indicator light on keyboard

2. Try alternate input method:
   - If on-screen keyboard: Click password field > Use on-screen keyboard to type
   - If keyboard: Try connecting external USB keyboard
   - Keyboard may have stuck keys causing wrong characters

3. Check for special characters:
   - If password contains special characters: Verify they typed correctly
   - Different keyboard layouts (US, UK, etc.) have different special char positions
   - Example: @ symbol may be Shift+' on UK keyboard

4. Language/keyboard layout:
   - Some computers have multiple language keyboards
   - If switched to different language: Special characters may be different
   - Right-click language selector > Switch to English
   - Try password again

5. Clear cached credentials (Windows):
   - Control Panel > Credential Manager
   - Click "Manage user credentials"
   - Find corporate domain credentials
   - Click > Remove
   - Next login will re-prompt for password

6. If still cannot log in:
   - Contact IT Help Desk
   - May indicate account issue or domain problem
   - IT can investigate and resolve
```

---

### Email Access Issues

**Issue: Cannot Access Email / Outlook Will Not Connect**

**Symptoms:**
- Outlook won't open or shows "Cannot connect to server"
- Error: "401 Unauthorized" or "Authentication failed"
- Outlook appears frozen trying to connect
- Email suddenly stopped working

**Troubleshooting:**

```
1. Verify internet connectivity:
   - Can you browse other websites?
   - If no: Fix WiFi/network connectivity first (see WiFi section above)

2. Check password is correct:
   - Try changing password (see Password Reset section above)
   - Passwords sometimes change automatically; may need to update in Outlook

3. Verify email address:
   - Confirm email address is correct: firstname.lastname@company.com
   - Check for typos or spaces

4. Restart Outlook:
   - Close Outlook completely
   - Ctrl+Alt+Delete > Task Manager (Windows)
   - Find "Outlook" or "OUTLOOK.EXE" in processes
   - Right-click > End Task
   - Wait 10 seconds
   - Open Outlook again

5. Check account settings:
   - Outlook > File > Account Settings > Account Settings
   - Verify Incoming (IMAP) and Outgoing (SMTP) settings:
     - Incoming server: mail.company.com:993
     - Outgoing server: mail.company.com:587
     - Use Secure Socket Layer (SSL): YES
   - If incorrect: Contact IT for correct settings

6. Try web email:
   - Go to: mail.company.com in web browser
   - Try logging in with email and password
   - If web email works: Outlook settings issue
   - If web email doesn't work: Email account issue

7. Clear Outlook cache:
   - Outlook > File > Options > Advanced > Outlook Start Options
   - Check "Start Outlook in Safe Mode"
   - Click OK
   - Restart Outlook (should open in Safe Mode)
   - If works in Safe Mode: Extension problem (add-in causing issue)
   - Contact IT to identify problematic add-in

8. If still not working:
   - Contact IT Help Desk
   - Provide error message exactly
   - Provide screenshot if possible
   - May require mailbox server restart or account reset
```

**Issue: Cannot Send Emails**

**Symptoms:**
- Emails get stuck in "Outbox"
- Error: "SMTP authentication failed" or "Cannot connect to mail server"
- Sent to some people but bouncing from others
- Server returns "550 Error: Relaying denied"

**Troubleshooting:**

```
1. Check outgoing (SMTP) server settings:
   - Outlook > File > Account Settings > Account Settings
   - Double-click email account
   - Verify:
     - Outgoing (SMTP) server: mail.company.com:587
     - Use Secure Socket Layer (SSL): YES
     - SMTP requires authentication: YES
     - Username: your full email (firstname.lastname@company.com)
     - Password: current password

2. Verify email address in "From" field:
   - Make sure sending from company.com email
   - If sending from alias: May fail if not authorized
   - Contact IT if need to send from specific address

3. Check recipient email address:
   - If certain recipients failing: May be typo in email address
   - Ask recipient to confirm their email
   - Try sending to different recipient to test

4. Restart Outlook:
   - Close Outlook completely
   - Open again after 30 seconds
   - Resend stuck email

5. Check Blocked Senders (external only):
   - If sending to external (non-company) email:
   - May be blocked by company security policy
   - Contact IT to whitelist email or domain

6. If still cannot send:
   - Contact IT Help Desk
   - Provide recipient email address(es) failing
   - Provide full error message
   - May require mailbox configuration adjustment
```

---

### Application Access & Permissions

**Issue: "Access Denied" When Opening Shared Folder or Network Drive**

**Symptoms:**
- Error: "Access Denied" or "Permission Denied" when opening network share
- Can access some folders but not others
- Recently lost access to folder

**Causes:**
- User not added to security group
- Permissions removed or changed
- User account issue
- Share temporarily unavailable

**Troubleshooting:**

```
1. Verify the share path:
   - Confirm correct folder name/path
   - Ask colleague: "What's the correct path to [folder]?"
   - Path structure: \\servername\sharename\foldername

2. Try accessing with alternate credentials:
   - Windows: Right-click folder > "Open with different user"
   - Enter domain\username (example: COMPANY\john.smith)
   - Enter password
   - If works: User account issue or wrong login
   - If fails: Permissions issue

3. Map network drive (Windows):
   - File Explorer > This PC > Right-click > Map network drive
   - Letter: Select available drive letter (Z, Y, X, etc.)
   - Folder: Enter \\servername\sharename
   - Check "Reconnect at sign-in"
   - Click Finish
   - Try accessing mapped drive

4. Check if folder recently moved:
   - Folder may have been moved to different location
   - Ask colleague or folder owner: "Where is [folder] now?"
   - Use new path to access

5. Contact folder owner:
   - Identify folder owner (can ask colleague)
   - Email owner: "I'm getting access denied on [folder path]. Can you verify my permissions?"
   - Owner may need to add you to access group

6. If still cannot access:
   - Contact IT Help Desk
   - Provide exact folder path (\\server\share\folder)
   - Provide error message
   - Provide owner name if known
   - IT can verify permissions and grant access
```

**Issue: "Session Expired" or "Application Requires Re-Authentication"**

**Symptoms:**
- Application suddenly logs out or closes
- Error: "Session expired, please log in again"
- Asked to enter password multiple times
- Cannot stay logged into application

**Causes:**
- Session timeout (inactive too long)
- Password changed
- Server restarted
- Temporary network connectivity loss
- Application security requirements

**Solutions:**

```
1. Log back in:
   - Enter username and password again
   - May require full password even if saved before

2. Change password if recent change:
   - If recently changed password: Update in application settings
   - Application may still have old password cached
   - Settings > Change Password > Enter new password

3. Clear browser cache (if web application):
   - Chrome: Settings > Privacy and security > Clear browsing data
   - Firefox: Edit > Preferences > Privacy > Clear Data
   - Edge: Settings > Privacy > Clear browsing data

4. Close and reopen application:
   - Completely close application
   - Open again fresh
   - Log in again

5. If session keeps expiring quickly:
   - Application may have strict timeout (e.g., 5 minute inactivity timeout)
   - Normal security measure for sensitive applications
   - Contact IT if timeout too short for your work

6. If cannot log in again:
   - Follow "Forgotten Password" or "Cannot Log In" sections above
```

---

### Common Hardware Errors & Diagnostics

**Blue Screen of Death (BSOD) - Windows**

**Symptom:**  
Computer suddenly shows blue screen with white error text and stops responding.

**Cause:**  
Critical system error or hardware failure.

**What to do:**

```
1. Note error message:
   - Read error code (e.g., "DRIVER_IRQL_NOT_LESS_OR_EQUAL")
   - Take photo if needed to remember

2. Restart computer:
   - Press Ctrl+Alt+Delete > Restart
   - Or power button if hanging

3. After restart:
   - If back to normal: Likely temporary issue
   - If BSOD occurs again: Indicates persistent problem

4. If BSOD repeats:
   - Try restart in Safe Mode:
     - Windows: Restart > Press F8 during startup
     - Select "Safe Mode"
   - If works in Safe Mode: Driver or startup item causing issue

5. Check for recent changes:
   - Updated Windows recently?
   - Installed new software?
   - Connected new hardware (printer, drive, etc.)?
   - Revert recent change if possible

6. Run diagnostics:
   - Windows: Settings > System > Recovery > Recovery options > See advanced startup options
   - Click "Restart now"
   - Select "Troubleshoot" > "Advanced options" > "Startup Repair"

7. If cannot fix:
   - Contact IT Help Desk immediately
   - Provide error code and description
   - Laptop may need professional diagnosis
   - Possible hardware failure or OS corruption
```

**Hard Drive Failing / Corrupted Files**

**Symptoms:**
- Files randomly disappear or become corrupted
- Frequent error messages: "The file is corrupted"
- Computer increasingly slow or freezing
- Strange clicking/beeping sounds from device
- Files cannot be accessed or opened

**Action:**

```
STOP USING DEVICE IMMEDIATELY

1. Contact IT Help Desk:
   - Describe symptoms
   - When did it start?
   - Any recent crashes or errors?
   - Save important files if still accessible

2. Do NOT:
   - Continue working on device (may worsen corruption)
   - Shut down improperly or force restart
   - Try to repair yourself
   - Restart multiple times

3. IT will:
   - Back up remaining data
   - Run diagnostics to confirm hard drive failure
   - Replace hard drive if failed
   - Restore system and files from backup

4. While waiting:
   - Use alternate device if available
   - Access files from backup or network storage
```

---

### Printer Issues

**Issue: Printer Not Working**

**Symptoms:**
- Cannot print; stuck in print queue
- Error: "Printer offline" or "Cannot connect to printer"
- Documents sent but nothing prints

**Troubleshooting:**

```
1. Check printer power and connectivity:
   - Is printer turned on? Check power button and power indicator
   - Is printer connected to network? (Check WiFi indicator or Ethernet cable)
   - If wired: Verify cable connected to both printer and network switch

2. Clear print queue (Windows):
   - Settings > Devices > Printers & scanners
   - Click printer > Open queue
   - Right-click documents > Cancel

3. Clear print queue (Mac):
   - System Preferences > Printers & Scanners
   - Select printer > Click "Delete" or "Open Print Queue"
   - Right-click documents > Cancel

4. Restart printer:
   - Turn off printer completely
   - Wait 30 seconds
   - Turn back on
   - Wait for full boot (1-2 minutes)

5. Check for paper and toner:
   - Open printer access doors
   - Verify paper loaded in tray
   - Check toner/ink level indicator
   - If low: Replace toner/ink cartridge

6. Verify correct printer selected:
   - Windows: Settings > Devices > Printers & Scanners > Set as default
   - Mac: System Preferences > Printers & Scanners > Select printer
   - When printing: Check printer name in print dialog (not sending to different printer)

7. If still not working:
   - Contact IT Help Desk
   - Provide printer name/location
   - May require printer reset or port reconfiguration
```

---

### General Computer Diagnostics

**Windows System Health Report:**

```
1. Run built-in diagnostics:
   - Settings > System > Recovery > Advanced startup options > Restart now
   - Select "Troubleshoot" > "Advanced options" > "Startup Repair" or "System Restore"

2. Check Event Viewer (errors/warnings):
   - Event Viewer > Windows Logs > System
   - Look for errors (red X) or warnings (yellow !)
   - Double-click event to see details
   - Note error codes and timestamps

3. Check Disk Health:
   - Command Prompt (Admin): chkdsk C: /f
   - Requires restart; runs on next boot
   - Scans disk for errors and repairs if possible

4. Performance Monitor:
   - Task Manager > Performance tab
   - Monitor CPU, Memory, Disk, Network usage
   - If consistently high: Identify process consuming resources
```

**Mac System Health Check:**

```
1. Run Disk Utility:
   - Applications > Utilities > Disk Utility
   - Select drive > First Aid > Run
   - Checks disk integrity and repairs if needed

2. Activity Monitor (like Task Manager):
   - Applications > Utilities > Activity Monitor
   - Monitor CPU, Memory, Disk, Network usage
   - If process consuming too much resource: Click > Force Quit

3. System Report:
   - Apple menu > About This Mac > System Report
   - View hardware specs, storage, installed software
   - Check for warnings or errors
```

---

### General Help Desk Chatbot Q&A

**Q: My laptop won't turn on. What should I do?**  
A: 1) Verify power adapter is plugged in and connected to laptop. 2) Wait 30+ seconds (battery may be completely drained). 3) Try pressing power button again. 4) If still nothing: Try force restart (hold power button 15 seconds). 5) If laptop LED lights but screen black: May be display issue; try external monitor. 6) If still nothing: Contact IT support - may be hardware failure requiring repair.

**Q: I forgot my password. How do I reset it?**  
A: Option 1 (Self-Service): Go to selfservice.company.com > Click "Password Reset" > Verify identity via email or security questions > Enter new password. Option 2 (Help Desk): Call +1-XXX-HELP (4357) > Provide employee ID and verify identity > IT will reset to temporary password > Change on next login.

**Q: I can't connect to WiFi. How do I fix it?**  
A: 1) Verify WiFi is enabled (check system tray icon, airplane mode off). 2) Move closer to router. 3) Try forgetting network and reconnecting with correct password. 4) Restart WiFi (toggle off/on). 5) Restart computer. 6) If still fails: Check if other users can connect (if no: WiFi issue; if yes: Your device issue). Contact IT support for further help.

**Q: My email isn't working. What do I check?**  
A: 1) Verify you can access mail.company.com in browser (tests if email account is working). 2) Check internet connectivity. 3) Verify your password hasn't expired. 4) Confirm outgoing (SMTP) server settings in Outlook. 5) Try restarting Outlook. 6) If still not working: Contact IT Help Desk with error message.

**Q: My computer is running very slow. How do I speed it up?**  
A: 1) Restart computer (often solves slowness). 2) Check disk space (Settings > Storage); if near full, delete unnecessary files. 3) Open Task Manager (Ctrl+Shift+Esc); close unnecessary programs. 4) Check for malware (Windows Security > Full scan). 5) Disable startup programs (Task Manager > Startup tab). 6) Update Windows. 7) If persistent: Contact IT; may need hardware upgrade or deeper diagnostics.

**Q: I got an "Access Denied" error. How do I fix it?**  
A: 1) Verify correct folder path/network share name. 2) Confirm you're logged in with correct account. 3) Try accessing from different device (tests if folder or device is issue). 4) Contact the folder owner: Ask to verify your permissions. 5) If owner doesn't know: Contact IT Help Desk with exact folder path - they can verify permissions and grant access.

**Q: I keep getting logged out of applications. Why?**  
A: Most likely: Session timeout (if inactive too long). Try: 1) Log back in. 2) If recently changed password: Update password in application settings. 3) Restart application. 4) Clear browser cache if web app. 5) Some applications have strict short timeouts (5-10 minutes) for security - this is normal. 6) If can't stay logged in: Contact IT support.

**Q: My printer won't print. How do I fix it?**  
A: 1) Verify printer is powered on and connected to network. 2) Check paper and toner levels. 3) Clear stuck print jobs (Settings > Printers > Open queue > Cancel). 4) Restart printer (power off 30 sec, power back on). 5) Verify correct printer selected when printing. 6) If still not working: Contact IT Help Desk with printer name/location.

**Q: I see error message "File is corrupted" or hear clicking sounds from device. What do I do?**  
A: STOP using device immediately. Contact IT Help Desk RIGHT NOW. Do NOT restart or force shutdown - this may worsen damage. Provide: 1) When did this start? 2) What were you doing? 3) Any crashes before this? 4) Where is device? IT will back up data and diagnose hard drive failure.

---

## Configuration Management

### Configuration Management Overview

**Definition:**  
Configuration Management is the process of identifying, recording, maintaining, and controlling the configuration of IT infrastructure components (Configuration Items or CIs) throughout their lifecycle.

**Core Purpose:**
- Maintain accurate, up-to-date inventory of all IT infrastructure
- Understand relationships and dependencies between components
- Support troubleshooting and change management with accurate data
- Verify compliance with approved configurations
- Enable faster incident resolution through better asset visibility

### Configuration Management Database (CMDB)

**Definition:**  
The CMDB is the central repository that stores information about all Configuration Items (CIs) and their relationships.

**Key Information Stored in CMDB:**

| Attribute | Definition | Example |
|---|---|---|
| **CI ID** | Unique identifier | CI-2024-005678 |
| **CI Name** | Descriptive name | "Production Email Server" |
| **CI Type** | Category of component | Server, Application, Database, Network Device |
| **Owner** | Person/team responsible | "Database Team" |
| **Status** | Lifecycle stage | Active, Retired, Development, Test |
| **Location** | Physical/logical location | "Data Center A, Rack 12" |
| **Manufacturer** | Vendor/manufacturer | Dell, Microsoft, IBM |
| **Model** | Product model | PowerEdge R740, Windows Server 2022 |
| **Serial Number** | Unique manufacturer identifier | CN6821V8P7 |
| **Asset Tag** | Organization asset ID | HW-2024-001234 |
| **Installed Date** | When deployed to production | 2024-03-15 |
| **Support End Date** | Warranty/support expiration | 2027-03-14 |
| **Version/Build** | Software version | 15.2.3, Build 20230415 |
| **Configuration Details** | Specific configuration info | CPU: 16 cores, RAM: 256GB, OS: Windows Server 2022 |
| **Dependencies** | Related CIs | Depends on: Load Balancer 1, Database Server 2 |
| **Related Documents** | Links to procedures, diagrams | Link to runbook, architecture diagram |

### CI Relationships & Dependency Mapping

**Types of CI Relationships:**

| Relationship Type | Definition | Example |
|---|---|---|
| **Depends On** | Component requires other component to function | Application depends on database server |
| **Supports** | Component provides services to other component | Email server supports users |
| **Uses** | Component uses resources from other component | VM uses storage array |
| **Connects To** | Physical/network connection between components | Server connects to network switch |
| **Hosts** | Component runs/hosts another component | VM host runs 5 virtual machines |
| **Related To** | Logical relationship | Incident related to problem ticket |

---

## Integration: ITAM & ITSM

### How ITAM & ITSM Work Together

**ITAM focuses on:**
- Asset procurement, deployment, refresh, and retirement
- License compliance and cost management
- Asset lifecycle optimization
- Vendor management and contracts

**ITSM focuses on:**
- Service delivery and support
- Incident response and service restoration
- Change management and deployment
- Problem management and root cause analysis

**Where They Integrate:**

| Integration Point | ITAM Role | ITSM Role | Mutual Benefit |
|---|---|---|---|
| **Incident Resolution** | Provide asset information (CI data, configurations, support status) | Use asset data to troubleshoot faster; route to specialized support teams | Faster incident resolution; accurate diagnosis |
| **Change Planning** | Validate asset readiness for new software/updates; assess license availability | Coordinate change deployment; validate asset is on support; test compatibility | Successful deployments; prevented compatibility issues |
| **Asset Refresh** | Plan refresh cycle; coordinate procurement | Ensure user disruption is minimized; coordinate service transition | Timely equipment replacement; minimal service impact |
| **Problem Resolution** | Identify if issue is hardware age/failure; recommend replacement; provide asset usage data | Coordinate with ITAM for hardware refresh if problem is age-related | Prevent recurring incidents through hardware refresh |
| **Compliance & Audits** | Track license compliance; audit asset configuration | Verify service delivery compliance (SLAs); track incident trends | Complete compliance picture; identified risks mitigated |

---

## Common Templates & Forms

### Incident Report Template

**Incident Summary Report (for P1/P2 incidents):**

```
INCIDENT SUMMARY REPORT

Incident ID:                INC-2025-XXXXX
Incident Title:             [Title]
Date/Time of Incident:      [Date and duration]
Impact:                     [Number of users, systems affected, business impact]
Status:                     [Resolved / Monitoring / Escalated]

EXECUTIVE SUMMARY
[2-3 sentences summarizing what happened and current status]

INCIDENT TIMELINE
[Chronological list of key events and actions]

ROOT CAUSE (if known)
[Initial assessment or determined root cause]

ACTIONS TAKEN
[List of steps taken to resolve or mitigate]

CURRENT STATUS
[Current state of systems and services]

OUTSTANDING ITEMS
[If not yet fully resolved, what remains to be done?]

NEXT STEPS
- [Immediate next step]
- [Follow-up investigation]
- [Prevention measures]
```

---

## Service Level Agreements (SLAs)

### SLA Framework

**Definition:**  
Service Level Agreements define measurable commitments between IT service provider and business customers regarding service availability, performance, and support response times.

**Sample SLA: Help Desk Support**

```
SERVICE: IT Help Desk Support

PASSWORD RESET:
- Response: Immediate (self-service) or 15 minutes (phone)
- Resolution: 15 minutes (self-service) or 1 hour (phone)
- SLA Target: 90% within 1 hour

TECHNICAL SUPPORT:
- P1 (Critical): Response 15 min, Resolution 2 hours
- P2 (High): Response 30 min, Resolution 4 hours
- P3 (Medium): Response 4 hours, Resolution 8 business hours
- P4 (Low): Response 24 hours, Resolution 48 hours

SUPPORT HOURS:
- Standard: Monday-Friday, 7am-6pm
- Extended: Monday-Friday, 7am-10pm (additional charge)

CONTACT METHODS:
- Phone: +1-XXX-HELP (4357)
- Email: itsupport@company.com
- Chat: Teams #itsupport
- Portal: selfservice.company.com
```

---

## Policies & Best Practices

### IT Support Best Practices

**For End Users:**
- Report issues promptly via proper channels (portal, phone, email, chat)
- Provide accurate information when submitting tickets (error messages, steps taken, affected systems)
- Try basic troubleshooting first (restart, clear cache, check connections)
- Document what happened and when issue started
- Be patient during diagnosis; provide requested information quickly
- Escalate to appropriate team if issue not resolved after first contact

**For Support Staff:**
- Listen carefully to user description of problem
- Ask clarifying questions to understand issue fully
- Try to reproduce issue to understand scope
- Document all troubleshooting steps taken
- Communicate status regularly, especially for longer resolutions
- Escalate to specialized team if beyond support level
- Document resolution for knowledge base
- Follow up after resolution to confirm satisfaction

---

## FAQ: Common Chatbot Questions

**Q: What's the difference between an incident and a problem?**  
A: Incident = unplanned service disruption (needs urgent fix to restore service). Problem = root cause of incidents (prevents future incidents). Example: Server down = incident; missing database index causing server to crash = problem.

**Q: Should I request a change or submit a service request?**  
A: Service Request = pre-approved, low-risk work (password reset, new user, software install). Change = modification to production infrastructure (needs CAB approval). When in doubt, ask IT help desk for guidance.

**Q: How long will my service request take?**  
A: Depends on type: Password reset (15 min-1 hr), Software install (1 day), Hardware (3-5 days), Access grant (4-8 hrs). Check SLA for your request category.

**Q: What should I do if I think something is a critical incident?**  
A: Call IT Help Desk immediately (+1-XXX-HELP) and explain what's down and who's affected. Email itsupport@company.com as backup. Don't wait to submit through portal; verbal escalation is faster for critical issues.

**Q: How do I find information about an asset or system?**  
A: Check CMDB portal (cmdb.company.com) or ask IT help desk. Provide asset tag, hostname, or system name. This gives you owner, configuration, related systems, support info.

**Q: My device won't turn on. What do I do?**  
A: First, verify power adapter is plugged in and connected to your device. Wait 30+ seconds (battery may be completely drained). Press power button again. If still nothing, contact IT Help Desk immediately - may be hardware failure.

**Q: I can't connect to WiFi. How do I fix it?**  
A: Check: 1) WiFi is enabled (check system tray). 2) Airplane mode is OFF. 3) You're entering correct password. 4) Try moving closer to router. 5) Restart WiFi on your device. If other users can connect and you can't, contact IT support.

**Q: My computer is running very slow. What should I do?**  
A: Try: 1) Restart computer. 2) Check disk space (if near full: delete files). 3) Close unnecessary programs (Ctrl+Shift+Esc). 4) Scan for malware. 5) Update Windows. If still slow, contact IT support - may need hardware upgrade or deeper diagnostics.

**Q: How do I reset my password?**  
A: Go to selfservice.company.com > Click "Password Reset" > Verify via email or security questions > Enter new password. Or call IT Help Desk: +1-XXX-HELP. Password must have: 12+ chars, 1 uppercase, 1 number, 1 special character.

---

## Document Control

| Version | Date | Author | Changes |
|---|---|---|---|
| 1.0 | December 2025 | IT Knowledge Management | Initial creation |
| 1.1 | December 2025 | IT Knowledge Management | Added IT Support & Help Desk section |

**Update Frequency:** Quarterly (or as processes change)  
**Next Review Date:** March 2026

---

**END OF KNOWLEDGE BASE**

This knowledge base is designed for RAG (Retrieval-Augmented Generation) chatbot systems and can be chunked by section headers for optimal LLM retrieval and context window management. It includes comprehensive ITAM & ITSM processes plus detailed IT Support troubleshooting guides for common user issues.