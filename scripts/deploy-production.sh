#!/bin/bash
# Production Deployment Script for WEPPcloud
# Usage: ./scripts/deploy-production.sh [--build-retained-candidate|--retain-images-from RECEIPT --source-receipt-sha256 SHA256|--resume-retained-candidate RECEIPT] [--new-service NAME] [--targeted-web|--targeted-cap|--targeted-batch] [--source-overlay-manifest PATH|--batch-rollback-image-id ID] [--print-plan] [--skip-pull] [--skip-build] [--skip-themes] [--flush-rq-db|--no-flush-rq-db] [--skip-docker-prune] [--docker-prune-volumes]
# The installed wctl preset selects full production, worker-pool, or the
# dedicated wepp3 fork/archive deployment automatically.

set -Eeuo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
ORIGINAL_ARGS=("$@")
SHAPE_COMPOSE_PROJECT=docker

# Harden compose passthrough calls against occasional docker compose hangs.
WCTL_COMPOSE_TIMEOUT_SECONDS="${WCTL_COMPOSE_TIMEOUT_SECONDS:-180}"
WCTL_COMPOSE_RETRIES="${WCTL_COMPOSE_RETRIES:-3}"
WCTL_COMPOSE_RETRY_DELAY_SECONDS="${WCTL_COMPOSE_RETRY_DELAY_SECONDS:-5}"

read_env_value() {
    local key="$1"
    local file="$2"
    local value

    value=$(awk -F= -v key="${key}" '
        $0 ~ "^[[:space:]]*"key"=" {
            sub("^[[:space:]]*"key"=", "", $0)
            sub(/[[:space:]]+#.*$/, "", $0)
            print $0
            exit
        }' "${file}")

    value="${value%\"}"
    value="${value#\"}"
    value="${value%\'}"
    value="${value#\'}"

    echo "${value}"
}

run_with_timeout() {
    local timeout_seconds="$1"
    shift

    if command -v timeout >/dev/null 2>&1; then
        timeout --foreground --signal=TERM --kill-after=15 "${timeout_seconds}" "$@"
        return $?
    fi

    echo "Warning: 'timeout' command not found; running without timeout protection." >&2
    "$@"
}

run_wctl_with_retry() {
    local timeout_seconds="$1"
    local retries="$2"
    local retry_delay_seconds="$3"
    shift 3
    local cmd=("$@")
    local attempt=1
    local exit_code=0

    while [ "${attempt}" -le "${retries}" ]; do
        if run_with_timeout "${timeout_seconds}" wctl "${cmd[@]}"; then
            return 0
        else
            exit_code=$?
        fi
        if [ "${attempt}" -ge "${retries}" ]; then
            echo "✗ Command failed after ${attempt} attempts: wctl ${cmd[*]} (exit ${exit_code})" >&2
            return "${exit_code}"
        fi

        if [ "${exit_code}" -eq 124 ]; then
            echo "    Command timed out after ${timeout_seconds}s (attempt ${attempt}/${retries}); retrying in ${retry_delay_seconds}s..." >&2
        else
            echo "    Command failed with exit ${exit_code} (attempt ${attempt}/${retries}); retrying in ${retry_delay_seconds}s..." >&2
        fi
        sleep "${retry_delay_seconds}"
        attempt=$((attempt + 1))
    done

    return "${exit_code}"
}

capture_wctl_with_retry() {
    local timeout_seconds="$1"
    local retries="$2"
    local retry_delay_seconds="$3"
    shift 3
    local cmd=("$@")
    local attempt=1
    local exit_code=0
    local output=""

    while [ "${attempt}" -le "${retries}" ]; do
        if output="$(run_with_timeout "${timeout_seconds}" wctl "${cmd[@]}")"; then
            printf "%s\n" "${output}"
            return 0
        else
            exit_code=$?
        fi
        if [ "${attempt}" -ge "${retries}" ]; then
            echo "✗ Command failed after ${attempt} attempts: wctl ${cmd[*]} (exit ${exit_code})" >&2
            return "${exit_code}"
        fi

        if [ "${exit_code}" -eq 124 ]; then
            echo "    Command timed out after ${timeout_seconds}s (attempt ${attempt}/${retries}); retrying in ${retry_delay_seconds}s..." >&2
        else
            echo "    Command failed with exit ${exit_code} (attempt ${attempt}/${retries}); retrying in ${retry_delay_seconds}s..." >&2
        fi
        sleep "${retry_delay_seconds}"
        attempt=$((attempt + 1))
    done

    return "${exit_code}"
}

print_limited_list() {
    local header="$1"
    local items="$2"
    local limit="${3:-20}"
    local count

    count=$(printf "%s\n" "${items}" | sed '/^$/d' | wc -l | tr -d ' ')
    if [ "${count}" -eq 0 ]; then
        return 0
    fi

    echo "${header}"
    printf "%s\n" "${items}" | sed '/^$/d' | sed -n "1,${limit}p" | sed 's/^/    /'
    if [ "${count}" -gt "${limit}" ]; then
        echo "    ... (${count} total; showing first ${limit})"
    fi
}

validate_git_credential_helpers() {
    local helper
    local missing=0
    local needs_gh_auth=0

    while IFS= read -r helper; do
        [ -z "${helper}" ] && continue
        case "${helper}" in
            gh)
                needs_gh_auth=1
                if ! command -v git-credential-gh >/dev/null 2>&1; then
                    echo "✗ Git credential helper 'gh' is configured but git-credential-gh is not installed/found on PATH." >&2
                    echo "  Remediation: run 'gh auth setup-git' (or fix credential.helper) before deploying." >&2
                    missing=1
                fi
                ;;
        esac
    done < <(git config --get-all credential.helper 2>/dev/null || true)

    if [ "${needs_gh_auth}" -eq 1 ]; then
        if ! command -v gh >/dev/null 2>&1; then
            echo "✗ Git credential helper 'gh' is configured but GitHub CLI 'gh' is not installed/found on PATH." >&2
            echo "  Remediation: install gh and run 'gh auth login' + 'gh auth setup-git' before deploying." >&2
            missing=1
        elif ! gh auth status --hostname github.com >/dev/null 2>&1; then
            echo "✗ GitHub CLI auth check failed for github.com." >&2
            echo "  Remediation: re-authenticate with 'gh auth login' (and optionally rerun 'gh auth setup-git')." >&2
            missing=1
        fi
    fi

    if [ "${missing}" -ne 0 ]; then
        return 1
    fi
    return 0
}

ensure_git_worktree_clean() {
    local tracked_changes=""
    local untracked_files=""

    tracked_changes="$(git status --porcelain=v1 --untracked-files=no || true)"
    if [ -n "${tracked_changes}" ]; then
        echo "✗ Refusing deployment pull: tracked git changes are present in working tree/index." >&2
        print_limited_list "  Tracked changes:" "${tracked_changes}" 30 >&2
        echo "  Commit/stash/discard tracked changes or rerun with --skip-pull." >&2
        return 1
    fi

    untracked_files="$(git ls-files --others --exclude-standard || true)"
    if [ -n "${untracked_files}" ]; then
        echo "✗ Refusing deployment pull: untracked files are present and may block fast-forward update." >&2
        print_limited_list "  Untracked files:" "${untracked_files}" 30 >&2
        echo "  Remediation options:" >&2
        echo "    - stash with untracked: git stash push --include-untracked" >&2
        echo "    - or clean untracked: git clean -fd" >&2
        echo "    - or rerun deploy with --skip-pull if repo is already updated" >&2
        return 1
    fi

    return 0
}

ensure_shape_converter_build_inputs_clean() {
    local build_input_changes=""
    if ! build_input_changes="$(
        git status --porcelain=v1 --untracked-files=all -- \
            .dockerignore \
            docker/Dockerfile.shape-converter \
            docker/Dockerfile.shape-converter.dockerignore \
            docker/docker-compose.prod.yml \
            docker/docker-compose.prod.wepp1.yml \
            docker/requirements-shape-converter.txt \
            wepppy/__init__.py \
            wepppy/microservices/__init__.py \
            wepppy/microservices/shape_converter \
            wepppy/observability
    )"; then
        echo "✗ Refusing shape-converter release build: unable to inspect build inputs." >&2
        return 1
    fi
    if [ -n "${build_input_changes}" ]; then
        echo "✗ Refusing shape-converter release build: inputs differ from HEAD." >&2
        print_limited_list "  Dirty shape-converter build inputs:" "${build_input_changes}" 30 >&2
        echo "  Commit/stash the listed paths; unrelated worktree changes are allowed." >&2
        return 1
    fi
}

stop_shape_converter_fail_closed() {
    local -a container_id_list=()
    local container_ids=""
    local running_container=""
    echo "✗ Deployment failed; stopping shape-converter instead of restoring an unreviewed parser." >&2
    if ! container_ids="$(
        docker ps -aq \
            --filter "label=com.docker.compose.service=shape-converter" \
            --filter "label=com.docker.compose.project=${SHAPE_COMPOSE_PROJECT}"
    )"; then
        echo "✗ SHAPE_CONVERTER_FAIL_CLOSED_FAILED: unable to discover service containers" >&2
        return 88
    fi
    if [ -n "${container_ids}" ]; then
        readarray -t container_id_list <<< "${container_ids}"
        if ! docker stop --time 30 "${container_id_list[@]}" >/dev/null 2>&1; then
            echo "✗ SHAPE_CONVERTER_FAIL_CLOSED_FAILED: unable to stop the service" >&2
            return 88
        fi
    fi
    if ! running_container="$(
        docker ps -q \
            --filter "label=com.docker.compose.service=shape-converter" \
            --filter "label=com.docker.compose.project=${SHAPE_COMPOSE_PROJECT}"
    )"; then
        echo "✗ SHAPE_CONVERTER_FAIL_CLOSED_FAILED: unable to verify service state" >&2
        return 88
    fi
    if [ -n "${running_container}" ]; then
        echo "✗ SHAPE_CONVERTER_FAIL_CLOSED_FAILED: service still has a running container" >&2
        return 88
    fi
    echo "✓ shape-converter is down; no GDAL/Fiona or unreviewed parser fallback was activated" >&2
}

fail_shape_release_preflight() {
    if [ "${FULL_STACK_DEPLOY_PRESET:-false}" = true ] \
        && [ "${TARGETED_WEB}" = false ] \
        && [ "${TARGETED_CAP}" = false ] \
        && [ "${TARGETED_BATCH}" = false ] \
        && [ "${PRINT_PLAN}" = false ]; then
        if ! stop_shape_converter_fail_closed; then
            return 88
        fi
    fi
    return 1
}

configure_shape_parser_release_provenance() {
    ensure_shape_converter_build_inputs_clean || return $?
    SHAPE_PARSER_SOURCE_REVISION="$(git rev-parse HEAD)" || return $?
    if [ -n "${RESUME_RETAINED_CANDIDATE:-}" ]; then
        # The gate below validates the receipt and source equivalence before activation.
        SHAPE_PARSER_SOURCE_REVISION="$(python3 -c 'import json, sys; print(json.load(open(sys.argv[1]))["source_revision"])' "${RESUME_RETAINED_CANDIDATE}")" || return 1
    fi
    [[ "${SHAPE_PARSER_SOURCE_REVISION}" =~ ^[a-f0-9]{40}$ ]] || return 1
    SHAPE_PARSER_RELEASE_LABEL="wepppy-${SHAPE_PARSER_SOURCE_REVISION:0:12}"
    SHAPE_PARSER_BUILT_UTC="$(git show -s --format=%cI "${SHAPE_PARSER_SOURCE_REVISION}")" || return $?
    export SHAPE_PARSER_SOURCE_REVISION SHAPE_PARSER_RELEASE_LABEL SHAPE_PARSER_BUILT_UTC
    echo "    Shape parser release revision: ${SHAPE_PARSER_SOURCE_REVISION}"
}

safe_git_fast_forward_pull() {
    local original_head=""
    local current_branch=""
    local upstream_ref=""
    local remote_name=""
    local remote_branch=""
    local fetched_head=""

    current_branch="$(git rev-parse --abbrev-ref HEAD)"
    if [ "${current_branch}" = "HEAD" ]; then
        echo "✗ Refusing deployment pull from detached HEAD." >&2
        return 1
    fi

    original_head="$(git rev-parse HEAD)"
    upstream_ref="$(git rev-parse --abbrev-ref --symbolic-full-name @{u} 2>/dev/null || true)"
    if [ -z "${upstream_ref}" ]; then
        upstream_ref="origin/${current_branch}"
    fi

    remote_name="${upstream_ref%%/*}"
    remote_branch="${upstream_ref#*/}"

    validate_git_credential_helpers
    ensure_git_worktree_clean

    echo "    Fetching ${upstream_ref}..."
    git fetch --prune "${remote_name}" "${remote_branch}"
    fetched_head="$(git rev-parse FETCH_HEAD)"

    if [ "${fetched_head}" = "${original_head}" ]; then
        echo "    Already up to date."
        return 0
    fi

    if ! git merge-base --is-ancestor "${original_head}" "${fetched_head}"; then
        echo "✗ Refusing deployment pull: local HEAD is not an ancestor of ${upstream_ref} (non-fast-forward)." >&2
        echo "  Local HEAD : ${original_head}" >&2
        echo "  Upstream   : ${fetched_head}" >&2
        echo "  Resolve branch divergence manually, then rerun deployment." >&2
        return 1
    fi

    echo "    Fast-forwarding ${current_branch} to ${fetched_head}..."
    if ! git merge --ff-only "${fetched_head}"; then
        echo "✗ Fast-forward apply failed; rolling repository back to ${original_head}." >&2
        git reset --hard "${original_head}" >/dev/null 2>&1 || true
        return 1
    fi

    return 0
}

# Parse arguments
SKIP_PULL=false
SKIP_BUILD=false
SKIP_THEMES=false
FLUSH_RQ_DB=false
FLUSH_RQ_DB_EXPLICIT=false
REQUIRE_RQ_REDIS=false
SKIP_DOCKER_PRUNE=false
DOCKER_PRUNE_VOLUMES=false
TARGETED_WEB=false
TARGETED_CAP=false
TARGETED_BATCH=false
SOURCE_OVERLAY_MANIFEST=""
BATCH_ROLLBACK_IMAGE_ID=""
PRINT_PLAN=false
BUILD_RETAINED_CANDIDATE=false
RESUME_RETAINED_CANDIDATE=""
IMPORTED_CANDIDATE=""
IMPORTED_CANDIDATE_SHA256=""
NEW_SERVICES=()
HEALTHCHECK_URL="${HEALTHCHECK_URL:-}"
RQ_ENGINE_HEALTHCHECK_URL="${RQ_ENGINE_HEALTHCHECK_URL:-}"
CAP_HEALTHCHECK_URL="${CAP_HEALTHCHECK_URL:-}"
SHAPE_CONVERTER_HEALTHCHECK_URL="${SHAPE_CONVERTER_HEALTHCHECK_URL:-}"
CAP_RUNTIME_VALIDATOR="${CAP_RUNTIME_VALIDATOR:-${PROJECT_ROOT}/docker/validate-cap-runtime-contract.sh}"
CAP_RUNTIME_PREPARER="${CAP_RUNTIME_PREPARER:-${PROJECT_ROOT}/docker/prepare-cap-runtime.sh}"
WEPPCLOUDR_RUNTIME_VALIDATOR="${WEPPCLOUDR_RUNTIME_VALIDATOR:-${PROJECT_ROOT}/docker/validate-weppcloudr-runtime-contract.sh}"
CONTROLLERS_JS_BUILDER="${CONTROLLERS_JS_BUILDER:-${PROJECT_ROOT}/wepppy/weppcloud/controllers_js/build_controllers_js.py}"
CONTROLLERS_JS_TARGET="${CONTROLLERS_JS_TARGET:-${PROJECT_ROOT}/wepppy/weppcloud/static/js/controllers-gl.js}"
DEPLOY_STATE_DIR="${DEPLOY_STATE_DIR:-/var/tmp}"

while [[ $# -gt 0 ]]; do
    case $1 in
        --targeted-web)
            TARGETED_WEB=true
            shift
            ;;
        --targeted-cap)
            TARGETED_CAP=true
            shift
            ;;
        --targeted-batch)
            TARGETED_BATCH=true
            shift
            ;;
        --source-overlay-manifest)
            SOURCE_OVERLAY_MANIFEST="${2:?--source-overlay-manifest requires a path}"
            shift 2
            ;;
        --batch-rollback-image-id)
            BATCH_ROLLBACK_IMAGE_ID="${2:?--batch-rollback-image-id requires an image ID}"
            shift 2
            ;;
        --print-plan)
            PRINT_PLAN=true
            shift
            ;;
        --build-retained-candidate)
            BUILD_RETAINED_CANDIDATE=true
            shift
            ;;
        --retain-images-from)
            IMPORTED_CANDIDATE="${2:?--retain-images-from requires a receipt path}"
            BUILD_RETAINED_CANDIDATE=true
            shift 2
            ;;
        --source-receipt-sha256)
            IMPORTED_CANDIDATE_SHA256="${2:?--source-receipt-sha256 requires a digest}"
            shift 2
            ;;
        --new-service)
            NEW_SERVICES+=("${2:?--new-service requires a service name}")
            shift 2
            ;;
        --resume-retained-candidate)
            RESUME_RETAINED_CANDIDATE="${2:?--resume-retained-candidate requires a receipt path}"
            shift 2
            ;;
        --skip-pull)
            SKIP_PULL=true
            shift
            ;;
        --skip-build)
            SKIP_BUILD=true
            shift
            ;;
        --skip-themes)
            SKIP_THEMES=true
            shift
            ;;
        --flush-rq-db)
            FLUSH_RQ_DB=true
            FLUSH_RQ_DB_EXPLICIT=true
            shift
            ;;
        --no-flush-rq-db)
            FLUSH_RQ_DB=false
            FLUSH_RQ_DB_EXPLICIT=true
            shift
            ;;
        --require-rq-redis)
            REQUIRE_RQ_REDIS=true
            shift
            ;;
        --skip-docker-prune)
            SKIP_DOCKER_PRUNE=true
            shift
            ;;
        --docker-prune-volumes)
            DOCKER_PRUNE_VOLUMES=true
            shift
            ;;
        *)
            echo "Unknown option: $1"
            echo "Usage: $0 [--build-retained-candidate|--retain-images-from RECEIPT --source-receipt-sha256 SHA256|--resume-retained-candidate RECEIPT] [--new-service NAME] [--targeted-web|--targeted-cap] [--print-plan] [--skip-pull] [--skip-build] [--skip-themes] [--flush-rq-db|--no-flush-rq-db] [--require-rq-redis] [--skip-docker-prune] [--docker-prune-volumes]"
            exit 1
            ;;
    esac
done

cd "${PROJECT_ROOT}"

configure_deploy_topology() {
    if ! DEPLOY_PRESET_FILES="$(
        capture_wctl_with_retry \
            "${WCTL_COMPOSE_TIMEOUT_SECONDS}" \
            "${WCTL_COMPOSE_RETRIES}" \
            "${WCTL_COMPOSE_RETRY_DELAY_SECONDS}" \
            show-compose-files
    )"; then
        echo "✗ Unable to identify the installed wctl deployment preset." >&2
        if [ "${PRINT_PLAN}" = false ] \
            && [ "${TARGETED_WEB}" = false ] \
            && [ "${TARGETED_CAP}" = false ] \
            && [ "${TARGETED_BATCH}" = false ]; then
            if ! stop_shape_converter_fail_closed; then
                exit 88
            fi
        fi
        exit 1
    fi
    FULL_STACK_DEPLOY_PRESET=false
    if printf "%s\n" "${DEPLOY_PRESET_FILES}" \
        | grep -qx "docker/docker-compose.prod.yml"; then
        FULL_STACK_DEPLOY_PRESET=true
    fi

    if [ "${FULL_STACK_DEPLOY_PRESET}" = true ] \
        && [ "${TARGETED_WEB}" = false ] \
        && [ "${TARGETED_CAP}" = false ] \
        && [ "${TARGETED_BATCH}" = false ] \
        && [ "${PRINT_PLAN}" = false ]; then
        if ! configure_shape_parser_release_provenance; then
            if ! stop_shape_converter_fail_closed; then
                exit 88
            fi
            exit 1
        fi
        SHAPE_RELEASE_PROVENANCE_CONFIGURED=true
    fi

    if ! COMPOSE_SERVICES="$(
        capture_wctl_with_retry \
            "${WCTL_COMPOSE_TIMEOUT_SECONDS}" \
            "${WCTL_COMPOSE_RETRIES}" \
            "${WCTL_COMPOSE_RETRY_DELAY_SECONDS}" \
            docker compose config --services
    )"; then
        local failure_status=1
        fail_shape_release_preflight || failure_status=$?
        return "${failure_status}"
    fi
    HAS_WEPPCLOUD=false
    IS_WEPP3_FORK_ARCHIVE=false
    ACTIVE_SERVICE_ARGS=()
    while IFS= read -r service; do
        [ -n "${service}" ] && ACTIVE_SERVICE_ARGS+=(--active-service "${service}")
    done <<< "${COMPOSE_SERVICES}"

    if echo "${COMPOSE_SERVICES}" | grep -q "^weppcloud$"; then
        HAS_WEPPCLOUD=true
    fi
    if [ "$(printf '%s\n' "${COMPOSE_SERVICES}" | LC_ALL=C sort)" = $'rq-worker-fork-archive\nrq-worker-query-catalog' ]; then
        IS_WEPP3_FORK_ARCHIVE=true
    fi

    if [ "${HAS_WEPPCLOUD}" = true ] \
        && echo "${COMPOSE_SERVICES}" | grep -q "^rq-worker$"; then
        DEPLOY_MODE="full"
    elif [ "${IS_WEPP3_FORK_ARCHIVE}" = true ]; then
        DEPLOY_MODE="wepp3-fork-archive"
    elif echo "${COMPOSE_SERVICES}" | grep -q "^rq-worker$" \
        && echo "${COMPOSE_SERVICES}" | grep -q "^rq-worker-batch$" \
        && echo "${COMPOSE_SERVICES}" | grep -q "^weppcloudr$"; then
        DEPLOY_MODE="worker"
    else
        echo "✗ Unsupported production Compose topology; refusing to guess deployment services." >&2
        echo "  Effective services:" >&2
        printf "%s\n" "${COMPOSE_SERVICES}" | sed 's/^/    /' >&2
        echo "  Reinstall the intended wctl preset before deploying." >&2
        if [ "${FULL_STACK_DEPLOY_PRESET}" = true ] \
            && [ "${TARGETED_WEB}" = false ] \
            && [ "${TARGETED_CAP}" = false ] \
            && [ "${TARGETED_BATCH}" = false ] \
            && [ "${PRINT_PLAN}" = false ]; then
            if ! stop_shape_converter_fail_closed; then
                exit 88
            fi
        fi
        exit 1
    fi

    if [ "${IS_WEPP3_FORK_ARCHIVE}" = true ]; then
        RQ_CONTROL_SERVICE="rq-worker-fork-archive"
        RQ_DRAIN_DESCRIPTION="fork-archive and query-catalog"
        RQ_DRAIN_REGISTRIES="fork-archive,query-catalog"
    else
        RQ_CONTROL_SERVICE="rq-worker"
        RQ_DRAIN_DESCRIPTION="default and batch"
        RQ_DRAIN_REGISTRIES="default,batch"
    fi

    if ! BUILD_OUTPUT="$(
        wctl docker compose config --format json \
            | python3 "${SCRIPT_DIR}/compose_deploy_contract.py" \
                build-services "${ACTIVE_SERVICE_ARGS[@]}"
    )"; then
        local failure_status=1
        fail_shape_release_preflight || failure_status=$?
        return "${failure_status}"
    fi
    mapfile -t BUILD_SERVICES <<< "${BUILD_OUTPUT}"
    if ! EXPECTED_OUTPUT="$(
        wctl docker compose config --format json \
            | python3 "${SCRIPT_DIR}/compose_deploy_contract.py" \
                expected-services "${ACTIVE_SERVICE_ARGS[@]}"
    )"; then
        local failure_status=1
        fail_shape_release_preflight || failure_status=$?
        return "${failure_status}"
    fi
    mapfile -t EXPECTED_RUNNING_SERVICES <<< "${EXPECTED_OUTPUT}"
    if [ "${DEPLOY_MODE}" = "full" ]; then
        FILTERED_EXPECTED_SERVICES=()
        for service in "${EXPECTED_RUNNING_SERVICES[@]}"; do
            case "${service}" in
                rq-worker-fork-archive|rq-worker-query-catalog) continue ;;
            esac
            FILTERED_EXPECTED_SERVICES+=("${service}")
        done
        EXPECTED_RUNNING_SERVICES=("${FILTERED_EXPECTED_SERVICES[@]}")
    fi
    RECREATED_SERVICES=("${EXPECTED_RUNNING_SERVICES[@]}")

    if [ "${TARGETED_WEB}" = true ]; then
        if [ "${DEPLOY_MODE}" != "full" ] \
            || ! echo "${COMPOSE_SERVICES}" | grep -q "^rq-engine$"; then
            echo "✗ --targeted-web requires a full stack containing weppcloud and rq-engine." >&2
            exit 1
        fi
        # Both services resolve to the same WEPPCLOUD_IMAGE. Building both in
        # one Compose invocation races two writes to the same tag.
        BUILD_SERVICES=(weppcloud)
        RECREATED_SERVICES=(weppcloud rq-engine)
        EXPECTED_RUNNING_SERVICES=(weppcloud rq-engine)
    fi

    if [ "${TARGETED_CAP}" = true ]; then
        if [ "${DEPLOY_MODE}" != "full" ] \
            || ! echo "${COMPOSE_SERVICES}" | grep -q "^cap$"; then
            echo "✗ --targeted-cap requires a full stack containing CAP." >&2
            exit 1
        fi
        BUILD_SERVICES=(cap)
        RECREATED_SERVICES=(cap)
        EXPECTED_RUNNING_SERVICES=(cap)
    fi

    if [ "${TARGETED_BATCH}" = true ]; then
        if [ "${IS_WEPP3_FORK_ARCHIVE}" = true ] \
            || ! echo "${COMPOSE_SERVICES}" | grep -qx "rq-worker-batch" \
            || ! printf "%s\n" "${EXPECTED_RUNNING_SERVICES[@]}" | grep -qx "rq-worker-batch"; then
            echo "✗ --targeted-batch requires an existing batch worker service." >&2
            exit 1
        fi
        BUILD_SERVICES=(rq-worker-batch)
        RECREATED_SERVICES=(rq-worker-batch)
        EXPECTED_RUNNING_SERVICES=(rq-worker-batch)
    fi

    # Validate only this deployment's cutover set; preserve targeted repairs.
    RUNTIME_SERVICE_ARGS=()
    for service in "${RECREATED_SERVICES[@]}"; do
        RUNTIME_SERVICE_ARGS+=(--active-service "${service}")
    done
    if ! wctl docker compose config --format json \
        | python3 "${SCRIPT_DIR}/compose_deploy_contract.py" \
            validate-runtime-config "${RUNTIME_SERVICE_ARGS[@]}"; then
        local failure_status=1
        fail_shape_release_preflight || failure_status=$?
        return "${failure_status}"
    fi
}

SHAPE_RELEASE_PROVENANCE_CONFIGURED=false
if [ "${PRINT_PLAN}" = false ]; then
    DEPLOY_LOCK_FILE="${DEPLOY_LOCK_FILE:-${PROJECT_ROOT}/.git/wepppy-production-deploy.lock}"
    if [ "${DEPLOY_LOCK_HELD_PID:-}" != "$$" ]; then
        exec 9>"${DEPLOY_LOCK_FILE}"
        if ! flock -n 9; then
            echo "✗ Another deployment holds ${DEPLOY_LOCK_FILE}; refusing concurrent activation." >&2
            exit 1
        fi
        export DEPLOY_LOCK_HELD_PID="$$"
    fi
fi
configure_deploy_topology

validate_deploy_topology() {
    if [ -n "${IMPORTED_CANDIDATE}${IMPORTED_CANDIDATE_SHA256}" ]; then
        if [ -z "${IMPORTED_CANDIDATE}" ] || ! [[ "${IMPORTED_CANDIDATE_SHA256}" =~ ^[a-f0-9]{64}$ ]]; then
            echo "✗ Image import requires a receipt and its exact SHA-256." >&2
            exit 1
        fi
    fi
    for service in "${NEW_SERVICES[@]}"; do
        if ! printf '%s\n' "${RECREATED_SERVICES[@]}" | grep -Fxq -- "${service}"; then
            echo "✗ New service is outside the deployment selection: ${service}" >&2
            exit 1
        fi
    done
    if [ "${BUILD_RETAINED_CANDIDATE}" = true ] && [ -n "${RESUME_RETAINED_CANDIDATE}" ]; then
        echo "✗ Select build-only or retained resume, not both." >&2
        exit 1
    fi
    if [ "${BUILD_RETAINED_CANDIDATE}" = true ] || [ -n "${RESUME_RETAINED_CANDIDATE}" ]; then
        if [ "${DEPLOY_MODE}" != "full" ] && [ "${DEPLOY_MODE}" != "worker" ] \
            && [ "${DEPLOY_MODE}" != "wepp3-fork-archive" ]; then
            echo "✗ Retained-candidate mode does not support this deployment topology." >&2
            exit 1
        fi
        if [ "${TARGETED_WEB}" = true ] || [ "${TARGETED_CAP}" = true ] \
            || [ "${TARGETED_BATCH}" = true ] \
            || [ -n "${SOURCE_OVERLAY_MANIFEST}${BATCH_ROLLBACK_IMAGE_ID}" ]; then
            echo "✗ Retained-candidate mode does not support targeted/source/rollback options." >&2
            exit 1
        fi
        if [ "${SKIP_BUILD}" = true ]; then
            echo "✗ Generic --skip-build cannot be combined with retained-candidate mode." >&2
            exit 1
        fi
    elif [ "${PRINT_PLAN}" = false ] \
        && [ "${TARGETED_WEB}" = false ] && [ "${TARGETED_CAP}" = false ] \
        && [ "${TARGETED_BATCH}" = false ] \
        && { [ "${DEPLOY_MODE}" = "full" ] || [ "${DEPLOY_MODE}" = "worker" ]; }; then
        echo "✗ Common-image activation requires --build-retained-candidate or --resume-retained-candidate." >&2
        exit 1
    fi
    if [ "${PRINT_PLAN}" = false ] \
        && { [ "${TARGETED_WEB}" = true ] || [ "${TARGETED_BATCH}" = true ] \
            || { [ "${IS_WEPP3_FORK_ARCHIVE}" = true ] \
                && [ "${BUILD_RETAINED_CANDIDATE}" = false ] \
                && [ -z "${RESUME_RETAINED_CANDIDATE}" ]; }; }; then
        echo "✗ This common-image scope is fail-closed until retained-candidate support is reviewed." >&2
        exit 1
    fi
    if [ "${TARGETED_BATCH}" = true ]; then
        if [ "${TARGETED_WEB}" = true ] || [ "${TARGETED_CAP}" = true ] \
            || [ "${DOCKER_PRUNE_VOLUMES}" = true ]; then
            echo "✗ --targeted-batch conflicts with other targeted modes or volume pruning." >&2
            exit 1
        fi
        if [ -n "${SOURCE_OVERLAY_MANIFEST}" ] && [ -n "${BATCH_ROLLBACK_IMAGE_ID}" ]; then
            echo "✗ Select source derivation or exact-image rollback, not both." >&2
            exit 1
        fi
        if [ "${PRINT_PLAN}" = false ] && [ -z "${SOURCE_OVERLAY_MANIFEST}${BATCH_ROLLBACK_IMAGE_ID}" ]; then
            echo "✗ Targeted batch activation requires a source manifest or exact rollback image ID." >&2
            exit 1
        fi
    elif [ -n "${SOURCE_OVERLAY_MANIFEST}${BATCH_ROLLBACK_IMAGE_ID}" ]; then
        echo "✗ Source derivation and batch rollback require --targeted-batch." >&2
        exit 1
    fi
    if [ "${FLUSH_RQ_DB}" = true ]; then
        echo "✗ Deploy-time Redis flushing is incompatible with the global RQ cutover fence." >&2
        echo "  Perform destructive queue maintenance as a separate, explicitly fenced operation." >&2
        exit 1
    fi
    if [ "${TARGETED_WEB}" = true ] && [ "${TARGETED_CAP}" = true ]; then
        echo "✗ --targeted-web and --targeted-cap are mutually exclusive." >&2
        exit 1
    fi

    if [ "${TARGETED_WEB}" = true ] && [ "${FLUSH_RQ_DB}" = true ]; then
        echo "✗ --targeted-web cannot be combined with --flush-rq-db." >&2
        echo "  Targeted web deployment must leave Redis and workers untouched." >&2
        exit 1
    fi

    if [ "${TARGETED_CAP}" = true ] && [ "${FLUSH_RQ_DB}" = true ]; then
        echo "✗ --targeted-cap cannot be combined with --flush-rq-db." >&2
        exit 1
    fi

    if [ "${IS_WEPP3_FORK_ARCHIVE}" = true ] && [ "${FLUSH_RQ_DB}" = true ]; then
        echo "✗ Refusing --flush-rq-db on the dedicated wepp3 worker deployment." >&2
        echo "  Redis DB 9 is shared production state and is not owned by wepp3." >&2
        exit 1
    fi

    if [ "${IS_WEPP3_FORK_ARCHIVE}" = true ] && [ "${PRINT_PLAN}" = false ]; then
        if ! wctl docker compose run --rm --no-deps --entrypoint /bin/sh \
            rq-worker-fork-archive -c \
            'test -r /run/secrets/redis_password && test -r /opt/vendor/weppcloud2/weppcloud2/discord_bot/.bot_token'; then
            echo "✗ The wepp3 worker identity (uid 1002) cannot read a required mounted secret." >&2
            echo "  Redis remediation (preserves the secret's 0600 base mode):" >&2
            echo "  sudo setfacl -m u:1002:r docker/secrets/redis_password" >&2
            echo "  If DISCORD_BOT_TOKEN_FILE is set, grant uid 1002 read access there too." >&2
            exit 1
        fi
    fi
}

if [ "${PRINT_PLAN}" = true ]; then
    validate_deploy_topology
    echo "mode=${DEPLOY_MODE}"
    printf "build=%s\n" "${BUILD_SERVICES[*]}"
    printf "recreate=%s\n" "${RECREATED_SERVICES[*]}"
    printf "expected-running=%s\n" "${EXPECTED_RUNNING_SERVICES[*]}"
    exit 0
fi

DEPLOY_LOCK_FILE="${DEPLOY_LOCK_FILE:-${PROJECT_ROOT}/.git/wepppy-production-deploy.lock}"
if [ "${DEPLOY_LOCK_HELD_PID:-}" != "$$" ]; then
    exec 9>"${DEPLOY_LOCK_FILE}"
    if ! flock -n 9; then
        echo "✗ Another deployment holds ${DEPLOY_LOCK_FILE}; refusing concurrent activation." >&2
        exit 1
    fi
    export DEPLOY_LOCK_HELD_PID="$$"
fi

echo "============================================"
echo "WEPPcloud Production Deployment"
echo "============================================"
echo "Project root: ${PROJECT_ROOT}"
echo "Mode: ${DEPLOY_MODE}"
if [ "${TARGETED_WEB}" = true ]; then
    echo "Scope: targeted weppcloud + rq-engine recreation; dependencies remain running"
elif [ "${TARGETED_CAP}" = true ]; then
    echo "Scope: targeted CAP recreation; all other services remain running"
elif [ "${TARGETED_BATCH}" = true ]; then
    echo "Scope: targeted batch worker recreation; all other services remain running"
fi
echo "Timestamp: $(date --iso-8601=seconds)"
echo ""

# Capture the running topology before a pull can change Compose semantics.
PRE_PULL_CAP_CONFIG=""
if [ "${BUILD_RETAINED_CANDIDATE}" = false ] \
    && printf "%s\n" "${RECREATED_SERVICES[@]}" | grep -qx "cap" \
    && [ -n "$(wctl docker compose ps -q cap)" ]; then
    PRE_PULL_CAP_CONFIG="$(mktemp "${DEPLOY_STATE_DIR%/}/wepppy-cap-prepull-config.XXXXXX.yml")"
    wctl docker compose config > "${PRE_PULL_CAP_CONFIG}"
    chmod 0600 "${PRE_PULL_CAP_CONFIG}"
fi

# Git pull
if [ "${SKIP_PULL}" = false ]; then
    echo ">>> Step 1: Pulling latest changes from git..."
    SCRIPT_SHA_BEFORE_PULL="$(sha256sum "${SCRIPT_DIR}/deploy-production.sh" | awk '{print $1}')"
    safe_git_fast_forward_pull
    SCRIPT_SHA_AFTER_PULL="$(sha256sum "${SCRIPT_DIR}/deploy-production.sh" | awk '{print $1}')"
    if [ "${SCRIPT_SHA_BEFORE_PULL}" != "${SCRIPT_SHA_AFTER_PULL}" ]; then
        echo "    Deployment script changed during pull; restarting with the updated script..."
        exec "${SCRIPT_DIR}/deploy-production.sh" "${ORIGINAL_ARGS[@]}" --skip-pull
    fi
    # Compose files may change even when this script does not. Re-resolve the
    # effective topology before constructing any build or stop command.
    configure_deploy_topology
    echo ""
else
    echo ">>> Step 1: Skipping git pull (--skip-pull)"
    echo ""
fi

# Verify exact integrated source before builds, worker suspension, or activation.
# Public GitHub read access is sufficient; GH_TOKEN may raise the API rate limit.
python3 "${PROJECT_ROOT}/tools/check_deployment_governance.py" --root "${PROJECT_ROOT}"

validate_deploy_topology

SHAPE_CONVERTER_RELEASE_REQUIRED=false
if [ "${FULL_STACK_DEPLOY_PRESET}" = true ] \
    && [ "${TARGETED_WEB}" = false ] \
    && [ "${TARGETED_CAP}" = false ] \
    && [ "${TARGETED_BATCH}" = false ]; then
    SHAPE_CONVERTER_RELEASE_REQUIRED=true
elif printf "%s\n" "${RECREATED_SERVICES[@]}" | grep -qx "shape-converter"; then
    SHAPE_CONVERTER_RELEASE_REQUIRED=true
fi

if [ "${SHAPE_CONVERTER_RELEASE_REQUIRED}" = true ]; then
    SHAPE_RELEASE_PROVENANCE_FAILED=false
    if [ "${SHAPE_RELEASE_PROVENANCE_CONFIGURED}" != true ] \
        && ! configure_shape_parser_release_provenance; then
        SHAPE_RELEASE_PROVENANCE_FAILED=true
    fi
    if [ "${SHAPE_RELEASE_PROVENANCE_FAILED}" = true ] \
        || ! printf "%s\n" "${COMPOSE_SERVICES}" | grep -qx "shape-converter" \
        || ! printf "%s\n" "${RECREATED_SERVICES[@]}" | grep -qx "shape-converter" \
        || ! printf "%s\n" "${BUILD_SERVICES[@]}" | grep -qx "shape-converter"; then
        echo "✗ Refusing full activation without the reviewed shape-converter service/build contract." >&2
        if ! stop_shape_converter_fail_closed; then
            exit 88
        fi
        exit 1
    fi
fi

if [ "${SKIP_BUILD}" = true ] && [ "${#BUILD_SERVICES[@]}" -gt 0 ]; then
    echo "✗ --skip-build is unsafe when locally built services will be recreated." >&2
    echo "  Build the candidate images or use --print-plan for a read-only inspection." >&2
    exit 1
fi

RETAINED_CANDIDATE_HELPER="${PROJECT_ROOT}/tools/security/retained_candidate.py"
RETAINED_ACTIVATION_CONFIG=""
RETAINED_IMAGE_OVERRIDE=""
retained_candidate_args() {
    RETAINED_ARGS=(
        --project-root "${PROJECT_ROOT}"
        --deploy-script "${SCRIPT_DIR}/deploy-production.sh"
        --deploy-mode "${DEPLOY_MODE}"
        --deploy-option "skip_themes=${SKIP_THEMES}"
        --deploy-option "flush_rq_db=${FLUSH_RQ_DB}"
        --deploy-option "require_rq_redis=${REQUIRE_RQ_REDIS}"
        --deploy-option "skip_docker_prune=${SKIP_DOCKER_PRUNE}"
        --deploy-option "docker_prune_volumes=${DOCKER_PRUNE_VOLUMES}"
    )
    for service in "${BUILD_SERVICES[@]}"; do
        RETAINED_ARGS+=(--build-service "${service}")
    done
    for service in "${RECREATED_SERVICES[@]}"; do
        RETAINED_ARGS+=(--recreated-service "${service}")
    done
    for service in "${NEW_SERVICES[@]}"; do
        RETAINED_ARGS+=(--deploy-option "new_service=${service}")
    done
}

run_retained_candidate_check() {
    local command="$1"
    local result
    retained_candidate_args
    if ! result="$(
        wctl docker compose config --format json \
            | python3 "${RETAINED_CANDIDATE_HELPER}" "${command}" \
                "${RETAINED_ARGS[@]}" \
                --receipt "${RESUME_RETAINED_CANDIDATE}"
    )"; then
        return 1
    fi
    RETAINED_ACTIVATION_CONFIG="$(
        python3 -c 'import json,sys; print(json.load(sys.stdin)["activation_config"])' <<< "${result}"
    )"
    SHAPE_COMPOSE_PROJECT="$(python3 -c 'import json, sys; print(json.load(open(sys.argv[1]))["name"])' "${RETAINED_ACTIVATION_CONFIG}")" || return 1
    RETAINED_IMAGE_OVERRIDE="$(
        python3 -c 'import json,sys; print(json.load(sys.stdin)["image_override"])' <<< "${result}"
    )"
}

create_retained_candidate() {
    local result
    retained_candidate_args
    result="$(
        wctl docker compose config --format json \
            | python3 "${RETAINED_CANDIDATE_HELPER}" create "${RETAINED_ARGS[@]}" \
                "${RETAINED_EXPECTED_IMAGE_ARGS[@]}"
    )"
    echo "${result}"
}

retained_image_for_service() {
    local service="$1"
    python3 - "${RETAINED_IMAGE_OVERRIDE}" "${service}" <<'PY'
import json
import pathlib
import sys

config = json.loads(pathlib.Path(sys.argv[1]).read_text(encoding="utf-8"))
print(config["services"][sys.argv[2]]["image"])
PY
}

active_rq_job_count() {
    if ! printf "%s\n" "${COMPOSE_SERVICES}" | grep -qx "${RQ_CONTROL_SERVICE}"; then
        echo 0
        return 0
    fi
    run_rq_control_program '
import redis
import sys
from rq.registry import StartedJobRegistry
from wepppy.config.redis_settings import RedisDB, redis_connection_kwargs
connection = redis.Redis(**redis_connection_kwargs(RedisDB.RQ))
queue_names = tuple(filter(None, sys.argv[1].split(",")))
print(sum(connection.zcard(StartedJobRegistry(name, connection=connection).key) for name in queue_names))
' "${RQ_DRAIN_REGISTRIES}"
}

assert_no_active_rq_jobs() {
    echo "    Verifying no ${RQ_DRAIN_DESCRIPTION} RQ jobs are executing..."
    ACTIVE_RQ_JOBS="$(active_rq_job_count)"
    [[ "${ACTIVE_RQ_JOBS}" =~ ^[0-9]+$ ]] || {
        echo "✗ Unable to determine active RQ job count." >&2
        return 1
    }
    [ "${ACTIVE_RQ_JOBS}" -eq 0 ] || {
        echo "✗ Refusing deployment while ${ACTIVE_RQ_JOBS} ${RQ_DRAIN_DESCRIPTION} RQ jobs are executing." >&2
        return 1
    }
}

wait_for_active_rq_jobs() {
    local active_jobs
    local deadline=$((SECONDS + ${RQ_DRAIN_TIMEOUT_SECONDS:-216000}))
    while true; do
        active_jobs="$(active_rq_job_count)"
        [[ "${active_jobs}" =~ ^[0-9]+$ ]] || {
            echo "✗ Unable to determine active RQ job count during drain." >&2
            return 1
        }
        if [ "${active_jobs}" -eq 0 ]; then
            echo "    ${RQ_DRAIN_DESCRIPTION} RQ registries are drained."
            return 0
        fi
        if [ "${SECONDS}" -ge "${deadline}" ]; then
            echo "✗ Timed out draining ${active_jobs} active ${RQ_DRAIN_DESCRIPTION} RQ jobs." >&2
            return 1
        fi
        echo "    Waiting for ${active_jobs} active ${RQ_DRAIN_DESCRIPTION} RQ jobs to finish..."
        sleep 5
        assert_rq_fence
    done
}

RQ_SUSPENDED_BY_DEPLOY=false
RQ_FENCE_ACTIVE=false
RQ_FENCE_HEARTBEAT_PID=""
RQ_FENCE_FAILURE_FILE=""
RQ_FENCE_TOKEN=""
RQ_FENCE_SERIAL_LOCK=""
RQ_FENCE_STOP_FILE=""
RQ_FENCE_CONTROL_TIMEOUT_SECONDS="${RQ_FENCE_CONTROL_TIMEOUT_SECONDS:-10}"
RQ_FENCE_RENEW_RETRIES="${RQ_FENCE_RENEW_RETRIES:-20}"
RQ_FENCE_RETRY_DELAY_SECONDS="${RQ_FENCE_RETRY_DELAY_SECONDS:-3}"
run_rq_control_program() {
    local program="$1"
    local control_status
    shift
    if timeout --foreground --kill-after=5 \
        "${RQ_FENCE_CONTROL_TIMEOUT_SECONDS}" \
        wctl docker compose exec -T "${RQ_CONTROL_SERVICE}" /opt/venv/bin/python -c \
        "${program}" "$@"; then
        return 0
    else
        control_status="$?"
        if [ "${control_status}" -eq 79 ] || [ "${control_status}" -eq 80 ]; then
            return "${control_status}"
        fi
        if [ -n "${RESUME_RETAINED_CANDIDATE:-}" ]; then
            [ -n "${KNOWN_GOOD_CONFIG:-}" ] && [ -n "${KNOWN_GOOD_OVERRIDE:-}" ] || {
                echo "✗ Immutable known-good RQ control image is unavailable." >&2
                return 1
            }
            timeout --foreground --kill-after=5 \
                "${RQ_FENCE_CONTROL_TIMEOUT_SECONDS}" \
                docker compose -f "${KNOWN_GOOD_CONFIG}" -f "${KNOWN_GOOD_OVERRIDE}" \
                run --rm --no-deps --entrypoint /opt/venv/bin/python \
                "${RQ_CONTROL_SERVICE}" -c "${program}" "$@"
        else
            timeout --foreground --kill-after=5 \
                "${RQ_FENCE_CONTROL_TIMEOUT_SECONDS}" \
                wctl docker compose run --rm --no-deps \
                --entrypoint /opt/venv/bin/python "${RQ_CONTROL_SERVICE}" -c "${program}" "$@"
        fi
    fi
}

renew_rq_fence_once() {
    local program='
# rq-fence-renew
import redis
import sys
from wepppy.config.redis_settings import RedisDB, redis_connection_kwargs
connection = redis.Redis(**redis_connection_kwargs(RedisDB.RQ))
token = sys.argv[1]
renewed = connection.eval(
    "if redis.call([[get]], KEYS[1]) ~= ARGV[1] then return 0 end "
    "redis.call([[expire]], KEYS[1], ARGV[2]) "
    "redis.call([[set]], KEYS[2], [[1]], [[EX]], ARGV[2]) "
    "return 1",
    2, "wepppy:deploy:rq-fence", "rq:suspended", token, 3600,
)
if renewed != 1:
    raise SystemExit("deployment fence ownership lost")
'
    run_rq_control_program "${program}" "${RQ_FENCE_TOKEN}"
}

assert_rq_fence() {
    [ "${RQ_FENCE_ACTIVE}" = true ] || return 0
    if [ -n "${RQ_FENCE_FAILURE_FILE}" ] && [ -s "${RQ_FENCE_FAILURE_FILE}" ]; then
        echo "✗ Global RQ suspension heartbeat failed." >&2
        return 1
    fi
    RQ_FENCE_STATE="$(run_rq_control_program '
import redis
import sys
from rq.suspension import is_suspended
from wepppy.config.redis_settings import RedisDB, redis_connection_kwargs
connection = redis.Redis(**redis_connection_kwargs(RedisDB.RQ))
owned = connection.get("wepppy:deploy:rq-fence") == sys.argv[1].encode()
print("yes" if owned and is_suspended(connection) else "no")
' "${RQ_FENCE_TOKEN}")"
    [ "${RQ_FENCE_STATE}" = "yes" ] || {
        echo "✗ Global RQ suspension fence was lost." >&2
        return 1
    }
}

suspend_rq_dequeue() {
    if ! printf "%s\n" "${COMPOSE_SERVICES}" | grep -qx "${RQ_CONTROL_SERVICE}"; then
        return 0
    fi
    if [ "${RQ_FENCE_ACTIVE}" = true ]; then
        assert_rq_fence
        return 0
    fi
    RQ_FENCE_TOKEN="$(hostname)-$$-$(date +%s)"
    RQ_WAS_SUSPENDED="$(run_rq_control_program '
# rq-fence-acquire
import redis
import sys
from wepppy.config.redis_settings import RedisDB, redis_connection_kwargs
connection = redis.Redis(**redis_connection_kwargs(RedisDB.RQ))
token = sys.argv[1]
result = connection.eval(
    "if redis.call([[get]], KEYS[3]) == ARGV[1] then return 2 end "
    "local owner = redis.call([[get]], KEYS[1]) "
    "if owner then "
    "  if owner ~= ARGV[1] then return -1 end "
    "  redis.call([[expire]], KEYS[1], ARGV[2]) "
    "  redis.call([[set]], KEYS[2], [[1]], [[EX]], ARGV[2]) "
    "  return 1 "
    "end "
    "if redis.call([[exists]], KEYS[2]) == 1 then return -2 end "
    "redis.call([[set]], KEYS[1], ARGV[1], [[EX]], ARGV[2]) "
    "redis.call([[set]], KEYS[2], [[1]], [[EX]], ARGV[2]) "
    "return 1",
    3, "wepppy:deploy:rq-fence", "rq:suspended",
    "wepppy:deploy:rq-fence:resumed:" + token, token, 3600,
)
if result == -1:
    raise SystemExit("another deployment owns the RQ fence")
if result == -2:
    raise SystemExit("RQ is already suspended by an external operator")
if result == 2:
    raise SystemExit("deployment token was already resumed")
print("no")
' "${RQ_FENCE_TOKEN}")"
    if [ "${RQ_WAS_SUSPENDED}" = "no" ]; then
        RQ_SUSPENDED_BY_DEPLOY=true
        echo "    Suspended global RQ dequeue for deployment cutover."
    else
        echo "✗ Unable to establish the global RQ suspension fence." >&2
        return 1
    fi
    RQ_FENCE_ACTIVE=true
    RQ_FENCE_FAILURE_FILE="$(mktemp "${DEPLOY_STATE_DIR%/}/wepppy-rq-fence.XXXXXX")"
    RQ_FENCE_SERIAL_LOCK="$(mktemp "${DEPLOY_STATE_DIR%/}/wepppy-rq-fence-lock.XXXXXX")"
    RQ_FENCE_STOP_FILE="${RQ_FENCE_SERIAL_LOCK}.stop"
    rm -f -- "${RQ_FENCE_STOP_FILE}"
    local deployment_pid="$$"
    (
        while kill -0 "${deployment_pid}" 2>/dev/null; do
            [ ! -e "${RQ_FENCE_STOP_FILE}" ] || exit 0
            sleep 30
            kill -0 "${deployment_pid}" 2>/dev/null || exit 0
            [ ! -e "${RQ_FENCE_STOP_FILE}" ] || exit 0
            renewal_succeeded=false
            for _attempt in $(seq 1 "${RQ_FENCE_RENEW_RETRIES}"); do
                if (
                    flock -x 9
                    [ ! -e "${RQ_FENCE_STOP_FILE}" ] || exit 0
                    renew_rq_fence_once >/dev/null 2>&1
                ) 9>"${RQ_FENCE_SERIAL_LOCK}"; then
                    renewal_succeeded=true
                    break
                fi
                kill -0 "${deployment_pid}" 2>/dev/null || exit 0
                sleep "${RQ_FENCE_RETRY_DELAY_SECONDS}"
            done
            if [ "${renewal_succeeded}" != true ]; then
                printf 'renewal failed\n' > "${RQ_FENCE_FAILURE_FILE}"
                exit 1
            fi
        done
    ) &
    RQ_FENCE_HEARTBEAT_PID="$!"
    assert_rq_fence
}

resume_rq_if_owned() {
    local rq_fence_lock_fd
    local resume_failed=false
    rq_fence_lock_fd=""
    if [ -n "${RQ_FENCE_SERIAL_LOCK}" ]; then
        : > "${RQ_FENCE_STOP_FILE}"
        exec {rq_fence_lock_fd}>"${RQ_FENCE_SERIAL_LOCK}"
        flock -x "${rq_fence_lock_fd}"
    fi
    if [ -n "${RQ_FENCE_HEARTBEAT_PID}" ]; then
        kill "${RQ_FENCE_HEARTBEAT_PID}" 2>/dev/null || true
        wait "${RQ_FENCE_HEARTBEAT_PID}" 2>/dev/null || true
        RQ_FENCE_HEARTBEAT_PID=""
    fi
    if [ "${RQ_SUSPENDED_BY_DEPLOY}" = true ]; then
        RQ_RESUME_PROGRAM='
# rq-fence-resume
import redis
import sys
from wepppy.config.redis_settings import RedisDB, redis_connection_kwargs
connection = redis.Redis(**redis_connection_kwargs(RedisDB.RQ))
result = connection.eval(
    "if redis.call([[get]], KEYS[1]) == ARGV[1] then "
    "  redis.call([[del]], KEYS[2]) "
    "  redis.call([[del]], KEYS[1]) "
    "  redis.call([[set]], KEYS[3], ARGV[1], [[EX]], 3600) "
    "  return 1 "
    "end "
    "if redis.call([[get]], KEYS[3]) == ARGV[1] then return 1 end "
    "return 0",
    3, "wepppy:deploy:rq-fence", "rq:suspended",
    "wepppy:deploy:rq-fence:resumed:" + sys.argv[1], sys.argv[1],
)
if result != 1:
    raise SystemExit("deployment fence ownership lost before resume")
'
        if ! run_rq_control_program "${RQ_RESUME_PROGRAM}" "${RQ_FENCE_TOKEN}"; then
            echo "✗ Failed to resume the deployment-owned global RQ suspension." >&2
            resume_failed=true
        fi
    fi
    if [ -n "${rq_fence_lock_fd}" ]; then
        flock -u "${rq_fence_lock_fd}"
        exec {rq_fence_lock_fd}>&-
    fi
    [ "${resume_failed}" = false ] || return 1
    if [ -n "${RQ_FENCE_FAILURE_FILE}" ]; then
        rm -f -- "${RQ_FENCE_FAILURE_FILE}"
        RQ_FENCE_FAILURE_FILE=""
    fi
    if [ -n "${RQ_FENCE_SERIAL_LOCK}" ]; then
        rm -f -- "${RQ_FENCE_SERIAL_LOCK}"
        RQ_FENCE_SERIAL_LOCK=""
    fi
    if [ -n "${RQ_FENCE_STOP_FILE}" ]; then
        rm -f -- "${RQ_FENCE_STOP_FILE}"
        RQ_FENCE_STOP_FILE=""
    fi
    RQ_FENCE_ACTIVE=false
    if [ "${RQ_SUSPENDED_BY_DEPLOY}" != true ]; then
        return 0
    fi
    RQ_SUSPENDED_BY_DEPLOY=false
    echo "    Resumed global RQ dequeue."
}

stop_rq_heartbeat_preserve_fence() {
    if [ -n "${RQ_FENCE_STOP_FILE}" ]; then
        : > "${RQ_FENCE_STOP_FILE}"
    fi
    if [ -n "${RQ_FENCE_HEARTBEAT_PID}" ]; then
        kill "${RQ_FENCE_HEARTBEAT_PID}" 2>/dev/null || true
        wait "${RQ_FENCE_HEARTBEAT_PID}" 2>/dev/null || true
        RQ_FENCE_HEARTBEAT_PID=""
    fi
}

CAP_RESCUE_IMAGE=""
CAP_RESCUE_CONFIG=""
CAP_RESCUE_OVERRIDE=""
CAP_ACTIVATION_STARTED=false
SHAPE_CONVERTER_FAIL_CLOSED=false
if printf "%s\n" "${RECREATED_SERVICES[@]}" | grep -qx "shape-converter"; then
    SHAPE_CONVERTER_FAIL_CLOSED=true
fi
STAGED_CONTROLLERS_JS=""
BACKUP_CONTROLLERS_JS=""
KNOWN_GOOD_DIR=""
KNOWN_GOOD_CONFIG=""
KNOWN_GOOD_OVERRIDE=""
KNOWN_GOOD_ROWS=""
CUTOVER_STARTED=false

stopped_shape_image() {
    local cid
    cid="$(wctl docker compose ps --all -q shape-converter)" || return 1
    [ -n "${cid}" ] && [[ "${cid}" != *$'\n'* ]] || return 1
    [ "$(docker inspect --format '{{.State.Status}}' "${cid}")" = exited ] || return 1
    docker inspect --format '{{.Image}}' "${cid}"
}

capture_known_good_state() {
    local container_ids all_container_ids
    KNOWN_GOOD_DIR="$(mktemp -d "${DEPLOY_STATE_DIR%/}/wepppy-known-good.XXXXXX")"
    chmod 0700 "${KNOWN_GOOD_DIR}"
    KNOWN_GOOD_CONFIG="${KNOWN_GOOD_DIR}/activation-compose.json"
    KNOWN_GOOD_OVERRIDE="${KNOWN_GOOD_DIR}/image-override.json"
    KNOWN_GOOD_ROWS="${KNOWN_GOOD_DIR}/images.tsv"
    [ -n "${RETAINED_ACTIVATION_CONFIG}" ] || {
        echo "✗ Approved retained activation configuration is unavailable." >&2
        return 1
    }
    cp -- "${RETAINED_ACTIVATION_CONFIG}" "${KNOWN_GOOD_CONFIG}"
    chmod 0600 "${KNOWN_GOOD_CONFIG}"
    : > "${KNOWN_GOOD_ROWS}"
    chmod 0600 "${KNOWN_GOOD_ROWS}"
    for service in "${RECREATED_SERVICES[@]}"; do
        container_ids="$(wctl docker compose ps -q "${service}")" || return 1
        if [ -z "${container_ids}" ]; then
            if [ "${service}" = shape-converter ] && [ "${SHAPE_CONVERTER_FAIL_CLOSED}" = true ]; then
                expected_id="$(retained_image_for_service "${service}")" || return 1
                if [[ "${expected_id}" =~ ^sha256:[a-f0-9]{64}$ ]] && [ "$(stopped_shape_image)" = "${expected_id}" ]; then
                    printf '%s\t%s\t0\n' "${service}" "${expected_id}" >> "${KNOWN_GOOD_ROWS}"
                    continue
                fi
            fi
            if ! printf '%s\n' "${NEW_SERVICES[@]}" | grep -Fxq -- "${service}"; then
                echo "✗ Cannot retain known-good state: ${service} has no container; declare first installation with --new-service." >&2
                return 1
            fi
            all_container_ids="$(wctl docker compose ps --all -q "${service}")" || return 1
            if [ -n "${all_container_ids}" ]; then
                echo "✗ Cannot retain known-good state: ${service} has stopped containers." >&2
                return 1
            fi
            printf '%s\t-\t0\n' "${service}" >> "${KNOWN_GOOD_ROWS}"
            continue
        fi
        mapfile -t containers <<< "${container_ids}"
        expected_id=""
        for container in "${containers[@]}"; do
            image_id="$(docker inspect --format '{{.Image}}' "${container}")"
            [[ "${image_id}" =~ ^sha256:[a-f0-9]{64}$ ]] || return 1
            if [ -n "${expected_id}" ] && [ "${expected_id}" != "${image_id}" ]; then
                echo "✗ ${service} replicas do not share one known-good image." >&2
                return 1
            fi
            expected_id="${image_id}"
        done
        printf '%s\t%s\t%s\n' "${service}" "${expected_id}" "${#containers[@]}" >> "${KNOWN_GOOD_ROWS}"
    done
    python3 - "${KNOWN_GOOD_ROWS}" > "${KNOWN_GOOD_OVERRIDE}" <<'PY'
import json
import pathlib
import sys

rows = {}
for line in pathlib.Path(sys.argv[1]).read_text(encoding="utf-8").splitlines():
    service, image_id, count = line.split("\t")
    if count == "0":
        continue
    rows[service] = {"image": image_id}
json.dump({"services": rows}, sys.stdout, sort_keys=True, separators=(",", ":"))
sys.stdout.write("\n")
PY
    chmod 0600 "${KNOWN_GOOD_OVERRIDE}"
}

assert_known_good_state_unchanged() {
    local service expected_id expected_count container current_id container_ids
    while IFS=$'\t' read -r service expected_id expected_count; do
        [ -n "${service}" ] || continue
        if [ "${expected_count}" -eq 0 ]; then
            if [ "${service}" = shape-converter ] && [ "${expected_id}" != - ]; then
                [ "$(stopped_shape_image)" = "${expected_id}" ] || return 1
                continue
            fi
            container_ids="$(wctl docker compose ps --all -q "${service}")" || return 1
            if [ -n "${container_ids}" ]; then
                echo "✗ ${service} appeared after absence was captured." >&2
                return 1
            fi
            continue
        fi
        mapfile -t containers < <(wctl docker compose ps -q "${service}")
        if [ "${#containers[@]}" -ne "${expected_count}" ]; then
            echo "✗ ${service} replica count changed after known-good capture." >&2
            return 1
        fi
        for container in "${containers[@]}"; do
            current_id="$(docker inspect --format '{{.Image}}' "${container}")"
            if [ "${current_id}" != "${expected_id}" ]; then
                echo "✗ ${service} image changed after known-good capture." >&2
                return 1
            fi
        done
    done < "${KNOWN_GOOD_ROWS}"
}

prepare_retained_cutover() {
    [ -n "${RESUME_RETAINED_CANDIDATE}" ] || return 0
    echo "    Running the final complete gate immediately before first stop..."
    run_retained_candidate_check gate
    assert_known_good_state_unchanged
    CUTOVER_STARTED=true
}

verify_dedicated_registration() {
    local service="$1" registration
    registration="$(wctl docker compose exec -T "${service}" /opt/venv/bin/python -c '
import socket
import sys
from rq import Worker
from wepppy.config.redis_settings import redis_client, RedisDB

queue = sys.argv[1]
connection = redis_client(RedisDB.RQ)
workers = [worker for worker in Worker.all(connection=connection)
           if connection.ttl(worker.key) > 0 and queue in worker.queue_names()]
current = [worker for worker in workers
           if worker.hostname == socket.gethostname() and worker.queue_names() == [queue]]
if queue == "query-catalog":
    from rq import Queue
    from wepppy.rq.query_catalog_rq import consumer_status
    status = consumer_status(Queue(queue, connection=connection))
    if status["compatible"] != 1 or status["incompatible"]:
        sys.exit(1)
print(f"{len(workers)}:{len(current)}")
' "${service#rq-worker-}")" || return 1
    [ "${registration}" = "1:1" ]
}

verify_known_good_state_once() {
    local expected_args=()
    local container_ids
    while IFS=$'\t' read -r service expected_id expected_count; do
        [ -n "${service}" ] || continue
        if [ "${SHAPE_CONVERTER_FAIL_CLOSED}" = true ] && [ "${service}" = shape-converter ] && [ "${expected_id}" != - ]; then
            container_ids="$(wctl docker compose ps -q "${service}")" || return 1
            [ -z "${container_ids}" ] || return 1
            continue
        fi
        if [ "${expected_count}" -eq 0 ]; then
            container_ids="$(wctl docker compose ps --all -q "${service}")" || return 1
            [ -z "${container_ids}" ] || return 1
            continue
        fi
        expected_args+=(--expected-service "${service}")
        mapfile -t restored_containers < <(wctl docker compose ps -q "${service}")
        [ "${#restored_containers[@]}" -eq "${expected_count}" ] || return 1
        while IFS= read -r container; do
            [ -n "${container}" ] || continue
            [ "$(docker inspect --format '{{.Image}}' "${container}")" = "${expected_id}" ] || return 1
        done < <(printf '%s\n' "${restored_containers[@]}")
    done < "${KNOWN_GOOD_ROWS}"
    wctl docker compose ps --all --format json \
        | python3 "${SCRIPT_DIR}/compose_deploy_contract.py" \
            validate-ps "${expected_args[@]}" || return 1
    if printf "%s\n" "${RECREATED_SERVICES[@]}" | grep -qx "rq-worker"; then
        local default_hostname batch_hostname registration
        default_hostname="$(wctl docker compose exec -T rq-worker hostname)"
        batch_hostname="$(wctl docker compose exec -T rq-worker-batch hostname)"
        registration="$(run_rq_control_program '
import redis
import sys
from rq import Worker
from wepppy.config.redis_settings import RedisDB, redis_connection_kwargs
connection = redis.Redis(**redis_connection_kwargs(RedisDB.RQ))
workers = [worker for worker in Worker.all(connection=connection) if connection.ttl(worker.key) > 0]
print("{}:{}".format(
    sum(worker.hostname == sys.argv[1] and "default" in worker.queue_names() for worker in workers),
    sum(worker.hostname == sys.argv[2] and "batch" in worker.queue_names() for worker in workers),
))
' "${default_hostname}" "${batch_hostname}")"
        [[ "${registration}" =~ ^[1-9][0-9]*:[1-9][0-9]*$ ]] || return 1
    elif [ "${IS_WEPP3_FORK_ARCHIVE}" = true ]; then
        while IFS=$'\t' read -r service expected_id expected_count; do
            [ "${expected_count}" -gt 0 ] || continue
            verify_dedicated_registration "${service}" || return 1
        done < "${KNOWN_GOOD_ROWS}"
    fi
}

verify_known_good_state() {
    local attempt
    local attempts="${KNOWN_GOOD_READINESS_ATTEMPTS:-60}"
    local delay="${KNOWN_GOOD_READINESS_DELAY_SECONDS:-2}"
    for attempt in $(seq 1 "${attempts}"); do
        if verify_known_good_state_once; then
            return 0
        fi
        [ "${attempt}" -lt "${attempts}" ] && sleep "${delay}"
    done
    echo "✗ Known-good workload did not become healthy and registered after ${attempts} checks." >&2
    return 1
}

protect_known_good_images() {
    local service image_id expected_count retained_tag existing_id
    while IFS=$'\t' read -r service image_id expected_count; do
        [ -n "${service}" ] || continue
        [ "${expected_count}" -gt 0 ] || continue
        retained_tag="wepppy-retained-rollback:${image_id#sha256:}"
        existing_id="$(docker image inspect --format '{{.Id}}' "${retained_tag}" 2>/dev/null || true)"
        if [ -n "${existing_id}" ]; then
            [ "${existing_id}" = "${image_id}" ] || {
                echo "✗ Retained rollback tag collision for ${image_id}." >&2
                return 1
            }
        else
            docker tag "${image_id}" "${retained_tag}"
        fi
        [ "$(docker image inspect --format '{{.Id}}' "${retained_tag}")" = "${image_id}" ] || return 1
    done < "${KNOWN_GOOD_ROWS}"
}

record_retained_activation() {
    python3 "${RETAINED_CANDIDATE_HELPER}" record-activation \
        --receipt "${RESUME_RETAINED_CANDIDATE}" \
        --known-good-config "${KNOWN_GOOD_CONFIG}" \
        --known-good-override "${KNOWN_GOOD_OVERRIDE}" \
        --known-good-rows "${KNOWN_GOOD_ROWS}"
}
if [ "${BUILD_RETAINED_CANDIDATE}" = false ] \
    && printf "%s\n" "${RECREATED_SERVICES[@]}" | grep -qx "cap"; then
    CURRENT_CAP_CONTAINER="$(wctl docker compose ps -q cap)"
    if [ "${TARGETED_CAP}" = true ] && [ -z "${CURRENT_CAP_CONTAINER}" ]; then
        echo "✗ Targeted CAP requires a currently running known-good CAP container." >&2
        exit 1
    fi
    if [ -n "${CURRENT_CAP_CONTAINER}" ]; then
        CURRENT_CAP_IMAGE_ID="$(docker inspect --format '{{.Image}}' "${CURRENT_CAP_CONTAINER}")"
        CAP_RESCUE_IMAGE="wepppy-cap-rescue:$(date -u +%Y%m%dT%H%M%SZ)"
        docker tag "${CURRENT_CAP_IMAGE_ID}" "${CAP_RESCUE_IMAGE}"
        CAP_RESCUE_CONFIG="${PRE_PULL_CAP_CONFIG}"
        [ -n "${CAP_RESCUE_CONFIG}" ] || CAP_RESCUE_CONFIG="$(mktemp "${DEPLOY_STATE_DIR%/}/wepppy-cap-rescue-config.XXXXXX.yml")"
        CAP_RESCUE_OVERRIDE="$(mktemp "${DEPLOY_STATE_DIR%/}/wepppy-cap-rescue-override.XXXXXX.yml")"
        [ -s "${CAP_RESCUE_CONFIG}" ] || wctl docker compose config > "${CAP_RESCUE_CONFIG}"
        printf 'services:\n  cap:\n    image: %s\n' "${CAP_RESCUE_IMAGE}" > "${CAP_RESCUE_OVERRIDE}"
        chmod 0600 "${CAP_RESCUE_CONFIG}" "${CAP_RESCUE_OVERRIDE}"
        run_with_timeout 30 wctl docker compose exec -T cap node - < "${PROJECT_ROOT}/services/cap/canary.js"
        echo "    Preserved known-good CAP rescue image: ${CAP_RESCUE_IMAGE}"
        echo "    Preserved known-good rendered config: ${CAP_RESCUE_CONFIG}"
    fi
fi

recover_targeted_cap() {
    local original_exit="$?"
    local recovery_exit="${original_exit}"
    local shape_shutdown_failed=false
    trap - ERR
    if [ "${SHAPE_CONVERTER_FAIL_CLOSED}" = true ]; then
        if ! stop_shape_converter_fail_closed; then
            shape_shutdown_failed=true
            recovery_exit=88
        fi
    fi
    if [ -n "${STAGED_CONTROLLERS_JS}" ]; then
        rm -f -- "${STAGED_CONTROLLERS_JS}"
        STAGED_CONTROLLERS_JS=""
    fi
    if [ -n "${BACKUP_CONTROLLERS_JS}" ] && [ -f "${BACKUP_CONTROLLERS_JS}" ]; then
        mv -f -- "${BACKUP_CONTROLLERS_JS}" "${CONTROLLERS_JS_TARGET}"
        BACKUP_CONTROLLERS_JS=""
        echo "✓ Restored the pre-deploy controllers bundle" >&2
    fi
    if [ "${CUTOVER_STARTED}" = true ] && [ -n "${KNOWN_GOOD_CONFIG}" ]; then
        local -a recovery_services=()
        local -a introduced_services=()
        local service expected_id expected_count
        while IFS=$'\t' read -r service expected_id expected_count; do
            [ -n "${service}" ] || continue
            if [ "${service}" = shape-converter ] && [ "${expected_id}" != - ] && [ "${SHAPE_CONVERTER_FAIL_CLOSED}" = true ]; then
                continue
            fi
            if [ "${expected_count}" -eq 0 ]; then
                introduced_services+=("${service}")
                continue
            fi
            recovery_services+=("${service}")
        done < "${KNOWN_GOOD_ROWS}"
        if [ "${#introduced_services[@]}" -gt 0 ]; then
            # Restore pre-cutover absence, retaining volumes for diagnosis/retry.
            if ! docker compose -f "${KNOWN_GOOD_CONFIG}" rm --stop --force "${introduced_services[@]}"; then
                echo "✗ NEW_SERVICE_CLEANUP_FAILED: restoring existing workloads before verifying absence" >&2
            fi
        fi
        echo "✗ Cutover failed; restoring the retained workloads except any fail-closed shape-converter" >&2
        # Explicit services and --no-deps prevent Compose from reactivating the
        # stopped parser through the full retained config or dependency closure.
        if [ "${#recovery_services[@]}" -eq 0 ]; then
            stop_rq_heartbeat_preserve_fence
            return 88
        fi
        if docker compose -f "${KNOWN_GOOD_CONFIG}" -f "${KNOWN_GOOD_OVERRIDE}" \
            up -d --force-recreate --no-build --pull never --no-deps "${recovery_services[@]}" \
            && verify_known_good_state; then
            CUTOVER_STARTED=false
            if [ "${shape_shutdown_failed}" = true ]; then
                stop_rq_heartbeat_preserve_fence
                return 88
            fi
            if ! resume_rq_if_owned; then
                echo "✗ RQ_RESUME_FAILED after known-good restoration" >&2
                return 87
            fi
            echo "✓ Retained workloads restored and verified; fail-closed services remain stopped" >&2
            return "${recovery_exit}"
        fi
        echo "✗ KNOWN_GOOD_RESTORE_FAILED: RQ fence retained for bounded recovery" >&2
        stop_rq_heartbeat_preserve_fence
        return 88
    fi
    if [ "${CAP_ACTIVATION_STARTED}" != true ] || [ -z "${CAP_RESCUE_IMAGE}" ]; then
        if ! resume_rq_if_owned; then
            echo "✗ RQ_RESUME_FAILED: the 3600-second suspension TTL remains as break-glass protection" >&2
            recovery_exit=87
        fi
        [ "${shape_shutdown_failed}" = false ] || return 88
        return "${recovery_exit}"
    fi
    echo "✗ Candidate CAP activation failed; restoring ${CAP_RESCUE_IMAGE}" >&2
    local recovered=false
    if docker compose -f "${CAP_RESCUE_CONFIG}" -f "${CAP_RESCUE_OVERRIDE}" \
        up -d --no-deps --force-recreate cap; then
      for _recovery_attempt in $(seq 1 60); do
        if run_with_timeout 30 docker compose -f "${CAP_RESCUE_CONFIG}" -f "${CAP_RESCUE_OVERRIDE}" \
            exec -T cap node - < "${PROJECT_ROOT}/services/cap/canary.js"; then
          recovered=true
          break
        fi
        sleep 2
      done
    fi
    if [ "${recovered}" = true ]; then
        # Reconcile the public route as well: a full-stack activation may have
        # replaced or interrupted Caddy before the candidate failed.
        local rescue_caddy
        if ! rescue_caddy="$(docker compose -f "${CAP_RESCUE_CONFIG}" -f "${CAP_RESCUE_OVERRIDE}" ps -q caddy)"; then
            echo "✗ CAP_RESCUE_FAILED: unable to inspect Caddy" >&2
            if ! resume_rq_if_owned; then recovery_exit=87; else recovery_exit=86; fi
            [ "${shape_shutdown_failed}" = false ] || return 88
            return "${recovery_exit}"
        fi
        if [ -z "${rescue_caddy}" ] \
            || [ "$(docker inspect --format '{{.State.Running}}' "${rescue_caddy}" 2>/dev/null || true)" != "true" ]; then
            if ! docker compose -f "${CAP_RESCUE_CONFIG}" -f "${CAP_RESCUE_OVERRIDE}" \
                up -d --no-deps caddy >/dev/null; then
                echo "✗ CAP_RESCUE_FAILED: unable to restore Caddy" >&2
                if ! resume_rq_if_owned; then recovery_exit=87; else recovery_exit=86; fi
                [ "${shape_shutdown_failed}" = false ] || return 88
                return "${recovery_exit}"
            fi
        fi
        local recovery_cap_url="${CAP_HEALTHCHECK_URL}"
        local recovery_host=""
        if [ -z "${recovery_cap_url}" ] && [ -f "${PROJECT_ROOT}/docker/.env" ]; then
            recovery_host="$(read_env_value EXTERNAL_HOST "${PROJECT_ROOT}/docker/.env")"
            if [ -n "${recovery_host}" ]; then
                case "${recovery_host}" in
                    http://*|https://*) recovery_cap_url="${recovery_host%/}/cap/health" ;;
                    *) recovery_cap_url="https://${recovery_host}/cap/health" ;;
                esac
            fi
        fi
        if [ -n "${recovery_cap_url}" ]; then
            for _external_attempt in $(seq 1 30); do
                if curl --connect-timeout 5 --max-time 10 -fsS "${recovery_cap_url}" >/dev/null; then
                    if ! resume_rq_if_owned; then
                        echo "✗ RQ_RESUME_FAILED after CAP recovery" >&2
                        [ "${shape_shutdown_failed}" = false ] || return 88
                        return 87
                    fi
                    echo "✓ Known-good CAP rescue image restored; internal functional and public health passed" >&2
                    [ "${shape_shutdown_failed}" = false ] || return 88
                    return "${recovery_exit}"
                fi
                sleep 2
            done
            echo "✗ CAP_RESCUE_FAILED: public CAP route did not recover" >&2
            if ! resume_rq_if_owned; then recovery_exit=87; else recovery_exit=86; fi
            [ "${shape_shutdown_failed}" = false ] || return 88
            return "${recovery_exit}"
        fi
        echo "✗ CAP_RESCUE_FAILED: no public CAP health URL could be resolved" >&2
        if ! resume_rq_if_owned; then recovery_exit=87; else recovery_exit=86; fi
        [ "${shape_shutdown_failed}" = false ] || return 88
        return "${recovery_exit}"
    else
        echo "✗ CAP_RESCUE_FAILED: rescue image retained as ${CAP_RESCUE_IMAGE}" >&2
        if ! resume_rq_if_owned; then recovery_exit=87; else recovery_exit=86; fi
        [ "${shape_shutdown_failed}" = false ] || return 88
        return "${recovery_exit}"
    fi
    [ "${shape_shutdown_failed}" = false ] || return 88
    return "${recovery_exit}"
}
trap recover_targeted_cap ERR
trap 'echo "✗ Deployment interrupted" >&2; false' INT TERM

if [ -n "${RESUME_RETAINED_CANDIDATE}" ]; then
    echo "    Validating retained candidate and independent approval before RQ drain..."
    run_retained_candidate_check gate
    echo "    Capturing exact pre-cutover known-good image map..."
    capture_known_good_state
    protect_known_good_images
    suspend_rq_dequeue
    if ! wait_for_active_rq_jobs; then
        resume_rq_if_owned
        exit 1
    fi
    echo "    Revalidating retained candidate and evidence after RQ drain..."
    if ! run_retained_candidate_check gate; then
        resume_rq_if_owned
        exit 1
    fi
elif [ "${BUILD_RETAINED_CANDIDATE}" = false ] \
    && [ "${TARGETED_WEB}" = false ] && [ "${TARGETED_CAP}" = false ]; then
    assert_no_active_rq_jobs
fi

# Build Docker images
if [ "${TARGETED_BATCH}" = true ]; then
    BATCH_IMAGE="$(wctl docker compose config --format json | python3 -c 'import json,sys; print(json.load(sys.stdin)["services"]["rq-worker-batch"]["image"])')"
    BATCH_CONTAINER="$(wctl docker compose ps -q rq-worker-batch)"
    if [ -n "${SOURCE_OVERLAY_MANIFEST}" ]; then
        OVERLAY_RESULT_DIR="$(mktemp -d "${DEPLOY_STATE_DIR%/}/wepppy-batch-source.XXXXXX")"
        python3 "${SCRIPT_DIR}/build_source_overlay.py" \
            --manifest "${SOURCE_OVERLAY_MANIFEST}" --source-root "${PROJECT_ROOT}" \
            --image "${BATCH_IMAGE}" --container "${BATCH_CONTAINER}" \
            --result "${OVERLAY_RESULT_DIR}/result.json"
        echo "    Source derivation evidence: ${OVERLAY_RESULT_DIR}/result.json"
    else
        [[ "${BATCH_ROLLBACK_IMAGE_ID}" =~ ^sha256:[a-f0-9]{64}$ ]]
        [ "$(docker image inspect --format '{{.Id}}' "${BATCH_IMAGE}")" = "${BATCH_ROLLBACK_IMAGE_ID}" ]
        echo "    Verified exact retained rollback image ${BATCH_ROLLBACK_IMAGE_ID}"
    fi
    wctl docker compose run --rm --no-deps --entrypoint /opt/venv/bin/python \
        rq-worker-batch -B -c 'from wepppy.rq import query_catalog_rq; import wepppyo3; print(query_catalog_rq.catalog_worker_configuration())'
elif [ -n "${IMPORTED_CANDIDATE}" ]; then
    echo ">>> Step 2: Verifying loaded images from the source receipt (no rebuild)"
    retained_candidate_args
    IMPORTED_IMAGE_MAP="$(wctl docker compose config --format json \
        | python3 "${RETAINED_CANDIDATE_HELPER}" prepare-images \
            "${RETAINED_ARGS[@]}" --source-receipt "${IMPORTED_CANDIDATE}" \
            --source-receipt-sha256 "${IMPORTED_CANDIDATE_SHA256}")"
    echo "${IMPORTED_IMAGE_MAP}"
elif [ "${SKIP_BUILD}" = false ] && [ -z "${RESUME_RETAINED_CANDIDATE}" ]; then
    echo ">>> Step 2: Building Docker images..."
    BASE_BUILD_SERVICES=()
    DEPENDENT_BUILD_SERVICES=()
    for service in "${BUILD_SERVICES[@]}"; do
        if [ "${service}" = "fcgiwrap" ]; then
            DEPENDENT_BUILD_SERVICES+=("${service}")
        else
            BASE_BUILD_SERVICES+=("${service}")
        fi
    done
    if [ "${#BASE_BUILD_SERVICES[@]}" -gt 0 ]; then
        wctl build --no-cache "${BASE_BUILD_SERVICES[@]}"
    fi
    if [ "${#DEPENDENT_BUILD_SERVICES[@]}" -gt 0 ]; then
        echo "    Building dependent images after the canonical wepppy base..."
        wctl build --no-cache "${DEPENDENT_BUILD_SERVICES[@]}"
    fi
    echo ""
    
    echo ">>> Step 2b: Pruning Docker build cache..."
    docker builder prune -af
    echo ""
else
    echo ">>> Step 2: Reusing the immutable retained candidate (no rebuild)"
    echo ""
fi

RETAINED_EXPECTED_IMAGE_ARGS=()
declare -A RETAINED_RESOLVED_IMAGES=()
if [ "${BUILD_RETAINED_CANDIDATE}" = true ]; then
    RETAINED_CONFIG_JSON="$(wctl docker compose config --format json)"
    for service in "${RECREATED_SERVICES[@]}"; do
        source_image="$(python3 -c 'import json,sys; print(json.load(sys.stdin)["services"][sys.argv[1]]["image"])' "${service}" <<< "${RETAINED_CONFIG_JSON}")"
        if [ -n "${IMPORTED_CANDIDATE}" ]; then
            image_id="$(python3 -c 'import json,sys; print(json.load(sys.stdin)["images"][sys.argv[1]])' "${service}" <<< "${IMPORTED_IMAGE_MAP}")"
        else
            image_id="$(docker image inspect --format '{{.Id}}' "${source_image}")"
        fi
        [[ "${image_id}" =~ ^sha256:[a-f0-9]{64}$ ]]
        RETAINED_RESOLVED_IMAGES["${service}"]="${image_id}"
        RETAINED_EXPECTED_IMAGE_ARGS+=(--expected-image "${service}=${image_id}")
    done
fi

if printf "%s\n" "${BUILD_SERVICES[@]}" | grep -qx "weppcloudr"; then
    if [ -n "${RESUME_RETAINED_CANDIDATE}" ]; then
        WEPPCLOUDR_IMAGE="$(retained_image_for_service weppcloudr)"
        WORKER_IMAGE="$(retained_image_for_service rq-worker)"
    elif [ "${BUILD_RETAINED_CANDIDATE}" = true ]; then
        WEPPCLOUDR_IMAGE="${RETAINED_RESOLVED_IMAGES[weppcloudr]}"
        WORKER_IMAGE="${RETAINED_RESOLVED_IMAGES[rq-worker]}"
    else
        WEPPCLOUDR_IMAGE="$(wctl docker compose config --format json | python3 -c 'import json,sys; c=json.load(sys.stdin); print(c["services"]["weppcloudr"]["image"])')"
        WORKER_IMAGE="$(wctl docker compose config --format json | python3 -c 'import json,sys; c=json.load(sys.stdin); print(c["services"]["rq-worker"]["image"])')"
    fi
    "${WEPPCLOUDR_RUNTIME_VALIDATOR}" "${WEPPCLOUDR_IMAGE}" "${WORKER_IMAGE}"
fi

if printf "%s\n" "${RECREATED_SERVICES[@]}" | grep -qx "cap"; then
    if [ -n "${RESUME_RETAINED_CANDIDATE}" ]; then
        CAP_IMAGE="$(retained_image_for_service cap)"
    elif [ "${BUILD_RETAINED_CANDIDATE}" = true ]; then
        CAP_IMAGE="${RETAINED_RESOLVED_IMAGES[cap]}"
    else
        CAP_IMAGE="$(wctl docker compose config --format json | python3 -c 'import json,sys; print(json.load(sys.stdin)["services"]["cap"]["image"])')"
    fi
    "${CAP_RUNTIME_VALIDATOR}" "${CAP_IMAGE}"
    "${CAP_RUNTIME_PREPARER}" --secret-only
fi

# Native CSV is a required common-image artifact. Check actual HTTP bytes under
# the configured browse identity before any candidate activation/service stop.
if printf "%s\n" "${RECREATED_SERVICES[@]}" | grep -qx "browse"; then
    if [ -n "${RESUME_RETAINED_CANDIDATE}" ]; then
        CSV_CANDIDATE_IMAGE="$(retained_image_for_service browse)"
    elif [ "${BUILD_RETAINED_CANDIDATE}" = true ]; then
        CSV_CANDIDATE_IMAGE="${RETAINED_RESOLVED_IMAGES[browse]}"
    else
        CSV_CANDIDATE_IMAGE="$(wctl docker compose config --format json | python3 -c 'import json,sys; print(json.load(sys.stdin)["services"]["browse"]["image"])')"
    fi
    CSV_RUNTIME_USER="$(wctl docker compose config --format json | python3 -c 'import json,sys; print(json.load(sys.stdin)["services"]["browse"].get("user", ""))')"
    "${PROJECT_ROOT}/docker/validate-parquet-csv-runtime-contract.sh" "${CSV_CANDIDATE_IMAGE}" "${CSV_RUNTIME_USER}"
fi

if [ "${BUILD_RETAINED_CANDIDATE}" = true ]; then
    echo ">>> Retaining immutable candidate without stopping services..."
    create_retained_candidate
    echo "✓ Retained candidate build complete; no service or RQ state changed"
    exit 0
fi
# Stop services. For wepp3, SIGTERM initiates an RQ warm shutdown before
# Compose removes the container: the worker stops dequeuing first and any job
# already running is allowed to finish, closing the check-then-stop race.
echo ">>> Step 3: Stopping services..."
if [ "${DEPLOY_MODE}" = "full" ] && [ "${FLUSH_RQ_DB}" = true ]; then
    suspend_rq_dequeue
    assert_no_active_rq_jobs
    prepare_retained_cutover
    run_wctl_with_retry 216030 1 0 docker compose stop --timeout 216000 rq-worker rq-worker-batch
fi
if [ "${DEPLOY_MODE}" = "worker" ] && [ "${TARGETED_BATCH}" = false ]; then
    suspend_rq_dequeue
    assert_no_active_rq_jobs
    prepare_retained_cutover
    run_wctl_with_retry 216030 1 0 docker compose stop --timeout 216000 rq-worker rq-worker-batch
fi
if [ "${TARGETED_BATCH}" = true ]; then
    suspend_rq_dequeue
    assert_no_active_rq_jobs
    run_wctl_with_retry 216030 1 0 docker compose stop --timeout 216000 rq-worker-batch
elif [ "${TARGETED_WEB}" = true ] || [ "${TARGETED_CAP}" = true ]; then
    echo "    Skipping stack shutdown; workers and dependencies remain running."
elif [ "${DEPLOY_MODE}" = "full" ]; then
    echo "    Skipping full-stack down; services will be force-recreated in place."
elif [ "${IS_WEPP3_FORK_ARCHIVE}" = true ]; then
    FORK_ARCHIVE_STOP_TIMEOUT_SECONDS="${FORK_ARCHIVE_STOP_TIMEOUT_SECONDS:-216000}"
    prepare_retained_cutover
    echo "    Requesting warm shutdown of both dedicated workers..."
    run_wctl_with_retry \
        "$((FORK_ARCHIVE_STOP_TIMEOUT_SECONDS + 30))" \
        1 \
        0 \
        docker compose stop --timeout "${FORK_ARCHIVE_STOP_TIMEOUT_SECONDS}" \
        rq-worker-fork-archive rq-worker-query-catalog
fi
if [ "${TARGETED_WEB}" = false ] && [ "${TARGETED_CAP}" = false ] \
    && [ "${TARGETED_BATCH}" = false ] && [ "${DEPLOY_MODE}" != "full" ]; then
    run_wctl_with_retry \
        "${WCTL_COMPOSE_TIMEOUT_SECONDS}" \
        "${WCTL_COMPOSE_RETRIES}" \
        "${WCTL_COMPOSE_RETRY_DELAY_SECONDS}" \
        down
fi
echo ""

# Flush RQ Redis DB 9 (optional, default off)
if [ "${FLUSH_RQ_DB}" = true ]; then
    echo ">>> Step 3b: Flushing Redis DB 9 (RQ)..."

    REQUIRE_FLUSH_REDIS="${REQUIRE_RQ_REDIS}"

    # Ensure redis is reachable locally when running a full stack with a redis service.
    # On worker-only hosts, redis may be absent and/or remote; the flush script will best-effort skip when unreachable.
    if echo "${COMPOSE_SERVICES}" | grep -q "^redis$"; then
        echo "    Bringing up redis service for RQ flush..."
        run_wctl_with_retry \
            "${WCTL_COMPOSE_TIMEOUT_SECONDS}" \
            "${WCTL_COMPOSE_RETRIES}" \
            "${WCTL_COMPOSE_RETRY_DELAY_SECONDS}" \
            up -d redis
        echo ""

        if [ -z "${REDIS_PORT:-}" ] && [ -f "${PROJECT_ROOT}/docker/.env" ]; then
            REDIS_PORT_FROM_ENV="$(read_env_value "REDIS_PORT" "${PROJECT_ROOT}/docker/.env")"
            if [ -n "${REDIS_PORT_FROM_ENV}" ]; then
                export REDIS_PORT="${REDIS_PORT_FROM_ENV}"
            fi
        fi

        export REDIS_HOST="${REDIS_HOST:-127.0.0.1}"
        export REDIS_PORT="${REDIS_PORT:-6379}"
        REQUIRE_FLUSH_REDIS=true
    fi

    if [ -z "${RQ_REDIS_URL:-}" ] && [ -f "${PROJECT_ROOT}/docker/.env" ]; then
        RQ_REDIS_URL="$(read_env_value "RQ_REDIS_URL" "${PROJECT_ROOT}/docker/.env")"
        if [ -n "${RQ_REDIS_URL}" ]; then
            export RQ_REDIS_URL
        fi
    fi

    if [ -z "${REDIS_PASSWORD_FILE:-}" ]; then
        if [ -f "/run/secrets/redis_password" ]; then
            export REDIS_PASSWORD_FILE="/run/secrets/redis_password"
        elif [ -f "${PROJECT_ROOT}/docker/secrets/redis_password" ]; then
            echo "    Using compose secrets file for Redis auth: ${PROJECT_ROOT}/docker/secrets/redis_password"
            export REDIS_PASSWORD_FILE="${PROJECT_ROOT}/docker/secrets/redis_password"
        fi
    fi

    FLUSH_ARGS=()
    if [ "${REQUIRE_FLUSH_REDIS}" = true ]; then
        FLUSH_ARGS+=(--require-redis)
        export REDIS_PING_ATTEMPTS="${REDIS_PING_ATTEMPTS:-120}"
        export REDIS_PING_DELAY_SECONDS="${REDIS_PING_DELAY_SECONDS:-1}"
    fi

    "${SCRIPT_DIR}/redis_flush_rq_db.sh" "${FLUSH_ARGS[@]}"
    echo ""
else
    echo ">>> Step 3b: Skipping Redis DB 9 flush (default policy; pass --flush-rq-db to enable)"
    echo ""
fi

# Build static assets (controllers and themes)
if [ "${HAS_WEPPCLOUD}" = true ] && [ "${TARGETED_CAP}" = false ] && [ "${TARGETED_BATCH}" = false ]; then
    echo ">>> Step 4: Building static assets..."

    # Build controllers-gl.js
    echo "    Building controllers-gl.js..."
    STAGED_CONTROLLERS_JS="$(mktemp "${CONTROLLERS_JS_TARGET}.deploy.XXXXXX")"
    python3 "${CONTROLLERS_JS_BUILDER}" \
        --output "${STAGED_CONTROLLERS_JS}"

    # Build themes
    if [ "${SKIP_THEMES}" = false ]; then
        echo "    Building theme CSS files..."
        if [ -f "wepppy/weppcloud/static-src/themes/build-themes.js" ]; then
            npm --prefix wepppy/weppcloud/static-src run build:themes
        else
            echo "    Warning: Theme build script not found, skipping"
        fi
    else
        echo "    Skipping theme build (--skip-themes)"
    fi

    echo ""
else
    echo ">>> Step 4: Skipping static assets (worker stack detected)..."
    echo ""
fi

# Start services
echo ">>> Step 5: Starting services..."
if [ "${DEPLOY_MODE}" = "full" ] \
    && [ "${TARGETED_WEB}" = false ] && [ "${TARGETED_CAP}" = false ] \
    && [ "${TARGETED_BATCH}" = false ] && [ "${FLUSH_RQ_DB}" = false ]; then
    suspend_rq_dequeue
    assert_no_active_rq_jobs
    prepare_retained_cutover
    run_wctl_with_retry 216030 1 0 docker compose stop --timeout 216000 rq-worker rq-worker-batch
fi
assert_rq_fence
if printf "%s\n" "${RECREATED_SERVICES[@]}" | grep -qx "cap"; then
    # Keep login available through every build/static step.  The closed-ledger
    # interval starts only immediately before migration and activation.
    CAP_ACTIVATION_STARTED=true
    run_wctl_with_retry \
        "${WCTL_COMPOSE_TIMEOUT_SECONDS}" \
        "${WCTL_COMPOSE_RETRIES}" \
        "${WCTL_COMPOSE_RETRY_DELAY_SECONDS}" \
        docker compose stop cap
    "${CAP_RUNTIME_PREPARER}" --data-only
fi
if [ -n "${STAGED_CONTROLLERS_JS}" ]; then
    CONTROLLERS_BACKUP_CANDIDATE="$(mktemp "${CONTROLLERS_JS_TARGET}.rollback.XXXXXX")"
    if ! cp --preserve=mode,timestamps -- "${CONTROLLERS_JS_TARGET}" "${CONTROLLERS_BACKUP_CANDIDATE}"; then
        rm -f -- "${CONTROLLERS_BACKUP_CANDIDATE}"
        false
    fi
    BACKUP_CONTROLLERS_JS="${CONTROLLERS_BACKUP_CANDIDATE}"
    mv -f -- "${STAGED_CONTROLLERS_JS}" "${CONTROLLERS_JS_TARGET}"
    STAGED_CONTROLLERS_JS=""
    echo "    Published controllers-gl.js atomically immediately before service cutover."
fi
if [ "${TARGETED_WEB}" = true ]; then
    run_wctl_with_retry \
        "${WCTL_COMPOSE_TIMEOUT_SECONDS}" \
        "${WCTL_COMPOSE_RETRIES}" \
        "${WCTL_COMPOSE_RETRY_DELAY_SECONDS}" \
        docker compose up -d --no-deps --force-recreate weppcloud rq-engine
elif [ "${TARGETED_CAP}" = true ]; then
    CAP_ACTIVATION_STARTED=true
    run_wctl_with_retry \
        "${WCTL_COMPOSE_TIMEOUT_SECONDS}" \
        "${WCTL_COMPOSE_RETRIES}" \
        "${WCTL_COMPOSE_RETRY_DELAY_SECONDS}" \
        docker compose up -d --no-deps --force-recreate cap
elif [ "${TARGETED_BATCH}" = true ]; then
    run_wctl_with_retry \
        "${WCTL_COMPOSE_TIMEOUT_SECONDS}" "${WCTL_COMPOSE_RETRIES}" \
        "${WCTL_COMPOSE_RETRY_DELAY_SECONDS}" \
        docker compose up -d --no-deps --force-recreate rq-worker-batch
else
    if [ -n "${CAP_RESCUE_IMAGE}" ]; then
        CAP_ACTIVATION_STARTED=true
    fi
    if [ -n "${RESUME_RETAINED_CANDIDATE}" ]; then
        # Final post-drain identity/freshness check. Activation consumes only
        # retained immutable IDs; mutable Compose tags are never an input.
        run_retained_candidate_check gate
        run_with_timeout "${WCTL_COMPOSE_TIMEOUT_SECONDS}" \
            docker compose -f "${RETAINED_ACTIVATION_CONFIG}" \
                -f "${RETAINED_IMAGE_OVERRIDE}" \
                up -d --force-recreate --no-build --pull never "${RECREATED_SERVICES[@]}"
    else
        run_wctl_with_retry \
            "${WCTL_COMPOSE_TIMEOUT_SECONDS}" \
            "${WCTL_COMPOSE_RETRIES}" \
            "${WCTL_COMPOSE_RETRY_DELAY_SECONDS}" \
            up -d --force-recreate
    fi
fi
echo ""

# Wait for health check
if [ "${HAS_WEPPCLOUD}" = true ] && [ "${TARGETED_BATCH}" = false ]; then
    echo ">>> Step 6: Waiting for services to be healthy..."
    sleep 5

    # Resolve health check URL (prefer explicit override, then EXTERNAL_HOST from docker/.env)
    if [ -z "${HEALTHCHECK_URL}" ] && [ -f "${PROJECT_ROOT}/docker/.env" ]; then
        HEALTHCHECK_URL="$(read_env_value "HEALTHCHECK_URL" "${PROJECT_ROOT}/docker/.env")"
    fi
    if [ -z "${EXTERNAL_HOST:-}" ] && [ -f "${PROJECT_ROOT}/docker/.env" ]; then
        EXTERNAL_HOST="$(read_env_value "EXTERNAL_HOST" "${PROJECT_ROOT}/docker/.env")"
    fi

    if [ -z "${HEALTHCHECK_URL}" ]; then
        if [ -n "${EXTERNAL_HOST:-}" ]; then
            case "${EXTERNAL_HOST}" in
                http://*|https://*)
                    HEALTHCHECK_URL="${EXTERNAL_HOST%/}/weppcloud/health"
                    ;;
                *)
                    HEALTHCHECK_URL="https://${EXTERNAL_HOST}/weppcloud/health"
                    ;;
            esac
        else
            HEALTHCHECK_URL="http://localhost:8080/weppcloud/health"
        fi
    fi

    echo "    Health check URL: ${HEALTHCHECK_URL}"

    # Check weppcloud health
    MAX_ATTEMPTS=30
    ATTEMPT=0
    while [ $ATTEMPT -lt $MAX_ATTEMPTS ]; do
        if curl --connect-timeout 5 --max-time 10 -fsS "${HEALTHCHECK_URL}" > /dev/null 2>&1; then
            echo "✓ WEPPcloud is healthy"
            break
        fi
        ATTEMPT=$((ATTEMPT + 1))
        if [ $ATTEMPT -eq $MAX_ATTEMPTS ]; then
            echo "✗ WEPPcloud health check failed after ${MAX_ATTEMPTS} attempts"
            false
        fi
        echo "  Waiting for WEPPcloud to be ready (attempt ${ATTEMPT}/${MAX_ATTEMPTS})..."
        sleep 2
    done

    if printf "%s\n" "${RECREATED_SERVICES[@]}" | grep -qx "rq-engine"; then
        if [ -z "${RQ_ENGINE_HEALTHCHECK_URL}" ]; then
            case "${HEALTHCHECK_URL}" in
                */weppcloud/health)
                    RQ_ENGINE_HEALTHCHECK_URL="${HEALTHCHECK_URL%/weppcloud/health}/rq-engine/health"
                    ;;
                *)
                    echo "✗ Set RQ_ENGINE_HEALTHCHECK_URL when HEALTHCHECK_URL does not end in /weppcloud/health." >&2
                    false
                    ;;
            esac
        fi
        echo "    RQ-engine health check URL: ${RQ_ENGINE_HEALTHCHECK_URL}"
        RQ_ENGINE_ATTEMPT=0
        while [ "${RQ_ENGINE_ATTEMPT}" -lt "${MAX_ATTEMPTS}" ]; do
            if curl --connect-timeout 5 --max-time 10 -fsS "${RQ_ENGINE_HEALTHCHECK_URL}" > /dev/null 2>&1; then
                echo "✓ rq-engine is healthy"
                break
            fi
            RQ_ENGINE_ATTEMPT=$((RQ_ENGINE_ATTEMPT + 1))
            if [ "${RQ_ENGINE_ATTEMPT}" -eq "${MAX_ATTEMPTS}" ]; then
                echo "✗ rq-engine health check failed after ${MAX_ATTEMPTS} attempts" >&2
                false
            fi
            echo "  Waiting for rq-engine to be ready (attempt ${RQ_ENGINE_ATTEMPT}/${MAX_ATTEMPTS})..."
            sleep 2
        done
    fi

    if printf "%s\n" "${RECREATED_SERVICES[@]}" | grep -qx "shape-converter"; then
        if [ -z "${SHAPE_CONVERTER_HEALTHCHECK_URL}" ]; then
            case "${HEALTHCHECK_URL}" in
                */weppcloud/health)
                    SHAPE_CONVERTER_HEALTHCHECK_URL="${HEALTHCHECK_URL%/weppcloud/health}/utils/shape-converter/health/ready"
                    ;;
                *)
                    echo "✗ Set SHAPE_CONVERTER_HEALTHCHECK_URL when HEALTHCHECK_URL does not end in /weppcloud/health." >&2
                    false
                    ;;
            esac
        fi
        echo "    Shape-converter readiness URL: ${SHAPE_CONVERTER_HEALTHCHECK_URL}"
        SHAPE_ATTEMPT=0
        while [ "${SHAPE_ATTEMPT}" -lt "${MAX_ATTEMPTS}" ]; do
            if curl --connect-timeout 5 --max-time 10 -fsS "${SHAPE_CONVERTER_HEALTHCHECK_URL}" >/dev/null 2>&1; then
                echo "✓ shape-converter startup parser canary and public readiness passed"
                break
            fi
            SHAPE_ATTEMPT=$((SHAPE_ATTEMPT + 1))
            if [ "${SHAPE_ATTEMPT}" -eq "${MAX_ATTEMPTS}" ]; then
                echo "✗ shape-converter readiness failed; fail-closed shutdown required" >&2
                false
            fi
            sleep 2
        done
    fi
else
    echo ">>> Step 6: Skipping WEPPcloud health check (worker stack detected)..."
    if [ "${IS_WEPP3_FORK_ARCHIVE}" = true ]; then
        for service in rq-worker-fork-archive rq-worker-query-catalog; do
            WORKER_UID="$(wctl docker compose exec -T "${service}" id -u)"
            WORKER_GID="$(wctl docker compose exec -T "${service}" id -g)"
            if [ "${WORKER_UID}:${WORKER_GID}" != "1002:130" ]; then
                echo "✗ ${service} identity is ${WORKER_UID}:${WORKER_GID}; expected 1002:130 for production NFS writes." >&2
                false
            fi
            registered=false
            for _attempt in $(seq 1 60); do
                if verify_dedicated_registration "${service}"; then
                    registered=true
                    break
                fi
                sleep 2
            done
            if [ "${registered}" != true ]; then
                echo "✗ Expected one live exclusive ${service} registration from its current container." >&2
                false
            fi
        done
        assert_rq_fence
        run_wctl_with_retry \
            "${WCTL_COMPOSE_TIMEOUT_SECONDS}" \
            "${WCTL_COMPOSE_RETRIES}" \
            "${WCTL_COMPOSE_RETRY_DELAY_SECONDS}" \
            rq-info --service rq-worker-fork-archive --detail
        echo "✓ Both wepp3 workers are running as 1002:130 and registered with RQ"
    fi
fi

if printf "%s\n" "${RECREATED_SERVICES[@]}" | grep -qx "cap"; then
    if [ -z "${CAP_HEALTHCHECK_URL}" ]; then
        case "${HEALTHCHECK_URL}" in
            */weppcloud/health)
                CAP_HEALTHCHECK_URL="${HEALTHCHECK_URL%/weppcloud/health}/cap/health"
                ;;
            *)
                echo "✗ Set CAP_HEALTHCHECK_URL when HEALTHCHECK_URL does not end in /weppcloud/health." >&2
                false
                ;;
        esac
    fi
    echo "    CAP health check URL: ${CAP_HEALTHCHECK_URL}"
    CAP_ATTEMPT=0
    while [ "${CAP_ATTEMPT}" -lt "${MAX_ATTEMPTS:-30}" ]; do
        if curl --connect-timeout 5 --max-time 10 -fsS "${CAP_HEALTHCHECK_URL}" >/dev/null 2>&1 \
            && wctl docker compose exec -T cap node - < "${PROJECT_ROOT}/services/cap/canary.js"; then
            echo "✓ CAP readiness and functional canary passed"
            break
        fi
        CAP_ATTEMPT=$((CAP_ATTEMPT + 1))
        if [ "${CAP_ATTEMPT}" -eq "${MAX_ATTEMPTS:-30}" ]; then
            echo "✗ CAP readiness or challenge/redeem/siteverify canary failed" >&2
            false
        fi
        sleep 2
    done
fi

EXPECTED_SERVICE_ARGS=()
for service in "${EXPECTED_RUNNING_SERVICES[@]}"; do
    EXPECTED_SERVICE_ARGS+=(--expected-service "${service}")
done
echo "    Waiting for every recreated service to reach its accepted state..."
SERVICE_STATE_ATTEMPT=0
while [ "${SERVICE_STATE_ATTEMPT}" -lt 60 ]; do
    PS_OUTPUT="$(wctl docker compose ps --all --format json)"
    if printf "%s\n" "${PS_OUTPUT}" \
        | python3 "${SCRIPT_DIR}/compose_deploy_contract.py" \
            validate-ps "${EXPECTED_SERVICE_ARGS[@]}" 2>/dev/null; then
        break
    fi
    SERVICE_STATE_ATTEMPT=$((SERVICE_STATE_ATTEMPT + 1))
    if [ "${SERVICE_STATE_ATTEMPT}" -eq 60 ]; then
        printf "%s\n" "${PS_OUTPUT}" \
            | python3 "${SCRIPT_DIR}/compose_deploy_contract.py" \
                validate-ps "${EXPECTED_SERVICE_ARGS[@]}"
    fi
    sleep 5
done
echo "✓ All recreated services are running and healthy where healthchecks exist"

echo "    Verifying candidate image identity for locally built services..."
if [ -n "${RESUME_RETAINED_CANDIDATE}" ]; then
    CANDIDATE_IMAGE_ROWS="$(
        python3 -c 'import json,sys; value=json.load(open(sys.argv[1], encoding="utf-8")); [print(name, row["image"], sep="\t") for name,row in value["services"].items()]' \
            "${RETAINED_IMAGE_OVERRIDE}"
    )"
else
    CANDIDATE_IMAGE_ROWS="$(
        wctl docker compose config --format json \
            | python3 "${SCRIPT_DIR}/compose_deploy_contract.py" \
                candidate-images "${EXPECTED_SERVICE_ARGS[@]}"
    )"
fi
while IFS=$'\t' read -r service image; do
    [ -n "${service}" ] || continue
    if [ -n "${RESUME_RETAINED_CANDIDATE}" ]; then
        CANDIDATE_IMAGE_ID="${image}"
    else
        CANDIDATE_IMAGE_ID="$(docker image inspect --format '{{.Id}}' "${image}")"
    fi
    while IFS= read -r container; do
        [ -n "${container}" ] || continue
        RUNNING_IMAGE_ID="$(docker inspect --format '{{.Image}}' "${container}")"
        if [ "${RUNNING_IMAGE_ID}" != "${CANDIDATE_IMAGE_ID}" ]; then
            echo "✗ ${service} is not running candidate image ${image}" >&2
            false
        fi
    done < <(wctl docker compose ps -q "${service}")
done <<< "${CANDIDATE_IMAGE_ROWS}"
echo "✓ Every locally built recreated service runs its candidate image"

echo "    Observing container identity and restart counts for 15 seconds..."
STABILITY_BEFORE="$(
    for service in "${EXPECTED_RUNNING_SERVICES[@]}"; do
        while IFS= read -r container; do
            [ -z "${container}" ] || docker inspect --format '{{.Id}} {{.RestartCount}}' "${container}"
        done < <(wctl docker compose ps -q "${service}")
    done | sort
)"
sleep 15
STABILITY_AFTER="$(
    for service in "${EXPECTED_RUNNING_SERVICES[@]}"; do
        while IFS= read -r container; do
            [ -z "${container}" ] || docker inspect --format '{{.Id}} {{.RestartCount}}' "${container}"
        done < <(wctl docker compose ps -q "${service}")
    done | sort
)"
[ "${STABILITY_BEFORE}" = "${STABILITY_AFTER}" ] || {
    echo "✗ Container identity or restart count changed during stability observation." >&2
    false
}
echo "✓ Recreated services remained stable"

if printf "%s\n" "${COMPOSE_SERVICES}" | grep -qx "rq-worker"; then
    DEFAULT_WORKER_HOSTNAME="$(wctl docker compose exec -T rq-worker hostname)"
    BATCH_WORKER_HOSTNAME="$(wctl docker compose exec -T rq-worker-batch hostname)"
    # Both pools start asynchronously after their containers are running.
    for attempt in $(seq 1 60); do
        RQ_REGISTRATION="$(run_with_timeout "${WCTL_COMPOSE_TIMEOUT_SECONDS}" wctl docker compose exec -T rq-worker /opt/venv/bin/python -c '
import redis
import sys
from rq import Worker
from wepppy.config.redis_settings import RedisDB, redis_connection_kwargs
connection = redis.Redis(**redis_connection_kwargs(RedisDB.RQ))
workers = [worker for worker in Worker.all(connection=connection) if connection.ttl(worker.key) > 0]
print("{}:{}".format(
    sum(worker.hostname == sys.argv[1] and "default" in worker.queue_names() for worker in workers),
    sum(worker.hostname == sys.argv[2] and "batch" in worker.queue_names() for worker in workers),
))
' "${DEFAULT_WORKER_HOSTNAME}" "${BATCH_WORKER_HOSTNAME}")"
        if [[ "${RQ_REGISTRATION}" =~ ^[1-9][0-9]*:[1-9][0-9]*$ ]]; then
            break
        fi
        if [ "${attempt}" -eq 60 ]; then
            echo "✗ RQ default/batch worker registration is incomplete: ${RQ_REGISTRATION}" >&2
            false
        fi
        assert_rq_fence
        sleep 2
    done
    echo "✓ RQ default/batch workers are registered"
    assert_rq_fence
fi

if [ -n "${RESUME_RETAINED_CANDIDATE}" ]; then
    record_retained_activation
fi
CUTOVER_STARTED=false
resume_rq_if_owned

if [ -n "${BACKUP_CONTROLLERS_JS}" ]; then
    rm -f -- "${BACKUP_CONTROLLERS_JS}"
    BACKUP_CONTROLLERS_JS=""
fi
if [ -n "${KNOWN_GOOD_DIR}" ] && [ -d "${KNOWN_GOOD_DIR}" ]; then
    rm -f -- "${KNOWN_GOOD_CONFIG}" "${KNOWN_GOOD_OVERRIDE}" "${KNOWN_GOOD_ROWS}"
    rmdir -- "${KNOWN_GOOD_DIR}"
    KNOWN_GOOD_DIR=""
fi

if [ "${TARGETED_WEB}" = true ] || [ "${TARGETED_CAP}" = true ] \
    || [ "${TARGETED_BATCH}" = true ] || [ -n "${CAP_RESCUE_IMAGE}" ]; then
    echo ""
    echo ">>> Step 7: Skipping broad Docker runtime prune after targeted deployment"
elif [ "${IS_WEPP3_FORK_ARCHIVE}" = true ]; then
    echo ""
    echo ">>> Step 7: Skipping broad Docker runtime prune on the dedicated wepp3 host"
    echo "    Build cache was pruned after the image build; unrelated host images are left intact."
elif [ "${SKIP_DOCKER_PRUNE}" = false ]; then
    echo ""
    echo ">>> Step 7: Pruning unused Docker runtime artifacts..."
    PRUNE_ARGS=(-a -f)
    if [ "${DOCKER_PRUNE_VOLUMES}" = true ]; then
        echo "    WARNING: --docker-prune-volumes enabled; unused Docker volumes will be deleted."
        PRUNE_ARGS+=(--volumes)
    fi
    docker system prune "${PRUNE_ARGS[@]}"
else
    echo ""
    echo ">>> Step 7: Skipping Docker runtime prune (--skip-docker-prune)"
fi

echo ""
echo "============================================"
echo "Deployment complete!"
echo "============================================"
if [ "${HAS_WEPPCLOUD}" = true ] && [ "${TARGETED_BATCH}" = false ]; then
    echo "Controllers bundle: wepppy/weppcloud/static/js/controllers-gl.js"
    echo "Theme CSS: wepppy/weppcloud/static/css/themes/"
    echo ""
    echo "Remember to hard refresh your browser (Ctrl+Shift+R or Cmd+Shift+R)"
    echo "to bypass cache and load the new assets."
elif [ "${IS_WEPP3_FORK_ARCHIVE}" = true ]; then
    echo "Dedicated services: rq-worker-fork-archive rq-worker-query-catalog"
    echo "Runtime identity: 1002:130"
fi
