# Init & Export Architecture

This document describes how awsbak maintains the existing `init` workflow for S3 bootstrapping while introducing a CloudFormation-first export workflow and its configuration model. It focuses on the high-level components, their responsibilities, and the data flows between them.

## Goals

- Preserve the `init` command as the supported path for provisioning a secure, cost-optimised S3 bucket that will host account export archives.
- Introduce an `export` command that gathers CloudFormation stack data into an archive while reusing shared configuration and avoiding duplicated logic.
- Provide a configuration model that records environment details (account, region, destinations) and can be extended for exporter settings.
- Enable future restore functionality by ensuring export data is produced in a deterministic, well-documented layout.

## Components

### CLI Layer (`awsbak.cli`)
- `init` command: interacts with `ConfigStore`, synthesises the CDK stack via `cdk_actions`, and optionally deploys it.
- `export` command: validates parameters, loads configuration, and orchestrates exporters (placeholder today).
- Shared options: account, region, profile; both commands rely on common validation helpers in `ConfigStore` and `AwsEnvironment`.

### Configuration (`awsbak.config`)
- `ProjectConfig`: persists account/region, stack metadata, bucket name, last deployment time, and (soon) export defaults (destination, archive format, service filters).
- Stored at `.awsbak/config.json` so both commands work with the same environment metadata.
- Future extension: add `ExportSettings` sub-model (default destination, format, concurrency) without breaking init consumers.

### CDK Layer (`awsbak.stacks.storage`, `awsbak.cdk_actions`)
- `BackupStorageStack`: defines the S3 bucket, policies, lifecycle rules, and managed policy.
- `cdk_actions.synth_storage_stack`: generates the CloudFormation template; outputs recorded on the config.
- `cdk_actions.deploy_storage_stack`: applies the template using CloudFormation APIs (no CDK CLI dependency).
- Exporters read the persisted bucket name if they need to upload archives to the bootstrapped bucket.

### Export Pipeline (CloudFormation-first)
- `awsbak/export/` package will host the orchestration engine:
  - `ExportController`: orchestrates CloudFormation collection, manifest generation, and archive writing.
  - `DestinationWriter`: abstracts local filesystem vs. S3 uploads, using shared configuration defaults when present.
  - `ManifestBuilder`: maintains a manifest that references stack templates, parameters, outputs, and provides integrity metadata.
- `awsbak/services/cloudformation.py` (planned) will gather stacks via the CloudFormation API, fetching:
  - `DescribeStacks` summaries (parameters, outputs, tags, last update time).
  - Templates via `GetTemplate` (stored as YAML/JSON files).
  - Resource inventories via `ListStackResources`.
- Future service collectors (EC2, Route 53, S3, ECR) will live under `awsbak/services/` and share the same controller interfaces.

## Data Flow

```
          ┌────────────┐
          │   CLI      │
          │ (typer)    │
          └────┬───────┘
               │
               ▼
      ┌─────────────────┐
      │ ConfigStore      │
      │ (ProjectConfig)  │
      └────┬─────────────┘
           │          ┌────────────────────┐
           │          │ Export Controller   │
           │          │ (planned)           │
           │          └──┬─────────────┬────┘
           │             │             │
           │             │             │
           ▼             ▼             ▼
 ┌────────────────┐  ┌───────────┐  ┌───────────┐
 │ CDK Synthesis  │  │ Collector │  │ Manifest  │
 │ & Deployment   │  │ (CloudF.) │  │ Builder   │
 └────────────────┘  └───────────┘  └───────────┘
                                   │
                                   ▼
                           ┌───────────────┐
                           │ Destinations  │
                           │ (local / S3)  │
                           └───────────────┘
```

## Configuration Strategy

1. `awsbak init` populates `.awsbak/config.json` with:
   - `environment`: account/region used for both init and export commands.
   - `bucket_name`: default S3 target for archives (optional).
   - `stack_name`, `project_name`, and `last_deploy_timestamp`.
2. `awsbak export` reads the same config:
   - CLI arguments can override destination/format; fall back to stored defaults when not provided.
   - Adds CloudFormation-specific state (e.g., last successful export timestamp, manifest location) without coupling to CDK logic.
3. Future `ExportSettings` schema:
   ```json
   {
     "export_settings": {
       "default_destination": "s3://my-export-bucket/exports/",
       "default_format": "zip",
       "service_filters": ["ec2", "route53"],
       "concurrency": 4
     }
   }
   ```

## Interaction Between Init and Export

- Export can run without init, but when init has been executed the exporter uses the bootstrapped bucket by default.
- Init exposes stack outputs (bucket ARN, writer policy ARN) in the config file so exporters can discover destination details and programmatically validate permissions.
- Export status (manifest path, last run timestamp) will be appended to the same config file to keep environment metadata centralised.

## Future Considerations

- **Restore tooling**: design CloudFormation exports so a future restore command can replay templates/parameters directly (possibly via Change Sets).
- **Multi-account deployments**: extend the config model to support multiple profiles/regions with a top-level registry (e.g., `projects: [{name, environment, config_path}]`).
- **Observability**: share logging/metrics configuration across commands so init and export emit consistent operational data.
- **Security**: incorporate IAM least-privilege checks (via CDK Nag or manual review) and document expected IAM policies for both init and export commands.
