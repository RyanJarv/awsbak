# awsbak

**NOTE:** This project is not functional currently.

`awsbak` focuses on exporting an AWS account’s state—configuration metadata, resource inventories, and supporting artifacts—into a compressed archive. The exported bundle is designed to be comprehensive enough to reconstruct or audit the account elsewhere, with support for writing to local paths or S3 URIs.

## Getting started

1. Quick run (no installation): execute commands through `uv run`, e.g.:

   ```bash
   uv run awsbak --help
   ```

2. For a persistent environment, create and activate a Python 3.10+ virtual environment and install the project:

   ```bash
   uv venv .venv
   source .venv/bin/activate
   uv pip install -e .
   ```

3. Verify the tool is reachable:

   ```bash
   awsbak --help
   ```

## `awsbak export` (in design)

The upcoming `export` subcommand will:

- Enumerate target services (initially EC2 instances, Route 53 hosted zones, S3 buckets, and Elastic Container Registry repositories).
- Capture resource configuration and relevant metadata into a structured directory tree grouped by service and resource type.
- Package the collected data into a compressed archive (zip by default, extensible to other formats).
- Write the archive to either a local path (e.g. `./exports/account.zip`) or an S3 URI (`s3://my-bucket/exports/account.zip`).
- Produce a manifest describing contents and integrity metadata to streamline eventual restore workflows.

Until the command lands, the CLI exposes scaffolding (`awsbak export --help`) and supporting modules that will orchestrate enumeration, serialization, and upload routines. Invoking the command today logs the chosen parameters so the interface can stabilise before the implementation is wired up.

```bash
awsbak export \
  --account 123456789012 \
  --region us-east-1 \
  ./out/account-export.zip \
  --service ec2 \
  --service route53
```

## Optional: `awsbak init`

The `init` subcommand remains available to provision a hardened S3 bucket suited for low-cost, long-term storage. While exports can be written to any destination, running `awsbak init` ensures you have a secure bucket with versioning, lifecycle policies, and IAM tooling ready to receive generated archives.

```bash
awsbak init \
  --account 123456789012 \
  --region us-east-1 \
  --bucket-name my-backup-exports
```

Add `--deploy` to have the CLI create or update the CloudFormation stack automatically. This step is optional but recommended if you plan to store exports in S3 for disaster recovery or auditing.


## Roadmap highlights

- **Phase 1**: Define the export pipeline skeleton, manifest format, and storage abstraction; add automated tests around configuration and path handling.
- **Phase 2**: Implement per-service collectors for EC2, Route 53, S3, and ECR, including data serialization into the archive.
- **Phase 3**: Validate archive integrity, add optional restore helpers, and extend coverage to additional AWS services.

Refer to `ROADMAP.md` for the detailed task list and progress tracker.

For component-level details, see `docs/architecture.md`.
