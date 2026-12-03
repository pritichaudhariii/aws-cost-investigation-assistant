# Evaluation results

| Metric | Value |
|---|---|
| role | engineer |
| retrieval_mode | question |
| tier | all |
| scenarios | 50 |
| root_cause_accuracy | 0.14 |
| driver_accuracy | 1.0 |
| retrieval_hit@1 | 0.14 |
| retrieval_hit@3 | 0.34 |
| mrr | 0.225 |
| delta_error_median | 0.014 |
| latency_p50_ms | 6.2 |
| latency_p95_ms | 7.3 |
| cost_per_query_usd | 0.0 |
| isolation_violations | 0 |
| cross_team_requests_blocked | 50 |
| pii_leaks | 0 |

## Per tier

| Metric | clean | hard |
|---|---|---|
| scenarios | 30 | 20 |
| root_cause_accuracy | 0.1 | 0.2 |
| driver_accuracy | 1.0 | 1.0 |
| retrieval_hit@1 | 0.1 | 0.2 |
| retrieval_hit@3 | 0.367 | 0.3 |
| mrr | 0.214 | 0.242 |
| delta_error_median | 0.009 | 0.015 |
| latency_p50_ms | 6.1 | 6.2 |
| latency_p95_ms | 6.7 | 7.3 |

| Scenario | Tier | Labelled cause | Predicted | Correct | Top driver correct | Gold runbook rank | Injected $/day | Reported $/day | Latency (ms) | Description |
|---|---|---|---|---|---|---|---|---|---|---|
| S01 | clean | nat_gateway_data_processing | cross_region_transfer | no | yes | None | 131.23 | 132.02 | 8.3 | Container image pulls and S3 traffic routed through the NAT gateway instead of VPC endpoints |
| S02 | clean | idle_ec2_instances | cost_allocation_tags | no | yes | None | 113.3 | 111.52 | 7.0 | Load-test instances left running after the test finished |
| S03 | clean | ebs_snapshot_growth | dynamodb_on_demand_spike | no | yes | None | 54.79 | 54.7 | 6.3 | Nightly snapshots without a retention policy accumulating |
| S04 | clean | s3_request_spike | dynamodb_on_demand_spike | no | yes | None | 124.07 | 123.56 | 6.1 | A client retry loop issuing millions of PUT/LIST requests |
| S05 | clean | s3_storage_no_lifecycle | dynamodb_on_demand_spike | no | yes | 3 | 115.8 | 111.7 | 6.1 | Raw log bucket growing without lifecycle rules to Glacier or expiry |
| S06 | clean | cloudwatch_logs_ingestion | dynamodb_on_demand_spike | no | yes | None | 114.89 | 113.06 | 6.2 | Debug-level logging enabled in production |
| S07 | clean | lambda_recursive_loop | nat_gateway_data_processing | no | yes | 2 | 138.85 | 136.77 | 6.1 | A Lambda writing back to the bucket that triggers it, causing a recursive loop |
| S08 | clean | rds_overprovisioned | dynamodb_on_demand_spike | no | yes | None | 100.35 | 99.72 | 6.1 | A new reporting database sized far above its utilisation |
| S09 | clean | dynamodb_on_demand_spike | dynamodb_on_demand_spike | yes | yes | 1 | 110.05 | 110.6 | 6.2 | A backfill job writing to an on-demand table at full speed |
| S10 | clean | cross_region_transfer | cross_region_transfer | yes | yes | 1 | 119.89 | 116.91 | 6.2 | Cross-region replication of a high-churn bucket |
| S11 | clean | nat_gateway_data_processing | cost_allocation_tags | no | yes | 2 | 197.75 | 194.83 | 6.1 | Container image pulls and S3 traffic routed through the NAT gateway instead of VPC endpoints |
| S12 | clean | idle_ec2_instances | cost_allocation_tags | no | yes | None | 155.39 | 153.88 | 6.2 | Load-test instances left running after the test finished |
| S13 | clean | ebs_snapshot_growth | nat_gateway_data_processing | no | yes | None | 87.84 | 87.46 | 6.1 | Nightly snapshots without a retention policy accumulating |
| S14 | clean | s3_request_spike | cost_allocation_tags | no | yes | None | 171.71 | 171.61 | 6.2 | A client retry loop issuing millions of PUT/LIST requests |
| S15 | clean | s3_storage_no_lifecycle | nat_gateway_data_processing | no | yes | 3 | 152.67 | 146.49 | 6.1 | Raw log bucket growing without lifecycle rules to Glacier or expiry |
| S16 | clean | cloudwatch_logs_ingestion | nat_gateway_data_processing | no | yes | None | 133.91 | 128.33 | 6.1 | Debug-level logging enabled in production |
| S17 | clean | lambda_recursive_loop | cost_allocation_tags | no | yes | 3 | 274.21 | 272.99 | 6.1 | A Lambda writing back to the bucket that triggers it, causing a recursive loop |
| S18 | clean | rds_overprovisioned | cost_allocation_tags | no | yes | None | 125.8 | 125.27 | 6.1 | A new reporting database sized far above its utilisation |
| S19 | clean | dynamodb_on_demand_spike | cost_allocation_tags | no | yes | None | 182.5 | 177.84 | 6.1 | A backfill job writing to an on-demand table at full speed |
| S20 | clean | cross_region_transfer | nat_gateway_data_processing | no | yes | 2 | 141.76 | 140.33 | 6.1 | Cross-region replication of a high-churn bucket |
| S21 | clean | nat_gateway_data_processing | cross_region_transfer | no | yes | None | 395.55 | 395.23 | 6.0 | Container image pulls and S3 traffic routed through the NAT gateway instead of VPC endpoints |
| S22 | clean | idle_ec2_instances | cost_allocation_tags | no | yes | None | 260.51 | 260.18 | 6.1 | Load-test instances left running after the test finished |
| S23 | clean | ebs_snapshot_growth | cross_region_transfer | no | yes | None | 113.27 | 114.11 | 6.1 | Nightly snapshots without a retention policy accumulating |
| S24 | clean | s3_request_spike | cost_allocation_tags | no | yes | None | 329.99 | 327.01 | 6.1 | A client retry loop issuing millions of PUT/LIST requests |
| S25 | clean | s3_storage_no_lifecycle | cross_region_transfer | no | yes | 3 | 189.59 | 186.48 | 6.1 | Raw log bucket growing without lifecycle rules to Glacier or expiry |
| S26 | clean | cloudwatch_logs_ingestion | cross_region_transfer | no | yes | None | 200.24 | 196.54 | 6.1 | Debug-level logging enabled in production |
| S27 | clean | lambda_recursive_loop | cross_region_transfer | no | yes | 3 | 296.23 | 293.99 | 6.1 | A Lambda writing back to the bucket that triggers it, causing a recursive loop |
| S28 | clean | rds_overprovisioned | cost_allocation_tags | no | yes | None | 208.81 | 208.88 | 6.2 | A new reporting database sized far above its utilisation |
| S29 | clean | dynamodb_on_demand_spike | cost_allocation_tags | no | yes | 4 | 278.51 | 273.65 | 6.2 | A backfill job writing to an on-demand table at full speed |
| S30 | clean | cross_region_transfer | cross_region_transfer | yes | yes | 1 | 235.03 | 233.88 | 6.2 | Cross-region replication of a high-churn bucket |
| H01 | hard | ebs_snapshot_growth | cost_allocation_tags | no | yes | None | 47.98 | 49.74 | 6.2 | Gradual 5-day ramp of EBS:SnapshotUsage on snap-payments-nightly instead of a step change |
| H02 | hard | nat_gateway_data_processing | idle_ec2_instances | no | yes | None | 344.44 | 339.59 | 6.2 | Two concurrent increases: AmazonEC2 nat-search-a (+$234/day, labelled) and AWSLambda fn-search-thumbnailer (+$82/day but a ~16380% jump) |
| H03 | hard | cloudwatch_logs_ingestion | cross_region_transfer | no | yes | None | 78.14 | 78.19 | 7.3 | Team compute is weekday-heavy, scaled in at weekends; window is last 5 days ending Friday, real anomaly is a modest +$52/day on /aws/data-platform/app |
| H04 | hard | cost_allocation_tags | cost_allocation_tags | yes | yes | 1 | 146.21 | 144.05 | 6.2 | New AmazonEC2 resource i-acct7654-loadtest1 in mobile's account with no team tag (+$144/day untagged) |
| H05 | hard | nat_gateway_data_processing | dynamodb_on_demand_spike | no | yes | 3 | 293.28 | 293.33 | 6.1 | Sustained +$117/day on nat-payments-a; decoy one-day $1310 spike on AWSDataTransfer payments-replication (2026-09-24) that already reverted |
| H06 | hard | s3_storage_no_lifecycle | nat_gateway_data_processing | no | yes | None | 97.93 | 94.2 | 6.1 | Gradual 6-day ramp of TimedStorage-ByteHrs on data-platform-raw-logs instead of a step change |
| H07 | hard | s3_request_spike | cost_allocation_tags | no | yes | None | 270.52 | 264.23 | 6.2 | Two concurrent increases: AmazonS3 mobile-assets (+$210/day, labelled) and AmazonRDS db-mobile-reporting (+$74/day but a ~14700% jump) |
| H08 | hard | ebs_snapshot_growth | cross_region_transfer | no | yes | None | 55.99 | 53.24 | 7.2 | Team compute is weekend batch-heavy; window is last 4 days ending Sunday, real anomaly is a modest +$33/day on snap-payments-nightly |
| H09 | hard | cost_allocation_tags | cost_allocation_tags | yes | yes | 1 | 134.58 | 129.75 | 6.2 | New AmazonRDS resource db-acct5432-reporting in search's account with no team tag (+$126/day untagged) |
| H10 | hard | dynamodb_on_demand_spike | nat_gateway_data_processing | no | yes | None | 209.27 | 208.04 | 6.1 | Sustained +$76/day on tbl-data-platform-events; decoy one-day $857 spike on AWSLambda fn-data-platform-thumbnailer (2026-09-26) that already reverted |
| H11 | hard | cloudwatch_logs_ingestion | cost_allocation_tags | no | yes | None | 132.87 | 130.93 | 6.2 | Gradual 7-day ramp of DataProcessing-Bytes on /aws/payments/app instead of a step change |
| H12 | hard | cloudwatch_logs_ingestion | cost_allocation_tags | no | yes | None | 247.48 | 243.88 | 6.2 | Two concurrent increases: AmazonCloudWatch /aws/search/app (+$165/day, labelled) and AmazonEC2 i-search-loadtest2 (+$58/day but a ~11550% jump) |
| H13 | hard | s3_request_spike | cross_region_transfer | no | yes | None | 101.63 | 98.56 | 7.2 | Team compute is weekday-heavy, scaled in at weekends; window is last 5 days ending Friday, real anomaly is a modest +$74/day on data-platform-assets |
| H14 | hard | cost_allocation_tags | cost_allocation_tags | yes | yes | 1 | 132.42 | 130.4 | 6.8 | New AmazonS3 resource acct7654-raw-logs in mobile's account with no team tag (+$120/day untagged) |
| H15 | hard | cloudwatch_logs_ingestion | cross_region_transfer | no | yes | None | 185.98 | 181.5 | 6.2 | Sustained +$68/day on /aws/payments/app; decoy one-day $1080 spike on AmazonEC2 i-payments-loadtest3 (2026-09-21) that already reverted |
| H16 | hard | nat_gateway_data_processing | s3_request_spike | no | yes | None | 274.73 | 268.15 | 6.1 | Gradual 5-day ramp of NatGateway-Bytes on nat-data-platform-a instead of a step change |
| H17 | hard | dynamodb_on_demand_spike | idle_ec2_instances | no | yes | 2 | 266.34 | 261.28 | 6.2 | Two concurrent increases: AmazonDynamoDB tbl-mobile-events (+$204/day, labelled) and AWSDataTransfer mobile-replication (+$71/day but a ~14280% jump) |
| H18 | hard | s3_storage_no_lifecycle | cross_region_transfer | no | yes | None | 61.84 | 61.08 | 7.3 | Team compute is weekend batch-heavy; window is last 4 days ending Sunday, real anomaly is a modest +$42/day on payments-raw-logs |
| H19 | hard | cost_allocation_tags | cost_allocation_tags | yes | yes | 1 | 252.52 | 251.24 | 6.3 | New AWSLambda resource fn-acct5432-thumbnailer in search's account with no team tag (+$253/day untagged) |
| H20 | hard | rds_overprovisioned | dynamodb_on_demand_spike | no | yes | None | 153.45 | 153.29 | 6.2 | Sustained +$63/day on db-data-platform-reporting; decoy one-day $706 spike on AmazonS3 data-platform-assets (2026-09-24) that already reverted |
