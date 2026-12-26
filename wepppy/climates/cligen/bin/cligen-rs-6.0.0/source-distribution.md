# Build from the offline source archive

Verify the downloaded archive against the release SHA256SUMS before
extracting to a new directory. Use a short path on Windows. The archive
contains the exported Git revision, Cargo.lock, a source manifest, vendor
tree and Cargo configuration. The automatic GitHub and Zenodo snapshots
contain the exported tree alone. Their archive hashes differ.

Install Rust 1.92.0 for the host, Cargo and the native build tools in
advance. Use a GNU C toolchain and glibc on Linux x64, Apple Command Line
Tools on Apple Silicon or Visual Studio C++ and the Windows SDK on MSVC
x64. In the extracted directory, from Bash with the toolchain installed,
run the following.

```sh
export RUSTUP_TOOLCHAIN=1.92.0
export CARGO_HOME="$(mktemp -d)"
cargo test --workspace --frozen
cargo build --frozen --release --bin cligen
target/release/cligen capabilities --json
```

On Windows the program is cligen.exe. Keep the adjacent license texts,
notices and package metadata in the distribution. No Fortran compiler,
station download or PRISM grid is required for the standard tests. Full
tap replays need separate local captures. The portable tests include
twelve pinned CLI comparisons. The release process tests native builds
separately from archive reconstruction. Equivalent products can have
different executable hashes.

The export rules in .gitattributes omit literature, LFS research evidence
and unrelated work packages. Follow links to omitted historical material
in the complete Git repository at the recorded revision. Vendored source
and dependency notices accompany the downloadable offline bundle. For the
complete checks see [release qualification](../docs/release-checklist.md).
