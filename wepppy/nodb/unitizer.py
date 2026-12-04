# Copyright (c) 2016-2018, University of Idaho
# All rights reserved.
#
# Roger Lew (rogerlew@gmail.com)
#
# The project described was supported by NSF award number IIA-1301792
# from the NSF Idaho EPSCoR Program and by the National Science Foundation.

"""Unit conversion helpers and a NoDb controller for renderer preferences."""

from __future__ import annotations

import json
from collections import OrderedDict
from collections.abc import Mapping as MappingABC, Sequence as SequenceABC
from dataclasses import dataclass
from hashlib import sha256
from typing import Any, Callable, Dict, Mapping, Optional, OrderedDict as OrderedDictType, Set

from wepppy.all_your_base import isfloat, isnan

from .base import NoDbBase

__all__ = [
    'converters',
    'precisions',
    'get_unit_class',
    'UnitTargetResolution',
    'UnitConversionMetadata',
    'UnitizedScalar',
    'UnitizedSequence',
    'UnitizedTable',
    'UnitizerNoDbLockedException',
    'Unitizer',
]

ConverterFunc = Callable[[float], float]
ConverterRegistry = Dict[str, Dict[tuple[str, str], ConverterFunc]]
PrecisionRegistry = OrderedDictType[str, OrderedDictType[str, int]]


converters: ConverterRegistry = {
    'temperature': {
        ('degf', 'degc'): lambda v: (v - 32.0) / 1.8,
        ('degc', 'degf'): lambda v: v * 1.8 + 32
    },
    'distance': {
        ('km', 'mi'): lambda v: v * 0.621371,
        ('mi', 'm'): lambda v: v * 1.60934
    },
    'sm-distance': {
        ('m', 'ft'): lambda v: v * 3.28084,
        ('ft', 'm'): lambda v: v * 0.3048
    },
    'xs-distance': {
        ('mm', 'in'): lambda v: v * 0.0393701,
        ('in', 'mm'): lambda v: v * 25.4
    },
    'xs-distance-rate': {
        ('mm/hour', 'in/hour'): lambda v: v * 0.0393701,
        ('in/hour', 'mm/hour'): lambda v: v * 25.4
    },
    'xs-distance-annual': {
        ('mm/yr', 'in/yr'): lambda v: v * 0.0393701,
        ('in/yr', 'mm/yr'): lambda v: v * 25.4
    },
    'area': {
        ('ha', 'acre'): lambda v: v * 2.47105,
        ('ha', 'm^2'): lambda v: v * 1000.0,
        ('ha', 'km^2'): lambda v: v * 0.01,
        ('m^2', 'ha'): lambda v: v * 0.0001,
        ('m^2', 'acre'): lambda v: v * 0.000247105,
        ('m^2', 'km^2'): lambda v: v * 0.000001,
        ('acre', 'ha'): lambda v: v * 0.404686,
        ('acre', 'm^2'): lambda v: v * 4046.86266972,
        ('acre', 'km^2'): lambda v: v * 0.00404686,
        ('km^2', 'ha'): lambda v: v * 100.0,
        ('km^2', 'm^2'): lambda v: v * 1000000.0,
        ('km^2', 'acre'): lambda v: v * 247.105,
    },
    'currency-mass': {
        ('$/kg', '$/lb'): lambda v: v * 0.45359237,
        ('$/lb', '$/kg'): lambda v: v / 0.45359237,
    },
    'currency-area': {
        ('$/ha', '$/acre'): lambda v: v * 0.40468564224,
        ('$/acre', '$/ha'): lambda v: v * 2.47105381467,
    },
    'weight': {
        ('tonne', 'ton'): lambda v: v * 1.10231,
        ('ton', 'tonne'): lambda v: v * 0.90718474
    },
    'weight-annual': {
        ('tonne/yr', 'ton/yr'): lambda v: v * 1.10231,
        ('ton/yr', 'tonne/yr'): lambda v: v * 0.90718474
    },
    'concentration': {
        ('g/L', 'ppm'): lambda v: v * 1000.0,
        ('ppm', 'g/L'): lambda v: v * 0.001
    },
    'sm-concentration': {
        ('mg/L', 'ppm'): lambda v: v * 1.0,
        ('ppm', 'mg/L'): lambda v: v * 1.0
    },
    'xs-concentration': {
        ('µg/L', 'ppm'): lambda v: v * 0.001,
        ('ppm', 'µg/L'): lambda v: v * 1000
    },
    'sm-weight': {
        ('kg', 'lb'): lambda v: v * 2.20462,
        ('lb', 'kg'): lambda v: v * 0.453592
    },
    'xs-weight': {
        ('g', 'lb'): lambda v: v * 0.002204623,
        ('lb', 'g'): lambda v: v * 453.5924
    },
    'sm-weight-annual': {
        ('kg/yr', 'lb/yr'): lambda v: v * 2.20462,
        ('lb/yr', 'kg/yr'): lambda v: v * 0.453592
    },
    'volume': {
        ('m^3', 'ft^3'): lambda v: v * 35.3146667,
        ('ft^3', 'm^3'): lambda v: v * 0.0283168,
    },
    'volume-annual': {
        ('m^3/yr', 'ft^3/yr'): lambda v: v * 35.3146667,
        ('ft^3/yr', 'm^3/yr'): lambda v: v * 0.0283168,
    },
    'area-xs-distance-annual': {
        ('ha-m/yr', 'acre-ft/yr'): lambda v: v * 8.11,
        ('acre-ft/yr', 'ha-m/yr'): lambda v: v * 0.12,
    },
    'flow': {
        ('m^3/s', 'ft^3/min'): lambda v: v * 2118.88,
        ('m^3/s', 'ft^3/s'): lambda v: v * 35.3147,
        ('ft^3/s', 'm^3/s'): lambda v: v * 0.0283168
    },
    'xs-surface-density': {
        ('kg/ha,3', 'lb/acre,3'): lambda v: v * 0.892179,
        ('lb/acre,3', 'kg/ha,3'): lambda v: v * 1.12085,
    },
    'sm-surface-density': {
        ('kg/ha', 'lb/acre'): lambda v: v * 0.892179,
        ('kg/ha', 'kg/m^2'): lambda v: v * 0.0001,
        ('kg/ha', 'lb/mi^2'): lambda v: v * 570.994638,
        ('lb/acre', 'kg/ha'): lambda v: v * 1.12085,
        ('lb/acre', 'kg/m^2'): lambda v: v * 0.000112085116,
        ('lb/acre', 'lb/mi^2'): lambda v: v * 640,
        ('kg/m^2', 'kg/ha'): lambda v: v * 10000.0,
        ('kg/m^2', 'lb/acre'): lambda v: v * 8921.79,
        ('kg/m^2', 'lb/mi^2'): lambda v: v * 5709946.38,
        ('lb/mi^2', 'kg/ha'): lambda v: v * 0.00175132993,
        ('lb/mi^2', 'lb/acre'): lambda v: v * 0.0015625,
        ('lb/mi^2', 'kg/m^2'): lambda v: v * 1.75132993E-7,
    },
    'xs-surface-density-annual': {
        ('kg/ha/yr,3', 'lb/acre/yr,3'): lambda v: v * 0.892179,
        ('lb/acre/yr,3', 'kg/ha/yr,3'): lambda v: v * 1.12085,
    },
    'sm-surface-density-annual': {
        ('kg/ha/yr', 'lb/acre/yr'): lambda v: v * 0.892179,
        ('kg/ha/yr', 'kg/m^2/yr'): lambda v: v * 0.0001,
        ('kg/ha/yr', 'lb/mi^2/yr'): lambda v: v * 570.994638,
        ('lb/acre/yr', 'kg/ha/yr'): lambda v: v * 1.12085,
        ('lb/acre/yr', 'kg/m^2/yr'): lambda v: v * 0.000112085116,
        ('lb/acre/yr', 'lb/mi^2/yr'): lambda v: v * 640,
        ('kg/m^2/yr', 'kg/ha/yr'): lambda v: v * 10000.0,
        ('kg/m^2/yr', 'lb/acre/yr'): lambda v: v * 8921.79,
        ('kg/m^2/yr', 'lb/mi^2/yr'): lambda v: v * 5709946.38,
        ('lb/mi^2/yr', 'kg/ha/yr'): lambda v: v * 0.00175132993,
        ('lb/mi^2/yr', 'lb/acre/yr'): lambda v: v * 0.0015625,
        ('lb/mi^2/yr', 'kg/m^2/yr'): lambda v: v * 1.75132993E-7,
    },
    'surface-density': {
        ('tonne/ha', 'ton/acre'): lambda v: v * 0.44609,
        ('tonne/ha', 'ton/mi^2'): lambda v: v * 285.497319,
        ('ton/acre', 'tonne/ha'): lambda v: v * 2.24170010536,
        ('ton/acre', 'ton/mi^2'): lambda v: v * 640,
        ('ton/mi^2', 'tonne/ha'): lambda v: v * 0.00350265986,
        ('ton/mi^2', 'ton/acre'): lambda v: v * 0.0015625,
    },
    'surface-density-annual': {
        ('tonne/ha/yr', 'ton/acre/yr'): lambda v: v * 0.44609,
        ('tonne/ha/yr', 'ton/mi^2/yr'): lambda v: v * 285.497319,
        ('ton/acre/yr', 'tonne/ha/yr'): lambda v: v * 2.24170010536,
        ('ton/acre/yr', 'ton/mi^2/yr'): lambda v: v * 640,
        ('ton/mi^2/yr', 'tonne/ha/yr'): lambda v: v * 0.00350265986,
        ('ton/mi^2/yr', 'ton/acre/yr'): lambda v: v * 0.0015625,
    },
    'bulk-density': {
        ('g/cm^3', 'lb/ft^3'): lambda v: v * 62.42796,
        ('lb/ft^3', 'g/cm^3'): lambda v: v * 0.0160185,
    },
    'snow-density': {
        ('g/cm^3', 'lb/ft^3'): lambda v: v * 62.42796,
        ('lb/ft^3', 'g/cm^3'): lambda v: v * 0.0160185,
    },
    'shear-stress': {
        ('N/m^2', 'lb/ft^2'): lambda v: v * 0.0208854,
        ('lb/ft^2', 'N/m^2'): lambda v: v * 47.8803,
    }
}

precisions: PrecisionRegistry = OrderedDict([
    ('temperature', OrderedDict([
        ('degc', 2),
        ('degf', 2)])
     ),
    ('distance', OrderedDict([
        ('km', 2),
        ('mi', 2)])
     ),
    ('sm-distance', OrderedDict([
        ('m', 2),
        ('ft', 2)])
     ),
    ('xs-distance', OrderedDict([
        ('mm', 2),
        ('in', 2)])
     ),
    ('xs-distance-rate', OrderedDict([
        ('mm/hour', 2),
        ('in/hour', 2)])
     ),
    ('xs-distance-annual', OrderedDict([
        ('mm/yr', 2),
        ('in/yr', 2)])
     ),
    ('area', OrderedDict([
        ('ha', 2),
        ('acre', 2),
        ('m^2', 2),
        ('km^2', 2)])
     ),
    ('currency-mass', OrderedDict([
        ('$/kg', 2),
        ('$/lb', 2)])
     ),
    ('currency-area', OrderedDict([
        ('$/ha', 2),
        ('$/acre', 2)])
     ),
    ('weight', OrderedDict([
        ('tonne', 2),
        ('ton', 2)])
     ),
    ('weight-annual', OrderedDict([
        ('tonne/yr', 2),
        ('ton/yr', 2)])
     ),
    ('concentration', OrderedDict([
        ('g/L', 2),
        ('ppm', 0)])
     ),
    ('sm-concentration', OrderedDict([
        ('mg/L', 2),
        ('ppm', 2)])
     ),
    ('xs-concentration', OrderedDict([
        ('µg/L', 2),
        ('ppm', 5)])
     ),
    ('sm-weight', OrderedDict([
        ('kg', 2),
        ('lb', 2)])
     ),
    ('xs-weight', OrderedDict([
        ('g', 1),
        ('lb', 3)])
     ),
    ('sm-weight-annual', OrderedDict([
        ('kg/yr', 2),
        ('lb/yr', 2)])
     ),
    ('volume', OrderedDict([
        ('m^3', 2),
        ('ft^3', 2)])
     ),
    ('volume-annual', OrderedDict([
        ('m^3/yr', 2),
        ('ft^3/yr', 2)])
     ),
    ('flow', OrderedDict([
        ('m^3/s', 2),
        ('ft^3/s', 2)])
     ),
    ('xs-distance-annual', OrderedDict([
        ('mm/yr', 0),
        ('in/yr', 3)])
    ),
    ('area-xs-distance-annual', OrderedDict([
        ('ha-m/yr', 3),
        ('acre-ft/yr', 3)]),
    ),
    ('xs-surface-density', OrderedDict([
        ('kg/ha,3', 2),
        ('lb/acre,3', 2)])
     ),
    ('sm-surface-density', OrderedDict([
        ('kg/ha', 2),
        ('lb/acre', 2),
        ('kg/m^2', 2),
        ('lb/mi^2', 2)])
     ),
    ('xs-surface-density-annual', OrderedDict([
        ('kg/ha/yr,3', 3),
        ('lb/acre/yr,3', 3)])
     ),
    ('sm-surface-density-annual', OrderedDict([
        ('kg/ha/yr', 2),
        ('lb/acre/yr', 2),
        ('kg/m^2/yr', 2),
        ('lb/mi^2/yr', 2)])
     ),
    ('surface-density', OrderedDict([
        ('tonne/ha', 2),
        ('ton/acre', 2),
        ('ton/mi^2', 2)])
     ),
    ('surface-density-annual', OrderedDict([
        ('tonne/ha/yr', 2),
        ('ton/acre/yr', 2),
        ('ton/mi^2/yr', 2)])
     ),
    ('bulk-density', OrderedDict([
        ('g/cm^3', 3),
        ('lb/ft^3', 3)])
     ),
    ('snow-density', OrderedDict([
        ('g/cm^3', 0),
        ('lb/ft^3', 0)])
     ),
    ('shear-stress', OrderedDict([
        ('N/m^2', 1),
        ('lb/ft^2', 2)])
     )
])


for _k in converters:
    assert _k in precisions, _k

for _k in precisions:
    assert _k in converters, _k


_VALID_UNIT_MODES = frozenset({'si', 'english', 'project'})


@dataclass(frozen=True)
class UnitTargetResolution:
    """Resolved target unit details for numeric conversion APIs."""

    source_unit: Optional[str]
    target_unit: Optional[str]
    unit_class: Optional[str]
    precision_policy: Optional[int]
    pass_through_reason: Optional[str]


@dataclass(frozen=True)
class UnitConversionMetadata:
    """Machine-readable metadata describing one conversion contract."""

    source_unit: Optional[str]
    target_unit: Optional[str]
    unit_class: Optional[str]
    precision_policy: Optional[int]
    conversion_applied: bool
    pass_through_reason: Optional[str]


@dataclass(frozen=True)
class UnitizedScalar:
    """Scalar conversion payload with metadata."""

    value: Any
    metadata: UnitConversionMetadata


@dataclass(frozen=True)
class UnitizedSequence:
    """Sequence conversion payload with metadata."""

    values: list[Any]
    metadata: UnitConversionMetadata


@dataclass(frozen=True)
class UnitizedTable:
    """Tabular conversion payload with per-column metadata."""

    data: Any
    metadata_by_column: Dict[str, UnitConversionMetadata]


def get_unit_class(in_units: Optional[str]) -> Optional[str]:
    """Return the registered unit class for ``in_units``."""

    classes = _get_unit_classes(in_units)
    if not classes:
        return None
    return classes[0]


def _get_unit_classes(in_units: Optional[str]) -> list[str]:
    if in_units is None:
        return []

    in_units_str = str(in_units)
    classes: list[str] = []
    for unit_class, available_units in precisions.items():
        if in_units_str in available_units:
            classes.append(unit_class)
    return classes


class UnitizerNoDbLockedException(Exception):
    """Legacy exception preserved for backwards compatibility."""


class Unitizer(NoDbBase):
    """Persisted unit preferences driving front-end unit toggles."""

    __name__ = 'Unitizer'

    filename = 'unitizer.nodb'
    
    def __init__(
        self,
        wd: str,
        cfg_fn: str,
        run_group: Optional[str] = None,
        group_name: Optional[str] = None,
    ) -> None:
        global precisions
        super().__init__(wd, cfg_fn, run_group=run_group, group_name=group_name)
        is_english = self.config_get_bool('unitizer', 'is_english')

        with self.locked():
            # make the second in the list the default (English Units)
            self._preferences = \
                {k: list(v.keys())[is_english] for k, v in precisions.items()}

    @property
    def preferences(self) -> Dict[str, str]:
        """Return the unit preference per measurement class."""

        if 'currency-mass' in self._preferences:
            return self._preferences
        area_unit = self._preferences.get('currency-area')
        english = (area_unit == '$/acre' if area_unit is not None
                   else self.config_get_bool('unitizer', 'is_english'))
        return {**self._preferences, 'currency-mass': '$/lb' if english else '$/kg'}

    @property
    def is_english(self) -> Optional[bool]:
        """Return ``True`` if all preferences use English units, ``False`` for metric."""

        global precisions

        selections = []
        for k, v in precisions.items():
            opts = list(v.keys())

            if k in self._preferences:
                selections.append(self._preferences[k] == opts[1])

        sum_select = sum(selections)

        if sum_select == 0:
            return False

        elif sum_select == len(selections):
            return True

        return None

    def set_preferences(self, kwds: Mapping[str, object], *, strict: bool = True) -> Dict[str, str]:
        """Update unit preferences using key/value mappings.

        ``kwds`` may contain scalars or iterables of candidate values; the last
        item wins, mirroring existing template semantics. Set ``strict`` to
        ``False`` to ignore unknown categories/values (with a warning) so newer
        front-ends do not break older back-ends.
        """

        unknown_keys: Set[str] = set()
        invalid_values: Set[str] = set()

        with self.locked():
            for key, raw_value in kwds.items():
                if raw_value is None:
                    continue

                if isinstance(raw_value, (list, tuple, set)):
                    if not raw_value:
                        continue
                    value = raw_value[-1]
                else:
                    value = raw_value

                key_str = str(key)
                value_str = str(value).replace('-/', ',')

                allowed_units = precisions.get(key_str)
                if allowed_units is None:
                    if strict:
                        raise KeyError(f'Unknown unitizer preference key: {key_str}')
                    unknown_keys.add(key_str)
                    continue

                if value_str not in allowed_units:
                    if strict:
                        raise ValueError(f'Invalid unitizer preference value {value_str!r} for key {key_str!r}')
                    invalid_values.add(f'{key_str}={value_str}')
                    continue

                self._preferences[key_str] = value_str

        logger = getattr(self, '_logger', None)
        if logger is not None:
            if unknown_keys:
                logger.warning(
                    'Ignoring unknown unitizer preference keys: %s',
                    ', '.join(sorted(unknown_keys)),
                )
            if invalid_values:
                logger.warning(
                    'Ignoring invalid unitizer preference values: %s',
                    ', '.join(sorted(invalid_values)),
                )

        return self._preferences

    def preferences_fingerprint(self) -> str:
        """Return a stable fingerprint of current unit preferences."""

        canonical_payload = json.dumps(
            dict(self._preferences),
            sort_keys=True,
            separators=(',', ':'),
        )
        return sha256(canonical_payload.encode('utf-8')).hexdigest()

    @staticmethod
    def _normalize_units_mode(units_mode: str) -> str:
        canonical_mode = str(units_mode).strip().lower()
        if canonical_mode not in _VALID_UNIT_MODES:
            allowed = ', '.join(sorted(_VALID_UNIT_MODES))
            raise ValueError(f'Unsupported units mode {units_mode!r}; expected one of {allowed}')
        return canonical_mode

    def resolve_target_unit(
        self,
        source_unit: Optional[str],
        *,
        units_mode: str = 'project',
        target_unit: Optional[str] = None,
    ) -> UnitTargetResolution:
        """Resolve a target unit for ``source_unit`` under the requested mode."""

        source_unit_str = None if source_unit is None else str(source_unit)
        source_unit_classes = _get_unit_classes(source_unit_str)
        if not source_unit_classes:
            pass_through_reason = 'source_unit_missing' if source_unit_str is None else 'unit_class_not_found'
            return UnitTargetResolution(
                source_unit=source_unit_str,
                target_unit=None,
                unit_class=None,
                precision_policy=None,
                pass_through_reason=pass_through_reason,
            )

        target_unit_str: Optional[str] = None
        if target_unit is not None:
            target_unit_str = str(target_unit)
            target_unit_classes = _get_unit_classes(target_unit_str)
            candidate_classes = [
                unit_class_name
                for unit_class_name in source_unit_classes
                if unit_class_name in target_unit_classes
            ]
            if not candidate_classes:
                raise ValueError(
                    f'target_unit {target_unit_str!r} is not compatible with source_unit {source_unit_str!r}'
                )
            if len(candidate_classes) > 1:
                return UnitTargetResolution(
                    source_unit=source_unit_str,
                    target_unit=target_unit_str,
                    unit_class=None,
                    precision_policy=None,
                    pass_through_reason='ambiguous_unit_class',
                )
            unit_class = candidate_classes[0]
        else:
            if len(source_unit_classes) > 1:
                return UnitTargetResolution(
                    source_unit=source_unit_str,
                    target_unit=None,
                    unit_class=None,
                    precision_policy=None,
                    pass_through_reason='ambiguous_unit_class',
                )
            unit_class = source_unit_classes[0]

        canonical_mode = self._normalize_units_mode(units_mode)
        known_units = list(precisions[unit_class].keys())

        if target_unit_str is not None:
            if target_unit_str not in precisions[unit_class]:
                raise ValueError(
                    f'target_unit {target_unit_str!r} does not belong to the available units for '
                    f'source_unit {source_unit_str!r}'
                )
        elif canonical_mode == 'project':
            target_unit_str = (self.preferences if unit_class == 'currency-mass' else self._preferences).get(unit_class)
            if target_unit_str is None:
                return UnitTargetResolution(
                    source_unit=source_unit_str,
                    target_unit=None,
                    unit_class=unit_class,
                    precision_policy=None,
                    pass_through_reason='preference_missing',
                )
        elif canonical_mode == 'si':
            target_unit_str = known_units[0]
        else:
            target_unit_str = known_units[1] if len(known_units) > 1 else known_units[0]

        precision_policy = precisions[unit_class].get(target_unit_str)
        if precision_policy is None:
            return UnitTargetResolution(
                source_unit=source_unit_str,
                target_unit=target_unit_str,
                unit_class=unit_class,
                precision_policy=None,
                pass_through_reason='target_unit_not_supported',
            )

        pass_through_reason = None
        if source_unit_str != target_unit_str:
            converter = converters[unit_class].get((source_unit_str, target_unit_str))
            if converter is None:
                pass_through_reason = 'no_mapping'

        return UnitTargetResolution(
            source_unit=source_unit_str,
            target_unit=target_unit_str,
            unit_class=unit_class,
            precision_policy=precision_policy,
            pass_through_reason=pass_through_reason,
        )

    @staticmethod
    def _convert_scalar_with_resolution(
        value: Any,
        resolution: UnitTargetResolution,
    ) -> tuple[Any, bool, Optional[str]]:
        """Convert ``value`` using an already-resolved target unit."""

        if resolution.pass_through_reason is not None:
            return value, False, resolution.pass_through_reason

        if not isfloat(value) or isnan(value):
            return value, False, 'non_numeric'

        numeric_value = float(value)
        if resolution.source_unit == resolution.target_unit:
            return value, False, 'identity'

        if resolution.unit_class is None:
            return value, False, 'unit_class_not_found'

        converter = converters[resolution.unit_class].get((resolution.source_unit, resolution.target_unit))
        if converter is None:
            return value, False, 'no_mapping'

        try:
            return converter(numeric_value), True, None
        except (TypeError, ValueError, OverflowError):
            return value, False, 'conversion_error'

    @staticmethod
    def _metadata_from_resolution(
        resolution: UnitTargetResolution,
        *,
        conversion_applied: bool,
        pass_through_reason: Optional[str],
    ) -> UnitConversionMetadata:
        return UnitConversionMetadata(
            source_unit=resolution.source_unit,
            target_unit=resolution.target_unit,
            unit_class=resolution.unit_class,
            precision_policy=resolution.precision_policy,
            conversion_applied=conversion_applied,
            pass_through_reason=pass_through_reason,
        )

    def convert_scalar(
        self,
        value: Any,
        source_unit: Optional[str],
        *,
        units_mode: str = 'project',
        target_unit: Optional[str] = None,
    ) -> UnitizedScalar:
        """Convert one numeric value and return machine-readable metadata."""

        resolution = self.resolve_target_unit(
            source_unit,
            units_mode=units_mode,
            target_unit=target_unit,
        )
        converted_value, conversion_applied, item_reason = self._convert_scalar_with_resolution(value, resolution)
        pass_through_reason = None if conversion_applied else item_reason
        metadata = self._metadata_from_resolution(
            resolution,
            conversion_applied=conversion_applied,
            pass_through_reason=pass_through_reason,
        )
        return UnitizedScalar(value=converted_value, metadata=metadata)

    def convert_sequence(
        self,
        values: SequenceABC[Any],
        source_unit: Optional[str],
        *,
        units_mode: str = 'project',
        target_unit: Optional[str] = None,
    ) -> UnitizedSequence:
        """Convert a sequence while preserving order and returning one metadata payload."""

        resolution = self.resolve_target_unit(
            source_unit,
            units_mode=units_mode,
            target_unit=target_unit,
        )

        if resolution.pass_through_reason is not None:
            metadata = self._metadata_from_resolution(
                resolution,
                conversion_applied=False,
                pass_through_reason=resolution.pass_through_reason,
            )
            return UnitizedSequence(values=list(values), metadata=metadata)

        converted_values: list[Any] = []
        conversion_applied = False
        saw_non_numeric = False
        saw_conversion_error = False

        for value in values:
            converted_value, value_converted, item_reason = self._convert_scalar_with_resolution(value, resolution)
            converted_values.append(converted_value)
            conversion_applied = conversion_applied or value_converted
            saw_non_numeric = saw_non_numeric or item_reason == 'non_numeric'
            saw_conversion_error = saw_conversion_error or item_reason == 'conversion_error'

        pass_through_reason = None
        if conversion_applied:
            if saw_conversion_error:
                pass_through_reason = 'partial_conversion_error'
            elif saw_non_numeric:
                pass_through_reason = 'partial_non_numeric'
        else:
            if resolution.source_unit == resolution.target_unit:
                pass_through_reason = 'identity'
            elif saw_conversion_error:
                pass_through_reason = 'conversion_error'
            elif saw_non_numeric:
                pass_through_reason = 'non_numeric'

        metadata = self._metadata_from_resolution(
            resolution,
            conversion_applied=conversion_applied,
            pass_through_reason=pass_through_reason,
        )
        return UnitizedSequence(values=converted_values, metadata=metadata)

    @staticmethod
    def _missing_column_metadata(source_unit: Optional[str]) -> UnitConversionMetadata:
        source_unit_str = None if source_unit is None else str(source_unit)
        return UnitConversionMetadata(
            source_unit=source_unit_str,
            target_unit=None,
            unit_class=get_unit_class(source_unit_str),
            precision_policy=None,
            conversion_applied=False,
            pass_through_reason='missing_column',
        )

    def convert_table(
        self,
        table: Any,
        column_units: Mapping[str, Optional[str]],
        *,
        units_mode: str = 'project',
        target_units: Optional[Mapping[str, Optional[str]]] = None,
    ) -> UnitizedTable:
        """Convert table-like payloads with pandas-aware and fallback support."""

        target_units = target_units or {}
        metadata_by_column: Dict[str, UnitConversionMetadata] = {}

        try:
            import pandas as pd  # type: ignore
        except ImportError:
            pd = None

        if pd is not None and isinstance(table, pd.DataFrame):
            converted_df = table.copy()
            for column_name, source_unit in column_units.items():
                if column_name not in converted_df.columns:
                    metadata_by_column[column_name] = self._missing_column_metadata(source_unit)
                    continue

                sequence_result = self.convert_sequence(
                    converted_df[column_name].tolist(),
                    source_unit,
                    units_mode=units_mode,
                    target_unit=target_units.get(column_name),
                )
                converted_df[column_name] = sequence_result.values
                metadata_by_column[column_name] = sequence_result.metadata

            return UnitizedTable(data=converted_df, metadata_by_column=metadata_by_column)

        if isinstance(table, MappingABC):
            converted_mapping = dict(table)
            for column_name, source_unit in column_units.items():
                if column_name not in table:
                    metadata_by_column[column_name] = self._missing_column_metadata(source_unit)
                    continue

                column_values = table[column_name]
                if isinstance(column_values, SequenceABC) and not isinstance(column_values, (str, bytes, bytearray)):
                    sequence_result = self.convert_sequence(
                        column_values,
                        source_unit,
                        units_mode=units_mode,
                        target_unit=target_units.get(column_name),
                    )
                    converted_mapping[column_name] = sequence_result.values
                    metadata_by_column[column_name] = sequence_result.metadata
                else:
                    scalar_result = self.convert_scalar(
                        column_values,
                        source_unit,
                        units_mode=units_mode,
                        target_unit=target_units.get(column_name),
                    )
                    converted_mapping[column_name] = scalar_result.value
                    metadata_by_column[column_name] = scalar_result.metadata

            return UnitizedTable(data=converted_mapping, metadata_by_column=metadata_by_column)

        if isinstance(table, SequenceABC) and not isinstance(table, (str, bytes, bytearray)):
            if all(isinstance(row, MappingABC) for row in table):
                converted_rows = [dict(row) for row in table]
                for column_name, source_unit in column_units.items():
                    indices: list[int] = []
                    values: list[Any] = []
                    for idx, row in enumerate(converted_rows):
                        if column_name in row:
                            indices.append(idx)
                            values.append(row[column_name])

                    if not indices:
                        metadata_by_column[column_name] = self._missing_column_metadata(source_unit)
                        continue

                    sequence_result = self.convert_sequence(
                        values,
                        source_unit,
                        units_mode=units_mode,
                        target_unit=target_units.get(column_name),
                    )
                    for idx, converted_value in zip(indices, sequence_result.values):
                        converted_rows[idx][column_name] = converted_value
                    metadata_by_column[column_name] = sequence_result.metadata

                return UnitizedTable(data=converted_rows, metadata_by_column=metadata_by_column)

        raise TypeError(
            'Unsupported table shape. Expected pandas.DataFrame, mapping-of-columns, or sequence-of-record mappings.'
        )

    @staticmethod
    def context_processor_package() -> Dict[str, Callable[..., str]]:
        global converters, precisions

        def tostring(v, p):
            if p <= 0:
                p = 4

            try:
                fmt = '%.' + str(int(p)) + 'g'
                _v = float(fmt % v)

                if _v == float(int(_v)):
                    return str(int(_v))

                return str(_v)
            except (TypeError, ValueError):
                return str(v)

        def determine_unitclass(in_units):
            return get_unit_class(in_units)

        def str_other_class(other_classes):
            oc = ''
            if other_classes is not None:
                oc = ' ' + ' '.join(other_classes)

            return oc

        def cls_units(units):
            return str(units).replace('/', '_') \
                .replace('$', 'usd') \
                .replace('^2', '-sqr') \
                .replace('^3', '-cube') \
                .replace(',', '-_')

        def str_units(units):
            return str(units)\
                .split(',')[0] \
                .replace('^2', '<sup>2</sup>') \
                .replace('^3', '<sup>3</sup>')

        def unitizer_units(in_units, other_classes=None, parentheses=False):

            if in_units is None:
                return ''

            if in_units == 'pct' or in_units == '%':
                return '%'

            unitclass = determine_unitclass(in_units)
            if unitclass is None:
                return str(in_units)

            oc = str_other_class(other_classes)

            if parentheses:
                s = '<div class="unitizer units-{u0} {oc}">({u1})</div>' \
                    .format(u0=cls_units(in_units), u1=str_units(in_units), oc=oc)
            else:
                s = '<div class="unitizer units-{u0} {oc}">{u1}</div>' \
                    .format(u0=cls_units(in_units), u1=str_units(in_units), oc=oc)

            for u in precisions[unitclass].keys():
                if u == in_units:
                    continue

                if parentheses:
                    s += '<div class="unitizer units-{u0} invisible{oc}">({u1})</div>' \
                        .format(u0=cls_units(u), u1=str_units(u), oc=oc)
                else:
                    s += '<div class="unitizer units-{u0} invisible{oc}">{u1}</div>' \
                        .format(u0=cls_units(u), u1=str_units(u), oc=oc)

            return '<div class="unitizer-wrapper">{}</div>'.format(s)

        def unitizer(value, in_units, other_classes=None, parentheses=False, precision=None):

            if value is None:
                return ''

            if precision is not None:
                assert float(int(precision)) == float(precision)
                precision = int(precision)

            if in_units is None:
                if precision is None:
                    precision = 3
                    try:
                        if float(int(value)) == float(value):
                            precision = 0
                    except (TypeError, ValueError, OverflowError):
                        pass

                if isfloat(value):
                    return tostring(value, precision)

                return str(value)

            if in_units == 'pct' or in_units == '%':
                if isfloat(value):
                    if value < 0.1 and value != 0.0:
                        return '%0.E' % float(value)
                    else:
                        return '%0.1f' % float(value)

                return '<i>{}</i>'.format(value)
            
            if in_units == 'hours':
                # convert to HH:MM representation
                if isfloat(value) and not isnan(value):
                    hours = int(value)
                    minutes = int((value - hours) * 60)
                    return f'{hours}:{minutes:02}'

                return '<i>{}</i>'.format(value)

            unitclass = determine_unitclass(in_units)
            if unitclass is None:
                return '<i>{}</i>'.format(value)

            oc = str_other_class(other_classes)

            if precision is not None:
                p = precision
            else:
                p = precisions[unitclass][in_units]

            if parentheses:
                s = '<div class="unitizer units-{u} {oc}">({v})</div>' \
                    .format(u=cls_units(in_units), oc=oc, v=tostring(value, p))
            else:
                s = '<div class="unitizer units-{u} {oc}">{v}</div>' \
                    .format(u=cls_units(in_units), oc=oc, v=tostring(value, p))

            for u in precisions[unitclass].keys():
                if u == in_units:
                    continue
                f = converters[unitclass][(in_units, u)]
                p = precisions[unitclass][u]
                try:
                    v = tostring(f(value), p)
                except (TypeError, ValueError, OverflowError):
                    v = '<i>%s</i>' % str(value)

                if parentheses:
                    s += '<div class="unitizer units-{u} invisible{oc}">({v})</div>' \
                        .format(u=cls_units(u), oc=oc, v=v)
                else:
                    s += '<div class="unitizer units-{u} invisible{oc}">{v}</div>' \
                        .format(u=cls_units(u), oc=oc, v=v)

            return '<div class="unitizer-wrapper">{}</div>'.format(s)

        def unitizer_with_units(value, in_units, other_classes=None, parentheses=False, precision=None):

            if value is None:
                return ''

            if precision is not None:
                assert float(int(precision)) == float(precision)
                precision = int(precision)

            if in_units is None:
                if precision is None:
                    precision = 3
                    try:
                        if float(int(value)) == float(value):
                            precision = 0
                    except (TypeError, ValueError, OverflowError):
                        pass

                if isfloat(value):
                    return tostring(value, precision)

                return str(value)

            if in_units == 'pct' or in_units == '%':
                if isfloat(value):
                    if value < 0.1 and value != 0.0:
                        return '%0.E' % float(value)
                    else:
                        return '%0.1f' % float(value)

                return '<i>{}</i>'.format(value)

            unitclass = determine_unitclass(in_units)
            if unitclass is None:
                return '<i>{}</i>'.format(value)

            oc = str_other_class(other_classes)

            if precision is not None:
                p = precision
            else:
                p = precisions[unitclass][in_units]

            if parentheses:
                s = '<div class="unitizer units-{u} {oc}">({v} {u1})</div>' \
                    .format(u=cls_units(in_units), oc=oc, u1=str_units(in_units), v=tostring(value, p))
            else:
                s = '<div class="unitizer units-{u} {oc}">{v} {u1}</div>' \
                    .format(u=cls_units(in_units), oc=oc, u1=str_units(in_units), v=tostring(value, p))

            for u in precisions[unitclass].keys():
                if u == in_units:
                    continue
                f = converters[unitclass][(in_units, u)]
                p = precisions[unitclass][u]
                try:
                    v = tostring(f(value), p)
                except (TypeError, ValueError, OverflowError):
                    v = '<i>%s</i>' % str(value)

                if parentheses:
                    s += '<div class="unitizer units-{u} invisible{oc}">({v} {u1})</div>' \
                        .format(u=cls_units(u), oc=oc, v=v, u1=str_units(u))
                else:
                    s += '<div class="unitizer units-{u} invisible{oc}">{v} {u1}</div>' \
                        .format(u=cls_units(u), oc=oc, v=v, u1=str_units(u))

            return '<div class="unitizer-wrapper">{}</div>'.format(s)

        return {
            'cls_units': cls_units,
            'str_units': str_units,
            'unitizer': unitizer,
            'sum': sum,
            'mean': lambda x: sum(x) / len(x),
            'unitizer_units': unitizer_units,
            'unitizer_with_units': unitizer_with_units,
        }
