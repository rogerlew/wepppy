"""Palouse agricultural classification of the original cropland footprint."""
from pathlib import Path

from wepppy.all_your_base.file_digest import sha256_file
from wepppy.nodb.base import NoDbBase

from .classification import classify_cropland

SOURCE = Path(__file__).parent / "data/dynamicAec_20180307.tif"
SOURCE_SHA256 = "a2ca2fc893c591ae20304de6fa0b3741362c818c665277137a3caf6350c897c2"


REFERENCE_BY_FAMILY = {"annual": "222", "occasional-fallow": "233", "alternate-year-fallow": "235"}


class PalouseAg(NoDbBase):
    filename = "palouse_ag.nodb"

    def __init__(self, wd, cfg_fn, **kwargs):
        super().__init__(wd, cfg_fn, **kwargs)
        with self.locked():
            self._source_sha256 = SOURCE_SHA256

    def classify(self, landuse, source_classes):
        if sha256_file(SOURCE) != self._source_sha256:
            raise ValueError("Palouse AEC source does not match the pinned GeoTIFF. Check Git LFS.")
        result = classify_cropland(SOURCE, landuse.lc_fn, landuse.watershed_instance.bound_shp,
                                   "82" in source_classes.values())
        return dict(result, source=SOURCE.name, sha256=self._source_sha256)

    def resolve(self, landuse, classes, catalog):
        vote = self.classify(landuse, classes)
        family = vote["family"]
        if family is None:
            return dict(vote, treatment=None), classes
        key = REFERENCE_BY_FAMILY[family]
        if catalog[key]["FertilizerProgram"]["level"] != "Reference":
            raise ValueError(f"Palouse family {family} requires a reference fertilizer treatment.")
        return dict(vote, treatment=key, description=catalog[key]["Description"]), {hill: key if value == "82" else value
                                          for hill, value in classes.items()}

    @property
    def classification(self):
        """Read the vote associated with the most recent saved Landuse source build."""
        return self.landuse_instance.palouse_classification


__all__ = ["PalouseAg"]
