#!/usr/bin/env bats
#
# End-to-end tests for the optional-joy glue (bin/action.sh). Uses a temp state
# file via LARARIUM_STATE so the real pet is never touched.

setup() {
  cd "$BATS_TEST_DIRNAME/.." || exit 1
  STATE="$(mktemp)"
  export LARARIUM_STATE="$STATE"
  CONFIG="$(mktemp -u)"   # start from a not-yet-existing path -- config.json is optional
  export LARARIUM_CONFIG="$CONFIG"
}

teardown() {
  rm -f "$STATE" "$CONFIG"
}

@test "feed prints a warm line and cheers the pet" {
  run sh -c 'sh bin/action.sh feed'
  [ "$status" -eq 0 ]
  [[ "$output" == *Lar* ]]
  run jq -r .mood "$STATE"
  [ "$output" = "happy" ]
}

@test "play works too" {
  run sh -c 'sh bin/action.sh play'
  [ "$status" -eq 0 ]
  [[ "$output" == *Lar* ]]
}

@test "no argument is a read-only check-in" {
  run sh -c 'sh bin/action.sh'
  [ "$status" -eq 0 ]
  [[ "$output" == *Lar* ]]
}

@test "mute_toggle_persists" {
  run sh -c 'sh bin/action.sh mute'
  [ "$status" -eq 0 ]
  run jq -r .muted "$CONFIG"
  [ "$output" = "true" ]
  # a preference toggle never touches the pet's own state file
  [ ! -s "$STATE" ]
}

@test "unmute reverses a mute, still with zero pet consequence" {
  run sh -c 'sh bin/action.sh mute'
  [ "$status" -eq 0 ]
  run sh -c 'sh bin/action.sh unmute'
  [ "$status" -eq 0 ]
  run jq -r .muted "$CONFIG"
  [ "$output" = "false" ]
}

@test "shop lists nothing yet for a fresh, zero-point pet and never a number" {
  run sh -c 'sh bin/action.sh shop'
  [ "$status" -eq 0 ]
  [[ "$output" != *[0-9]* ]]
}

@test "buying an unaffordable item grants no cosmetic" {
  run sh -c 'sh bin/action.sh buy tiny_hat'
  [ "$status" -eq 0 ]
  run jq -r '.cosmetics | length' "$STATE"
  [ "$output" = "0" ]
  run jq -r '.points' "$STATE"
  [ "$output" = "0" ]
}

@test "scene is a warm, read-only pull that never writes state" {
  run sh -c 'sh bin/action.sh scene'
  [ "$status" -eq 0 ]
  [[ -n "$output" ]]
  # a fresh pet has never had a state file written by this read-only pull
  [ ! -s "$STATE" ]
}

@test "scene reflects a standing transition-scene without touching state" {
  printf '%s' '{"hook_event_name":"SessionStart","source":"startup"}' | sh bin/hook.sh
  run jq -r '.scene' "$STATE"
  [ "$output" = "arrival" ]
  run sh -c 'sh bin/action.sh scene'
  [ "$status" -eq 0 ]
  [[ "$output" == *arrival* ]]
  run jq -r '.scene' "$STATE"
  [ "$output" = "arrival" ]   # the pull never clears or mutates the marker
}

@test "keepsakes is a warm, read-only pull that never writes state and never a number" {
  run sh -c 'sh bin/action.sh keepsakes'
  [ "$status" -eq 0 ]
  [[ -n "$output" ]]
  [[ "$output" != *[0-9]* ]]
  # a fresh pet has never had a state file written by this read-only pull
  [ ! -s "$STATE" ]
}

@test "goal with no argument is a warm, read-only show and never a number" {
  run sh -c 'sh bin/action.sh goal'
  [ "$status" -eq 0 ]
  [[ -n "$output" ]]
  [[ "$output" != *[0-9]* ]]
  [ ! -s "$STATE" ]
}

@test "goal sets, holds, and clears an intention" {
  run sh -c 'sh bin/action.sh goal "ship the parser refactor"'
  [ "$status" -eq 0 ]
  run jq -r '.goal' "$STATE"
  [ "$output" = "ship the parser refactor" ]

  run sh -c 'sh bin/action.sh goal done'
  [ "$status" -eq 0 ]
  run jq -r '.goal' "$STATE"
  [ "$output" = "null" ]
}
