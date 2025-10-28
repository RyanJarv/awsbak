"""CDK stack for S3 backup storage."""

from __future__ import annotations

from typing import Optional

from aws_cdk import (
    Duration,
    RemovalPolicy,
    Stack,
    aws_iam as iam,
    aws_s3 as s3,
)
from constructs import Construct


class BackupStorageStack(Stack):
    """
    Provisions a cost-optimised, secure S3 bucket for full-account backups.

    The stack creates:
    - Versioned S3 bucket with server-side encryption
    - Lifecycle rules transitioning data to lower-cost storage tiers
    - A managed policy that callers can attach to principals performing backups
    """

    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        *,
        bucket_name: str,
        project_name: str = "awsbak",
        description: Optional[str] = None,
        **kwargs,
    ) -> None:
        super().__init__(scope, construct_id, description=description, **kwargs)

        self.backup_bucket = s3.Bucket(
            self,
            "BackupBucket",
            bucket_name=bucket_name,
            versioned=True,
            encryption=s3.BucketEncryption.S3_MANAGED,
            block_public_access=s3.BlockPublicAccess.BLOCK_ALL,
            enforce_ssl=True,
            intelligent_tiering_configurations=None,
            lifecycle_rules=[
                s3.LifecycleRule(
                    id="TransitionToArchive",
                    enabled=True,
                    transitions=[
                        s3.Transition(
                            storage_class=s3.StorageClass.GLACIER_INSTANT_RETRIEVAL,
                            transition_after=Duration.days(30),
                        ),
                        s3.Transition(
                            storage_class=s3.StorageClass.DEEP_ARCHIVE,
                            transition_after=Duration.days(180),
                        ),
                    ],
                    noncurrent_version_transitions=[
                        s3.NoncurrentVersionTransition(
                            storage_class=s3.StorageClass.DEEP_ARCHIVE,
                            transition_after=Duration.days(90),
                        )
                    ],
                    noncurrent_version_expiration=Duration.days(365 * 7),
                    abort_incomplete_multipart_upload_after=Duration.days(7),
                )
            ],
            encryption_key=None,
            removal_policy=RemovalPolicy.RETAIN,
            auto_delete_objects=False,
        )

        self.backup_bucket.add_lifecycle_rule(
            id="PermanentlyDeleteDeleteMarkers",
            enabled=True,
            expired_object_delete_marker=True,
        )

        self.backup_bucket.add_to_resource_policy(
            iam.PolicyStatement(
                sid="DenyInsecureTransport",
                effect=iam.Effect.DENY,
                principals=[iam.AnyPrincipal()],
                actions=["s3:*"],
                resources=[self.backup_bucket.bucket_arn, self.backup_bucket.arn_for_objects("*")],
                conditions={"Bool": {"aws:SecureTransport": "false"}},
            )
        )

        # Managed policy that can be attached to backup jobs or service principals.
        self.backup_policy = iam.ManagedPolicy(
            self,
            "BackupWriterPolicy",
            managed_policy_name=f"{project_name.capitalize()}BackupWriter",
            description=f"Permissions for awsbak to manage objects in {bucket_name}.",
            statements=[
                iam.PolicyStatement(
                    actions=[
                        "s3:PutObject",
                        "s3:AbortMultipartUpload",
                        "s3:ListBucketMultipartUploads",
                        "s3:GetObject",
                        "s3:GetObjectTagging",
                        "s3:PutObjectTagging",
                        "s3:DeleteObject",
                        "s3:DeleteObjectTagging",
                    ],
                    resources=[self.backup_bucket.arn_for_objects("*")],
                ),
                iam.PolicyStatement(
                    actions=[
                        "s3:ListBucket",
                        "s3:GetBucketLocation",
                        "s3:GetBucketVersioning",
                    ],
                    resources=[self.backup_bucket.bucket_arn],
                ),
            ],
        )

        self._register_outputs(project_name)

    def _register_outputs(self, project_name: str) -> None:
        from aws_cdk import CfnOutput  # Imported lazily to keep the namespace tidy

        CfnOutput(self, "BackupBucketName", value=self.backup_bucket.bucket_name)
        CfnOutput(self, "BackupBucketArn", value=self.backup_bucket.bucket_arn)
        CfnOutput(self, "BackupPolicyArn", value=self.backup_policy.managed_policy_arn)
        CfnOutput(self, "ProjectTag", value=project_name)
