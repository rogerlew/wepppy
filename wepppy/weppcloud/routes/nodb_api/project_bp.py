"""Routes for project blueprint extracted from app.py."""

from wepppy.nodb.mods.weppwq import management_owns_wq
from wepppy.observability.safe_traceback import render_current_exception
from wepppy.observability.safe_logging import current_profile
from wepppy.observability.secret_profiles import WEB

from wepppy.request_payload import RequestPayloadError

from datetime import datetime
from subprocess import PIPE, Popen
from contextlib import nullcontext
from wepppy.wepp.interchange import _roads_lifecycle as roads_lifecycle

import os
import redis
from werkzeug.exceptions import HTTPException
from rq import Queue
from wepppy.nodb.single_input_policy import require_feature_allowed
from wepppy.config.redis_settings import (
    RedisDB,
    redis_connection_kwargs,
)

from .._common import *  # noqa: F401,F403

from sqlalchemy import func

from wepppy.nodb.core import Ron
from wepppy.nodb.base import NoDbBase, clear_nodb_file_cache, iter_nodb_mods_subclasses
from wepppy.nodb.core import Watershed
from wepppy.nodb.redis_prep import RedisPrep
from wepppy.rq.submission_recovery import (
    RqSubmissionConflict,
    checkpoint_run_lifecycle,
    enqueue_tracked_rq_job,
    rq_submission_lock,
)

from wepppy.weppcloud.utils.helpers import (
    success_factory, error_factory, exception_factory,
    get_run_owners_lazy, get_user_models, authorize,
    authorize_and_handle_with_exception_factory, run_lifecycle_mutation
)
from wepppy.weppcloud.feature_registry.runtime import (
    backend_matches_requirement,
    feature_registry_by_id,
    user_meets_min_role,
)


from wepppy.weppcloud.utils.feature_access_flask import require_feature

project_bp = Blueprint('project', __name__)


def _feature_spec(mod_name: str):
    return feature_registry_by_id().get(mod_name)


def _feature_label(mod_name: str) -> str:
    spec = _feature_spec(mod_name)
    return spec.label if spec is not None else mod_name


def _feature_role_display(min_role: str) -> str:
    display = {
        "user": "User",
        "poweruser": "PowerUser",
        "dev": "Dev",
        "admin": "Admin",
        "root": "Root",
    }
    return display.get(min_role, min_role)


def _feature_role_enabled(mod_name: str) -> bool:
    spec = _feature_spec(mod_name)
    if spec is None:
        return False
    return user_meets_min_role(current_user, spec.min_role)


def _feature_role_restriction_message(mod_name: str) -> str:
    spec = _feature_spec(mod_name)
    if spec is None:
        return f"Unknown module '{mod_name}'."
    return f"{spec.label} is restricted to {_feature_role_display(spec.min_role)} users"


def _delineation_backend_is_wbt(wd: str) -> bool:
    watershed = Watershed.getInstance(wd)
    return bool(getattr(watershed, "delineation_backend_is_wbt", False))


def _feature_or_prerequisite_label(feature_id: str) -> str:
    spec = _feature_spec(feature_id)
    if spec is not None:
        return spec.label
    return feature_id.replace("_", " ").title()


def _validate_feature_enable_preconditions(
    *,
    spec,
    active_mods: set[str],
    wd: str,
) -> None:
    require_feature_allowed(Ron.getInstance(wd), spec.id)
    is_wbt_backend = _delineation_backend_is_wbt(wd)
    if not backend_matches_requirement(spec.requires_backend, is_wbt=is_wbt_backend):
        if spec.requires_backend == "wbt":
            raise ValueError(
                f"{spec.label} requires the WBT delineation backend; TOPAZ runs are not supported."
            )
        if spec.requires_backend == "topaz":
            raise ValueError(
                f"{spec.label} requires the TOPAZ delineation backend; WBT runs are not supported."
            )
        raise ValueError(f"{spec.label} backend requirements are not satisfied.")

    missing_required = [
        feature_id for feature_id in spec.requires_features if feature_id not in active_mods
    ]
    if not missing_required:
        return
    pretty = ", ".join(_feature_or_prerequisite_label(feature_id) for feature_id in missing_required)
    raise ValueError(f"{spec.label} requires {pretty} to be enabled.")


def _mod_state_paths(wd: str, mod_name: str) -> tuple[str, str]:
    nodb_path = os.path.join(wd, f'{mod_name}.nodb')
    backup_path = os.path.join(wd, f'{mod_name}.bak')
    return nodb_path, backup_path


def _restore_mod_backup(wd: str, mod_name: str) -> bool:
    nodb_path, backup_path = _mod_state_paths(wd, mod_name)
    if not os.path.exists(backup_path):
        return False
    if os.path.exists(nodb_path):
        os.remove(nodb_path)
    os.replace(backup_path, nodb_path)
    return True


def _backup_mod_state(wd: str, mod_name: str) -> bool:
    nodb_path, backup_path = _mod_state_paths(wd, mod_name)
    if not os.path.exists(nodb_path):
        return False
    if os.path.exists(backup_path):
        os.remove(backup_path)
    os.replace(nodb_path, backup_path)
    return True


def _append_mod(ron: Ron, mod_name: str) -> bool:
    """Ensure ``mod_name`` is recorded on the project. Returns True when added."""
    current_mods = list(ron.mods or [])
    if mod_name in current_mods:
        return False

    with ron.locked():
        mods = ron.mods
        if mods is None:
            ron._mods = [mod_name]
        elif mod_name not in mods:
            ron._mods.append(mod_name)
            current_mods = ron._mods

    return mod_name in (ron.mods or [])


def _instantiate_mod_if_available(wd: str, cfg_fn: str, mod_name: str) -> bool:
    """Instantiate the NoDb controller when a matching subclass exists."""
    registry = {name: cls for name, cls in iter_nodb_mods_subclasses()}
    cls = registry.get(mod_name)
    if cls is None:
        NoDbBase._import_mod_module(mod_name)
        registry = {name: cls for name, cls in iter_nodb_mods_subclasses()}
        cls = registry.get(mod_name)
        if cls is None:
            return False

    existing = cls.tryGetInstance(wd)
    if existing is not None:
        return True
    cls(wd, cfg_fn)
    return True


def _enable_mod_for_run(ron: Ron, wd: str, cfg_fn: str, mod_name: str) -> bool:
    """Add the mod (and dependencies) then materialize their controllers."""
    with roads_lifecycle.operation(wd) if mod_name == "roads" else nullcontext():
        spec = _feature_spec(mod_name)
        if spec is None:
            raise ValueError(f"Unknown module '{mod_name}'.")

        # Validate the complete closure before module state or backups can change.
        pending = [mod_name]
        checked = set()
        while pending:
            candidate = pending.pop()
            if candidate in checked:
                continue
            checked.add(candidate)
            require_feature_allowed(ron, candidate)
            candidate_spec = _feature_spec(candidate)
            if candidate_spec is not None:
                pending.extend(candidate_spec.enable_dependencies)
                pending.extend(candidate_spec.requires_features)
        changed = _append_mod(ron, mod_name)

        for dependency in spec.enable_dependencies:
            dependency_added = _append_mod(ron, dependency)
            if dependency_added:
                _restore_mod_backup(wd, dependency)
                _instantiate_mod_if_available(wd, cfg_fn, dependency)

        _restore_mod_backup(wd, mod_name)
        _instantiate_mod_if_available(wd, cfg_fn, mod_name)
        if mod_name == "roads":
            from wepppy.nodb.mods.roads import Roads
            Roads.getInstance(wd).set_enabled(True)
        return changed


def _disable_mod_for_run(ron: Ron, wd: str, mod_name: str) -> bool:
    """Remove a mod when doing so will not violate dependency guards."""
    if mod_name == "weppwq" and management_owns_wq(ron):
        raise ValueError("Landuse management requires WEPP-WQ for this project.")
    with roads_lifecycle.operation(wd) if mod_name == "roads" else nullcontext():
        spec = _feature_spec(mod_name)
        if spec is None:
            raise ValueError(f"Unknown module '{mod_name}'.")

        active_mods = set(ron.mods or [])
        blockers = [
            blocker for blocker in spec.disable_blockers
            if blocker in active_mods
        ]
        if blockers:
            pretty = ", ".join(sorted(_feature_label(blocker) for blocker in blockers))
            label = _feature_label(mod_name)
            raise ValueError(f"Disable {pretty} before removing {label}.")

        if mod_name not in active_mods:
            return False

        if mod_name == "roads":
            from wepppy.nodb.mods.roads import Roads
            Roads.getInstance(wd).set_enabled(False)
        _backup_mod_state(wd, mod_name)
        ron.remove_mod(mod_name)
        return True


def set_project_mod_state(runid: str, config: str, mod_name: str, enabled: bool) -> dict:
    """Toggle a project mod and return the updated state payload."""
    spec = _feature_spec(mod_name)
    if spec is None:
        raise ValueError(f"Unknown module '{mod_name}'.")

    if spec.access_group:
        require_feature(mod_name, wd=str(load_run_context(runid, config).active_root), check_capabilities=enabled)

    with redis.Redis(**redis_connection_kwargs(RedisDB.RQ)) as redis_conn, rq_submission_lock(
        redis_conn,
        f"{runid}:set-mod",
        lifecycle_key=runid,
    ):
        ctx = load_run_context(runid, config)
        wd = str(ctx.active_root)
        ron = Ron.getInstance(wd)
        cfg_fn = f"{config}.cfg"
        active_mods = set(ron.mods or [])

        if enabled:
            _validate_feature_enable_preconditions(
                spec=spec,
                active_mods=active_mods,
                wd=wd,
            )
            changed = _enable_mod_for_run(ron, wd, cfg_fn, mod_name)
        else:
            changed = _disable_mod_for_run(ron, wd, mod_name)

        return {
            "mod": mod_name,
            "enabled": enabled,
            "changed": bool(changed),
            "mods": list(ron.mods or []),
            "label": spec.label,
        }


@project_bp.route('/runs/<string:runid>/<config>/tasks/enable_developer_mode', methods=['POST'])
@authorize_and_handle_with_exception_factory
def enable_developer_mode(runid, config):
    if not current_user.is_authenticated or not current_user.has_role('Dev'):
        return error_factory('Dev role is required.', status_code=403)
    ctx = load_run_context(runid, config)
    if not request.is_json or request.get_json(silent=True) != {}:
        return error_factory('Expected an empty JSON object.', status_code=400)
    from wepppy.query_engine.catalog_refresh import catalog_lifecycle_guard
    with catalog_lifecycle_guard(str(ctx.active_root)):
        checkpoint_run_lifecycle(runid)
        ron = Ron.getInstance(str(ctx.active_root))
        if ron.readonly:
            return error_factory('Project is readonly.', status_code=403)
        ron.enable_developer_mode()
    return success_factory({'developer_mode': True})


@project_bp.route('/runs/<string:runid>/<config>/tasks/clear_locks', methods=['POST'])
@roles_accepted('Admin', 'Root', 'PowerUser')
@authorize_and_handle_with_exception_factory
def clear_locks(runid, config):
    """
    Clear the nodb locks
    """
    load_run_context(runid, config)
    from wepppy.nodb.base import clear_locks
    clear_locks(runid)
    return success_factory()


@project_bp.route('/runs/<string:runid>/<config>/tasks/clear_nodb_cache', methods=['POST'])
@roles_accepted('Admin', 'Root', 'PowerUser')
@authorize_and_handle_with_exception_factory
def clear_nodb_cache(runid, config):
    """Clear cached NoDb payloads for the active run."""
    load_run_context(runid, config)
    try:
        cleared = clear_nodb_file_cache(runid)
    except FileNotFoundError as exc:
        return error_factory(str(exc), status_code=404)
    except RuntimeError as exc:
        return error_factory(str(exc), status_code=503)
    cleared_entries = [str(path) for path in cleared]
    return success_factory({'cleared_entries': cleared_entries})


@project_bp.route('/runs/<string:runid>/<config>/tasks/delete', methods=['POST'])
@project_bp.route('/runs/<string:runid>/<config>/tasks/delete/', methods=['POST'])
@login_required
@authorize_and_handle_with_exception_factory
def delete_run(runid, config):
    authorize(runid, config)
    ctx = load_run_context(runid, config)
    wd = str(ctx.active_root)
    ron = Ron.getInstance(wd)
    if ron.readonly:
        return error_factory('cannot delete readonly project', status_code=400)

    try:
        try:
            NoDbBase.cleanup_run_instances(wd)
        except Exception as exc:
            current_app.logger.warning(
                "Failed to clean up NoDb instances for %s before delete: %s",
                wd,
                exc,
            )
        try:
            from wepppy.weppcloud.utils.run_ttl import mark_delete_state

            mark_delete_state(wd, "queued", touched_by="delete_request")
        except Exception as exc:  # broad-except: best-effort TTL telemetry must preserve delete workflow
            current_app.logger.warning(
                "Failed to update TTL delete state for %s: %s",
                wd,
                exc,
            )
        from wepppy.rq.project_rq import delete_run_rq, TIMEOUT

        with redis.Redis(**redis_connection_kwargs(RedisDB.RQ)) as redis_conn:
            queue = Queue(connection=redis_conn)
            job = enqueue_tracked_rq_job(
                queue,
                delete_run_rq,
                prep=RedisPrep.getInstance(wd),
                job_key="delete_run_rq",
                runid=runid,
                args=(runid, wd),
                timeout=TIMEOUT,
            )
    except Exception:  # broad-except: boundary contract
        # Boundary catch: preserve contract behavior while logging unexpected failures.
        __import__("logging").getLogger(__name__).exception("Boundary exception at wepppy/weppcloud/routes/nodb_api/project_bp.py:233", extra={"runid": locals().get("runid"), "config": locals().get("config"), "job_id": locals().get("job_id")})
        return exception_factory('Error queuing delete task', runid=runid)

    return success_factory({'job_id': job.id})


@project_bp.route('/runs/<string:runid>/<config>/meta/subcatchments.WGS.json')
@project_bp.route('/runs/<string:runid>/<config>/meta/subcatchments.WGS.json/')
@authorize_and_handle_with_exception_factory
@run_lifecycle_mutation
def meta_subcatchmets_wgs(runid, config):
    from wepppy.export import arc_export
    ctx = load_run_context(runid, config)
    wd = str(ctx.active_root)
    ron = Ron.getInstance(wd)
    arc_export(wd)

    if not request.args.get('no_retrieve', None) is not None:
        sub_fn = _join(wd, ron.export_dir, 'arcmap', 'subcatchments.WGS.json')
        return send_file(sub_fn)
    else:
        return success_factory()


@project_bp.route('/runs/<string:runid>/<config>/tasks/adduser/', methods=['POST'])
@login_required
@authorize_and_handle_with_exception_factory
def task_adduser(runid, config):
    authorize(runid, config)
    load_run_context(runid, config)
    owners = list(get_run_owners_lazy(runid) or [])
    email = None
    try:
        Run, User, user_datastore = get_user_models()
        payload = parse_request_payload(request, trim_strings=True)

        email = payload.get('email')
        if email in (None, ''):
            email = payload.get('adduser-email')
        if isinstance(email, list):
            email = email[0]
        if email is None:
            return error_factory('Email address is required.')
        email = str(email).strip()
        if not email:
            return error_factory('Email address is required.')

        user = None
        if hasattr(user_datastore, 'find_user'):
            try:
                user = user_datastore.find_user(email=email)
            except Exception:  # broad-except: boundary contract
                # Boundary catch: preserve contract behavior while logging unexpected failures.
                __import__("logging").getLogger(__name__).exception("Boundary exception at wepppy/weppcloud/routes/nodb_api/project_bp.py:282", extra={"runid": locals().get("runid"), "config": locals().get("config"), "job_id": locals().get("job_id")})
                user = None

        if user is None:
            try:
                user = User.query.filter(func.lower(User.email) == email.lower()).first()
            except Exception:  # broad-except: boundary contract
                # Boundary catch: preserve contract behavior while logging unexpected failures.
                __import__("logging").getLogger(__name__).exception("Boundary exception at wepppy/weppcloud/routes/nodb_api/project_bp.py:288", extra={"runid": locals().get("runid"), "config": locals().get("config"), "job_id": locals().get("job_id")})
                user = None

        if user is None:
            return error_factory(f'{email} does not have a WEPPcloud account.')

        try:
            run = Run.query.filter(Run.runid == runid).first()
        except Exception:  # broad-except: boundary contract
            # Boundary catch: preserve contract behavior while logging unexpected failures.
            __import__("logging").getLogger(__name__).exception("Boundary exception at wepppy/weppcloud/routes/nodb_api/project_bp.py:296", extra={"runid": locals().get("runid"), "config": locals().get("config"), "job_id": locals().get("job_id")})
            run = None

        if run is None:
            run = user_datastore.create_run(runid, config, user)

        if user in owners:
            if run and run not in getattr(user, 'runs', []):
                user_datastore.add_run_to_user(user, run)
            return success_factory({
                'already_member': True,
                'user_id': getattr(user, 'id', None),
                'email': getattr(user, 'email', email)
            })

        if run not in getattr(user, 'runs', []):
            user_datastore.add_run_to_user(user, run)

        return success_factory({
            'user_id': getattr(user, 'id', None),
            'email': getattr(user, 'email', email)
        })
    except RequestPayloadError:
        raise
    except Exception:  # broad-except: boundary contract
        # Boundary catch: preserve contract behavior while logging unexpected failures.
        __import__("logging").getLogger(__name__).exception("Boundary exception at wepppy/weppcloud/routes/nodb_api/project_bp.py:318", extra={"runid": locals().get("runid"), "config": locals().get("config"), "job_id": locals().get("job_id")})
        return exception_factory(f'Error adding user: {email}', runid=runid)


@project_bp.route('/runs/<string:runid>/<config>/tasks/removeuser/', methods=['POST'])
@login_required
@authorize_and_handle_with_exception_factory
def task_removeuser(runid, config):
    authorize(runid, config)
    load_run_context(runid, config)
    owners = list(get_run_owners_lazy(runid) or [])
    user_id = None
    try:
        Run, User, user_datastore = get_user_models()
        payload = parse_request_payload(request, trim_strings=True)

        user_id = payload.get('user_id')
        if user_id in (None, ''):
            user_id = payload.get('user-id')
        if isinstance(user_id, list):
            user_id = user_id[0]
        if user_id is None or (isinstance(user_id, str) and not user_id.strip()):
            return error_factory('user_id is required.')

        try:
            user_id = int(user_id)
        except (TypeError, ValueError):
            return error_factory('user_id must be an integer.')

        try:
            user = User.query.filter(User.id == user_id).first()
        except Exception:  # broad-except: boundary contract
            # Boundary catch: preserve contract behavior while logging unexpected failures.
            __import__("logging").getLogger(__name__).exception("Boundary exception at wepppy/weppcloud/routes/nodb_api/project_bp.py:348", extra={"runid": locals().get("runid"), "config": locals().get("config"), "job_id": locals().get("job_id")})
            user = None

        if user is None:
            return error_factory(f'User {user_id} not found.')

        try:
            run = Run.query.filter(Run.runid == runid).first()
        except Exception:  # broad-except: boundary contract
            # Boundary catch: preserve contract behavior while logging unexpected failures.
            __import__("logging").getLogger(__name__).exception("Boundary exception at wepppy/weppcloud/routes/nodb_api/project_bp.py:356", extra={"runid": locals().get("runid"), "config": locals().get("config"), "job_id": locals().get("job_id")})
            run = None

        if run is None:
            return error_factory('Project run not found.')

        if owners and user not in owners:
            return error_factory('User is not a collaborator on this project.')

        if run not in getattr(user, 'runs', []):
            return success_factory({
                'already_removed': True,
                'user_id': user_id
            })

        user_datastore.remove_run_to_user(user, run)

        return success_factory({'user_id': user_id})
    except RequestPayloadError:
        raise
    except Exception:  # broad-except: boundary contract
        # Boundary catch: preserve contract behavior while logging unexpected failures.
        __import__("logging").getLogger(__name__).exception("Boundary exception at wepppy/weppcloud/routes/nodb_api/project_bp.py:374", extra={"runid": locals().get("runid"), "config": locals().get("config"), "job_id": locals().get("job_id")})
        return exception_factory(f'Error removing user: {user_id}', runid=runid)


@project_bp.route('/runs/<string:runid>/<config>/report/users/')
@login_required
def report_users(runid, config):
    authorize(runid, config)
    load_run_context(runid, config)
    owners = get_run_owners_lazy(runid)
    return render_template('reports/users.htm', runid=runid, config=config, owners=owners)


# noinspection PyBroadException
@project_bp.route('/runs/<string:runid>/<config>/resources/netful.json')
@authorize_and_handle_with_exception_factory
def resources_netful_geojson(runid, config):
    ctx = load_run_context(runid, config)
    wd = str(ctx.active_root)
    watershed = Watershed.getInstance(wd)
    fn = watershed.netful_shp
    return send_file(fn, mimetype='application/json')


# noinspection PyBroadException
@project_bp.route('/runs/<string:runid>/<config>/resources/subcatchments.json')
@authorize_and_handle_with_exception_factory
def resources_subcatchments_geojson(runid, config):
    ctx = load_run_context(runid, config)
    wd = str(ctx.active_root)
    watershed = Watershed.getInstance(wd)
    fn = watershed.subwta_shp

    js = json.load(open(fn))
    ron = Ron.getInstance(wd)
    name = ron.name

    if name.strip() == '':
        js['name'] = runid
    else:
        js['name'] = name

    return jsonify(js)

@project_bp.route('/runs/<string:runid>/<config>/resources/bound.json')
@authorize_and_handle_with_exception_factory
@run_lifecycle_mutation
def resources_bounds_geojson(runid, config, simplify=False):
    ctx = load_run_context(runid, config)
    wd = str(ctx.active_root)
    watershed = Watershed.getInstance(wd)
    fn = watershed.bound_shp

    if 0:  #  disable simplify branch
        fn2 = fn.split('.')
        fn2.insert(-1, 'opt')
        fn2 = '.'.join(fn2)
        if _exists(fn2):
            return send_file(fn2)

        cmd = ['ogr2ogr', fn2, fn, '-simplify', '0.002']

        p = Popen(cmd, stdout=PIPE, stderr=PIPE)
        p.wait()
    else:
        fn2 = fn

    js = json.load(open(fn2))
    ron = Ron.getInstance(wd)
    name = ron.name

    js['features'] = [js['features'][0]]

    if name.strip() == '':
        js['name'] = runid
    else:
        js['name'] = name

    checkpoint_run_lifecycle(runid)
    with open(fn2, 'w') as fp:
        json.dump(js, fp)

    return jsonify(js)


@project_bp.route('/runs/<string:runid>/<config>/tasks/setname/', methods=['POST'])
@authorize_and_handle_with_exception_factory
def task_setname(runid, config):
    ctx = load_run_context(runid, config)
    payload = parse_request_payload(request)
    ron = Ron.getInstance(str(ctx.active_root))
    raw_name = payload.get('name', '')
    name = str(raw_name).strip() if raw_name is not None else ''
    if not name:
        name = 'Untitled'
    ron.name = name
    return success_factory({'name': name})


@project_bp.route('/runs/<string:runid>/<config>/tasks/setscenario/', methods=['POST'])
@authorize_and_handle_with_exception_factory
def task_setscenario(runid, config):
    ctx = load_run_context(runid, config)
    payload = parse_request_payload(request)
    ron = Ron.getInstance(str(ctx.active_root))
    raw_scenario = payload.get('scenario', '')
    scenario = str(raw_scenario).strip() if raw_scenario is not None else ''
    ron.scenario = scenario
    return success_factory({'scenario': scenario})


@project_bp.route('/runs/<string:runid>/<config>/tasks/set_public', methods=['POST'])
@authorize_and_handle_with_exception_factory
def task_set_public(runid, config):
    if not bool(getattr(current_user, 'is_authenticated', False)):
        abort(403)

    payload = parse_request_payload(request, boolean_fields={'public'})
    state = payload.get('public', None)

    if state is None:
        return error_factory('state is None')
    if isinstance(state, str):
        return error_factory('state must be boolean')

    try:
        ctx = load_run_context(runid, config)
        Ron.getInstance(str(ctx.active_root)).public = bool(state)
    except Exception:  # broad-except: boundary contract
        # Boundary catch: preserve contract behavior while logging unexpected failures.
        __import__("logging").getLogger(__name__).exception("Boundary exception at wepppy/weppcloud/routes/nodb_api/project_bp.py:497", extra={"runid": locals().get("runid"), "config": locals().get("config"), "job_id": locals().get("job_id")})
        return exception_factory('Error setting state', runid=runid)

    return success_factory({'public': bool(state)})


@project_bp.route('/runs/<string:runid>/<config>/tasks/set_ttl_disabled', methods=['POST'])
@authorize_and_handle_with_exception_factory
def task_set_ttl_disabled(runid, config):
    if not bool(getattr(current_user, 'is_authenticated', False)):
        abort(403)

    payload = parse_request_payload(request, boolean_fields={'ttl_disabled'})
    state = payload.get('ttl_disabled', None)

    if state is None:
        return error_factory('state is None')
    if isinstance(state, str):
        return error_factory('state must be boolean')

    user_id = None
    if hasattr(current_user, 'get_id'):
        user_id = current_user.get_id()
    if not user_id:
        user_id = getattr(current_user, 'id', None)
    if not user_id:
        return error_factory('user id unavailable')

    ctx = load_run_context(runid, config)
    wd = str(ctx.active_root)

    try:
        from wepppy.weppcloud.utils.run_ttl import set_user_ttl_disabled

        ttl_state = set_user_ttl_disabled(wd, bool(state), str(user_id))
    except Exception:  # broad-except: boundary contract
        # Boundary catch: preserve contract behavior while logging unexpected failures.
        __import__("logging").getLogger(__name__).exception("Boundary exception at wepppy/weppcloud/routes/nodb_api/project_bp.py:530", extra={"runid": locals().get("runid"), "config": locals().get("config"), "job_id": locals().get("job_id")})
        return exception_factory('Error setting TTL state', runid=runid)

    return success_factory({'ttl_disabled': bool(state), 'ttl': ttl_state})


@project_bp.route('/runs/<string:runid>/<config>/tasks/set_readonly', methods=['POST'])
@authorize_and_handle_with_exception_factory
def task_set_readonly(runid, config):
    from wepppy.rq.project_rq import (
        set_run_readonly_rq,
        TIMEOUT,
    )

    if not bool(getattr(current_user, 'is_authenticated', False)):
        abort(403)

    payload = parse_request_payload(request, boolean_fields={'readonly'})
    state = payload.get('readonly', None)

    if state is None:
        return error_factory('state is None')
    if isinstance(state, str):
        return error_factory('state must be boolean')

    try:
        ctx = load_run_context(runid, config)
        desired_state = bool(state)
        prep = RedisPrep.getInstance(str(ctx.active_root))

        with redis.Redis(**redis_connection_kwargs(RedisDB.RQ)) as redis_conn:
            queue = Queue(connection=redis_conn)
            job = enqueue_tracked_rq_job(
                queue,
                set_run_readonly_rq,
                prep=prep,
                job_key='set_readonly',
                runid=runid,
                args=(runid, desired_state),
                timeout=TIMEOUT,
            )
    except RqSubmissionConflict as exc:
        return error_factory(str(exc), status_code=409)
    except Exception:  # broad-except: boundary contract
        # Boundary catch: preserve contract behavior while logging unexpected failures.
        __import__("logging").getLogger(__name__).exception("Boundary exception at wepppy/weppcloud/routes/nodb_api/project_bp.py:559", extra={"runid": locals().get("runid"), "config": locals().get("config"), "job_id": locals().get("job_id")})
        return exception_factory('Error queuing readonly task', runid=runid)

    return success_factory({'readonly': desired_state, 'job_id': job.id})


@project_bp.route('/runs/<string:runid>/<config>/tasks/set_mod', methods=['POST'])
@project_bp.route('/runs/<string:runid>/<config>/tasks/set_mod/', methods=['POST'])
@authorize_and_handle_with_exception_factory
def task_set_mod(runid, config):
    payload = parse_request_payload(request, trim_strings=True, boolean_fields={'enabled'})
    mod_name = payload.get('mod')
    enabled = payload.get('enabled')

    if mod_name in (None, ''):
        return error_factory('mod is required')
    if enabled is None or isinstance(enabled, str):
        return error_factory('enabled must be boolean')

    mod_key = str(mod_name).strip()
    spec = _feature_spec(mod_key)
    if spec is not None and spec.access_group:
        require_feature(mod_key, wd=str(load_run_context(runid, config).active_root), check_capabilities=False)
    elif not _feature_role_enabled(mod_key):
        return error_factory(_feature_role_restriction_message(mod_key))

    try:
        state = set_project_mod_state(runid, config, mod_key, bool(enabled))
    except (roads_lifecycle.RoadsOperationBusy, roads_lifecycle.RoadsResultsUnavailable):
        raise
    except HTTPException:
        raise
    except ValueError as exc:
        return error_factory(str(exc))
    except Exception:  # broad-except: boundary contract
        # Boundary catch: preserve contract behavior while logging unexpected failures.
        __import__("logging").getLogger(__name__).exception("Boundary exception at wepppy/weppcloud/routes/nodb_api/project_bp.py:583", extra={"runid": locals().get("runid"), "config": locals().get("config"), "job_id": locals().get("job_id")})
        stacktrace = render_current_exception(source_profile=current_profile(WEB))
        return exception_factory(
            'Error updating module state',
            stacktrace=stacktrace,
            runid=runid,
            details=stacktrace,
        )

    return success_factory(state)


@project_bp.post('/runs/<string:runid>/<config>/tasks/weppwq')
@authorize_and_handle_with_exception_factory
def save_weppwq_input(runid, config):
    from wepppy.nodb.mods.weppwq import WeppWq

    wd = str(load_run_context(runid, config).active_root)
    ron = Ron.getInstance(wd)
    if not _feature_role_enabled("weppwq") or "weppwq" not in (ron.mods or ()) or ron.readonly:
        return error_factory("Enable WEPP-WQ in an editable beta project.", status_code=403)
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or data.get("action") not in ("save", "remove"):
        return error_factory("Select Save or Remove.", status_code=400)
    if data["action"] == "save" and not isinstance(data.get("text"), str):
        return error_factory("Enter WQ control text before saving.", status_code=400)
    model = WeppWq.getInstance(wd)
    try:
        model.set_control(data.get("hillslope"), data.get("text") if data["action"] == "save" else None)
    except ValueError as exc:
        return error_factory(str(exc), status_code=400)
    return success_factory({"controls": model.controls})
