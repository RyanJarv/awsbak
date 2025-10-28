# Project Goal

awsbak’s mission is to produce a complete, navigable export of an AWS account’s state so the environment can be reconstructed, audited, or migrated elsewhere. The export must:

- Capture every resource configuration and relationship required to recreate the account (starting with EC2 instances, Route 53 hosted zones, S3 buckets, and ECR repositories).
- Preserve metadata and manifests that describe the archive contents, enabling deterministic restores and integrity checks.
- Support writing to local paths or `s3://` destinations, and stream data in a way that future restore tooling can consume concurrently.
- Provide an optional `init` workflow that provisions a secure, cost-optimised S3 bucket so exports have a ready-made, resilient destination when stored in AWS.

Any work that does not directly contribute to this export capability should be deferred until the core goal is delivered.
