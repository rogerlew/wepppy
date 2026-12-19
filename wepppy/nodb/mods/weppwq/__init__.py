"""Run-scoped WEPP hillslope water-quality inputs."""
import math
import os
import tempfile
from pathlib import Path

from wepppy.wepp.wq_manifest import parse_wq_manifest
from wepppy.nodb.base import NoDbBase, NoDbStaleWriteError


DEFAULT_NITROGEN_PRICE_USD_PER_KG_N = 1.19 / 0.45359237


def management_owns_wq(config: NoDbBase) -> bool:
    """Read the effective project config, including scenario inheritance."""
    source = config.config_get_str("weppwq", "input_source", "manual")
    if source not in ("manual", "management"):
        raise ValueError(f"Unsupported WEPP-WQ input source: {source}")
    return source == "management"


class WeppWq(NoDbBase):
    filename = "weppwq.nodb"

    def __init__(self, wd, cfg_fn, **kwargs):
        super().__init__(wd, cfg_fn, **kwargs)
        with self.locked():
            self._controls = {}

    @classmethod
    def for_run(cls, wd):
        """Use the project mod list as the sole selector, including for Omni clones."""
        from wepppy.nodb.core import Ron

        ron = Ron.tryGetInstance(wd)
        if ron is not None:
            if "weppwq" in (ron.mods or ()):
                controller = cls.tryGetInstance(wd)
                if controller is None and management_owns_wq(ron):
                    raise ValueError("Management-owned WEPP-WQ controller is missing.")
                return controller if controller is not None else cls.getInstance(wd)
            if management_owns_wq(ron):
                raise ValueError("Management-owned inputs require the WEPP-WQ module.")
        return None

    @property
    def nitrogen_fertilizer_price_usd_per_kg_n(self):
        return getattr(self, "_nitrogen_fertilizer_price_usd_per_kg_n", DEFAULT_NITROGEN_PRICE_USD_PER_KG_N)

    def set_nitrogen_fertilizer_price(self, price):
        """Persist the shared report assumption without changing model inputs."""
        if isinstance(price, bool) or not isinstance(price, (float, int)):
            raise ValueError("Enter a finite, nonnegative nitrogen price.")
        try:
            price = float(price)
        except OverflowError as exc:
            raise ValueError("Enter a finite, nonnegative nitrogen price.") from exc
        if not math.isfinite(price) or price < 0:
            raise ValueError("Enter a finite, nonnegative nitrogen price.")
        for attempt in range(2):
            try:
                with self.locked():
                    self.recover_mutation_state()
                    self._nitrogen_fertilizer_price_usd_per_kg_n = price
                return
            except NoDbStaleWriteError:
                if attempt:
                    raise

    @property
    def controls(self):
        return dict(self._controls)

    def set_control(self, hillslope, text):
        if management_owns_wq(self):
            raise ValueError("Landuse management supplies the WEPP-WQ inputs for this project.")
        key = str(hillslope)
        if not key.isascii() or not key.isdecimal() or int(key) < 1:
            raise ValueError("Enter a positive WEPP hillslope ID.")
        if text is not None and (not isinstance(text, str) or not text.strip()):
            raise ValueError("Enter WQ control text before saving.")
        if text is not None:
            parse_wq_manifest(text)
        with self.locked():
            if text is None:
                self._controls.pop(str(int(key)), None)
            else:
                self._controls[str(int(key))] = text.rstrip("\r\n") + "\n"

    @staticmethod
    def forest_manifest(text):
        import toml
        manifest = parse_wq_manifest(text)
        manifest["outputs"] = dict(
            measures=["runoff_n", "sediment_n", "vertical_n", "runoff_p", "sediment_p", "vertical_p"],
            ofes=False, soil_layers=False,
        )
        staged = toml.dumps(manifest)
        if parse_wq_manifest(staged) != manifest:
            raise ValueError("Lossy Forest WQ serialization")
        return staged

    def materialize(self, hillslope, runs_dir, *, forest=False):
        text = self._controls.get(str(int(hillslope)))
        if text is None:
            return None
        parse_wq_manifest(text)
        if forest:
            text = self.forest_manifest(text)
        destination = Path(runs_dir) / f"p{int(hillslope)}.wq"
        fd, name = tempfile.mkstemp(dir=runs_dir, suffix=".wq.tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as out:
                out.write(text)
            os.replace(name, destination)
        finally:
            Path(name).unlink(missing_ok=True)
        if forest:
            return str(destination.absolute())
        # Fortran STATUS="REPLACE" follows an inherited link. Detach only
        # the two known products before the selected scenario writes them.
        for product in ("dailyChemicals.txt", "chemgraph.txt"):
            output = destination.with_name(f"{destination.name}.{product}")
            if output.is_symlink():
                output.unlink(missing_ok=True)
        return str(destination.absolute())
