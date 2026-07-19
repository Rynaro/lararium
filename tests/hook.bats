#!/usr/bin/env bats
#
# End-to-end tests for the hook glue (bin/hook.sh). Uses a temp state file via
# LARARIUM_STATE so the real pet is never touched.

setup() {
  cd "$BATS_TEST_DIRNAME/.." || exit 1
  STATE="$(mktemp)"
  export LARARIUM_STATE="$STATE"
}

teardown() {
  rm -f "$STATE"
}

WIN_JSON='{"hook_event_name":"PostToolUse","tool_name":"Bash","tool_input":{"command":"pytest"},"tool_output":{"exit_code":0}}'

@test "hook.sh exits 0 and is silent" {
  run sh -c "printf '%s' '$WIN_JSON' | sh bin/hook.sh"
  [ "$status" -eq 0 ]
  [ -z "$output" ]
}

@test "hook.sh records a win in the pet state" {
  printf '%s' "$WIN_JSON" | sh bin/hook.sh
  run jq -r .mood "$STATE"
  [ "$status" -eq 0 ]
  [ "$output" = "cheering" ]
}

@test "a failing check becomes a reassuring setback" {
  printf '%s' '{"hook_event_name":"PostToolUse","tool_name":"Bash","tool_input":{"command":"pytest"},"tool_output":{"exit_code":1}}' | sh bin/hook.sh
  run jq -r .mood "$STATE"
  [ "$output" = "reassuring" ]
}

@test "hook.sh never errors on garbage stdin" {
  run sh -c 'printf "garbage" | sh bin/hook.sh'
  [ "$status" -eq 0 ]
}
