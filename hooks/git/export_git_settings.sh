# zsh has no BASH_SOURCE and names the sourced file in $0.
agent_harness_root=${BASH_SOURCE[0]:-$0}
agent_harness_root=${agent_harness_root%/hooks/git/*}
agent_harness_data=$1
agent_harness_python=$2
agent_harness_max_runs=$3
agent_harness_required_skills=$4

export GIT_CONFIG_COUNT=$((${GIT_CONFIG_COUNT:-0} + 2))
export "GIT_CONFIG_KEY_$((GIT_CONFIG_COUNT - 2))=hook.block-unreviewed-push.event"
export "GIT_CONFIG_VALUE_$((GIT_CONFIG_COUNT - 2))=pre-push"
export "GIT_CONFIG_KEY_$((GIT_CONFIG_COUNT - 1))=hook.block-unreviewed-push.command"
export "GIT_CONFIG_VALUE_$((GIT_CONFIG_COUNT - 1))=env CLAUDE_PLUGIN_DATA='$agent_harness_data' CLAUDE_PLUGIN_OPTION_MAX_RUNS='$agent_harness_max_runs' CLAUDE_PLUGIN_OPTION_REQUIRED_SKILLS='$agent_harness_required_skills' '$agent_harness_python' '$agent_harness_root' hooks.git.block_unreviewed_push"

unset agent_harness_root agent_harness_data agent_harness_python
unset agent_harness_max_runs agent_harness_required_skills
