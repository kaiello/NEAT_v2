# AWS console review before deployment

**Status — awaiting owner review.** This is a read-only worksheet for a
Lambda pilot with one approved scope and one active PDF edition. No AWS
resources or permissions are assumed to exist. The stack includes no hosted
model or external inference service. Keep the completed worksheet
in the approved private change record. Leave account details, resource IDs,
endpoints, tokens and subject IDs out of Git and issue comments.

## Resolve the target first

- [ ] In the account menu, confirm the partition, account ID, environment,
  signed-in role ARN and workload owner. The runbook points west and earlier
  workload setup points east. Record the exact approved Region code and
  approving owner. Leave the target undecided until they agree.
- [ ] In that Region, verify service availability, quotas, residency policy
  and existing resources. Record each item below as existing, proposed or
  blocked. A missing item is a decision for the owner. Stop before creating
  a stack, uploading code or data, invoking functions, changing policies or
  running any paid test.

| Console area | Record privately and confirm |
| --- | --- |
| CloudFormation and IAM | Proposed stack name, approved deployment role ARN, permissions boundary ARN, allowed execution role paths, mandatory tags, organization controls and change approver. |
| Lambda and ECR | Function names, architecture, runtime, memory, timeout, temporary storage and concurrency limits. Record the private ingest repository URI, image digest, scan result and the SHA-256 of the single ZIP shared by Index, Search and Source. Verify OCR language files and native libraries for the selected architecture. |
| S3 and encryption | Bucket name and Region, source, manifest and artifact prefixes, block-public-access settings, versioning, retention and encryption policy. Record required key ARNs and key owners. Keep prior object versions available through rollback. |
| DynamoDB | Table name and ARN, partition key, approved scope ID, encryption, recovery policy, active generation and exact previous build pointer if present. Confirm consistent reads and conditional writes are permitted. |
| Cognito and API Gateway | Existing user pool ARN, issuer, permitted app client IDs, expected token type and audience, authorizer ID, REST API ID, stage and approved origin. Confirm issuer and client restrictions before accepting the verified subject claim. |
| Network and monitoring | Approved ingress, DNS, certificate ARN, resource policy, logging destination, retention, alarms, cost owner and incident contact. For required private connectivity record VPC, subnet, security group and endpoint IDs and service reachability. |

A Regional REST endpoint can be publicly reachable. If private ingress is
required, hold deployment until the endpoint design, DNS, policies and
network path have been reviewed and tested. Do not assume a user pool
makes the endpoint private. Redact queries, document contents, tokens and
sensitive identifiers from logs and traces.

## Verify the existing private graph service

- [ ] Record the service owner, exact Neo4j version and edition, dedicated
  scope and default database `neo4j`. Require network isolation from other
  teams, encrypted storage, tested backups and restore, monitoring, approved
  capacity and a plan to retire obsolete builds after the rollback window.
  The template assumes an existing service and creates no database server.
- [ ] Verify `Neo4jUri` with a trusted certificate matching the private DNS
  name. Allow only `neo4j+s://` or `bolt+s://` with no embedded credentials.
  Check reachability of every advertised routing address. Confirm the exact
  TLS port and limit graph ingress to the approved client security group.
- [ ] Record `PrivateSubnetIds` and `GraphSecurityGroupIds` in the same VPC.
  Verify address capacity and private paths for S3, DynamoDB and Secrets
  Manager, including endpoint policies and DNS. Review the six ENI permissions
  needed by Lambda on wildcard resources. Confirm Lambda can attach interfaces
  while function code cannot call those EC2 actions. Ingest receives neither
  VPC access to the graph nor a graph secret.
- [ ] Record separate `GraphWriteSecretArn` for Index and `GraphReadSecretArn`
  for Search and Source. Each secret must have a JSON `SecretString` with
  `username` and `password` fields. Check rotation, default service encryption
  and resource policies without copying secret values. Custom keys require
  separate key-policy and role review.
- [ ] Separate secret ARNs control credential access only. Do not assume
  Community Edition enforces fine-grained privileges. Verify the actual
  reader cannot mutate data and that writers cannot access another scope.
  If the selected edition cannot enforce required separation, hold the pilot
  for an approved isolation design and a repeatable negative test.

## Check the proposed access paths

- [ ] Only approved operators or automation may invoke ingest and promotion.
  The ingest image uses Docling Parse and Tesseract. Limit reads to pinned
  input versions and writes to derived outputs for this scope. The index
  function validates completion and conditionally promotes a verified build.
  A retry must not complete twice or replace a newer generation.
- [ ] Expose only Search and Source through the authenticated REST API.
  Limit invocation to the approved API, stage and methods. Verify no direct
  function URL or anonymous bucket access. Also audit same-account identity
  policies that might allow direct invocation with fabricated request claims. Derive the principal from the
  verified Cognito `sub` and bind scope server-side. Require separate
  permission for the full PDF, including every range request.
- [ ] Give readers only the state and versioned objects their verification
  needs. Deny reader writes, promotion and arbitrary object listing. Review
  key permissions, role trust, resource policies and effective denies.
- [ ] Confirm binary PDF handling and Base64 proxy responses. Budget for
  encoding and envelope overhead. Keep the 3 MiB full-response limit and
  accept only supported bounded single ranges after authorization. Disable
  shared caching of authorized results and document bytes.

## Future pilot and rollback

Proceed only after separate approval for the exact target, deployment
artifacts, policies, cost and synthetic validation plan.

1. Save the approved template revision, immutable code digests, previous
   Lambda versions, release pointer, source VersionId, SHA-256 and generation.
2. Use the [acceptance matrix](acceptance.md) on synthetic editions. Verify
   citations against the original physical pages, continuation order,
   ambiguity and abstention. Check full and partial PDF bytes, invalid
   ranges, revoked users, stale links and wrong editions. Confirm denials
   return no evidence or bytes.
3. On failure, pause publication. Restore the last approved function versions
   and API configuration if code changed. For a data rollback, revalidate the
   retained graph, build and original version, then compare-and-swap from the
   observed current generation to the prior build at a **new** generation.
   Keep current revocations. On a conflict, stop and inspect the new head.
4. Repeat positive and denial checks, including old-generation links. Record
   the outcome and owner sign-off privately. Keep the release blocked if
   any binding, authorization or rollback check fails.
