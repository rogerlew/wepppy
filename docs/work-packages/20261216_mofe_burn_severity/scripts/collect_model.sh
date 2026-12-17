#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p ../artifacts/model
extract() {
    local rid=$1
    local path="/geodata/wc1/runs/${rid:0:2}/$rid/archives/$rid.*.zip"
    if (set -o pipefail; ssh wepp1 "OPENBLAS_NUM_THREADS=1 python3 - $path" <model.py | gzip -n >"../artifacts/model/$rid.tmp"); then
        ssh wepp1 "python3 - $path" <archive_identity.py >"../artifacts/model/$rid.identity.tmp" || return 1
        mv "../artifacts/model/$rid.identity.tmp" "../artifacts/model/$rid.identity.json"
        mv "../artifacts/model/$rid.tmp" "../artifacts/model/$rid.csv.gz"
    else
        return 1
    fi
}
export -f extract
printf '%s\n' ebon-singlet suppressive-dove neat-collodion tweedy-coordinate proof-carbonation patrician-ambivalence poetic-crosier carved-letter uneasy-antinomian tough-woodshed elegant-footrace horned-reference slashing-adenopathy secretarial-paraphilia | xargs -n1 -P4 bash -c 'extract "$1"' _
