# Evaluation results

| Metric | Value |
|---|---|
| role | engineer |
| retrieval_mode | driver |
| tier | all |
| scenarios | 50 |
| root_cause_accuracy | 1.0 |
| driver_accuracy | 1.0 |
| retrieval_hit@1 | 1.0 |
| retrieval_hit@3 | 1.0 |
| mrr | 1.0 |
| delta_error_median | 0.014 |
| latency_p50_ms | 1598.0 |
| latency_p95_ms | 12952.7 |
| cost_per_query_usd | 0.0009 |
| isolation_violations | 0 |
| cross_team_requests_blocked | 50 |
| pii_leaks | 0 |

## Per tier

| Metric | clean | hard |
|---|---|---|
| scenarios | 30 | 20 |
| root_cause_accuracy | 1.0 | 1.0 |
| driver_accuracy | 1.0 | 1.0 |
| retrieval_hit@1 | 1.0 | 1.0 |
| retrieval_hit@3 | 1.0 | 1.0 |
| mrr | 1.0 | 1.0 |
| delta_error_median | 0.009 | 0.015 |
| latency_p50_ms | 2318.8 | 1285.8 |
| latency_p95_ms | 14248.1 | 10142.3 |

| Scenario | Tier | Labelled cause | Predicted | Correct | Top driver correct | Gold runbook rank | Injected $/day | Reported $/day | Latency (ms) | Description |
|---|---|---|---|---|---|---|---|---|---|---|
| S01 | clean | nat_gateway_data_processing | nat_gateway_data_processing | yes | yes | 1 | 131.23 | 132.02 | 1312.6 | Container image pulls and S3 traffic routed through the NAT gateway instead of VPC endpoints |
| S02 | clean | idle_ec2_instances | idle_ec2_instances | yes | yes | 1 | 113.3 | 111.52 | 1373.6 | Load-test instances left running after the test finished |
| S03 | clean | ebs_snapshot_growth | ebs_snapshot_growth | yes | yes | 1 | 54.79 | 54.7 | 2809.3 | Nightly snapshots without a retention policy accumulating |
| S04 | clean | s3_request_spike | s3_request_spike | yes | yes | 1 | 124.07 | 123.56 | 1564.8 | A client retry loop issuing millions of PUT/LIST requests |
| S05 | clean | s3_storage_no_lifecycle | s3_storage_no_lifecycle | yes | yes | 1 | 115.8 | 111.7 | 30765.9 | Raw log bucket growing without lifecycle rules to Glacier or expiry |
| S06 | clean | cloudwatch_logs_ingestion | cloudwatch_logs_ingestion | yes | yes | 1 | 114.89 | 113.06 | 4684.6 | Debug-level logging enabled in production |
| S07 | clean | lambda_recursive_loop | lambda_recursive_loop | yes | yes | 1 | 138.85 | 136.77 | 7744.1 | A Lambda writing back to the bucket that triggers it, causing a recursive loop |
| S08 | clean | rds_overprovisioned | rds_overprovisioned | yes | yes | 1 | 100.35 | 99.72 | 2855.5 | A new reporting database sized far above its utilisation |
| S09 | clean | dynamodb_on_demand_spike | dynamodb_on_demand_spike | yes | yes | 1 | 110.05 | 110.6 | 1227.3 | A backfill job writing to an on-demand table at full speed |
| S10 | clean | cross_region_transfer | cross_region_transfer | yes | yes | 1 | 119.89 | 116.91 | 2758.1 | Cross-region replication of a high-churn bucket |
| S11 | clean | nat_gateway_data_processing | nat_gateway_data_processing | yes | yes | 1 | 197.75 | 194.83 | 5786.0 | Container image pulls and S3 traffic routed through the NAT gateway instead of VPC endpoints |
| S12 | clean | idle_ec2_instances | idle_ec2_instances | yes | yes | 1 | 155.39 | 153.88 | 2300.5 | Load-test instances left running after the test finished |
| S13 | clean | ebs_snapshot_growth | ebs_snapshot_growth | yes | yes | 1 | 87.84 | 87.46 | 1033.9 | Nightly snapshots without a retention policy accumulating |
| S14 | clean | s3_request_spike | s3_request_spike | yes | yes | 1 | 171.71 | 171.61 | 6710.2 | A client retry loop issuing millions of PUT/LIST requests |
| S15 | clean | s3_storage_no_lifecycle | s3_storage_no_lifecycle | yes | yes | 1 | 152.67 | 146.49 | 2337.0 | Raw log bucket growing without lifecycle rules to Glacier or expiry |
| S16 | clean | cloudwatch_logs_ingestion | cloudwatch_logs_ingestion | yes | yes | 1 | 133.91 | 128.33 | 5344.5 | Debug-level logging enabled in production |
| S17 | clean | lambda_recursive_loop | lambda_recursive_loop | yes | yes | 1 | 274.21 | 272.99 | 1255.0 | A Lambda writing back to the bucket that triggers it, causing a recursive loop |
| S18 | clean | rds_overprovisioned | rds_overprovisioned | yes | yes | 1 | 125.8 | 125.27 | 4287.4 | A new reporting database sized far above its utilisation |
| S19 | clean | dynamodb_on_demand_spike | dynamodb_on_demand_spike | yes | yes | 1 | 182.5 | 177.84 | 1237.5 | A backfill job writing to an on-demand table at full speed |
| S20 | clean | cross_region_transfer | cross_region_transfer | yes | yes | 1 | 141.76 | 140.33 | 1488.5 | Cross-region replication of a high-churn bucket |
| S21 | clean | nat_gateway_data_processing | nat_gateway_data_processing | yes | yes | 1 | 395.55 | 395.23 | 9008.6 | Container image pulls and S3 traffic routed through the NAT gateway instead of VPC endpoints |
| S22 | clean | idle_ec2_instances | idle_ec2_instances | yes | yes | 1 | 260.51 | 260.18 | 1631.2 | Load-test instances left running after the test finished |
| S23 | clean | ebs_snapshot_growth | ebs_snapshot_growth | yes | yes | 1 | 113.27 | 114.11 | 1022.0 | Nightly snapshots without a retention policy accumulating |
| S24 | clean | s3_request_spike | s3_request_spike | yes | yes | 1 | 329.99 | 327.01 | 1090.7 | A client retry loop issuing millions of PUT/LIST requests |
| S25 | clean | s3_storage_no_lifecycle | s3_storage_no_lifecycle | yes | yes | 1 | 189.59 | 186.48 | 7328.5 | Raw log bucket growing without lifecycle rules to Glacier or expiry |
| S26 | clean | cloudwatch_logs_ingestion | cloudwatch_logs_ingestion | yes | yes | 1 | 200.24 | 196.54 | 1175.9 | Debug-level logging enabled in production |
| S27 | clean | lambda_recursive_loop | lambda_recursive_loop | yes | yes | 1 | 296.23 | 293.99 | 18534.9 | A Lambda writing back to the bucket that triggers it, causing a recursive loop |
| S28 | clean | rds_overprovisioned | rds_overprovisioned | yes | yes | 1 | 208.81 | 208.88 | 959.4 | A new reporting database sized far above its utilisation |
| S29 | clean | dynamodb_on_demand_spike | dynamodb_on_demand_spike | yes | yes | 1 | 278.51 | 273.65 | 1100.7 | A backfill job writing to an on-demand table at full speed |
| S30 | clean | cross_region_transfer | cross_region_transfer | yes | yes | 1 | 235.03 | 233.88 | 3207.3 | Cross-region replication of a high-churn bucket |
| H01 | hard | ebs_snapshot_growth | ebs_snapshot_growth | yes | yes | 1 | 47.98 | 49.74 | 1260.7 | Gradual 5-day ramp of EBS:SnapshotUsage on snap-payments-nightly instead of a step change |
| H02 | hard | nat_gateway_data_processing | nat_gateway_data_processing | yes | yes | 1 | 344.44 | 339.59 | 2233.2 | Two concurrent increases: AmazonEC2 nat-search-a (+$234/day, labelled) and AWSLambda fn-search-thumbnailer (+$82/day but a ~16380% jump) |
| H03 | hard | cloudwatch_logs_ingestion | cloudwatch_logs_ingestion | yes | yes | 1 | 78.14 | 78.19 | 989.5 | Team compute is weekday-heavy, scaled in at weekends; window is last 5 days ending Friday, real anomaly is a modest +$52/day on /aws/data-platform/app |
| H04 | hard | cost_allocation_tags | cost_allocation_tags | yes | yes | 1 | 146.21 | 144.05 | 4403.6 | New AmazonEC2 resource i-acct7654-loadtest1 in mobile's account with no team tag (+$144/day untagged) |
| H05 | hard | nat_gateway_data_processing | nat_gateway_data_processing | yes | yes | 1 | 293.28 | 293.33 | 1142.2 | Sustained +$117/day on nat-payments-a; decoy one-day $1310 spike on AWSDataTransfer payments-replication (2026-09-24) that already reverted |
| H06 | hard | s3_storage_no_lifecycle | s3_storage_no_lifecycle | yes | yes | 1 | 97.93 | 94.2 | 1242.3 | Gradual 6-day ramp of TimedStorage-ByteHrs on data-platform-raw-logs instead of a step change |
| H07 | hard | s3_request_spike | s3_request_spike | yes | yes | 1 | 270.52 | 264.23 | 889.0 | Two concurrent increases: AmazonS3 mobile-assets (+$210/day, labelled) and AmazonRDS db-mobile-reporting (+$74/day but a ~14700% jump) |
| H08 | hard | ebs_snapshot_growth | ebs_snapshot_growth | yes | yes | 1 | 55.99 | 53.24 | 4609.1 | Team compute is weekend batch-heavy; window is last 4 days ending Sunday, real anomaly is a modest +$33/day on snap-payments-nightly |
| H09 | hard | cost_allocation_tags | cost_allocation_tags | yes | yes | 1 | 134.58 | 129.75 | 9861.3 | New AmazonRDS resource db-acct5432-reporting in search's account with no team tag (+$126/day untagged) |
| H10 | hard | dynamodb_on_demand_spike | dynamodb_on_demand_spike | yes | yes | 1 | 209.27 | 208.04 | 5709.8 | Sustained +$76/day on tbl-data-platform-events; decoy one-day $857 spike on AWSLambda fn-data-platform-thumbnailer (2026-09-26) that already reverted |
| H11 | hard | cloudwatch_logs_ingestion | cloudwatch_logs_ingestion | yes | yes | 1 | 132.87 | 130.93 | 1178.1 | Gradual 7-day ramp of DataProcessing-Bytes on /aws/payments/app instead of a step change |
| H12 | hard | cloudwatch_logs_ingestion | cloudwatch_logs_ingestion | yes | yes | 1 | 247.48 | 243.88 | 4007.0 | Two concurrent increases: AmazonCloudWatch /aws/search/app (+$165/day, labelled) and AmazonEC2 i-search-loadtest2 (+$58/day but a ~11550% jump) |
| H13 | hard | s3_request_spike | s3_request_spike | yes | yes | 1 | 101.63 | 98.56 | 15482.1 | Team compute is weekday-heavy, scaled in at weekends; window is last 5 days ending Friday, real anomaly is a modest +$74/day on data-platform-assets |
| H14 | hard | cost_allocation_tags | cost_allocation_tags | yes | yes | 1 | 132.42 | 130.4 | 1143.3 | New AmazonS3 resource acct7654-raw-logs in mobile's account with no team tag (+$120/day untagged) |
| H15 | hard | cloudwatch_logs_ingestion | cloudwatch_logs_ingestion | yes | yes | 1 | 185.98 | 181.5 | 2571.9 | Sustained +$68/day on /aws/payments/app; decoy one-day $1080 spike on AmazonEC2 i-payments-loadtest3 (2026-09-21) that already reverted |
| H16 | hard | nat_gateway_data_processing | nat_gateway_data_processing | yes | yes | 1 | 274.73 | 268.15 | 1515.8 | Gradual 5-day ramp of NatGateway-Bytes on nat-data-platform-a instead of a step change |
| H17 | hard | dynamodb_on_demand_spike | dynamodb_on_demand_spike | yes | yes | 1 | 266.34 | 261.28 | 1030.5 | Two concurrent increases: AmazonDynamoDB tbl-mobile-events (+$204/day, labelled) and AWSDataTransfer mobile-replication (+$71/day but a ~14280% jump) |
| H18 | hard | s3_storage_no_lifecycle | s3_storage_no_lifecycle | yes | yes | 1 | 61.84 | 61.08 | 1301.6 | Team compute is weekend batch-heavy; window is last 4 days ending Sunday, real anomaly is a modest +$42/day on payments-raw-logs |
| H19 | hard | cost_allocation_tags | cost_allocation_tags | yes | yes | 1 | 252.52 | 251.24 | 1144.5 | New AWSLambda resource fn-acct5432-thumbnailer in search's account with no team tag (+$253/day untagged) |
| H20 | hard | rds_overprovisioned | rds_overprovisioned | yes | yes | 1 | 153.45 | 153.29 | 1269.9 | Sustained +$63/day on db-data-platform-reporting; decoy one-day $706 spike on AmazonS3 data-platform-assets (2026-09-24) that already reverted |
