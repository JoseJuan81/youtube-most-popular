#!/usr/bin/env bash
# Kill anything squatting on the dev ports (5173 + 8000) and any orphaned
# vite/fastapi/esbuild processes from previous sessions.
#
# Usage: bash scripts/dev-clean.sh
#
# Notes:
# - Uses both `lsof` and `fuser` to find PIDs (lsof misses some multiprocessing
#   workers that ss sees). At least one of the two is usually available.
# - Also kills python multiprocessing children explicitly — fastapi dev uses
#   spawn, so killing the parent leaves the worker orphaned and holding the port.
set -euo pipefail

echo "→ Freeing ports 5173 / 8000"
for port in 5173 8000; do
  pids=""
  # Try fuser first (most reliable for "what's on this port").
  if command -v fuser >/dev/null 2>&1; then
    fuser_pids="$(fuser "${port}/tcp" 2>/dev/null | tr -s ' ' '\n' | grep -E '^[0-9]+$' || true)"
    [[ -n "$fuser_pids" ]] && pids="$pids $fuser_pids"
  fi
  # Fall back to lsof for anything fuser missed.
  if command -v lsof >/dev/null 2>&1; then
    lsof_pids="$(lsof -ti:"$port" 2>/dev/null || true)"
    [[ -n "$lsof_pids" ]] && pids="$pids $lsof_pids"
  fi
  # Dedupe and kill.
  pids="$(echo $pids | tr ' ' '\n' | sort -u | grep -v '^$' || true)"
  if [[ -n "$pids" ]]; then
    echo "  killing PIDs on :$port → $pids"
    # shellcheck disable=SC2086
    kill -9 $pids 2>/dev/null || true
  fi
done

echo "→ Killing orphaned vite / fastapi / esbuild / dev processes"
pkill -9 -f 'node.*vite'                2>/dev/null || true
pkill -9 -f 'node.*esbuild'             2>/dev/null || true
pkill -9 -f 'fastapi dev'               2>/dev/null || true
pkill -9 -f 'fastapi run'               2>/dev/null || true
pkill -9 -f 'youtube_trending.dev'      2>/dev/null || true
pkill -9 -f 'youtube_trending.main'     2>/dev/null || true
pkill -9 -f 'uv run task dev'           2>/dev/null || true
# Multiprocessing spawn children that outlived their parent — these are the
# ones that actually hold the listening socket.
pkill -9 -f 'multiprocessing.spawn'     2>/dev/null || true
pkill -9 -f 'multiprocessing.resource_tracker' 2>/dev/null || true

sleep 1

# Final verification with `ss` (most authoritative on linux).
remaining="$(ss -tlnp 2>/dev/null | grep -E ':(5173|8000)' || true)"
if [[ -n "$remaining" ]]; then
  echo "✗ ports still busy after cleanup:"
  echo "$remaining"
  exit 1
fi
echo "✓ ports free"