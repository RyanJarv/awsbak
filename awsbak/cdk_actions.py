"""Helpers to interact with the AWS CDK for awsbak."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

import boto3
from botocore.exceptions import ClientError
from aws_cdk import App, Environment

from .config import ProjectConfig
from .stacks import BackupStorageStack


@dataclass
class SynthResult:
    """Represents the result of synthesising a CDK app."""

    assembly_directory: Path
    template_path: Path


@dataclass
class DeployResult:
    """Represents the outputs returned from a CDK deployment."""

    outputs: dict
    operation: str


class CdkExecutionError(RuntimeError):
    """Raised when the CDK CLI returns a non-zero exit code."""


def synth_storage_stack(config: ProjectConfig, output_directory: Path) -> SynthResult:
    """
    Synthesize the backup storage stack into the provided directory.

    Parameters
    ----------
    config:
        The project configuration describing the target account, region, and stack metadata.
    output_directory:
        Directory where the CDK Cloud Assembly will be written.
    """
    output_directory = output_directory.expanduser()
    output_directory.mkdir(parents=True, exist_ok=True)

    app = App(outdir=str(output_directory))
    environment = Environment(
        account=config.environment.account_id,
        region=config.environment.region,
    )

    BackupStorageStack(
        app,
        config.stack_name,
        bucket_name=config.bucket_name,
        project_name=config.project_name,
        env=environment,
        description="awsbak S3 storage stack for archival backups.",
    )

    assembly = app.synth(validate_on_synth=True)
    stack = assembly.get_stack_by_name(config.stack_name)
    template_path = Path(stack.template_full_path).resolve()
    assembly_directory = Path(assembly.directory).resolve()
    return SynthResult(assembly_directory=assembly_directory, template_path=template_path)


def deploy_storage_stack(
    *,
    config: ProjectConfig,
    template_path: Path,
    profile: Optional[str] = None,
) -> DeployResult:
    """
    Deploy the synthesised storage stack using CloudFormation.

    This routine avoids shelling out to the Node-based CDK CLI so that callers
    can manage deployments entirely through the Python interface.
    """
    template_path = template_path.expanduser().resolve()
    if not template_path.exists():
        msg = (
            "CloudFormation template not found. Ensure the stack was synthesised "
            "before attempting deployment."
        )
        raise FileNotFoundError(msg)

    session_kwargs = {"region_name": config.environment.region}
    if profile:
        session_kwargs["profile_name"] = profile

    session = boto3.Session(**session_kwargs)
    cloudformation = session.client("cloudformation")

    template_body = template_path.read_text()
    tags = [
        {"Key": "Project", "Value": config.project_name},
        {"Key": "awsbak:stack", "Value": config.stack_name},
    ]
    capabilities = ["CAPABILITY_IAM", "CAPABILITY_NAMED_IAM"]

    def _stack_exists() -> bool:
        try:
            cloudformation.describe_stacks(StackName=config.stack_name)
            return True
        except ClientError as exc:
            error_code = exc.response.get("Error", {}).get("Code")
            if error_code == "ValidationError" and "does not exist" in str(exc):
                return False
            raise

    try:
        if _stack_exists():
            try:
                cloudformation.update_stack(
                    StackName=config.stack_name,
                    TemplateBody=template_body,
                    Capabilities=capabilities,
                    Tags=tags,
                )
                waiter = cloudformation.get_waiter("stack_update_complete")
                waiter.wait(StackName=config.stack_name)
                operation = "updated"
            except ClientError as exc:
                message = exc.response.get("Error", {}).get("Message", "")
                if "No updates are to be performed" in message:
                    stack = cloudformation.describe_stacks(StackName=config.stack_name)["Stacks"][0]
                    outputs = _extract_outputs(stack)
                    return DeployResult(outputs=outputs, operation="unchanged")
                raise CdkExecutionError(message or str(exc)) from exc
        else:
            cloudformation.create_stack(
                StackName=config.stack_name,
                TemplateBody=template_body,
                Capabilities=capabilities,
                Tags=tags,
            )
            waiter = cloudformation.get_waiter("stack_create_complete")
            waiter.wait(StackName=config.stack_name)
            operation = "created"
    except ClientError as exc:
        message = exc.response.get("Error", {}).get("Message", "")
        raise CdkExecutionError(message or str(exc)) from exc

    stack = cloudformation.describe_stacks(StackName=config.stack_name)["Stacks"][0]
    outputs = _extract_outputs(stack)
    return DeployResult(outputs=outputs, operation=operation)


def _extract_outputs(stack_description: dict) -> dict:
    """Convert CloudFormation Outputs into a simple dict."""
    outputs = stack_description.get("Outputs", []) or []
    return {item["OutputKey"]: item["OutputValue"] for item in outputs if "OutputKey" in item}
