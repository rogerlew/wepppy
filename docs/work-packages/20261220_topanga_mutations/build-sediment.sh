#!/usr/bin/env bash
set -euo pipefail
dest="$1/recorders"
export PATH=/usr/bin:/bin:$PATH FC=/usr/bin/gfortran
for item in 261210:3ac8e81ff 261010:7471bb5e9 Forest:23918d27f Pre-port:b96bfced2 260430:dac3c950; do
    name=${item%:*}
    rev=${item#*:}
    mkdir -p "$dest/$name"
    parts=(src)
    if git -C /workdir/wepp-forest cat-file -e "$rev:fpm-src" 2>/dev/null; then parts+=(fpm-src); fi
    git -C /workdir/wepp-forest archive "$rev" "${parts[@]}" | tar -x -C "$dest/$name"
    (
        cd "$dest/$name/src"
        test "$(grep -c 'avsole, enrato(nplane)' sedout.for)" = 1
        sed -i '/avsole, enrato(nplane)/a\          if(ievt.eq.1) then\n            open(991,file="delivery.csv",position="append")\n            write(991,\x27(3(i5,","),es25.16)\x27) day,mon,year-ibyear+1,\n     1       avsole\n            close(991)\n          endif' sedout.for
        make clean && make -j8 wepp_hill
    ) > "$dest/$name/build.log" 2>&1
    echo "$name built"
done
