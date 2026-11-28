# Audio Data Governance

This policy applies to every recording, transcript, voice sample and generated audio asset used by this project.

## Allowed sources

Audio may be added only when it is one of the following:

1. Recorded specifically for this project by a contributor who gave explicit written permission.
2. Synthetically generated under terms that allow the intended testing and redistribution.
3. Released under a licence that permits the intended use.
4. Supplied by a client under a written agreement that explicitly authorizes its use in this repository.

Client production calls are excluded unless the client gives specific written authorization. A general services agreement or access to a system is not enough.

## Prohibited content

Do not add:

- secretly recorded calls;
- customer-support or sales calls copied from client systems;
- scraped voice clips;
- audio containing passwords, payment data, medical details or other sensitive information;
- celebrity or third-party voice clones without documented authorization;
- files whose origin or licence cannot be verified.

## Required manifest

Every retained audio file must have a matching entry in a dataset manifest containing:

| Field | Requirement |
|---|---|
| Asset ID | Unique, non-personal identifier |
| File path | Repository or secured-storage location |
| Source | How the audio was created or obtained |
| Rights holder | Person or organization controlling the rights |
| Permission basis | Consent record, contract or licence |
| Permitted uses | Development, testing, demonstration and/or redistribution |
| Restrictions | Any limits on geography, duration, model training or sharing |
| Personal data | Whether identifiable information is present |
| Retention | Deletion date or retention rule |
| Verification | Reviewer and review date |

## Storage rules

- Prefer synthetic, de-identified evaluation clips.
- Do not store raw production recordings in Git.
- Store sensitive authorized recordings in access-controlled storage.
- Keep credentials, signed agreements and identity documents outside the repository.
- Use stable asset IDs instead of personal names in filenames.
- Delete assets when consent is withdrawn or the retention period ends.

## Model-training rule

Permission to use audio for product testing does not automatically permit model training, voice cloning or resale. Those uses require separate, explicit authorization.

## Demonstrations

Public demonstrations must use synthetic or contributor-recorded material and must not imply that the system was deployed for a client unless that statement is true and authorized.

## Incident handling

If an asset has uncertain provenance:

1. Remove it from active development and distribution.
2. Record the reason and affected versions.
3. Verify the source and rights.
4. Restore it only after the permission basis is documented.
5. If it entered Git history, assess whether history rewriting and credential or data-incident procedures are required.
