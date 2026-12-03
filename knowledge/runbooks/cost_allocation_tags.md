---
title: Cost allocation and tagging policy
category: cost_allocation_tags
service: *
usage_type_pattern: untagged
allowed_roles: engineer,finance,admin
---

# Cost allocation and tagging policy

## Policy
Every resource must carry `team`, `service` and `env` tags. Untagged spend is reported weekly to engineering managers.

## Symptoms
An account's bill rises but no resource tagged to the owning team changed. The increase sits in line items with an
empty `team` tag: a resource created outside the usual Terraform modules, a console experiment, or an auto-created
resource (snapshots, log groups, replicas) that does not inherit tags.

## How to confirm
1. Group the account's cost by the `team` tag and compare untagged spend in the anomaly window with the baseline.
2. List the untagged resource IDs with the largest increase and when they were first seen.
3. Use CloudTrail (`RunInstances`, `CreateDBInstance`, `CreateBucket`, `CreateFunction`) to find who created each one.

## Fix
- Tag the resource with the owning `team` (or terminate it if nobody claims it within the review window).
- Add the tag to the Terraform module or launch template that created it so the next one inherits it.
- Activate `team` as a cost allocation tag and add an AWS Config rule (`required-tags`) that flags untagged resources.

## Investigating any anomaly
1. Identify the account, service and usage type with the largest change versus the trailing baseline.
2. Drill into resource IDs first seen in the anomaly window.
3. Use CloudTrail to find who created the resource and when.
4. Open a ticket with the owning team and link this investigation.
