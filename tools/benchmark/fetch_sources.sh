#!/usr/bin/env bash
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TARGET="${1:?usage: fetch_sources.sh TARGET_DIR}"
AGENT="${BENCHMARK_USER_AGENT:-twfilter-benchmark}"

ruby -rjson -e '
  JSON.parse(File.read(ARGV[0]))["sources"].each do |source|
    next unless source["used"]
    puts [source["path"], source["url"], source["sha256"]].join("\t")
  end
' "$HERE/sources_manifest.json" | while IFS=$'\t' read -r path url sha; do
  mkdir -p "$TARGET/$(dirname "$path")"
  curl -fsSL --retry 3 -A "$AGENT" -o "$TARGET/$path" "$url"
  actual="$(shasum -a 256 "$TARGET/$path" | cut -d' ' -f1)"
  if [ "$actual" = "$sha" ]; then
    echo "ok       $path"
  else
    echo "CHANGED  $path (publisher has updated it; figures will differ from the recorded ones)"
  fi
done
