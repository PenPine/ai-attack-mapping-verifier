# Identifiers shared between the evidence and the original event (genuine vs misleading)

Written by `scripts/shared_ids.py` from `results/stage3_v3/evidence_pairs.jsonl`: every genuine and misleading pair with evidence. The original is the event as the model saw it (not masked); the evidence is the masked text the model saw. A value counts as shared when it appears in the evidence text as a whole word, case-insensitive. Resolves the "to be counted after the audit" note of pair 5 in `audit_20.md`.

## Excluding built-in accounts (main count)

Left out: SYSTEM, LOCAL SERVICE, NETWORK SERVICE, ANONYMOUS LOGON, well-known SIDs (S-1-5-18, S-1-5-19, S-1-5-20, S-1-0-0, S-1-5-7, S-1-16-*), LogonIds 0x0, 0x3e7, 0x3e4, 0x3e5.

| identifier shared with the original | genuine (n = 103) | misleading (n = 102) |
|---|---|---|
| user name | 62 (60.2%) | 10 (9.8%) |
| user SID | 41 (39.8%) | 0 (0.0%) |
| LogonId | 8 (7.8%) | 0 (0.0%) |
| IP address | 0 (0.0%) | 0 (0.0%) |
| host name | 0 (0.0%) | 0 (0.0%) |
| any of these | 62 (60.2%) | 10 (9.8%) |

Values found (pairs):

- genuine, LogonId: `0x69099c7` 3, `0x824909` 3, `0x14f392e` 2
- genuine, user SID: `S-1-5-21-1830255721-3727074217-2423397540-1107` 33, `S-1-5-21-4228717743-1032521047-1810997296-1104` 4, `S-1-5-21-3669966080-2286457517-972388166-1104` 3, `S-1-5-21-1363495622-3806888128-621328882-1104` 1
- genuine, user name: `pbeesly` 38, `pgustavo` 19, `pedro` 4, `Administrator` 1
- misleading, user name: `pgustavo` 10

## Including built-in accounts

| identifier shared with the original | genuine (n = 103) | misleading (n = 102) |
|---|---|---|
| user name | 86 (83.5%) | 27 (26.5%) |
| user SID | 72 (69.9%) | 17 (16.7%) |
| LogonId | 9 (8.7%) | 0 (0.0%) |
| IP address | 0 (0.0%) | 0 (0.0%) |
| host name | 0 (0.0%) | 0 (0.0%) |
| any of these | 88 (85.4%) | 30 (29.4%) |

Values found (pairs):

- genuine, LogonId: `0x69099c7` 3, `0x824909` 3, `0x14f392e` 2, `0x3e7` 1
- genuine, user SID: `S-1-5-21-1830255721-3727074217-2423397540-1107` 33, `S-1-5-18` 31, `S-1-5-21-4228717743-1032521047-1810997296-1104` 4, `S-1-5-21-3669966080-2286457517-972388166-1104` 3, `S-1-5-21-1363495622-3806888128-621328882-1104` 1
- genuine, user name: `pbeesly` 38, `SYSTEM` 30, `pgustavo` 19, `pedro` 4, `Administrator` 1
- misleading, user SID: `S-1-5-18` 17
- misleading, user name: `SYSTEM` 27, `pgustavo` 10

Host names are masked as `[HOST]` in the evidence, and no original event contains an IP address, so both are 0 in every row. The 10 misleading user-name matches are all `pgustavo` with a different SID: the decoys come from another THESHIRE lab domain that uses the same user name.
