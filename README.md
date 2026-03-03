# Monitor ADO Pipeline

A reusable GitHub Action that polls an Azure DevOps pipeline run until it completes.

## Usage

```yaml
- name: Wait for ADO pipeline
  uses: hmcts/monitor-ado-pipeline@v1
  with:
    pipeline_id: 460
    run_id: ${{ steps.trigger.outputs.run_id }}
    ado_pat: ${{ secrets.HMCTS_ADO_PAT }}
```

## Inputs

| Input | Required | Default | Description |
|-------|----------|---------|-------------|
| `ado_org` | No | `hmcts-cpp` | Azure DevOps organisation name |
| `ado_project` | No | `cpp-apps` | Azure DevOps project name |
| `pipeline_id` | Yes | | ID of the ADO pipeline |
| `run_id` | Yes | | Run ID returned by trigger-ado-pipeline |
| `ado_pat` | Yes | | Azure DevOps PAT |
| `poll_interval` | No | `30` | Seconds between status checks |
| `timeout` | No | `1800` | Max seconds to wait (default 30 min) |
| `api_version` | No | `7.0` | Azure DevOps API version |

## Outputs

| Output | Description |
|--------|-------------|
| `result` | Pipeline result (succeeded/failed/canceled) |

## How it works

1. Polls the ADO pipeline run status at the configured interval
2. On `state: completed` with `result: succeeded` -- exits with code 0
3. On `state: completed` with any other result -- exits with code 1
4. On timeout -- exits with code 1
