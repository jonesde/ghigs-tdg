#!/bin/bash
# Verify src/sim/ does not import values from UI, render, sound, or persistence modules.
# Type-only imports (import type) are permitted: they are erased at build, so they cannot
# pull a store, a renderer, or a theme JSON chunk into the worker bundle.
allMatches=$(grep -rn "from ['\"]@/stores/\|from ['\"]@/components/\|from ['\"]@/router/\|from ['\"]@/sound/\|from ['\"]@/render/" src/sim/ 2>/dev/null || true)
if [ -z "$allMatches" ]; then
  exit 0
fi
matches=$(echo "$allMatches" | grep -v "import type" || true)
if [ -n "$matches" ]; then
  echo "ERROR: src/sim/ must not import values from stores, components, router, sound, or render" >&2
  echo "(type-only imports are permitted)" >&2
  echo "$matches" >&2
  exit 1
fi
