# Roadmap

This roadmap reflects the current understanding of awsbak’s objectives. It will evolve as requirements become clearer or new priorities emerge. If any goal or task below seems misaligned with your vision, let me know so we can adjust.

## Vision

- Deliver a reliable CloudFormation export that captures stack templates, parameters, outputs, and resource summaries, then iteratively expand to additional AWS services for full-account coverage.

## Phase 0 — Realignment (in progress)

Goal: Pivot the project from backup infrastructure provisioning to a CloudFormation-first export workflow.

- ✅ Update documentation (README, guidelines, roadmap) to reflect the export focus.
- ⬜ Maintain the `init` workflow for S3 bootstrapping while introducing the `export` CLI command and updated configuration shapes tailored to CloudFormation data.
- ⬜ Introduce high-level exporter architecture (pipeline, manifest structure, destination abstraction) optimised for CloudFormation templates and metadata.

## Phase 1 — Export Pipeline Skeleton (planned)

Goal: Provide a working command that exports CloudFormation stacks into a manifest-driven archive.

- ⬜ Implement `awsbak export` CLI with arguments for `--account`, `--region`, `--destination` (local path or `s3://` URI), and optional stack filters.
- ⬜ Build the exporter core: orchestration engine, CloudFormation manifest format, and streaming writer that can feed both archive creation and potential restore targets concurrently.
- ⬜ Add local filesystem destination support with deterministic directory layout (e.g., `cloudformation/{stack-name}/template.yaml`).
- ⬜ Validate archive integrity (hashing, manifest cross-checks) and add unit tests around configuration + path handling.

## Phase 2 — Service Collectors (planned)

Goal: Gather real resource state for the initial service set.

- ⬜ EC2 instances: describe instances, security groups, AMI references, tags; capture related metadata (e.g., launch templates).
- ⬜ Route 53: export hosted zone definitions and record sets.
- ⬜ S3: list buckets, bucket configuration (versioning, lifecycle), and optional inventory manifests.
- ⬜ ECR: capture repositories, image digests, lifecycle policies.
- ⬜ Ensure collectors stream serialised data into both the manifest and archive writer simultaneously to support eventual restore pipelines.

## Phase 3 — Destinations & Restore Hooks (future)

Goal: Harden delivery options and pave the way for restoration.

- ⬜ Implement S3 destination writer with multipart upload support and resumable transfers.
- ⬜ Add hooks/interfaces so restore tooling can consume the same stream emitted during export.
- ⬜ Provide progress reporting, error handling, and partial retry mechanics.
- ⬜ Extend service coverage beyond the initial set (IAM, CloudFormation, RDS, etc.).

## Supporting Work

- Observability: structured logging, metrics, and optional tracing for long-running exports.
- Security: default redaction for sensitive fields, clear IAM policy documentation, encryption at rest for stored archives.
- Performance: batching, pagination handling, and concurrency controls for large environments.

## Next Steps

- Finalise the CloudFormation exporter architecture and update the CLI to expose the new command.
- Prototype CloudFormation export end-to-end, then iterate on additional service collectors.
