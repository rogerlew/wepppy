# Daily chemistry file and scope review

Security impact is high under the package file-handling rule. The reviewed boundaries are native selection, per-run file publication and query catalog scope. The implementation uses the existing runner identity, Parquet sink, service startup verification and catalog access rules. [Correctness matrix](20261203_correctness_review.md)

- The worker records integer WEPP IDs from actual submissions. A pending receipt prevents standalone interchange from publishing an incomplete native run. A legacy child ignores inherited control and receipt links. An explicitly selected child with a linked daily file fails before decoding the parent data.
- The climate reference comes from the generated continuous run deck and passes the existing project catalog path check. Real Agriculture children use parent climate inputs. Chemistry controls and daily text stay local to the selected run.
- The native sink stages inside the result directory and commits after validation. The Python caller detaches an inherited output link. Missing, corrupt and disabled cases remove the scoped catalog entry. The physical all-pasture replay checked the child still had its result after parent withdrawal.
- Release startup verifies the expected extension origin, complete API and SHA-256. The image workflow pins the published native source revision. The qualification worker used the service UID/GID and isolated coordination directory.

The direct scope regressions are in `tests/wepp/interchange/test_hill_chemistry.py`. The unmocked malformed-source and catalog probe is [qualify_retry.py](qualify_retry.py). No new endpoint, privilege, subprocess or queue edge was introduced. No unresolved findings were identified in the reviewed paths.
