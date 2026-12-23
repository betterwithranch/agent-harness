# Sourced by the session's bash or zsh commands, with these arguments: the plugin's data folder,
# Python, max_runs and required_skills. zsh has no BASH_SOURCE and names the sourced file in $0.
agent_harness_root=${BASH_SOURCE[0]:-$0}
agent_harness_root=${agent_harness_root%/hooks/git/*}

export GIT_CONFIG_COUNT=$((${GIT_CONFIG_COUNT:-0} + 2))
export "GIT_CONFIG_KEY_$((GIT_CONFIG_COUNT - 2))=hook.block-unreviewed-push.event"
export "GIT_CONFIG_VALUE_$((GIT_CONFIG_COUNT - 2))=pre-push"
export "GIT_CONFIG_KEY_$((GIT_CONFIG_COUNT - 1))=hook.block-unreviewed-push.command"
export "GIT_CONFIG_VALUE_$((GIT_CONFIG_COUNT - 1))=env CLAUDE_PLUGIN_DATA='$1' CLAUDE_PLUGIN_OPTION_MAX_RUNS='$3' CLAUDE_PLUGIN_OPTION_REQUIRED_SKILLS='$4' '$2' '$agent_harness_root' hooks.git.block_unreviewed_push"

unset agent_harness_root
