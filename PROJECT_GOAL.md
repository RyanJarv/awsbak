# Project Goal

awsbak’s mission is to produce a complete, navigable export of an AWS account’s state so the environment can be reconstructed, audited, or migrated elsewhere. The fastest route to value is delivering a CloudFormation-first export that captures stack templates, stack parameters, and resource summaries. The solution must:

- Capture CloudFormation stacks and related metadata (templates, parameters, outputs, resource summaries) as the initial milestone.
- Provide clear manifests so archived CloudFormation artefacts can be replayed or inspected.
- Establish an extensible framework that later incorporates service-specific exports (e.g., EC2, Route 53, S3, ECR) without reworking the pipeline.
- Preserve metadata and manifests that describe the archive contents, enabling deterministic restores and integrity checks.
- Support writing to local paths or `s3://` destinations, and stream data in a way that future restore tooling can consume concurrently.
- Provide an optional `init` workflow that provisions a secure, cost-optimised S3 bucket so exports have a ready-made, resilient destination when stored in AWS.

Any work that does not directly contribute to this export capability should be deferred until the core goal is delivered.
