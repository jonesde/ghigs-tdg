#!/bin/bash
# Runs the balance matrix as one vitest process per (profile, map) shard in parallel
# and merges the shard summaries into tmp/balance/summary.txt, sorted by profile.
# Usage: BALANCE_BOTS=greedy,only-basic scripts/balance-sweep.sh "fresh mid full" "0 1 2"
set -u
profiles=${1:-"fresh mid full"}
maps=${2:-"0 12 24"}
cd "$(dirname "$0")/.."
mkdir -p tmp/balance
rm -f tmp/balance/summary-*.txt
pids=()
for profile in $profiles; do
  for map in $maps; do
    shard="$profile-$map"
    BALANCE_PROFILES=$profile BALANCE_MAPS=$map BALANCE_SUMMARY=summary-$shard.txt \
      npx vitest run --config vitest.balance.config.ts tests/balance/matrix.balance.ts > "tmp/balance/log-$shard.txt" 2>&1 &
    pids+=($!)
  done
done
status=0
for pid in "${pids[@]}"; do wait "$pid" || status=1; done
: > tmp/balance/summary.txt
for profile in $profiles; do
  for map in $maps; do cat "tmp/balance/summary-$profile-$map.txt" >> tmp/balance/summary.txt 2>/dev/null; done
done
cat tmp/balance/summary.txt
exit $status
