"""Command line interface for awsbak."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Optional

import typer
from pydantic import ValidationError
from rich.console import Console
from rich.table import Table

from .config import (
    AwsEnvironment,
    ConfigStore,
    ProjectConfig,
    normalise_bucket_name,
)
from .version import __version__

console = Console()
app = typer.Typer(
    add_completion=False,
    context_settings={"help_option_names": ["-h", "--help"]},
    help="Tools for exporting AWS account state into navigable archives.",
)


def _ensure_cdk_modules() -> None:
    """
    Delay import of heavy CDK modules until needed.

    This keeps the CLI responsive for light commands such as `--version`.
    """
    global cdk_actions  # noqa: PLW0603
    if "cdk_actions" not in globals():
        from . import cdk_actions  # type: ignore  # pragma: no cover


@app.callback(invoke_without_command=True)
def main(
    ctx: typer.Context,
    version: bool = typer.Option(
        False,
        "--version",
        "-v",
        help="Show the awsbak version and exit.",
    ),
) -> None:
    """Entry point callback that implements the `--version` option."""
    if version:
        typer.echo(__version__)
        raise typer.Exit(0)
    if ctx.invoked_subcommand is None:
        typer.echo(ctx.get_help())
        raise typer.Exit(0)


@app.command("init")
def init_command(
    account: str = typer.Option(..., "--account", "-a", help="Target AWS account id (12 digits)."),
    region: str = typer.Option(..., "--region", "-r", help="AWS region to deploy infrastructure."),
    project_name: str = typer.Option(
        "awsbak",
        "--project-name",
        "-p",
        help="Logical project name used for tagging and defaults.",
    ),
    bucket_name: Optional[str] = typer.Option(
        None,
        "--bucket-name",
        "-b",
        help="Name of the S3 bucket used to store backups.",
    ),
    stack_name: str = typer.Option(
        "AwsBakStorageStack",
        "--stack-name",
        help="CDK stack name that provisions the storage resources.",
    ),
    deploy: bool = typer.Option(
        False,
        "--deploy/--no-deploy",
        help="Immediately deploy the stack using the AWS CDK CLI.",
    ),
    profile: Optional[str] = typer.Option(
        None,
        "--profile",
        help="Named AWS profile to use for CDK commands.",
    ),
    outdir: Optional[Path] = typer.Option(
        None,
        "--outdir",
        help="Directory for CDK synthesis outputs. Defaults to .awsbak/cdk.out",
    ),
    force: bool = typer.Option(
        False,
        "--force",
        help="Overwrite existing configuration without prompting.",
    ),
) -> None:
    """
    Prepare an AWS account with low-cost S3 primitives to host backups.

    Generates a CDK stack that creates a locked-down bucket with lifecycle
    rules optimised for long-term archival while preserving historic versions.
    """
    store = ConfigStore(Path.cwd())
    try:
        existing = store.load()
    except (json.JSONDecodeError, ValidationError) as exc:
        console.print(
            "[bold red]Failed to parse existing configuration. "
            "Either fix the file or remove `.awsbak/config.json` and re-run.[/]"
        )
        console.print(f"[red]{exc}[/]")
        raise typer.Exit(code=1) from exc

    if existing and not force:
        console.print(
            "[yellow]Configuration already exists. Use --force to overwrite.[/]"
        )
        table = Table(show_header=True, header_style="bold")
        table.add_column("Field")
        table.add_column("Value")
        table.add_row("Project", existing.project_name)
        table.add_row("Account", existing.environment.account_id)
        table.add_row("Region", existing.environment.region)
        table.add_row("Bucket", existing.bucket_name)
        table.add_row("Stack", existing.stack_name)
        console.print(table)
        raise typer.Exit(code=0)

    resolved_bucket = bucket_name or normalise_bucket_name(project_name, account, region)
    cdk_outdir = outdir or (store.config_directory / "cdk.out")

    environment = AwsEnvironment(account_id=account, region=region)
    project_config = ProjectConfig(
        project_name=project_name,
        stack_name=stack_name,
        bucket_name=resolved_bucket,
        environment=environment,
        cdk_outdir=cdk_outdir,
    )

    store.save(project_config)
    console.print(f"[green]Saved configuration to[/] {store.config_file}")

    # Delay import to avoid CDK startup overhead unless the command gets this far.
    _ensure_cdk_modules()

    synth_result = cdk_actions.synth_storage_stack(
        config=project_config,
        output_directory=cdk_outdir,
    )
    project_config.template_file = synth_result.template_path
    store.save(project_config)

    console.print(
        "[green]Synthesised CDK template.[/] "
        f"CloudFormation template available at {synth_result.template_path}"
    )

    if deploy:
        try:
            deploy_result = cdk_actions.deploy_storage_stack(
                config=project_config,
                profile=profile,
                template_path=synth_result.template_path,
            )
        except cdk_actions.CdkExecutionError as exc:  # type: ignore[attr-defined]
            console.print(f"[bold red]CDK deployment failed:[/] {exc}")
            raise typer.Exit(code=1) from exc

        deploy_time = datetime.now(timezone.utc).isoformat()
        project_config.last_deploy_timestamp = deploy_time
        store.save(project_config)
        console.print(
            "[green]Deployment successful.[/] "
            f"Operation: {deploy_result.operation}. "
            f"Stack outputs: {json.dumps(deploy_result.outputs, indent=2)}"
        )
    else:
        console.print(
            "[cyan]Next step:[/] re-run `awsbak init` with `--deploy` when you are ready "
            "to apply the infrastructure and provision the S3 bucket for storing exports."
        )


@app.command("export")
def export_command(
    account: str = typer.Option(..., "--account", "-a", help="Target AWS account id (12 digits)."),
    region: str = typer.Option(..., "--region", "-r", help="AWS region to query during export."),
    destination: str = typer.Argument(
        ...,
        metavar="DESTINATION",
        help="Where to write the archive. Accepts local paths (e.g. ./out.zip) or S3 URIs (s3://bucket/key).",
    ),
    services: Optional[List[str]] = typer.Option(
        None,
        "--service",
        "-s",
        help="Optional list of services to include (defaults to initial supported set).",
    ),
    archive_format: str = typer.Option(
        "zip",
        "--format",
        "-f",
        help="Archive format to emit (zip by default).",
    ),
) -> None:
    """
    Export the AWS account state into a compressed archive.

    The implementation is under active development. The current command logs the
    intended parameters so that the interface can stabilise before collectors land.
    """
    console.print(
        "[yellow]Export pipeline under construction.[/] "
        "Received request with the following parameters:"
    )
    console.print(f"  Account: {account}")
    console.print(f"  Region: {region}")
    console.print(f"  Destination: {destination}")
    console.print(f"  Archive format: {archive_format}")
    if services:
        console.print(f"  Services: {', '.join(services)}")
    else:
        console.print("  Services: default (EC2, Route53, S3, ECR)")
    console.print(
        "[cyan]No archive was generated.[/] "
        "Once the exporter is implemented this command will produce the archive and "
        "optionally upload it to S3."
    )


def main_entry() -> None:
    """Invoke the Typer application. Provided for console_scripts."""
    try:
        app()
    except KeyboardInterrupt:
        typer.echo("Interrupted.", err=True)
        raise typer.Exit(code=130) from None


def main() -> None:  # pragma: no cover - console entry point
    main_entry()


if __name__ == "__main__":  # pragma: no cover
    main_entry()
