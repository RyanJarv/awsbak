"""Configuration helpers for awsbak."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Optional

from pydantic import BaseModel, Field, ValidationError, field_validator

CONFIG_DIR_NAME = ".awsbak"
CONFIG_FILE_NAME = "config.json"


class AwsEnvironment(BaseModel):
    """Represents the AWS environment (account + region) targeted by the CLI."""

    account_id: str = Field(
        ...,
        description="12 digit AWS account identifier.",
        examples=["123456789012"],
    )
    region: str = Field(
        ...,
        description="AWS region in which to deploy resources.",
        examples=["us-east-1"],
    )

    @field_validator("account_id")
    @classmethod
    def validate_account_id(cls, value: str) -> str:
        if not re.fullmatch(r"\d{12}", value):
            msg = "AWS account id must be a 12 digit number."
            raise ValueError(msg)
        return value

    @field_validator("region")
    @classmethod
    def validate_region(cls, value: str) -> str:
        if not re.fullmatch(r"[a-z]{2}-[a-z]+-\d", value):
            msg = "AWS region must look like 'us-east-1'."
            raise ValueError(msg)
        return value


class ProjectConfig(BaseModel):
    """Persisted project configuration for awsbak."""

    project_name: str = Field(default="awsbak")
    stack_name: str = Field(default="AwsBakStorageStack")
    bucket_name: str
    environment: AwsEnvironment
    cdk_outdir: Path = Field(default=Path(CONFIG_DIR_NAME) / "cdk.out")
    template_file: Optional[Path] = None
    last_deploy_timestamp: Optional[str] = None

    model_config = {
        "json_encoders": {Path: lambda value: str(value)},
        "populate_by_name": True,
    }

    @classmethod
    def from_dict(cls, data: dict) -> "ProjectConfig":
        """Create a config instance from raw dictionary data."""
        return cls.model_validate(data)

    def to_dict(self) -> dict:
        """Convert the configuration into a JSON-serialisable dictionary."""
        return self.model_dump(mode="json")


class ConfigStore:
    """Reads and writes project configuration to `.awsbak/config.json`."""

    def __init__(self, base_directory: Optional[Path] = None):
        self._base_directory = base_directory or Path.cwd()

    @property
    def base_directory(self) -> Path:
        return self._base_directory

    @property
    def config_directory(self) -> Path:
        return self.base_directory / CONFIG_DIR_NAME

    @property
    def config_file(self) -> Path:
        return self.config_directory / CONFIG_FILE_NAME

    def ensure_directory(self) -> None:
        self.config_directory.mkdir(parents=True, exist_ok=True)

    def load(self) -> Optional[ProjectConfig]:
        """Load the existing configuration if present."""
        if not self.config_file.exists():
            return None
        try:
            data = json.loads(self.config_file.read_text())
            return ProjectConfig.from_dict(data)
        except (json.JSONDecodeError, ValidationError):
            # A malformed configuration should be surfaced to the caller.
            raise

    def save(self, config: ProjectConfig) -> None:
        """Persist the configuration to disk."""
        self.ensure_directory()
        serialised = json.dumps(config.to_dict(), indent=2)
        self.config_file.write_text(serialised)


def normalise_bucket_name(project_name: str, account_id: str, region: str) -> str:
    """
    Produce a deterministic bucket name based on project/account parameters.

    Ensures S3 naming compliance by stripping disallowed characters and
    truncating overly long names.
    """
    slug = project_name.lower()
    slug = re.sub(r"[^a-z0-9-]", "-", slug)
    slug = re.sub(r"-{2,}", "-", slug).strip("-")
    slug = slug or "awsbak"
    candidate = f"{slug}-{account_id}-{region}"
    if len(candidate) > 63:
        overflow = len(candidate) - 63
        slug = slug[:-overflow] or "awsbak"
        candidate = f"{slug}-{account_id}-{region}"
    return candidate
