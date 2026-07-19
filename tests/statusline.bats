#!/usr/bin/env bats
#
# End-to-end tests for the shell glue (bin/statusline.sh, bin/pet.sh).
# Run with: make test-sh   (or: bats tests/statusline.bats)

setup() {
  cd "$BATS_TEST_DIRNAME/.." || exit 1
}

@test "statusline.sh renders a pet line from stdin" {
  run sh -c 'printf "{}" | sh bin/statusline.sh'
  [ "$status" -eq 0 ]
  [[ "$output" == *Lar* ]]
}

@test "statusline.sh composes: base statusline first, then the pet" {
  run sh -c 'printf "{}" | LARARIUM_BASE_STATUSLINE="printf base-line\n" sh bin/statusline.sh'
  [ "$status" -eq 0 ]
  [[ "$output" == *base-line* ]]
  [[ "$output" == *Lar* ]]
}

@test "statusline.sh never errors even on empty stdin" {
  run sh -c 'printf "" | sh bin/statusline.sh'
  [ "$status" -eq 0 ]
  [ -n "$output" ]
}

@test "pet.sh prints a warm check-in" {
  run sh -c 'sh bin/pet.sh'
  [ "$status" -eq 0 ]
  [[ "$output" == *Lar* ]]
}

@test "hard_mute_hides_pet_line" {
  STATE="$(mktemp)"
  CONFIG="$(mktemp)"
  printf '{"muted": true}' > "$CONFIG"
  run sh -c "printf '{}' | LARARIUM_STATE='$STATE' LARARIUM_CONFIG='$CONFIG' sh bin/statusline.sh"
  rm -f "$STATE" "$CONFIG"
  [ "$status" -eq 0 ]
  [[ "$output" != *Lar* ]]
  [[ "$output" != *🥚* ]]
}

@test "hard mute still composes: the base statusline renders, the pet line is empty" {
  STATE="$(mktemp)"
  CONFIG="$(mktemp)"
  printf '{"muted": true}' > "$CONFIG"
  run sh -c "printf '{}' | LARARIUM_STATE='$STATE' LARARIUM_CONFIG='$CONFIG' LARARIUM_BASE_STATUSLINE='printf base-line\n' sh bin/statusline.sh"
  rm -f "$STATE" "$CONFIG"
  [ "$status" -eq 0 ]
  [[ "$output" == *base-line* ]]
  [[ "$output" != *Lar* ]]
}

@test "unmuted statusline still renders the pet line normally" {
  STATE="$(mktemp)"
  CONFIG="$(mktemp)"
  printf '{"muted": false}' > "$CONFIG"
  run sh -c "printf '{}' | LARARIUM_STATE='$STATE' LARARIUM_CONFIG='$CONFIG' sh bin/statusline.sh"
  rm -f "$STATE" "$CONFIG"
  [ "$status" -eq 0 ]
  [[ "$output" == *Lar* ]]
}

@test "a muted line stays empty even with a cosmetic equipped" {
  STATE="$(mktemp)"
  CONFIG="$(mktemp)"
  printf '{"schema_version":1,"name":"Lar","stage":"egg","mood":"calm","bond":0,"points":0,"cosmetics":["tiny_hat"],"milestones":0,"sessions":0,"equipped":"tiny_hat"}' > "$STATE"
  printf '{"muted": true}' > "$CONFIG"
  run sh -c "printf '{}' | LARARIUM_STATE='$STATE' LARARIUM_CONFIG='$CONFIG' sh bin/statusline.sh"
  rm -f "$STATE" "$CONFIG"
  [ "$status" -eq 0 ]
  [[ "$output" != *Lar* ]]
  [[ "$output" != *"🎩"* ]]
}

@test "an equipped cosmetic renders when unmuted" {
  STATE="$(mktemp)"
  CONFIG="$(mktemp)"
  printf '{"schema_version":1,"name":"Lar","stage":"egg","mood":"calm","bond":0,"points":0,"cosmetics":["tiny_hat"],"milestones":0,"sessions":0,"equipped":"tiny_hat"}' > "$STATE"
  printf '{"muted": false}' > "$CONFIG"
  run sh -c "printf '{}' | LARARIUM_STATE='$STATE' LARARIUM_CONFIG='$CONFIG' sh bin/statusline.sh"
  rm -f "$STATE" "$CONFIG"
  [ "$status" -eq 0 ]
  [[ "$output" == *Lar* ]]
  [[ "$output" == *"🎩"* ]]
}
