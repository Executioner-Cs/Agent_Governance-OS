package governance.tool_call

import future.keywords.if
import future.keywords.in

# Default: deny unless explicitly allowed
default allow := false
default deny := false
default escalate := false

# Allow if the agent is active and the tool is in its allowed list
allow if {
    input.agent.status == "active"
    input.tool.name in input.agent.allowed_tool_ids
    not any_deny_rule
    not any_escalate_rule
}

# Deny if the agent is suspended or terminated
deny if {
    input.agent.status in {"suspended", "terminated"}
}

# Deny if a kill switch is active for this agent/tenant
deny if {
    input.kill_switch_active == true
}

# Escalate for high-risk agents using sensitive tools
escalate if {
    input.agent.risk_tier == "critical"
    input.tool.name in data.sensitive_tools
}

# Escalate if the tool is marked as requiring approval
escalate if {
    input.tool.requires_approval == true
}

any_deny_rule if { deny }
any_escalate_rule if { escalate }

# Policy decision output
decision := "allow" if { allow }
decision := "deny" if { deny }
decision := "escalate" if { escalate }
decision := "deny" if { deny; escalate }  # deny wins over escalate
