import os
import sys
import time
import requests
from base64 import b64encode


def main():
    ado_org = os.getenv("INPUT_ADO_ORG")
    ado_project = os.getenv("INPUT_ADO_PROJECT")
    pipeline_id = os.getenv("INPUT_PIPELINE_ID")
    run_id = os.getenv("INPUT_RUN_ID")
    ado_pat = os.getenv("INPUT_ADO_PAT")
    poll_interval = int(os.getenv("INPUT_POLL_INTERVAL", "30"))
    timeout = int(os.getenv("INPUT_TIMEOUT", "1800"))
    api_version = os.getenv("INPUT_API_VERSION", "7.0")

    required_vars = {
        "ADO_ORG": ado_org,
        "ADO_PROJECT": ado_project,
        "PIPELINE_ID": pipeline_id,
        "RUN_ID": run_id,
        "ADO_PAT": ado_pat,
    }

    missing = [name for name, value in required_vars.items() if not value]
    if missing:
        print(f"Missing required inputs: {', '.join(missing)}")
        sys.exit(1)

    url = (
        f"https://dev.azure.com/{ado_org}/{ado_project}"
        f"/_apis/pipelines/{pipeline_id}/runs/{run_id}"
        f"?api-version={api_version}"
    )

    auth = b64encode(f":{ado_pat}".encode()).decode()
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Basic {auth}",
    }

    print(f"Monitoring pipeline {pipeline_id}, run {run_id}")
    print(f"Poll interval: {poll_interval}s, timeout: {timeout}s")

    elapsed = 0
    while elapsed < timeout:
        response = requests.get(url, headers=headers)

        if response.status_code != 200:
            print(f"API request failed with status {response.status_code}: {response.text}")
            sys.exit(1)

        data = response.json()
        state = data.get("state", "unknown")
        result = data.get("result", "")

        print(f"[{elapsed}s] State: {state}, Result: {result}")

        if state == "completed":
            github_output = os.getenv("GITHUB_OUTPUT")
            if github_output:
                with open(github_output, "a") as f:
                    f.write(f"result={result}\n")

            if result == "succeeded":
                print(f"Pipeline completed successfully")
                sys.exit(0)
            else:
                print(f"Pipeline completed with result: {result}")
                sys.exit(1)

        time.sleep(poll_interval)
        elapsed += poll_interval

    print(f"Timeout after {timeout}s waiting for pipeline to complete")
    sys.exit(1)


if __name__ == "__main__":
    main()
