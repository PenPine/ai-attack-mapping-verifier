# ai-attack-mapping-verifier

Evidence-based self-verification of LLM-generated MITRE ATT&CK mappings (Georgia Tech Cybersecurity Practicum).

An LLM (Claude Sonnet 4.6, API default sampling) maps single Windows/Sysmon events from the Mordor datasets to one
of ten ATT&CK techniques across 5 tactics, with a confidence score. It then re-examines its own answer under three
conditions: **genuine** evidence (another real event from the same activity), **misleading** evidence (a real
event of a confusable decoy technique) and a **neutral** re-ask with no evidence. Labels come from per-technique
extraction rules, not from people, so "accuracy" means agreement with the rule label. The unit of analysis is the
attack-action cluster (same technique, same source file, same minute). The extraction rules gave 821 candidate
events, 292 after cleaning and 289 after one rule fix (the T1059.003 rule matched dsregcmd.exe), in 63 clusters.

## Main findings

- **Baseline:** the model agrees with the rule label on 85.7% of clusters (86.5% of events); macro-F1 by cluster
  is 0.84. A lookup that uses only the Event ID reaches 89.1% of clusters (leave-one-cluster-out), so the agreement
  is largely explained by event type. Repeating the baseline prompt changed 1 of 63 answers; hiding the Event ID,
  channel, source and category changed 7 (a net loss of one correct cluster). For T1059.001, 9 of the 23
  disagreements were defensible alternatives.
- **Neutral re-ask:** changed none of the 110 answers.
- **Misleading evidence (primary test):** lowered the mean cluster score from 0.824 to 0.691 on 55 clusters
  (exact paired permutation test, p = 0.002), and from 0.865 to 0.635 outside T1059.001 (p = 0.002). 11 events in
  10 clusters went from correct to wrong and none were corrected. The regressions fall in 7 of the 9 techniques
  with a misleading condition, and 10 of the 11 new answers were the decoy. The 11 answers that became wrong kept
  a mean confidence of 72 (72.1).
- **Checks of the misleading result:** misleading vs neutral, Holm-corrected p = 0.006; without the 3 doubtful
  clusters p = 0.008; one event per cluster p = 0.016; each technique left out in turn p <= 0.008; strict parsing
  p < 0.001.
- **Genuine evidence:** 2 corrections and 4 regressions (59 clusters), a change not detectable with this data.
- **Error analysis:** in 9 of the 11 regressions the model said the original event still supported its first
  answer. The 17 changed answers cite 62 artifacts: 56 appear verbatim in the prompt, 4 in an equivalent form,
  1 differs only in quoting and 1 is a stated inference.
- **Exploratory follow-up (designed after the results, run once):** the closing question was changed to name
  "the original telemetry event above". Under misleading evidence the regressions went from 11 to 0, with no new
  ones. Under genuine evidence there were 1 correction and 3 regressions (vs 2 and 4). Prose before the JSON went
  from 13 to 25 of 102 replies. This is a single exploratory run, not a tested fix.

## Study setup

- **Label issues:** 5 in total. 1 rule error (fixed: the T1059.003 rule matched dsregcmd.exe), 3 labels that match
  routine system activity (the doubtful clusters, left out in a sensitivity check) and 1 mislabeled service
  install (javamtsup, APT29: a local install, not lateral movement).
- **Evaluation set:** 110 events in 63 clusters, at most 3 events per cluster, fixed seed.
- **Stage 3 calls:** 103 genuine, 102 misleading and 110 neutral pairs, 315 calls, no failures, $2.18 (about
  USD 2). Claude Sonnet 4.6, default sampling, `max_tokens` 1024.
- **Pilot:** 15 calls. After the pilot the token limit was raised from 300 to 1024, the lenient parse became the
  primary rule and the strict parse a sensitivity check.
- **Hand audit of 20 evidence pairs:** round 1: 12 usable, 2 weak, 6 problematic; after the builder fixes: 14
  usable, 5 weak, 1 problematic (`results/stage3_v3/audit_20.md`).
- **Power:** the baseline is correct on 46 of the 55 clusters with a misleading condition, which gives 97% power
  to detect a 25% rate of broken clusters.
- **Tests:** 16 unittest tests for the Event ID lookup.

## Limitations

- Labels come from rules, not from experts; the benchmark may reward recognizing event types more than
  understanding the logged activity.
- One model (Claude Sonnet 4.6), default sampling, one answer per pair, one run.
- Public lab data that the model may have seen; not production SOC data.
- The original closing question did not name the event to classify, so the main result holds for that wording
  only. The follow-up that names the event was designed after the results and run once.
- Forged or tampered logs that appear to belong to the same event were not tested.

Genuine evidence shared a non-built-in user name with the original in 62 of 103 pairs, misleading evidence in 10
of 102, so decoys were easier to recognize as unrelated (`results/stage3_v3/shared_ids.md`).

Full results, decisions and deviations from the plan are in [results/CHANGELOG.md](results/CHANGELOG.md).

## Folder structure

```
data/
  techniques.py          the ten candidate techniques (IDs, names, tactics, descriptions)
  raw/                   Mordor datasets, downloaded by you (not in the repository, see below)
  labeled/               placeholder
extraction/
  config.py              per-technique extraction rules (Event ID + field filter) that assign the labels
  extract_pool.py        applies the rules to the raw files; load_events reads Mordor JSON
  clean_event.py         the fields the model sees (collector bookkeeping removed)
clean_pool.py            builds the cleaned pool: extraction, cleaning rules R1-R7, clusters, stable event IDs
build_eval_set.py        Stage 3 evaluation set: at most 3 events per cluster, fixed seed
llm/
  client.py              Anthropic API client; logs tokens, stop reason and request ID per call
  prompts.py             baseline and Stage 3 prompts (and the follow-up closing line)
evidence/
  stage3_builder.py      genuine / misleading / neutral evidence, masking, rules R-G1 and R-M1
run_pipeline_baseline.py Stage 2 baseline run (API calls)
run_stage3.py            Stage 3 runs: render, pilot, full, follow-ups (API calls except --render / --report)
evaluation/
  eventid_lookup.py      the Event ID lookup baseline
analysis/
  stage3_analysis.py     Stage 3 tests and descriptive results (no API calls)
  followup_analysis.py   exploratory follow-up analysis (no API calls)
pr4_checks.py, pr4_baseline_metrics.py, pr4_eventid_baseline.py, pr4_cluster_window.py
                         baseline checks of Progress Report 4, run by the table scripts
scripts/                 table builders, power table, audits, label checks, exports (no API calls)
tests/                   unit tests for the Event ID lookup
dev_checks/              one-off development checks and the feasibility pilots (not needed to reproduce)
results/                 every stored input and output (see below)
```

## Data: Mordor / Security-Datasets

The events come from the OTRF Security-Datasets project (formerly Mordor):
<https://github.com/OTRF/Security-Datasets>. Download each dataset below from the repository (atomic Windows
datasets, and the compound APT29 evaluation dataset), unzip it, and put the JSON file in a folder of the same
name under `data/raw/`:

```
data/raw/<dataset name>/<the dataset's .json file>
e.g. data/raw/apt29_evals_day1_manual/apt29_evals_day1_manual_2020-05-01225525.json
```

The code finds files by `data/raw/*/<file name>` and `data/raw/<dataset name>/*.json`. Datasets used, by technique
(the APT29 day-1 file, `apt29_evals_day1_manual`, is used for every technique):

| Technique | Datasets |
|---|---|
| T1059.001 | psh_cmstp_execution_bypassuac, psh_mshta_html_application_execution, psh_register_cimprovider_execute_dll, psh_lsass_memory_dump_comsvcs, psh_disable_eventlog_service_startuptype_modification |
| T1059.003 | cmd_sharpview_pcre_net, cmd_bitsadmin_download_psh_script, cmd_mshta_javascript_getobject_sct, cmd_netsh_fw_mod_open_ports, cmd_dumping_ntds_dit_file_ntdsutil |
| T1053.005 | empire_schtasks_creation_execution_elevated_user, empire_schtasks_creation_standard_user, schtask_create, schtask_modification |
| T1547.001 | empire_persistence_registry_modification_run_keys_elevated_user, empire_persistence_registry_modification_run_keys_standard_user |
| T1546.003 | empire_wmi_local_event_subscriptions_elevated_user, covenant_persistwmi, covenant_wmi_remote_event_subscription_ActiveScriptEventConsumers |
| T1003.001 | empire_mimikatz_logonpasswords, empire_mimikatz_lsadump_patch, empire_over_pth_patch_lsass, cmd_lsass_memory_dumpert_syscalls, rdp_interactive_taskmanager_lsass_dump, cmd_psexec_lsa_secrets_dump |
| T1003.006 | empire_dcsync_dcerpc_drsuapi_DsGetNCChanges, covenant_dcsync_dcerpc_drsuapi_DsGetNCChanges |
| T1055 | purplesharp_pe_injection_createremotethread, covenant_lolbin_wuauclt_createremotethread, empire_dllinjection_LoadLibrary_CreateRemoteThread, empire_psinject_PEinjection |
| T1562.002 | psh_stop_event_logging_controlset001_minint_key, reg_stop_event_logging_controlset001_minint_key, cmd_stop_event_logging_controlset001_minint_key, psh_disable_eventlog_service_startuptype_modification |
| T1021.002 | empire_psexec_dcerpc_tcp_svcctl, empire_smbexec_dcerpc_smb_svcctl, covenant_sharpsc_create_dcerpc_smb_svcctl, covenant_sharpsc_start_dcerpc_smb_svcctl |

The exact file names that reached the pool are the `source_file` values in `results/pool_clean_v3.jsonl`. The raw
files total about 1.2 GB with the zips; the APT29 day-1 file alone is about 385 MB unzipped.

## Setup

```bash
python -m venv venv
venv\Scripts\activate             # Linux/macOS: source venv/bin/activate
pip install -r requirements.txt   # tested with Python 3.13
```

**API key** (only needed for the steps marked *API*): copy `.env.example` to `.env` and fill in your key.

```
ANTHROPIC_API_KEY=sk-ant-...
LLM_MODEL=claude-sonnet-4-6
```

`.env` is in `.gitignore`; never commit it. `python dev_checks/test_api_connection.py` checks the key with one
short call.

## Reproduction

Run every command from the project root. Steps without *API* make no API calls. Most steps rewrite their output
file in `results/`, so the stored results are replaced by your rebuild; compare against a fresh clone to check.

1. **Rebuild the pool** (needs `data/raw/`):
   `python clean_pool.py` writes `results/pool_clean_v3.jsonl`, `excluded_v3.jsonl` and `baseline_clean_v3.jsonl`
   (the stored first-pass baseline answers, re-keyed by event). `python scripts/verify_rebuild_v3.py` rebuilds the
   pool in memory and diffs it against the stored pools.
2. **Baseline answers** (*API*, optional): `python run_pipeline_baseline.py` produced
   `results/baseline_full_results.jsonl` in Progress Report 3. The stored answers are used for everything below.
3. **Recompute the baseline tables:** `python scripts/recompute_tables_v3.py`, then
   `python scripts/build_tables_v3.py` (Tables 1-5 in `results/tables_v3/v3/`), and `python scripts/power_table.py`
   (power table).
4. **Run the tests:** `python -m unittest discover -s tests -t . -v` (16 tests)
5. **Build the Stage 3 inputs:** `python build_eval_set.py` (evaluation set, seed `stage3-v1`), then
   `python -m evidence.stage3_builder` (needs `data/raw/`; writes `results/stage3_v3/evidence_pairs.jsonl` and
   `summary.txt`). `python run_stage3.py --render 3e74cf0cc7262865` prints the prompts for one event without a call.
6. **Stage 3 runs** (*API*): `python run_stage3.py --full` makes 315 calls; the stored run cost $2.18 (about
   USD 2). A run appends to its results file and skips pairs already answered, so move the stored file away to
   repeat it. API failures go to a separate `*_api_failures.jsonl` and are retried on the next run.
7. **Exploratory follow-ups** (*API*; designed after the results and run once):
   `python run_stage3.py --followup` (misleading, 102 calls) and `python run_stage3.py --followup-genuine`
   (genuine, 103 calls), about $0.80 each.
8. **Analysis** (no API calls, uses the stored answers):
   `python analysis/stage3_analysis.py` (tests, sensitivity checks, calibration; saved to
   `results/stage3_v3/analysis_output.txt`), `python analysis/followup_analysis.py misleading` and
   `python analysis/followup_analysis.py genuine`.
9. **Checks of the answers and labels** (no API calls): `scripts/artifact_check.py`, `scripts/artifact_check2.py`,
   `scripts/label_verify_*.py`, `scripts/t1021_002_local_remote.py` (the last two need `data/raw/`),
   `scripts/export_changed_answers.py` (writes `results/stage3_v3/changed_answers.csv`) and
   `scripts/shared_ids.py` (identifiers shared between evidence and original; writes
   `results/stage3_v3/shared_ids.md`).

Each script's header says what it reads and writes.

## Main entry points and development checks

The steps above use only these entry points:

| Role | Files |
|---|---|
| Pipeline (root) | `clean_pool.py`, `build_eval_set.py`, `run_stage3.py`, `run_pipeline_baseline.py` (*API*); `python -m evidence.stage3_builder` |
| Called by the table scripts (root) | `pr4_checks.py` (also the noise and masking runs, *API*), `pr4_baseline_metrics.py`, `pr4_eventid_baseline.py`, `pr4_cluster_window.py` |
| Analysis and tables | `analysis/stage3_analysis.py`, `analysis/followup_analysis.py`, `scripts/recompute_tables_v3.py`, `scripts/build_tables_v3.py`, `scripts/power_table.py` |
| Checks of the results | the other files in `scripts/`, and `tests/` |

`dev_checks/` holds the one-off development checks from Progress Reports 2-4, kept for the record and not needed
to reproduce the results: `check_*.py`, `pr4_adjusted_agreement.py`, `pr4_rule_peek.py`, `pr4_t1059_*.py`,
`accuracy_by_group.py`, `cluster_report.py`, `compute_accuracy.py`, `filter_by_id.py`, `find_adjacent.py`
(feasibility check; its Event ID set is reused in `evidence/stage3_builder.py`), `inspect_events.py`,
`remove_diagtrack_noise.py`, `tag_t1059.py`, the 3-event feasibility pilots `run_baseline_pilot.py` and
`run_verification_pilot.py` (*API*; they use `evidence/pilot_evidence.py`), and `test_api_connection.py` (*API*).
Run them from the project root, e.g. `python dev_checks/check_boot_noise.py`. Some read files from earlier stages
and may not run on the current pool.

## Stored results

- `results/CHANGELOG.md`: every decision that changed the data, the evidence or the analysis, dated, with the
  numbers behind it.
- `results/pool_clean_v3.jsonl`, `excluded_v3.jsonl`, `baseline_clean_v3.jsonl`: the v3 pool, the excluded events
  and the baseline answers. Earlier versions (`pool_clean.jsonl`, `candidate_pool.jsonl`, ...) are kept unchanged.
- `results/tables_v3/`: baseline Tables 1-5 and the power table.
- `results/eval_set_v3.jsonl`: the Stage 3 evaluation set.
- `results/stage3_v3/`: evidence pairs, the hand audit of 20 pairs (two rounds), the shared-identifier count,
  the label check, the sensitivity clusters,
  every Stage 3 and follow-up answer with its raw reply, tokens and request ID (`*_results.jsonl`), the run logs,
  the analysis outputs and `changed_answers.csv`.

The volunteer relabel material and the scripts that built and scored it are not in the repository; the final
report does not use the volunteer relabel.

The stored event data is public Mordor telemetry. It contains lab account names and lab passwords that appear in
the attack commands, for example in the APT29 PsExec command lines.
