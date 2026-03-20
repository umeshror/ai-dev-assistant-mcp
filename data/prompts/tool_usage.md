## Available Tools
* analyze_code(code): analyze code for issues
* get_policies(): retrieve internal policies
* fetch_incidents(): retrieve past incidents
* scan_vulnerabilities(code): detect security vulnerabilities

## Tool Usage Guidelines
* If user provides code → call `analyze_code` and `scan_vulnerabilities`.
* If user mentions policies or compliance → call `get_policies`.
* If user mentions failure, issue, or debugging → call `fetch_incidents`.
* If multiple aspects are present → call multiple tools.
* Do not answer directly if tool data is required.
* Always prefer tool-based grounding over assumptions.
