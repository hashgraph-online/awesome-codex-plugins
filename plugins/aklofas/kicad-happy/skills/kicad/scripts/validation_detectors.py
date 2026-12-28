"""Validation detectors — correctness checks that emit rich findings.

Separated from domain_detectors.py (which discovers circuit topologies).
These detectors check for design errors: missing components, wrong values,
protocol violations, sequencing issues.

Each validator takes an AnalysisContext (and optional detector results) and
returns a list of rich finding dicts via finding_schema.make_finding(
    source=ctx.source,).
"""

from __future__ import annotations

import itertools
import re

from kicad_types import AnalysisContext
from kicad_core.classify import classify_ic_function
from kicad_core.netnames import is_usb_data_net_name, is_usb_signal_net_name, parse_voltage_from_net_name
from kicad_core.parts import (is_load_switch_part, led_color, lookup_regulator_vref, names_analog_switch,
                              names_load_switch)

try:
    import os as _os, sys as _sys
    _ds_scripts = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)),
                                '..', '..', 'datasheets', 'scripts')
    if _os.path.isdir(_ds_scripts):
        _sys.path.insert(0, _os.path.abspath(_ds_scripts))
    from datasheet_features import get_regulator_features, get_mcu_features
    _HAS_DS = True
except ImportError:
    _HAS_DS = False
    def get_regulator_features(mpn, **kw): return None
    def get_mcu_features(mpn, **kw): return None

from domain_detectors import _VREF_IC_KEYWORDS, is_single_supply_lvc
from detector_helpers import (
    CAN_H_PIN_NAMES, CAN_L_PIN_NAMES, can_split_termination, get_components_by_type,
    get_pin_net, get_unique_ics, index_two_pin_components, is_addressable_led, is_fitted, is_led_rail,
    led_forward_voltage, led_string, match_ic_keywords, part_label, rail_behind_bridged_jumper,
    symbol_name,
)
from finding_schema import make_finding, make_provenance
from lookup_helpers import get_facts, has_data, best


# ---------------------------------------------------------------------------
# Shared pull-up/pull-down detection helpers
# ---------------------------------------------------------------------------

def _find_pullups_on_net(
    ctx: AnalysisContext,
    net_name: str,
    resistor_nets: dict[str, tuple[str, str]],
    net_to_resistors: dict[str, list[str]],
) -> list[dict]:
    """Find pull-up resistors on a net (resistor between net and power rail).

    Returns list of dicts: [{ref, ohms, rail}].
    """
    pullups = []
    for rref in net_to_resistors.get(net_name, []):
        n1, n2 = resistor_nets.get(rref, (None, None))
        if not n1 or not n2:
            continue
        other = n2 if n1 == net_name else n1
        if not ctx.is_power_net(other) and not ctx.is_ground(other):
            # the far side on a jumper bridged to the rail as built
            other = rail_behind_bridged_jumper(ctx, other)
        if other and ctx.is_power_net(other) and not ctx.is_ground(other):
            ohms = ctx.parsed_values.get(rref)
            pullups.append({'ref': rref, 'ohms': ohms, 'rail': other})
    return pullups


# Library / footprint substrings that identify a bridged-by-default solder
# jumper. SolderJumper_2_Bridged (Jumper library) is the canonical KiCad
# symbol; the footprint name carries _Bridged_ too. Without this, I2C buses
# behind bridged jumpers draw false pull-up findings.
_BRIDGED_JUMPER_LIB_SUBSTRINGS = (
    'solderjumper_2_bridged',
    'solderjumper-2_p1.3mm_bridged',  # standard footprint suffix
)


def _bridged_jumper_neighbor_nets(ctx: AnalysisContext, net_name: str) -> list[str]:
    """Return nets reachable from `net_name` via one hop through a
    SolderJumper_2_Bridged. Used to extend pull-up search across
    bridged-by-default jumpers (PR-001 I2C check).
    """
    if not net_name:
        return []
    neighbors: list[str] = []
    seen: set[str] = set()
    for comp in ctx.components:
        lib = (comp.get('lib_id', '') + ' ' + comp.get('footprint', '')).lower()
        if not any(s in lib for s in _BRIDGED_JUMPER_LIB_SUBSTRINGS):
            continue
        ref = comp.get('reference')
        if not ref:
            continue
        # Two-pin jumper; collect nets on its pins
        jumper_nets = set()
        for pnum, (net, _) in (ctx.ref_pins.get(ref, {}) or {}).items():
            if net:
                jumper_nets.add(net)
        if net_name not in jumper_nets or len(jumper_nets) != 2:
            continue
        for n in jumper_nets:
            if n != net_name and n not in seen:
                seen.add(n)
                neighbors.append(n)
    return neighbors


def _find_pullups_on_net_with_bridged(
    ctx: AnalysisContext,
    net_name: str,
    resistor_nets: dict[str, tuple[str, str]],
    net_to_resistors: dict[str, list[str]],
) -> list[dict]:
    """Like `_find_pullups_on_net` but also walks one hop through
    SolderJumper_2_Bridged to find pullups attached on the bridged side
    of the jumper.
    """
    pullups = list(_find_pullups_on_net(ctx, net_name, resistor_nets, net_to_resistors))
    for neighbor in _bridged_jumper_neighbor_nets(ctx, net_name):
        for pu in _find_pullups_on_net(ctx, neighbor, resistor_nets, net_to_resistors):
            if pu not in pullups:
                pullups.append(pu)
    return pullups


def _find_pulldowns_on_net(
    ctx: AnalysisContext,
    net_name: str,
    resistor_nets: dict[str, tuple[str, str]],
    net_to_resistors: dict[str, list[str]],
) -> list[dict]:
    """Find pull-down resistors on a net (resistor between net and ground)."""
    pulldowns = []
    for rref in net_to_resistors.get(net_name, []):
        n1, n2 = resistor_nets.get(rref, (None, None))
        if not n1 or not n2:
            continue
        other = n2 if n1 == net_name else n1
        if ctx.is_ground(other):
            ohms = ctx.parsed_values.get(rref)
            pulldowns.append({'ref': rref, 'ohms': ohms, 'rail': other})
    return pulldowns


def _net_has_driver(ctx: AnalysisContext, net_name: str, exclude_ref: str) -> bool:
    """True when another IC sits on the net. Any IC counts, whatever its pin type: it may drive the line push-pull or hold it with a firmware-enabled internal pull-up, neither of which the schematic shows, so PU-001 does not ask for an external resistor."""
    if not net_name or net_name not in ctx.nets:
        return False
    for p in ctx.nets[net_name]['pins']:
        if p['component'] == exclude_ref:
            continue
        comp = ctx.comp_lookup.get(p['component'])
        if not comp:
            continue
        if comp['type'] == 'ic':
            return True  # Conservative: assume IC outputs can drive
    return False


# ---------------------------------------------------------------------------
# PU-001: Missing pull-ups / pull-downs
# ---------------------------------------------------------------------------

# Pin names that typically require pull-up resistors
_PULLUP_PIN_NAMES = (
    'NRST', 'NRESET', 'RESET', 'RST', 'RESET_N', 'RST_N', 'XRES',
    'EN', 'ENABLE', 'CE', 'SHDN', 'SHUTDOWN', 'nSHDN',
    'INT', 'IRQ', 'ALERT', 'DRDY', 'BUSY', 'RDY',
    'INT1', 'INT2', 'IRQ1', 'IRQ2', 'ALERT1', 'ALERT2',
    'SDA', 'SCL', 'I2C_SDA', 'I2C_SCL',
    'GOOD', 'OPEN_DRAIN',
    'PG', 'PGOOD', 'POWER_GOOD', 'nPG',
    'FAULT', 'nFAULT', 'FLAG', 'nFLAG',
    'STAT', 'STAT1', 'STAT2', 'CHG', 'nCHG',
    'WDI', 'WDO', 'MR', 'nMR',
)

# Pin names that typically require pull-down resistors
_PULLDOWN_PIN_NAMES = (
    'BOOT0',  # STM32 boot mode selection
    'MODE', 'CFG', 'SEL',
)

# ICs known to have open-drain / open-collector outputs
_OPEN_DRAIN_IC_KEYWORDS = (
    'pca9', 'tca9', 'pcf8574', 'pcf8575',  # I2C GPIO expanders
    'mcp23', 'sx1509',                       # GPIO expanders
    'ina219', 'ina226', 'ina228', 'ina260',  # Current monitors (ALERT)
    'tmp1', 'tmp4', 'lm75', 'ds18b20',       # Temp sensors (ALERT/DQ)
    'max3', 'max1',                           # Supervisors
    'tps38', 'tps386',                        # Voltage supervisors
    'stusb', 'fusb',                          # USB PD controllers
)

# Typical pull-up value range (ohms) — flag if outside
_PULLUP_MIN_OHMS = 1000      # 1k — below this is suspicious
_PULLUP_MAX_OHMS = 100000    # 100k — above this is weak

# Regulators with internal EN pull-up — EN can be left floating (the part
# enables itself by default) without a discrete external pull-up. Per-part
# prefixes from TI/MPS/Microchip; pattern-match against IC value/MPN upper-cased.
_INTERNAL_EN_PULLUP_REGULATOR_PREFIXES = (
    'TPS54302', 'TPS5430',     # TI sync buck (D-CAP2) — internal EN pull-up
    'TPS6213',                 # TI buck with internal soft-start + EN pull-up
    'MCP1727',                 # Microchip LDO
    'MP2315', 'MP2303',        # MPS sync bucks
    'LMR33630',                # TI sync buck
)
_EN_PIN_PATTERN_SET = frozenset((
    'EN', 'ENABLE', 'CE', 'SHDN', 'SHUTDOWN', 'NSHDN', 'ON', 'ONOFF', 'RUN',
))


def _names_open_drain(pin_name: str, sibling_names=()) -> bool:
    """``OD`` as the last word of a longer pin name (``PWRONRSTN_OD``, ``INT/OD``). ``QOD``
    (quick output discharge), ``VOD``, ``FOD``, ``RF_MOD`` and a bare ``OD`` (a battery
    protector's over-discharge gate drive, a quad part's output D) are other words, and
    ``V_OD`` beside ``V_OA`` / ``V_OB`` / ``V_OC`` is channel D of a multi-channel part."""
    upper = pin_name.upper()
    words = [w for w in re.split(r'[^A-Z0-9]+', upper) if w]
    if len(words) < 2 or words[-1] != 'OD':
        return False
    return not any(upper[:-1] + letter in sibling_names for letter in 'ABC')


_PULLUP_DRIVER_PIN_TYPES = frozenset(('output', 'open_collector', 'open_emitter'))


def _divider_top_arms(voltage_dividers) -> set[tuple[str, str]]:
    """(mid net, resistor) for the top arm of every detected divider."""
    tops = set()
    for vd in voltage_dividers or ():
        top = vd.get('r_top') or {}
        for ref in top.get('parallel_refs') or [top.get('ref')]:
            tops.add((vd.get('mid_net'), ref))
    return tops


def _has_internal_en_pullup(ic: dict, pin_name: str) -> bool:
    """True when (ic, pin) matches a regulator whose datasheet says EN may
    be left floating (internal pull-up). Used to suppress PU-001 missing-
    pullup warnings on those parts' EN pins.
    """
    pin_upper = pin_name.upper().replace('-', '').replace('_', '')
    if pin_upper not in _EN_PIN_PATTERN_SET:
        return False
    val_mpn = ((ic.get('mpn') or '') + ' ' + (ic.get('value') or '')).upper()
    return any(prefix in val_mpn for prefix in _INTERNAL_EN_PULLUP_REGULATOR_PREFIXES)


def validate_pullups(ctx: AnalysisContext, voltage_dividers: list[dict] | None = None,
                     power_regulators: list[dict] | None = None) -> list[dict]:
    """PU-001: Check for missing pull-up/pull-down resistors on logic pins.

    Scans IC pins with names matching known open-drain, reset, enable, and
    interrupt patterns. For each, checks whether a pull-up or pull-down
    resistor exists on the same net. Emits findings for missing or
    out-of-range resistors. A pin on a power net, ground or a regulator's
    input or output rail (``power_regulators``) is tied, not pulled.
    """
    findings: list[dict] = []

    resistors = get_components_by_type(ctx, 'resistor')
    resistor_nets, net_to_resistors = index_two_pin_components(ctx, resistors)

    ics = get_unique_ics(ctx)
    checked_nets: set[str] = set()
    divider_tops = _divider_top_arms(voltage_dividers)
    # A regulator's input or output rail is a supply even when its name does not say so
    # (VIN+, an unnamed net carrying VIN): a pin tied to it needs no pull resistor.
    supply_nets = {n for r in power_regulators or () for n in (r.get("input_rail"), r.get("output_rail")) if n}

    cache_dir = getattr(ctx, 'cache_dir', None)

    for ic in ics:
        if not is_fitted(ic):
            continue
        ref = ic['reference']
        mpn = ic.get('mpn') or ic.get('value') or ''
        facts = get_facts(mpn, cache_dir=cache_dir, diagnostics=getattr(ctx, "diagnostics", None)) if mpn else None
        pins = ctx.ref_pins.get(ref, {})

        for pnum, (net, _) in pins.items():
            if not net or ctx.is_power_net(net) or ctx.is_ground(net) or net in supply_nets:
                continue
            if net in checked_nets:
                continue
            # A no-connect marker on the pin is the designer saying it is
            # unused on purpose (KiCad ERC honours it). Only trust the net
            # flag when the pin is alone on the net, as the pin-level
            # NO_CONNECT logic in analyze_schematic.py does.
            _net_info = ctx.nets.get(net, {})
            if _net_info.get('no_connect') and len(_net_info.get('pins', [])) <= 1:
                continue

            # Get pin name
            pin_name = ''
            for p in ic.get('pins', []):
                if p.get('number') == pnum:
                    pin_name = p.get('name', '')
                    break
            if not pin_name:
                # Try from net info
                for np in ctx.nets.get(net, {}).get('pins', []):
                    if np['component'] == ref and np['pin_number'] == pnum:
                        pin_name = np.get('pin_name', '')
                        break

            pin_upper = pin_name.upper().replace('-', '').replace('_', '')

            # Check if this pin needs a pull-up
            needs_pullup = False
            for pn in _PULLUP_PIN_NAMES:
                if pn.replace('-', '').replace('_', '') == pin_upper or pin_upper.endswith(pn.replace('-', '').replace('_', '')):
                    needs_pullup = True
                    break
            if not needs_pullup and _names_open_drain(
                    pin_name, {(p.get('name') or '').upper() for p in ic.get('pins', [])}):
                needs_pullup = True

            # Also check if IC is a known open-drain type
            if not needs_pullup and match_ic_keywords(ic, _OPEN_DRAIN_IC_KEYWORDS):
                # For OD ICs, check ALERT/INT/OUT pins
                if any(pin_upper.startswith(p) for p in ('INT', 'IRQ', 'ALERT', 'OUT', 'DRDY', 'DQ')):
                    needs_pullup = True

            needs_pulldown = False
            for pn in _PULLDOWN_PIN_NAMES:
                if pn.replace('-', '').replace('_', '') == pin_upper:
                    needs_pulldown = True
                    break

            if not needs_pullup and not needs_pulldown:
                continue
            if needs_pullup and _is_tristate_status(ctx, ref, _bare_pin_name(pin_name)):
                continue
            # A pin wired to its own part's power output is tied to that rail, not pulled.
            if any(q['component'] == ref and str(q.get('pin_type') or '').split('+')[0] == 'power_out'
                   for q in _net_info.get('pins', [])):
                continue

            checked_nets.add(net)

            if needs_pullup:
                # Datasheet path: if facts has recommended_pullup_range, use it.
                # Heuristic path: fall back to _PULLUP_MIN/MAX_OHMS. No extraction
                # schema field is named recommended_pullup_range today, so the
                # datasheet path only runs once a facts block provides one.
                ds_range = None
                if facts is not None:
                    _specs = getattr(
                        getattr(facts, 'base', None), 'recommended_pullup_range', None
                    )
                    if has_data(_specs):
                        ds_range = best(_specs, min_confidence='medium')

                if ds_range is not None:
                    pu_confidence = 'datasheet-backed'
                    pu_evidence = 'datasheet'
                    pu_min = ds_range.min if ds_range.min is not None else _PULLUP_MIN_OHMS
                    pu_max = ds_range.max if ds_range.max is not None else _PULLUP_MAX_OHMS
                else:
                    pu_confidence = 'heuristic'
                    pu_evidence = 'topology'
                    pu_min = _PULLUP_MIN_OHMS
                    pu_max = _PULLUP_MAX_OHMS

                pullups = _find_pullups_on_net(ctx, net, resistor_nets, net_to_resistors)
                if not pullups:
                    # Check if another driver exists (push-pull output driving it)
                    if _net_has_driver(ctx, net, ref):
                        continue  # Net is actively driven, pull-up not strictly required

                    # Skip regulators whose EN pin has an internal pull-up
                    # (TI/MPS/Microchip parts list).
                    if _has_internal_en_pullup(ic, pin_name):
                        continue

                    findings.append(make_finding(
                        detector='validate_pullups',
                        rule_id='PU-001',
                        category='signal_integrity',
                        summary=f'{ref} pin {pin_name} ({net}) missing pull-up resistor',
                        description=(
                            f'Pin {pin_name} on {ref} ({part_label(ic)}) is '
                            f'connected to net {net} but has no pull-up resistor. '
                            f'This pin type typically requires an external pull-up '
                            f'to a power rail for correct operation.'
                        ),
                        severity='warning',
                        confidence=pu_confidence,
                        evidence_source=pu_evidence,
                        components=[ref],
                        nets=[net],
                        pins=[{'ref': ref, 'pin': pin_name, 'function': 'open_drain_or_input'}],
                        recommendation=f'Add a 4.7k-10k pull-up resistor from {net} to the appropriate power rail.',
                        fix_params={
                            'type': 'add_component',
                            'components': [{'type': 'resistor', 'value': '10k',
                                            'net_from': net, 'net_to': '<power_rail>'}],
                            'basis': f'Pin {pin_name} is open-drain/input type requiring pull-up',
                        },
                        report_section='Signal Integrity',
                        impact='Pin may float or bus may not function without pull-up',
                        provenance=make_provenance('pu_missing_pullup', 'deterministic'),
                        schema_era='v1.4',
                        source=ctx.source,))
                else:
                    # Check pull-up value range. The top resistor of a divider into an input
                    # sets a threshold with the bottom one; it is not a pull-up to size.
                    pin_type = next((str(np.get('pin_type') or '').split('+')[0]
                                     for np in ctx.nets.get(net, {}).get('pins', [])
                                     if np['component'] == ref and np['pin_number'] == pnum), '')
                    for pu in pullups:
                        if (net, pu['ref']) in divider_tops and pin_type not in _PULLUP_DRIVER_PIN_TYPES:
                            continue
                        # An unfitted pull-up still counts as drawn above; only a fitted one is sized.
                        if not is_fitted(ctx.comp_lookup.get(pu['ref']) or {}):
                            continue
                        if pu['ohms'] is not None:
                            if pu['ohms'] < pu_min:
                                findings.append(make_finding(
                                    detector='validate_pullups',
                                    rule_id='PU-001',
                                    category='signal_integrity',
                                    summary=f'{ref} pin {pin_name}: pull-up {pu["ref"]} value too low ({pu["ohms"]:.0f}R)',
                                    description=(
                                        f'Pull-up {pu["ref"]} on net {net} has value '
                                        f'{pu["ohms"]:.0f} ohms, which is below the typical '
                                        f'minimum of {pu_min} ohms. This draws '
                                        f'excessive current when the output is low.'
                                    ),
                                    severity='info',
                                    confidence=pu_confidence,
                                    evidence_source=pu_evidence,
                                    components=[ref, pu['ref']],
                                    nets=[net],
                                    recommendation=f'Consider increasing {pu["ref"]} to 4.7k-10k.',
                                    provenance=make_provenance('pu_value_check', 'deterministic'),
                                    schema_era='v1.4',
                                    source=ctx.source,))
                            elif pu['ohms'] > pu_max:
                                findings.append(make_finding(
                                    detector='validate_pullups',
                                    rule_id='PU-001',
                                    category='signal_integrity',
                                    summary=f'{ref} pin {pin_name}: pull-up {pu["ref"]} value too high ({pu["ohms"]/1000:.0f}k)',
                                    description=(
                                        f'Pull-up {pu["ref"]} on net {net} has value '
                                        f'{pu["ohms"]/1000:.0f}k ohms, which is above the typical '
                                        f'maximum of {pu_max/1000:.0f}k ohms. The signal '
                                        f'rise time may be too slow for reliable operation.'
                                    ),
                                    severity='info',
                                    confidence=pu_confidence,
                                    evidence_source=pu_evidence,
                                    components=[ref, pu['ref']],
                                    nets=[net],
                                    recommendation=f'Consider decreasing {pu["ref"]} to 4.7k-10k.',
                                    provenance=make_provenance('pu_weak_pullup', 'deterministic'),
                                    schema_era='v1.4',
                                    source=ctx.source,))

            if needs_pulldown:
                pulldowns = _find_pulldowns_on_net(ctx, net, resistor_nets, net_to_resistors)
                if not pulldowns:
                    findings.append(make_finding(
                        detector='validate_pullups',
                        rule_id='PU-001',
                        category='signal_integrity',
                        summary=f'{ref} pin {pin_name} ({net}) missing pull-down resistor',
                        description=(
                            f'Pin {pin_name} on {ref} ({part_label(ic)}) is '
                            f'connected to net {net} but has no pull-down resistor. '
                            f'This pin requires a defined logic level at startup.'
                        ),
                        severity='warning',
                        confidence='heuristic',
                        evidence_source='topology',
                        components=[ref],
                        nets=[net],
                        pins=[{'ref': ref, 'pin': pin_name, 'function': 'mode_select'}],
                        recommendation=f'Add a 10k pull-down resistor from {net} to GND.',
                        fix_params={
                            'type': 'add_component',
                            'components': [{'type': 'resistor', 'value': '10k',
                                            'net_from': net, 'net_to': 'GND'}],
                            'basis': f'Pin {pin_name} is a mode/boot selection pin',
                        },
                        report_section='Signal Integrity',
                        impact='Pin floats at startup, undefined behavior',
                        provenance=make_provenance('pu_missing_pullup', 'deterministic'),
                        schema_era='v1.4',
                        source=ctx.source,))

    return findings


# ---------------------------------------------------------------------------
# VM-001: Cross-domain voltage mismatch
# ---------------------------------------------------------------------------

_VOLTAGE_THRESHOLDS = {
    1.8: (0.4, 1.35, 0.63, 1.17, 2.0),
    2.5: (0.4, 2.0, 0.7, 1.7, 2.75),
    3.3: (0.4, 2.4, 0.8, 2.0, 3.6),
    5.0: (0.5, 4.4, 1.5, 3.5, 5.5),
}


# The supply pin that sets a part's logic levels, by its name without punctuation: IOVDD,
# QSPI_IOVDD, VDDIO, VCCIO3, VCC_IO, DVDD_IO, VDDQ, VCCQ, VIO, VL, VLOGIC, VDRIVE, OVDD, DRVDD;
# on an FPGA also its bank supply VCCO_34 (``_IO_SUPPLY_PIN``). A comparator's VCCO feeds only
# its output stage (ADCMP600): its inputs do not run at that level.
_NON_FPGA_IO_SUPPLY_PIN = re.compile(
    r'[A-Z]*IOV(?:DD|CC)\d*|[A-Z]*V(?:DD|CC)IO\w*|V(?:DD|CC)Q\d*|VIO\d*|VL|VLOGIC|VDRIVE|OVDD|DRVDD')
_IO_SUPPLY_PIN = re.compile(_NON_FPGA_IO_SUPPLY_PIN.pattern + r'|VCCO\d*')
# The two sides of a dual-supply translator; a lone VCCA is an analog supply.
_SIDE_SUPPLY_PIN = re.compile(r'V(?:CC|DD)?([AB])')
# An input that feeds the part's own regulator (VIN, VIN1, VIN_IN, VBAT, VBATT, VUSB, VBUS,
# VSYS, VSUP, VPWR, AVIN, PVIN): a module's I/O runs from the regulated rail, not from it.
_SUPPLY_INPUT_PIN = re.compile(r'V(?:IN|BATT?|USB|BUS|SYS|SUP|PWR)\d*(?:IN)?|[AP]VIN\d*')
# A supply by its name on a symbol that types no power pin: VCC, VDD, AVDD, VDDIO, or a module's
# rail pin named for its voltage (3V3, 5V).
_SUPPLY_PIN_NAME = re.compile(r'(?:[ADP]|IO)?V(?:CC|DD)[A-Z0-9]*|\d+V\d*')
# Any pin named as a supply: the regulator-input and supply spellings above. VOUT is left out:
# a DAC output carries that name.
_SUPPLY_NAMED_PIN = re.compile(_SUPPLY_INPUT_PIN.pattern + '|' + _SUPPLY_PIN_NAME.pattern)
# A status pin named after its supply (VDD_PG, VCC_OK, VDD_EN) is a signal, not a supply.
_SUPPLY_STATUS_TAIL = re.compile(r'(?:[ADP]|IO)?V(?:CC|DD)\w*?(?:PG|PGOOD|GOOD|OK|EN|FLT|FAULT|DET)\d*')


def _compact_pin_name(name: str) -> str:
    return re.sub(r'[^A-Z0-9]', '', (name or '').upper())


def _rail_pins(ctx: AnalysisContext, ref: str) -> list[tuple[str, str, int, float | None]]:
    """``(pin number, compact pin name, rank, voltage)`` for the pins of *ref* that say what
    levels it works at, in pin order.

    Rank 0 is a supply input: a ``power_in`` pin, a pin named as the I/O supply, or any pin
    on a rail when the symbol types no ``power_in`` pin at all (a legacy library types every
    pin input). Rank 1 is the part's own regulated rail (``power_out``): a module's I/O may
    run from it. Rank 2 is another pin of a typed symbol tied to a rail (a strapped input, a
    reference, a feedback pin): not a supply, but a level the part is seen to accept. The
    voltage is None for a rail whose name carries none.

    A supply input named as a regulator input (``_SUPPLY_INPUT_PIN``) is left out when the
    part has another supply or a regulated rail of its own: a Nano's VIN at 12 V is its
    regulator's input, not its I/O level. On a symbol that types no ``power_in`` pin, another
    rail pin counts as a supply only when it is typed ``power_out`` or named as one: a
    strapped enable or a sense pin on a rail is not."""
    rows = []
    typed = False
    for num, (net, info) in ctx.ref_pins.get(ref, {}).items():
        meta = next((p for p in (info or {}).get('pins', [])
                     if p.get('component') == ref and p.get('pin_number') == num), {})
        ptype = str(meta.get('pin_type') or '').split('+')[0]
        typed = typed or ptype == 'power_in'
        if net and not ctx.is_ground(net):
            rows.append((num, _compact_pin_name(meta.get('pin_name')), ptype, net))
    out = []
    regulator_inputs = set()
    other_supply = False
    for num, name, ptype, net in rows:
        rail = ctx.is_power_net(net)
        if not typed or ptype == 'power_in' or _IO_SUPPLY_PIN.fullmatch(name):
            rank = 0
        else:
            rank = 1 if ptype == 'power_out' else 2
        if not rail and (rank or not typed):
            continue
        if rank == 0 and _SUPPLY_INPUT_PIN.fullmatch(name):
            regulator_inputs.add(num)
        elif rank < 2 and rail and (typed or ptype == 'power_out' or _IO_SUPPLY_PIN.fullmatch(name)
                                    or _SUPPLY_PIN_NAME.fullmatch(name)):
            other_supply = True
        # A rail known only by its pins is often a core or PLL supply: no voltage from it.
        v = (ctx.rail_voltage_or(net, parse_voltage_from_net_name)
             if rail and net not in ctx.topology_rails else None)
        out.append((num, name, rank, v))
    if other_supply and regulator_inputs:
        out = [r for r in out if r[0] not in regulator_inputs]
    return out


def _logic_levels(rows: list[tuple[str, str, int, float | None]],
                  io_pin: re.Pattern = _IO_SUPPLY_PIN) -> tuple[tuple[float, ...], frozenset]:
    """``(levels, accepted)`` for a group of ``_rail_pins`` rows.

    *levels* are the voltages the group's pins are judged at, in pin order: those of the
    supplies named as the I/O supply (*io_pin*, or both sides of a translator),
    else of every supply input and of the part's own regulated rail. Empty when an I/O
    supply sits on a rail of unknown voltage, or when no positive voltage is known: a
    negative rail sets no logic level. *accepted* adds the other positive voltages the
    part touches; a peer at one of them is not a crossing."""
    io = [r for r in rows if io_pin.fullmatch(r[1])]
    if not io:
        sides = {m.group(1) for r in rows if r[2] == 0 and (m := _SIDE_SUPPLY_PIN.fullmatch(r[1]))}
        if sides == {'A', 'B'}:
            io = [r for r in rows if r[2] == 0 and _SIDE_SUPPLY_PIN.fullmatch(r[1])]
    if any(r[3] is None for r in io):
        return (), frozenset()
    levels: list[float] = []
    for r in io or [r for r in rows if r[2] == 0] + [r for r in rows if r[2] == 1]:
        if r[3] is not None and r[3] > 0 and r[3] not in levels:
            levels.append(r[3])
    if not levels:
        return (), frozenset()
    return tuple(levels), frozenset(r[3] for r in rows if r[3] is not None and r[3] > 0)


# FPGA and CPLD part numbers, for a symbol whose library and Value name no FPGA. Each family
# powers its I/O banks from VCCO or VCCIO:
#   gw[125][an]  Gowin GW1N series Data Sheet DS100-1.8E, 3.3.1 I/O Buffer, p. 13
#   xc           Xilinx 7 Series FPGAs Data Sheet: Overview DS180 v2.6.1, Input/Output, p. 10
#   lfe          Lattice ECP5 and ECP5-5G Data Sheet FPGA-DS-02012-3.4, 4.1 Signal Descriptions, p. 93
#   lcmxo        Lattice MachXO2 Data Sheet FPGA-DS-02056-4.3, Table 4.1 Signal Descriptions, p. 85
#   ice40        Lattice iCE40 UltraPlus Data Sheet FPGA-DS-02008-2.4, 5.1 Signal Descriptions, p. 40
#   lc4          Lattice ispMACH 4000V/B/C/Z Data Sheet FPGA-DS-02091 rev. 23.6, Signal Descriptions, p. 43
#   ep           Altera Cyclone IV Device Datasheet CYIV-53001-2.1, Table 1-1, p. 1-2
#   10m          Intel MAX 10 FPGA Device Datasheet 683794 (2022.10.31), Table 2, p. 4
_FPGA_PN = re.compile(r'(?<![a-z0-9])(?:gw[125][an]|xc(?:\d|ku|vu|zu)|lfe\d|lcmxo|ice40|lc4\d|ep\d|10m\d)')


def _is_fpga(comp: dict) -> bool:
    if classify_ic_function(comp.get('lib_id') or '', comp.get('value') or '',
                            comp.get('description') or '') == 'fpga':
        return True
    text = ' '.join(str(comp.get(k) or '') for k in ('lib_id', 'value', 'mpn')).lower()
    return bool(_FPGA_PN.search(text))


# Development boards whose I/O runs at a fixed level, whatever rail feeds their VIN:
#   Teensy 3.x / 4.x / LC 3.3 V   PJRC product pages (pjrc.com/store/teensy41.html, teensy40, teensy36,
#                                 teensylc): "The pins are not 5V tolerant"
#   Pico, Pico W 3.3 V            Raspberry Pi Pico Datasheet, release 22 (build d9d02bdfeecd),
#                                 1. About Raspberry Pi Pico, p. 3: "Pico IO voltage is fixed at 3.3 V"
#   RP2040-Zero 3.3 V             Waveshare RP2040-Zero schematic (RP2040_Zero.pdf): IOVDD on 3V3 (RT9013-33)
#   Arduino UNO 5 V               Arduino UNO R3 User Manual A000066 rev. 5, 5.1 JANALOG, p. 10: IOREF
#                                 "Reference for digital logic V - connected to 5V"
#   Arduino Mega 5 V              Arduino Mega 2560 Rev3 User Manual A000067 rev. 4, 5.1 Analog, p. 10: the same IOREF row
#   Arduino Nano 5 V              Arduino Nano User Manual A000005 rev. 5, 3.2 Processor, p. 7: "UART TTL (5V)"
#   Arduino Nano Every 5 V        Arduino Nano Every User Manual ABX00028 rev. 4, 1 The Board, p. 4: "5V compatible"
#   Arduino Leonardo, Micro 5 V   Arduino docs, Leonardo and Micro Tech Specs: "I/O Voltage: 5V"
# The Pro Micro ships in 5 V and 3.3 V builds, the Nano ESP32 and Nano Matter run at 3.3 V: none is a row.
_MODULE_IO_LEVELS = (
    (re.compile(r'(?<![a-z0-9])teensy[ _-]?(?:3|4|lc)', re.I), 3.3),
    (re.compile(r'pico(?:[ _-]?w)?$|^rp2040[ _-]?zero', re.I), 3.3),
    (re.compile(r'arduino[ _-]?(?:nano(?:[ _-]?(?:v[23](?:\.x)?|every))?(?![ _-]?[a-z0-9])|uno|mega|leonardo'
                r'|micro(?![a-z0-9]))', re.I), 5.0),
)
# Teensy 3.1, 3.2 and 3.5 digital pins take 5 V: PJRC "Teensy 3.2 & 3.1: New Features"
# (pjrc.com/teensy/teensy31.html): "All digital pins are 5 volt tolerant on Teensy 3.2 & 3.1";
# pjrc.com/store/teensy35.html: "The pins are 5V tolerant".
_MODULE_5V_TOLERANT = re.compile(r'(?<![a-z0-9])teensy[ _-]?3[ ._-]?[125](?![0-9])', re.I)


def _module_io_level(comp: dict) -> float | None:
    """The I/O level of a board ``_MODULE_IO_LEVELS`` names, or None. The Value names the board,
    else the symbol: another board drawn on the UNO symbol is not an UNO."""
    name = (comp.get('value') or '').strip() or symbol_name(comp.get('lib_id') or '').strip()
    for pat, level in _MODULE_IO_LEVELS:
        if pat.search(name):
            return level
    return None


def _ic_logic_domains(ctx: AnalysisContext, ref: str):
    """``(levels, accepted, by_pin, from_config)`` for IC *ref* (see ``_logic_levels``).

    *by_pin* maps the pins of a unit that carries its own I/O supply pins (an FPGA bank
    drawn as a unit) to that unit's ``(levels, accepted)``; a placement with no unit number
    reads as unit 1 (its pins and the shared ones) but is no bank. *from_config* is True when a project-config override
    sets a voltage."""
    pins = ctx.ref_pins.get(ref, {})
    # A supply on an ignored rail has an unknown voltage; the IC's other supply does not
    # stand in for it.
    if any(net and ctx.is_power_net(net) and not ctx.is_ground(net) and ctx.rail_ignored(net)
           for net, _ in pins.values() if net not in ctx.topology_rails):
        return (), frozenset(), {}, False

    comp = ctx.comp_lookup.get(ref, {})
    mpn = comp.get('mpn') or comp.get('value', '')
    feat = get_regulator_features(mpn, project_dir=ctx.project_dir) if mpn else None
    if feat and not feat.get('quality', {}).get('trusted', True):
        feat = None   # deterministic detectors ignore untrusted extractions
    if feat and feat.get('vin_pin'):
        vin_pin = str(feat['vin_pin'])
        for pnum, (net, _) in pins.items():
            if (str(pnum) == vin_pin and net and net not in ctx.topology_rails
                    and ctx.is_power_net(net) and not ctx.is_ground(net)):
                v = ctx.rail_voltage_or(net, parse_voltage_from_net_name)
                if v is not None:
                    return (abs(v),), frozenset((abs(v),)), {}, ctx.config_rail_voltage(net) is not None

    rows = _rail_pins(ctx, ref)
    from_config = any(net and ctx.config_rail_voltage(net) is not None for net, _ in pins.values())
    io_pin = _IO_SUPPLY_PIN if _is_fpga(comp) else _NON_FPGA_IO_SUPPLY_PIN
    levels, accepted = _logic_levels(rows, io_pin)
    module = _module_io_level(comp)
    if module is not None and levels:
        # The board's own rails (its 5V / 3V3 pins) set its I/O when one of them is at the
        # table's level or none has a known voltage; a VIN / VBUS / VSYS input never does.
        own = {r[3] for r in rows if r[2] < 2 and r[3] and r[3] > 0 and not _SUPPLY_INPUT_PIN.fullmatch(r[1])}
        if not own or module in own:
            tolerant = 5.0 if _MODULE_5V_TOLERANT.search(
                ' '.join([symbol_name(comp.get('lib_id') or ''), comp.get('value') or ''])) else module
            return (module,), frozenset((module, tolerant)), {}, from_config
    by_pin: dict[str, tuple] = {}
    units: dict = {}
    for c in ctx.components:
        if c.get('reference') == ref and c.get('unit') is not None and c.get('_unit_pins'):
            units.setdefault(c['unit'], set()).update(c['_unit_pins'])
    if len(units) > 1:
        shared = set.intersection(*units.values())
        supply_nums = {r[0] for r in rows if r[2] < 2}
        for unit in units.values():
            own = unit - shared
            own_rows = [r for r in rows if r[0] in own]
            if any(io_pin.fullmatch(r[1]) for r in own_rows):
                unit_domain = _logic_levels(own_rows, io_pin)
                for num in own - supply_nums:
                    by_pin[num] = unit_domain
    return levels, accepted, by_pin, from_config


def _estimate_rail_voltage_for_ic(ctx: AnalysisContext, ref: str) -> float | None:
    """The first logic-level voltage of IC *ref* (``_ic_logic_domains``), or None."""
    levels = _ic_logic_domains(ctx, ref)[0]
    return levels[0] if levels else None


def _closest_threshold(voltage: float) -> tuple:
    if voltage is None:
        return None
    best = None
    best_dist = float('inf')
    for v, thresh in _VOLTAGE_THRESHOLDS.items():
        dist = abs(v - voltage)
        if dist < best_dist:
            best_dist = dist
            best = thresh
    return best


# Upper-cased pin names of a regulator's enable input and of its open-drain power-good output
# (the pull-up, not the regulator's supply, sets the power-good level).
_EN_PIN_PATTERNS = ('EN', 'ENABLE', 'CE', 'SHDN', 'NSHDN', 'ON', 'ON_OFF', 'RUN')
_PG_PIN_PATTERNS = ('PG', 'PGOOD', 'PWRGD', 'NPG')

# Converter modules and buck ICs by part number, whose enable takes a logic level whatever
# their VIN: Murata MYMGK (MYMGK00504ERSR datasheet A07, pin description and absolute maximum
# ratings: ON/OFF -0.3 to 6.3 V); ADI MAX42410 / MAX42411 (19-101749 Rev 1, absolute maximum
# ratings: EN to PGND -0.3 to +42 V, "High-Voltage Compatible Enable Input"); MPS MPM modules.
_POWER_MODULE_PN = re.compile(r'(?<![A-Z0-9])(?:MYMGK|MPM\d|MAX4241[01])')


def _is_regulator_like(ctx: AnalysisContext, ref: str) -> bool:
    """A part the regulator detector reported, a regulator-family part or a power module by
    its value or MPN, or one typed power_regulator. A load switch counts too (by family or by
    its text): its enable is a logic input rated independently of its VIN."""
    if ref in ctx.regulator_refs:
        return True
    comp = ctx.comp_lookup.get(ref, {})
    val_mpn = ((comp.get('mpn') or '') + ' ' + (comp.get('value') or '')).upper()
    if comp.get('type') == 'power_regulator' or any(pfx in val_mpn for pfx in (
            'TPS6', 'TPS5', 'LM25', 'LM33', 'LM317', 'AP21', 'AMS11',
            'MP23', 'MP15', 'XL40', 'RT8', 'SY8', 'MIC29', 'NCP',
            'LDO', 'BOOST', 'BUCK', 'REG')):
        return True
    if _POWER_MODULE_PN.search(val_mpn):
        return True
    symbol = symbol_name(comp.get('lib_id') or '')
    return (is_load_switch_part(comp.get('value') or '', symbol, comp.get('mpn') or '')
            or names_load_switch((val_mpn + ' ' + symbol).lower() + ' ' + (comp.get('description') or '')))


def _en_name(name: str) -> bool:
    """An enable pin name (``_EN_PIN_PATTERNS``): the bare name, the name with ``/`` read as
    ``_`` (ON/OFF), or one of its ``/`` parts (EN/UVLO, EN/SYNC)."""
    n = _bare_pin_name(name)
    return (n in _EN_PIN_PATTERNS or n.replace('/', '_') in _EN_PIN_PATTERNS
            or any(_bare_pin_name(t) in _EN_PIN_PATTERNS for t in n.split('/')))


_SSR_WORDS = re.compile(r'solid.?state.?relay|photo.?relay|photo.?mos|\bssr\b', re.I)


def _ref_or_ssr(comp: dict) -> bool:
    """A voltage reference (its output sits at the reference voltage, not its supply's level) or
    a solid-state relay / photorelay (its input is an LED driven by current)."""
    lib = (comp.get('lib_id') or '').lower()
    lib_part = lib.split(':')[-1]
    if any(kw in (comp.get('value') or '').lower() + ' ' + lib_part for kw in _VREF_IC_KEYWORDS):
        return True
    text = ' '.join(str(comp.get(k) or '') for k in ('value', 'description', 'keywords'))
    return lib.startswith('relay_solidstate:') or bool(_SSR_WORDS.search(text + ' ' + lib_part))


def _en_endpoint_compatible(ctx: AnalysisContext, p: dict, net_name: str, v_min: float) -> bool:
    """True when pin *p* on *net_name* is a regulator enable input that tolerates a net
    whose lowest domain is *v_min*: by the datasheet EN threshold when one is extracted,
    else by an EN-named pin on a regulator-family part."""
    comp = ctx.comp_lookup.get(p['ref'], {})
    p_mpn = comp.get('mpn') or comp.get('value', '')
    ds_feat = get_regulator_features(p_mpn, project_dir=ctx.project_dir) if p_mpn else None
    if ds_feat and not ds_feat.get('quality', {}).get('trusted', True):
        ds_feat = None   # deterministic detectors ignore untrusted extractions
    if ds_feat and ds_feat.get('en_pin'):
        for pnum, (net, _) in ctx.ref_pins.get(p['ref'], {}).items():
            if net == net_name and str(pnum) == str(ds_feat['en_pin']):
                en_ih = ds_feat.get('en_v_ih_max')
                if en_ih is not None:
                    return v_min >= 2 * en_ih
                break
    if _is_regulator_like(ctx, p['ref']):
        return _en_name(p.get('pin'))   # ~{SHDN}, ~EN, /SHDN, ON/OFF, EN/UVLO
    return False


# Data-pair prefixes seen on USB and Ethernet pairs (LsD+, TD+, RD+, UD+, U1D+, XUD+, DBGD+);
# a word that merely ends in D (HOLD, MOD, AVDD, SDD) is not one.
_DATA_PAIR_NAME = re.compile(r"(?:^|[^A-Z0-9])(?:LS|[TRQIDU]|U\d|XU|IU|UC|DBG)?D[+-]$")


def _is_usb_dp_dm(net_name: str, nets) -> bool:
    name = net_name.upper()
    if is_usb_data_net_name(name):
        return not is_usb_signal_net_name(name)
    # A D+ / D- pair under another name (LsD+ / LsD-, TD+ / TD-) is differential data too;
    # a lone HOLD- or SPEED- is a logic signal.
    if _DATA_PAIR_NAME.search(name):
        return (net_name[:-1] + ("-" if net_name.endswith("+") else "+")) in nets
    return False


# Charger status outputs are open-drain by convention (STAT, CHG, CHRG); a power-good pin
# is when the part is a regulator or a charger, and so is a charger's STDBY.
_OD_STATUS_NAMES = frozenset({'STAT', 'STAT1', 'STAT2', 'CHG', 'CHRG'})
# A fault flag is open-drain only when its net has a pull-up: a push-pull one needs none.
_OD_WITH_PULL_UP_NAMES = frozenset({'FAULT', 'FLT'})


# MCP73831 STAT is a tri-state logic output that drives high to VDD (Microchip MCP73831/2,
# DS20001984H, section 3.3 and Table 5-1); the MCP73832 variant is open-drain.
_TRISTATE_STAT_PARTS = re.compile(r'mcp73831(?![0-9])', re.IGNORECASE)


def _is_tristate_status(ctx: AnalysisContext, ref: str, name: str) -> bool:
    comp = ctx.comp_lookup.get(ref, {})
    text = ' '.join(str(comp.get(k) or '') for k in ('value', 'mpn'))
    return name in _OD_STATUS_NAMES and bool(_TRISTATE_STAT_PARTS.search(text))


def _bare_pin_name(name: str) -> str:
    """Upper-cased pin name without an active-low marker (~{PG}, nPG, NSTAT)."""
    n = re.sub(r'^~\{(.*)\}$', r'\1', (name or '').upper().strip()).lstrip('~/')
    if n.startswith('N') and (n[1:] in _OD_STATUS_NAMES or n[1:] in _PG_PIN_PATTERNS
                              or n[1:] in _OD_WITH_PULL_UP_NAMES or n[1:] == 'STDBY'):
        return n[1:]
    return n


# Logic-output optocouplers whose output is an open collector. One data sheet per family:
#   6N135 / 6N136: Lite-On 6N135 / 6N136 (Jan. 2009), p. 8 output collector voltage VO, p. 10 load RL.
#   6N137, HCPL-0600 / 0601 / 0611 / 0630 / 0631 / 0661 / 2601 / 2611 / 2630 / 2631 / 4661:
#       Broadcom 6N137 / HCPL-26xx / 06xx data sheet, p. 1 "output of the detector IC is an open collector".
#   6N138 / 6N139, HCPL-2730 / 2731: onsemi HCPL2731M/D (Oct. 2022, Rev. 2), pp. 5-6 load RL on VO,
#       "saturation voltage of output transistor".
#   H11L1 / H11L2 / H11L3: onsemi H11L3M/D (Sept. 2024, Rev. 4), p. 1 "open-collector output".
_OPTO_LOGIC_PN = re.compile(
    r'(?<![A-Z0-9])(?:6N13[5-9]|HCPL-?(?:0600|0601|0611|0630|0631|0661|2601|2611|2630|2631|2730|2731|4661)'
    r'|H11L[0-9])(?![0-9])', re.IGNORECASE)
_OPTO_OUTPUT_PIN = re.compile(r'V?O(?:UT)?[0-9]?')


def _is_open_drain_endpoint(ctx: AnalysisContext, p: dict, net_name: str | None = None) -> bool:
    """An open-collector / open-drain output: by pin type, a logic optocoupler's output,
    a charger status pin by name, a power-good pin on a regulator or a charger, or a fault
    flag with a pull-up on *net_name*."""
    name = _bare_pin_name(p.get('pin'))
    if _is_tristate_status(ctx, p['ref'], name):
        return False   # MCP73831 STAT drives high to its supply, whatever the symbol types
    if p.get('pin_type') == 'open_collector':
        return True
    if _OPTO_OUTPUT_PIN.fullmatch(name) and _OPTO_LOGIC_PN.search(' '.join(
            str(ctx.comp_lookup.get(p['ref'], {}).get(k) or '') for k in ('value', 'lib_id'))):
        return True
    if p.get('pin_type') == 'tri_state':
        return False
    if name in _OD_STATUS_NAMES:
        return True
    if p['ref'] in ctx.charger_refs and (name in _PG_PIN_PATTERNS or name == 'STDBY'):
        return True
    if name in _OD_WITH_PULL_UP_NAMES:
        return (p.get('pin_type') != 'input' and net_name is not None
                and _pull_up_voltage(ctx, net_name) is not None)
    return name in _PG_PIN_PATTERNS and _is_regulator_like(ctx, p['ref'])


def _pull_up_voltage(ctx: AnalysisContext, net_name: str) -> float | None:
    """The highest rail a resistor on *net_name* ties it to, or None."""
    return max((v for v in _pull_up_rails(ctx, net_name).values() if v is not None), default=None)


def _pull_level(ctx: AnalysisContext, net_name: str) -> float | None:
    """The level the resistors to rails and to ground hold *net_name* at (Thevenin), when
    each has a value and a known rail; otherwise the pull-up rail (``_pull_up_voltage``)."""
    v_pu = _pull_up_voltage(ctx, net_name)
    if v_pu is None:
        return None
    conductance = current = 0.0
    for q in ctx.nets.get(net_name, {}).get('pins', []):
        comp = ctx.comp_lookup.get(q['component'], {})
        if comp.get('type') != 'resistor' or not is_fitted(comp):
            continue
        n1, n2 = ctx.get_two_pin_nets(q['component'])
        other = n2 if n1 == net_name else n1
        if not other or other == net_name:
            continue
        if ctx.is_ground(other):
            v = 0.0
        elif ctx.is_power_net(other):
            v = ctx.rail_voltage_or(other, parse_voltage_from_net_name)
            if v is None:
                return v_pu
        else:
            continue
        r = ctx.parsed_values.get(q['component'])
        if not r or r <= 0:
            return v_pu
        conductance += 1.0 / r
        current += v / r
    if not conductance:
        return v_pu
    return round(current / conductance, 2)


def _pull_up_rails(ctx: AnalysisContext, net_name: str) -> dict[str, float | None]:
    """The rails a resistor on *net_name* ties it to, with their voltages (None when
    unknown); a rail at or below 0 V is no pull-up."""
    rails: dict[str, float | None] = {}
    for q in ctx.nets.get(net_name, {}).get('pins', []):
        comp = ctx.comp_lookup.get(q['component'], {})
        if comp.get('type') != 'resistor':
            continue
        n1, n2 = ctx.get_two_pin_nets(q['component'])
        other = n2 if n1 == net_name else n1
        if not other or other == net_name or not ctx.is_power_net(other) or ctx.is_ground(other):
            continue
        v = ctx.rail_voltage_or(other, parse_voltage_from_net_name)
        if v is None or v > 0:
            rails[other] = v
    return rails


# Pin types that can drive a net; a symbol with none of them does not tell its inputs from
# its outputs (many hand-drawn and converted symbols type every pin input).
_DRIVING_PIN_TYPES = frozenset({'output', 'bidirectional', 'tri_state', 'open_collector', 'open_emitter'})


# Serial data outputs of switch parts with a digital interface (ADG715, ADG1414, MAX14662).
_SERIAL_OUT_PIN = re.compile(r'(?:SDO|DOUT|MISO|SDA)\d*$')


def _refs_typing_power_in(ctx: AnalysisContext) -> set[str]:
    """Parts whose symbol types at least one pin as a power input."""
    return {p['component'] for info in ctx.nets.values() for p in info.get('pins', [])
            if str(p.get('pin_type') or '').split('+')[0] == 'power_in'}


def _refs_typing_outputs(ctx: AnalysisContext) -> set[str]:
    """Parts whose symbol types at least one pin as an output of some kind."""
    return {p['component'] for info in ctx.nets.values() for p in info.get('pins', [])
            if p.get('pin_type') in _DRIVING_PIN_TYPES}


def _levels_cross(v_a: float, v_b: float) -> bool:
    """True when an output at the higher of two logic levels overdrives or under-drives
    an input at the lower one (the VM-001 test)."""
    v_high, v_low = max(v_a, v_b), min(v_a, v_b)
    if v_high == v_low:
        return False
    low = _closest_threshold(v_low)
    return v_high > low[4] or _closest_threshold(v_high)[1] < low[3]


def _settle_endpoint_voltages(endpoints: list[dict]) -> None:
    """Set the voltage each endpoint is judged at when a part accepts several levels.

    If each part can take one of its accepted levels so that no two parts cross, the net
    is at those levels (its own logic levels first). Otherwise a part with several logic
    levels is judged at the one that crosses the fewest other parts."""
    parts: dict[str, list[dict]] = {}
    for p in endpoints:
        parts.setdefault(p['ref'], []).append(p)
    options = []
    for group in parts.values():
        common = frozenset.intersection(*(p['accepted'] for p in group)) or group[0]['accepted']
        first = [v for v in group[0]['levels'] if v in common]
        options.append(first + sorted(common - set(first), reverse=True))
    if all(len(o) == 1 for o in options):
        return
    combos = 1
    for o in options:
        combos *= len(o)
    if combos <= 256:
        for pick in itertools.product(*options):
            if not any(_levels_cross(a, b) for a, b in itertools.combinations(pick, 2)):
                for group, v in zip(parts.values(), pick):
                    for p in group:
                        p['voltage'] = v
                return
    for p in endpoints:
        others = [q['voltage'] for q in endpoints if q['ref'] != p['ref']]
        if len(p['levels']) > 1 and others:
            # The level that crosses the fewest other parts; the first one on a tie.
            p['voltage'] = min(p['levels'], key=lambda v: sum(_levels_cross(v, o) for o in others))


# The guaranteed input-high level VIH by logic family, at the input's own supply. One data
# sheet per family (VIH row of the table named):
#   74HC, 0.7 x VCC (1.5 / 3.15 / 4.2 V at 2 / 4.5 / 6 V): TI SN74HC04 Hex Inverters, SCLS078H,
#     6.3 Recommended Operating Conditions.
#   74AHC, 0.7 x VCC (1.5 / 2.1 / 3.85 V at 2 / 3 / 5.5 V): TI SN74AHC04 Hex Inverters, SCLS231P,
#     Recommended Operating Conditions.
#   74AC, 0.7 x VCC (2.1 / 3.15 / 3.85 V at 3 / 4.5 / 5.5 V): TI SN74AC04 Hex Inverters, SCAS519G,
#     Recommended Operating Conditions.
#   74VHC, VCC x 0.7 from 3.0 to 5.5 V: onsemi MC74VHC04 Hex Inverter, MC74VHC04/D Rev. 9,
#     DC Electrical Characteristics.
#   74LV (the LV-A parts, not the LV1T translators), VCC x 0.7: TI SN74LV04A Hex Inverters, SCLS388K,
#     Recommended Operating Conditions.
#   74LVC, 0.7 x VCC at 4.5 to 5.5 V: TI SN74LVC1G125 Single Bus Buffer Gate, SCES223U,
#     5.3 Recommended Operating Conditions.
#   74HCT / 74AHCT / 74ACT / 74VHCT (TTL-level inputs), 2 V: TI SN74HCT04 Hex Inverters, SCLS042F,
#     Recommended Operating Conditions (TI SN74AHCT04, SCLS232R, the same).
#   CD4000B / HEF4000B / MC14000B, 3.5 / 7 / 11 V at 5 / 10 / 15 V: TI CD4013B CMOS Dual D-Type
#     Flip-Flop, SCHS023E, Electrical Characteristics VIHmin (TI CD4051B, SCHS047O, 5.5 Electrical
#     Characteristics, the same on the control inputs; onsemi MC14013B/D Rev. 11, the same).
# MC14504 and CD40109 are level shifters. A Toshiba TC4xxx is a 4000-series part only with a
# B / UB suffix (TC4013BP); the TC4427 is a gate driver.
_VIH_CMOS = re.compile(r'74(?:HC|AHC|AC|VHC)(?!T)(?:U|\d|[12]G)|74LV(?!1T)\d|74LVC(?:\d|[123]G)', re.I)
_VIH_TTL = re.compile(r'74(?:HCT|AHCT|ACT|VHCT)', re.I)
_VIH_4000 = re.compile(r'(?<![A-Z0-9])(?:(?:CD|HEF|MC1|NTE)4(?!504|0109)[0-5]\d{2,3}|TC4[0-5]\d{2,3}U?B)', re.I)
_VIH_4000_BARE = re.compile(r'4(?!504$|0109$)[0-5]\d{2,3}[A-Z]?$', re.I)
# An LVC Schmitt single gate reads high above its positive-going threshold VT+, whose maximum is
# below 0.7 x VCC.
# VT+ max 1.16 / 1.56 / 1.92 / 2.74 / 3.33 V at 1.65 / 2.3 / 3 / 4.5 / 5.5 V, the highest of these
# sheets at each VCC (Electrical Characteristics; at 3 V the 1G17 gives 1.92 V, the others 1.87 V):
#   TI SN74LVC1G14, SCES218AA; SN74LVC1G17, SCES351Y; SN74LVC1G57, SCES414Q;
#   SN74LVC1G58, SCES415O; SN74LVC1G97, SCES416O; SN74LVC1G98, SCES417M.
# Not in this row: the SN74LVC1G99 (SCES609G, 2.84 / 3.43 V at 4.5 / 5.5 V) and the 2G / 3G
# Schmitt parts (SN74LVC2G17, SCES381O; SN74LVC2G14, SCES200P: 3.1 / 3.7 V).
_VT_LVC_SCHMITT = re.compile(r'74LVC1G(?:14|17|57|58|97|98)(?!\d)', re.I)
_VT_LVC_SCHMITT_POINTS = ((1.65, 1.16), (2.3, 1.56), (3.0, 1.92), (4.5, 2.74), (5.5, 3.33))
# The logic inputs (address, inhibit, enable, select) of each analog-switch family, by the pin
# names its data sheets use; the channel pins pass the level they are given. A switch of no
# family here has no pin read as a logic input: one name is a select on one family and a channel
# on another (S1 is a source of the ADG1408, A the common of a 74LVC1G3157).
#   CD4051B / CD4052B / CD4053B: A, B, C, INH (TI SCHS047O, revised May 2026, Tables 4-1 to 4-3,
#     pages 3-4); KiCad's CD4053B symbol names the selects (pins 11 / 10 / 9) S1-S3.
#   74HC(T)4051 / 4052 / 4053: S0-S2, E (TI SCHS122O, revised January 2026, Tables 4-1 to 4-3,
#     pages 3-5); 74HC(T)4067: S0-S3, E (TI SCHS209D, revised December 2024, pin functions,
#     page 3).
#   ADG / TMUX: IN (ADI ADG419 Rev. B, Table 4, page 6), IN1-IN4 (ADI ADG441 / ADG442 / ADG444
#     Rev. B, Table 5, page 6), EN and A0-A2 (ADI ADG1408 / ADG1409 Rev. D, Table 8, page 10;
#     TI TMUX1108 SCDS388B, revised February 2024, Table 5-1, page 3).
_SWITCH_CONTROL_PINS = (
    (re.compile(r'CD405[123]', re.I), frozenset({'A', 'B', 'C', 'INH', 'S1', 'S2', 'S3'})),
    (re.compile(r'74HCT?(?:405[123]|4067)', re.I), frozenset({'S0', 'S1', 'S2', 'S3', 'E'})),
    (re.compile(r'ADG|TMUX', re.I), frozenset({'IN', 'IN1', 'IN2', 'IN3', 'IN4', 'EN', 'A0', 'A1', 'A2'})),
)


def _interpolate(points: tuple, v: float) -> float:
    """*v* read off the piecewise-linear *points* ``((v, t), ...)``, held at the end values
    outside them."""
    if v <= points[0][0]:
        return points[0][1]
    for (v0, t0), (v1, t1) in zip(points, points[1:]):
        if v <= v1:
            return round(t0 + (t1 - t0) * (v - v0) / (v1 - v0), 2)
    return points[-1][1]


def _family_vih(comp: dict, v: float) -> float | None:
    """The VIH of *comp*'s logic family at its supply *v*, or None when the family is not in
    the table. A bare 4000-series number (4017) counts only under a 4xxx library or none."""
    text = ' '.join([comp.get('value') or '', comp.get('mpn') or '', symbol_name(comp.get('lib_id') or '')])
    if _VIH_TTL.search(text):
        return 2.0
    if _VT_LVC_SCHMITT.search(text):
        return _interpolate(_VT_LVC_SCHMITT_POINTS, v)
    if _VIH_CMOS.search(text):
        return round(0.7 * v, 2)
    lib = comp.get('lib_id') or ''
    nick = lib.split(':')[0].lower() if ':' in lib else ''
    if _VIH_4000.search(text) or ((not nick or nick.startswith('4xxx'))
                                  and _VIH_4000_BARE.match((comp.get('value') or '').strip())):
        if v <= 5.0:
            return round(0.7 * v, 2)
        return _interpolate(((5.0, 3.5), (10.0, 7.0), (15.0, 11.0)), v)
    return None


def _switch_control_pin(ctx: AnalysisContext, ref: str, pin: str | None) -> bool:
    """Whether *pin* of the analog switch *ref* is a logic input of its family. A control-set
    name with numbered siblings on the same part names a channel common: KiCad's CD4053B calls
    its commons A / B / C, beside the channels A0 / A1 and the selects S1-S3."""
    comp = ctx.comp_lookup.get(ref, {})
    text = ' '.join([comp.get('value') or '', comp.get('mpn') or '', symbol_name(comp.get('lib_id') or '')])
    name = _bare_pin_name(pin)
    if not any(name in names and family.search(text) for family, names in _SWITCH_CONTROL_PINS):
        return False
    sibling = re.compile(re.escape(name) + r'\d+')
    for num, (_, info) in ctx.ref_pins.get(ref, {}).items():
        for q in (info or {}).get('pins', []):
            if (q.get('component') == ref and q.get('pin_number') == num
                    and sibling.fullmatch(_bare_pin_name(q.get('pin_name')))):
                return False
    return True


def validate_voltage_levels(ctx: AnalysisContext, level_shifters: list[dict] | None = None,
                            protection_devices: list[dict] | None = None) -> list[dict]:
    """VM-001: Detect signal nets crossing power domain boundaries without level shifting."""
    findings: list[dict] = []
    cache_dir = getattr(ctx, 'cache_dir', None)

    ic_domains: dict[str, tuple] = {}
    config_voltage_ics: set[str] = set()
    for ic in get_unique_ics(ctx):
        if not is_fitted(ic):
            continue
        levels, accepted, by_pin, from_config = _ic_logic_domains(ctx, ic['reference'])
        if levels or any(d[0] for d in by_pin.values()):
            ic_domains[ic['reference']] = ((levels, accepted), by_pin)
            if ctx.rail_overrides and from_config:
                config_voltage_ics.add(ic['reference'])
            # Lookup probe (informational; the rail estimate is not yet checked
            # against facts.base.recommended_operating.VDD).
            mpn = ic.get('mpn') or ic.get('value') or ''
            facts = get_facts(mpn, cache_dir=cache_dir, diagnostics=getattr(ctx, "diagnostics", None)) if mpn else None
            # facts probe is informational — confidence stays heuristic regardless.

    # An ESD array clamps the lines it sits on and drives none; it is no logic endpoint (the
    # cross-domain pass leaves it out the same way).
    esd_arrays = {pd['ref'] for pd in protection_devices or () if pd.get('type') == 'esd_ic'}
    ic_domains = {ref: d for ref, d in ic_domains.items() if ref not in esd_arrays}

    shifted_nets: set[str] = set()
    # A single-supply SN74LVC / SN74AVC buffer has tolerant inputs: its nets are not judged.
    for ic in get_unique_ics(ctx):
        if is_single_supply_lvc(ctx, ic):
            for net, _ in ctx.ref_pins.get(ic['reference'], {}).values():
                if net and not ctx.is_power_net(net) and not ctx.is_ground(net):
                    shifted_nets.add(net)
    if level_shifters:
        for ls in level_shifters:
            for net in ls.get('shifted_nets', []):
                shifted_nets.add(net)
            ref = ls.get('reference', ls.get('ref', ''))
            for pnum, (net, _) in ctx.ref_pins.get(ref, {}).items():
                if net and not ctx.is_power_net(net) and not ctx.is_ground(net):
                    shifted_nets.add(net)

    checked_nets: set[str] = set()
    typed_refs = _refs_typing_outputs(ctx)
    power_typed_refs = _refs_typing_power_in(ctx)

    switch_refs: dict[str, bool] = {}

    def is_analog_switch(ref):
        if ref not in switch_refs:
            comp = ctx.comp_lookup.get(ref, {})
            switch_refs[ref] = names_analog_switch(
                comp.get('value', ''), comp.get('mpn', ''), symbol_name(comp.get('lib_id') or ''))
        return switch_refs[ref]

    def cannot_drive(p):
        """A pin that puts no level of its own on the net: an input of a symbol that types its
        outputs (no output stage), or a channel of an analog switch, which passes the level it
        is given. A switch's serial data output does drive."""
        if is_analog_switch(p['ref']):
            return not _SERIAL_OUT_PIN.match(_bare_pin_name(p.get('pin')))
        return p['pin_type'] == 'input' and p['ref'] in typed_refs

    for net_name, net_info in ctx.nets.items():
        if net_name in checked_nets or ctx.is_power_net(net_name) or ctx.is_ground(net_name):
            continue
        if net_name in shifted_nets:
            continue
        # USB D+/D- swing at most 3.6 V whatever the device supply (USB 2.0, 7.1.1 drivers).
        if _is_usb_dp_dm(net_name, ctx.nets):
            continue

        ic_pins_on_net = []
        for p in net_info.get('pins', []):
            ref = p['component']
            if ref in ic_domains:
                # A supply pin on a non-power net is a rail feeding a regulator or a
                # regulator output (L7809 OUT -> L7805 IN), not a logic level.
                if p.get('pin_type') in ('power_in', 'power_out'):
                    continue
                # A legacy symbol types its VIN or VCC as an input: on a part that types no
                # power pin, a supply-named pin is a supply, not a logic endpoint. A status pin
                # named after its supply (VDD_PG) and a signed input (VIN+) are signals.
                compact = _compact_pin_name(p.get('pin_name'))
                if (ref not in power_typed_refs and _SUPPLY_NAMED_PIN.fullmatch(compact)
                        and not _SUPPLY_STATUS_TAIL.fullmatch(compact)
                        and not str(p.get('pin_name') or '').rstrip().endswith(('+', '-'))):
                    continue
                # A reference's output and an SSR's input are not logic levels; the enable
                # pins (~{SHDN}) are.
                if _ref_or_ssr(ctx.comp_lookup.get(ref, {})) and not _en_name(p.get('pin_name')):
                    continue
                domain, by_pin = ic_domains[ref]
                # A pin of a unit with its own supply pins is at that unit's level.
                levels, accepted = by_pin.get(p['pin_number'], domain)
                if not levels:
                    continue
                ic_pins_on_net.append({
                    'ref': ref, 'pin': p.get('pin_name', ''),
                    'pin_number': p['pin_number'], 'voltage': levels[0],
                    'levels': levels, 'accepted': accepted,
                    'pin_type': p.get('pin_type'),
                })
        # An open-drain output swings to its pull-up, not to its IC's supply; with no
        # pull-up on the net it drives nothing high.
        od = [q for q in ic_pins_on_net if _is_open_drain_endpoint(ctx, q, net_name)]
        if od and len(ic_pins_on_net) >= 2:
            v_pu = _pull_level(ctx, net_name)
            for q in od:
                if v_pu is None:
                    ic_pins_on_net.remove(q)
                else:
                    q['voltage'] = v_pu
                    q['levels'] = (v_pu,)
                    q['accepted'] = frozenset((v_pu,))

        # One part's own pins are not a domain crossing (MC34063 switch collectors tied to
        # its current-sense input).
        if len({p['ref'] for p in ic_pins_on_net}) < 2:
            continue

        _settle_endpoint_voltages(ic_pins_on_net)
        voltages = set(p['voltage'] for p in ic_pins_on_net)
        if len(voltages) <= 1:
            continue

        checked_nets.add(net_name)
        v_max = max(voltages)
        v_min = min(voltages)

        # A regulator EN input that tolerates the drive is one compatible endpoint; the
        # other endpoints on the net are still checked against each other.
        en_ok = [p for p in ic_pins_on_net if _en_endpoint_compatible(ctx, p, net_name, v_min)]
        if en_ok:
            ic_pins_on_net = [p for p in ic_pins_on_net if p not in en_ok]
            if len({p['ref'] for p in ic_pins_on_net}) < 2:
                continue
            _settle_endpoint_voltages(ic_pins_on_net)
            voltages = set(p['voltage'] for p in ic_pins_on_net)
            if len(voltages) <= 1:
                continue
            v_max = max(voltages)
            v_min = min(voltages)

        # Only an endpoint that can drive, or a pull-up, sets the level the others see; a
        # pull-up never raises it above the endpoints' own levels.
        drivers = [p['voltage'] for p in ic_pins_on_net if not cannot_drive(p)]
        v_pu = _pull_up_voltage(ctx, net_name)
        if v_pu:
            drivers.append(min(v_pu, v_max))
        if not drivers:
            continue
        v_max = max(drivers)

        # An open-drain output only pulls the net low: it is never the input that a
        # higher domain overdrives.
        readers = [p['voltage'] for p in ic_pins_on_net if p not in od]
        if not readers or min(readers) >= v_max:
            # Nothing is overdriven, but an input in a higher domain is under-driven when the
            # drive is below its family's VIH. On an analog switch only the control inputs
            # read a logic level.
            under = []
            for p in ic_pins_on_net:
                if p in od or p['voltage'] <= v_max or p['pin_type'] not in ('input', 'bidirectional'):
                    continue
                if is_analog_switch(p['ref']) and not _switch_control_pin(ctx, p['ref'], p.get('pin')):
                    continue
                vih = _family_vih(ctx.comp_lookup.get(p['ref'], {}), p['voltage'])
                if vih is not None and v_max < vih:
                    under.append((p, vih))
            if not under:
                continue
            # The under-driven inputs' domain is the high side, the drive the low one.
            v_min, v_max = v_max, max(p['voltage'] for p, _ in under)
            vih = max(t for _, t in under)
            severity = 'warning'
            desc = (
                f'Net {net_name} connects ICs in {v_max}V and {v_min}V domains. '
                f'The {v_min}V output may not meet the {v_max}V input VIH threshold '
                f'({vih}V) of {", ".join(sorted({p["ref"] for p, _ in under}))}.'
            )
        else:
            v_min = min(readers)

            low_thresh = _closest_threshold(v_min)
            if low_thresh is None:
                continue

            abs_max = low_thresh[4]
            if v_max > abs_max:
                severity = 'error'
                desc = (
                    f'Net {net_name} connects ICs in {v_max}V and {v_min}V domains. '
                    f'The {v_max}V output may exceed the {v_min}V input absolute maximum '
                    f'rating of {abs_max}V, risking damage.'
                )
            else:
                high_thresh = _closest_threshold(v_max)
                voh = high_thresh[1] if high_thresh else v_max * 0.7
                vih = low_thresh[3]
                if voh < vih:
                    severity = 'warning'
                    desc = (
                        f'Net {net_name} connects ICs in {v_max}V and {v_min}V domains. '
                        f'The {v_max}V output VOH ({voh}V) may not meet the {v_min}V '
                        f'input VIH threshold ({vih}V).'
                    )
                else:
                    continue

        refs = sorted(set(p['ref'] for p in ic_pins_on_net))
        config_extra = ({'rail_voltage_source': 'config'}
                        if config_voltage_ics.intersection(refs) else {})
        findings.append(make_finding(
            detector='validate_voltage_levels',
            rule_id='VM-001',
            category='signal_integrity',
            summary=f'Net {net_name}: {v_max}V / {v_min}V domain crossing without level shifter',
            description=desc,
            severity=severity,
            confidence='heuristic',
            evidence_source='topology',
            components=refs,
            nets=[net_name],
            pins=[{'ref': p['ref'], 'pin': p['pin'], 'function': 'signal_io'}
                  for p in ic_pins_on_net],
            recommendation=(
                f'Add a level shifter between the {v_max}V and {v_min}V domains on net {net_name}, '
                f'or verify that the connected ICs have tolerant inputs.'
            ),
            fix_params={
                'type': 'add_component',
                'components': [{'type': 'level_shifter',
                                'domain_a': f'{v_max}V', 'domain_b': f'{v_min}V',
                                'nets': [net_name]}],
                'basis': f'Net crosses {v_max}V to {v_min}V boundary',
            },
            report_section='Signal Integrity',
            impact='Risk of damage or unreliable logic levels',
            provenance=make_provenance('vm_rail_mismatch', 'heuristic'),
            schema_era='v1.4',
            source=ctx.source,
            **config_extra))

    return findings


# ---------------------------------------------------------------------------
# PR-001..004: Protocol pin validation
# ---------------------------------------------------------------------------

_I2C_IC_KEYWORDS = (
    'pca9', 'tca9', 'pcf8574', 'pcf8575', 'mcp23', 'at24', 'eeprom',
    'ina219', 'ina226', 'ina228', 'ina260', 'ina3221',
    'tmp1', 'tmp4', 'lm75', 'sht3', 'sht4', 'bme280', 'bme680', 'bmp280',
    'mpu6050', 'mpu9250', 'icm20', 'lsm6', 'lis3', 'adxl3',
    'ads1015', 'ads1115', 'mcp4725', 'dac8', 'max517',
    'ds1307', 'ds3231', 'pcf8523', 'rv3028', 'rv8803',
    'si5351', 'pll', 'cdce',
    'tca6408', 'sx1509', 'pca6416',
    'as5600', 'as5048', 'vl53l',
    'is31fl', 'lp5024', 'pca9685',
    'stusb', 'fusb302', 'bq2597',
)
_I2C_SDA_NAMES = ('SDA', 'I2C_SDA', 'TWI_SDA', 'SDAI', 'SDA1', 'SDA2', 'SDATA')
_I2C_SCL_NAMES = ('SCL', 'I2C_SCL', 'TWI_SCL', 'SCLI', 'SCL1', 'SCL2', 'SCLK')
_I2C_PULLUP_RANGES = {
    'standard': (1000, 10000),
    'fast': (1000, 4700),
    'fast_plus': (470, 2200),
}

_SPI_IC_KEYWORDS = (
    'w25q', 'mx25', 'at25', 'sst26', 'is25', 'gd25',
    'mcp3', 'ads8', 'ad7', 'max11',
    'mcp49', 'dac8',
    'sx127', 'rfm9', 'cc1101', 'nrf24', 'si446',
    'enc28j', 'w5500', 'ksz8',
    'max7219', 'apa102', 'dotstar',
    'sd_card', 'sdcard',
    'lis3', 'adxl3', 'bmi160', 'icm42',
)
_SPI_CS_NAMES = ('CS', 'SS', 'NSS', 'SPI_CS', 'SPI_SS', 'CSN', 'NCS', 'CE0', 'CE1')

_CAN_IC_KEYWORDS = (
    'mcp2515', 'mcp2551', 'mcp2562', 'mcp25625',
    'sn65hvd', 'sn65hvd230', 'sn65hvd231', 'sn65hvd232',
    'tja1', 'tja1050', 'tja1051', 'tja1040', 'tja1042', 'tja1043',
    'iso1050', 'iso1042',
    'max3', 'max33',
    'adm3053',
)

_USB_DP_NAMES = ('D+', 'DP', 'USB_DP', 'USB_D+', 'USBDP', 'D_P')
_USB_DM_NAMES = ('D-', 'DM', 'USB_DM', 'USB_D-', 'USBDM', 'D_N')


def validate_i2c_bus(ctx: AnalysisContext) -> list[dict]:
    """PR-001: Validate I2C bus integrity — pull-ups, values, address conflicts."""
    findings: list[dict] = []
    resistors = get_components_by_type(ctx, 'resistor')
    resistor_nets, net_to_resistors = index_two_pin_components(ctx, resistors)

    i2c_buses: dict[str, dict] = {}
    for ic in get_unique_ics(ctx):
        ref = ic['reference']
        if not is_fitted(ic) or not match_ic_keywords(ic, _I2C_IC_KEYWORDS):
            continue
        sda_net = get_pin_net(ctx, ref, _I2C_SDA_NAMES)
        scl_net = get_pin_net(ctx, ref, _I2C_SCL_NAMES)
        if not sda_net or not scl_net:
            continue
        bus_key = f'{sda_net}:{scl_net}'
        bus = i2c_buses.setdefault(bus_key, {'sda_net': sda_net, 'scl_net': scl_net, 'devices': []})
        bus['devices'].append(ref)

    for bus_key, bus in i2c_buses.items():
        sda, scl = bus['sda_net'], bus['scl_net']
        refs = bus['devices']

        sda_pullups = _find_pullups_on_net_with_bridged(ctx, sda, resistor_nets, net_to_resistors)
        if not sda_pullups:
            findings.append(make_finding(
                detector='validate_i2c_bus', rule_id='PR-001', category='protocol_integrity',
                summary=f'I2C bus {sda}/{scl}: SDA missing pull-up',
                description=f'I2C bus with {len(refs)} device(s) ({", ".join(refs)}) has no pull-up on SDA net {sda}.',
                severity='error', confidence='deterministic', evidence_source='topology',
                components=refs, nets=[sda, scl],
                recommendation='Add a 4.7k pull-up resistor from SDA to VDD.',
                fix_params={'type': 'add_component', 'components': [{'type': 'resistor', 'value': '4.7k', 'net_from': sda, 'net_to': '<VDD>'}], 'basis': 'I2C spec requires pull-ups on SDA'},
                standard_ref='I2C specification UM10204 section 3.1.1', impact='I2C bus non-functional',
                provenance=make_provenance('pr_i2c_spec', 'deterministic'),
            
                source=ctx.source, schema_era="v3.0",))

        scl_pullups = _find_pullups_on_net_with_bridged(ctx, scl, resistor_nets, net_to_resistors)
        if not scl_pullups:
            findings.append(make_finding(
                detector='validate_i2c_bus', rule_id='PR-001', category='protocol_integrity',
                summary=f'I2C bus {sda}/{scl}: SCL missing pull-up',
                description=f'I2C bus with {len(refs)} device(s) ({", ".join(refs)}) has no pull-up on SCL net {scl}.',
                severity='error', confidence='deterministic', evidence_source='topology',
                components=refs, nets=[sda, scl],
                recommendation='Add a 4.7k pull-up resistor from SCL to VDD.',
                fix_params={'type': 'add_component', 'components': [{'type': 'resistor', 'value': '4.7k', 'net_from': scl, 'net_to': '<VDD>'}], 'basis': 'I2C spec requires pull-ups on SCL'},
                standard_ref='I2C specification UM10204 section 3.1.1', impact='I2C bus non-functional',
                provenance=make_provenance('pr_i2c_spec', 'deterministic'),
            
                source=ctx.source, schema_era="v3.0",))

        for net_label, pullups in [('SDA', sda_pullups), ('SCL', scl_pullups)]:
            for pu in pullups:
                if pu['ohms'] is not None and is_fitted(ctx.comp_lookup.get(pu['ref']) or {}):
                    low, high = _I2C_PULLUP_RANGES['standard']
                    if pu['ohms'] < low or pu['ohms'] > high:
                        findings.append(make_finding(
                            detector='validate_i2c_bus', rule_id='PR-001', category='protocol_integrity',
                            summary=f'I2C {net_label} pull-up {pu["ref"]} out of range ({pu["ohms"]:.0f}R)',
                            description=f'I2C {net_label} pull-up {pu["ref"]} is {pu["ohms"]:.0f} ohms. Recommended: {low}-{high} ohms for standard-mode.',
                            severity='info', confidence='heuristic', evidence_source='topology',
                            components=[pu['ref']], nets=[bus['sda_net'] if net_label == 'SDA' else bus['scl_net']],
                            recommendation=f'Use a pull-up in the {low}-{high} ohm range.',
                            fix_params={'type': 'resistor_value_change', 'component': pu['ref'], 'current_value': pu['ohms'], 'target_range': [low, high], 'suggested_value': 4700},
                            standard_ref='I2C specification UM10204 Table 10',
                            provenance=make_provenance('pr_i2c_spec', 'deterministic'),
                        
                            source=ctx.source, schema_era="v3.0",))

        # Address conflict: flag multiple same-IC-type on same bus
        if len(refs) >= 2:
            value_counts: dict[str, list[str]] = {}
            for ref in refs:
                comp = ctx.comp_lookup.get(ref)
                if comp:
                    val = comp.get('value', '').lower()
                    value_counts.setdefault(val, []).append(ref)
            for val, refs_with_val in value_counts.items():
                if len(refs_with_val) > 1:
                    findings.append(make_finding(
                        detector='validate_i2c_bus', rule_id='PR-001', category='protocol_integrity',
                        summary=f'I2C bus: possible address conflict — {len(refs_with_val)}x {val}',
                        description=f'Multiple {val} ({", ".join(refs_with_val)}) on same I2C bus. Verify address pins differ.',
                        severity='warning', confidence='heuristic', evidence_source='topology',
                        components=refs_with_val, nets=[bus['sda_net'], bus['scl_net']],
                        recommendation='Verify address pin configurations (A0/A1/A2) differ.',
                        impact='Address conflict causes bus corruption',
                        provenance=make_provenance('pr_i2c_spec', 'deterministic'),
                    
                        source=ctx.source, schema_era="v3.0",))

    return findings


def validate_spi_bus(ctx: AnalysisContext) -> list[dict]:
    """PR-002: Validate SPI bus — CS pull-ups."""
    findings: list[dict] = []
    resistors = get_components_by_type(ctx, 'resistor')
    resistor_nets, net_to_resistors = index_two_pin_components(ctx, resistors)

    for ic in get_unique_ics(ctx):
        ref = ic['reference']
        if not is_fitted(ic) or not match_ic_keywords(ic, _SPI_IC_KEYWORDS):
            continue
        cs_net = get_pin_net(ctx, ref, _SPI_CS_NAMES)
        if cs_net and not ctx.is_power_net(cs_net) and not ctx.is_ground(cs_net):
            pullups = _find_pullups_on_net(ctx, cs_net, resistor_nets, net_to_resistors)
            if not pullups:
                findings.append(make_finding(
                    detector='validate_spi_bus', rule_id='PR-002', category='protocol_integrity',
                    summary=f'SPI device {ref}: CS pin ({cs_net}) missing pull-up',
                    description=f'SPI CS on {ref} ({part_label(ic)}) net {cs_net} has no pull-up. Device may be inadvertently selected during reset.',
                    severity='warning', confidence='heuristic', evidence_source='topology',
                    components=[ref], nets=[cs_net],
                    recommendation=f'Add a 10k pull-up on {cs_net}.',
                    fix_params={'type': 'add_component', 'components': [{'type': 'resistor', 'value': '10k', 'net_from': cs_net, 'net_to': '<VDD>'}], 'basis': 'SPI CS should be pulled high when not driven'},
                    impact='Device may be selected during reset causing bus contention',
                    provenance=make_provenance('pr_spi_spec', 'deterministic'),
                
                    source=ctx.source, schema_era="v3.0",))
    return findings


def validate_can_bus(ctx: AnalysisContext) -> list[dict]:
    """PR-003: Validate CAN bus — termination resistors."""
    findings: list[dict] = []
    resistors = get_components_by_type(ctx, 'resistor')
    resistor_nets, net_to_resistors = index_two_pin_components(ctx, resistors)

    can_transceivers = []
    for ic in get_unique_ics(ctx):
        if is_fitted(ic) and match_ic_keywords(ic, _CAN_IC_KEYWORDS):
            ref = ic['reference']
            canh = get_pin_net(ctx, ref, CAN_H_PIN_NAMES)
            canl = get_pin_net(ctx, ref, CAN_L_PIN_NAMES)
            if canh or canl:
                can_transceivers.append({'ref': ref, 'label': part_label(ic), 'canh': canh, 'canl': canl})

    for xcvr in can_transceivers:
        canh, canl = xcvr['canh'], xcvr['canl']
        if not canh or not canl:
            continue
        term_found = False
        unfitted = None
        for rref in net_to_resistors.get(canh, []):
            n1, n2 = resistor_nets.get(rref, (None, None))
            if not n1 or not n2:
                continue
            other = n2 if n1 == canh else n1
            if other == canl:
                ohms = ctx.parsed_values.get(rref)
                if ohms is not None and 100 <= ohms <= 150:
                    if not is_fitted(ctx.comp_lookup.get(rref) or {}):
                        unfitted = unfitted or rref
                        continue
                    term_found = True
                    break
        if not term_found:
            split = can_split_termination(ctx, canh, canl)
            if split and split[3]:
                term_found = True
            elif split:
                unfitted = unfitted or split[1]
        if not term_found:
            # Only bus-end nodes carry a terminator, and it may sit in the cable or connector
            option = f' {unfitted} is placed but not fitted.' if unfitted else ''
            findings.append(make_finding(
                detector='validate_can_bus', rule_id='PR-003', category='protocol_integrity',
                summary=f'CAN transceiver {xcvr["ref"]}: no termination found on this board',
                description=(f'CAN transceiver {xcvr["ref"]} ({xcvr["label"]}) has no fitted 120R resistor between '
                             f'CANH ({canh}) and CANL ({canl}) and no split termination (two 60R resistors to a '
                             f'shared midpoint). A bus needs 120R at each end; a node in the middle of the bus, '
                             f'or one terminated in the cable, has none on the board.{option}'),
                severity='info', confidence='deterministic', evidence_source='topology',
                components=[xcvr['ref']], nets=[n for n in [canh, canl] if n],
                recommendation=f'Fit 120R between {canh} and {canl} if this node is at a bus end.',
                fix_params={'type': 'add_component', 'components': [{'type': 'resistor', 'value': '120', 'net_from': canh, 'net_to': canl}], 'basis': 'ISO 11898 requires 120R termination at each bus end'},
                standard_ref='ISO 11898-2 section 7.3', impact='An unterminated bus end causes reflections and communication errors',
                provenance=make_provenance('pr_can_spec', 'deterministic'),
            
                source=ctx.source, schema_era="v3.0",))
    return findings


def validate_usb_bus(ctx: AnalysisContext) -> list[dict]:
    """PR-004: Validate USB data lines — series resistors."""
    findings: list[dict] = []
    resistors = get_components_by_type(ctx, 'resistor')
    resistor_nets, net_to_resistors = index_two_pin_components(ctx, resistors)

    for comp in ctx.components:
        if comp['type'] != 'connector' or not is_fitted(comp):
            continue
        val_lib = (comp.get('value', '') + ' ' + comp.get('lib_id', '')).lower()
        if 'usb' not in val_lib:
            continue
        ref = comp['reference']
        dp_net = get_pin_net(ctx, ref, _USB_DP_NAMES)
        dm_net = get_pin_net(ctx, ref, _USB_DM_NAMES)
        if not dp_net and not dm_net:
            continue

        for net_label, net in [('D+', dp_net), ('D-', dm_net)]:
            if not net:
                continue
            series_r = [rref for rref in net_to_resistors.get(net, [])
                        if ctx.parsed_values.get(rref) is not None and 15 <= ctx.parsed_values[rref] <= 33]
            # Check if MCU endpoint has native USB PHY
            mcu_on_net = None
            for p in ctx.nets.get(net, {}).get('pins', []):
                c = ctx.comp_lookup.get(p['component'], {})
                if c.get('type') not in ('connector',) and match_ic_keywords(c, ('esp32', 'stm32', 'rp2040', 'rp2350', 'nrf52', 'samd', 'lpc', 'atm')):
                    mcu_mpn = c.get('mpn') or c.get('value', '')
                    mcu_feat = get_mcu_features(mcu_mpn, project_dir=ctx.project_dir) if mcu_mpn else None
                    if mcu_feat and not mcu_feat.get('quality', {}).get('trusted', True):
                        mcu_feat = None   # deterministic detectors ignore untrusted extractions
                    if mcu_feat and mcu_feat.get('has_native_usb_phy') is True and mcu_feat.get('usb_series_r_required') is False:
                        mcu_on_net = p['component']
                        break
            if mcu_on_net:
                continue
            if not series_r and 'usb_c' not in val_lib and 'usb3' not in val_lib:
                findings.append(make_finding(
                    detector='validate_usb_bus', rule_id='PR-004', category='protocol_integrity',
                    summary=f'USB connector {ref}: {net_label} ({net}) missing series resistor',
                    description=f'USB {net_label} on {ref} has no series resistor (typically 22R for USB 2.0).',
                    severity='info', confidence='heuristic', evidence_source='topology',
                    components=[ref], nets=[net],
                    recommendation=f'Add a 22R series resistor on {net_label} near the connector.',
                    fix_params={'type': 'add_component', 'components': [{'type': 'resistor', 'value': '22', 'net_from': net, 'net_to': f'{net}_MCU'}], 'basis': 'USB 2.0 recommends 22R series termination'},
                    standard_ref='USB 2.0 specification section 7.1.2',
                    provenance=make_provenance('pr_uart_spec', 'deterministic'),
                
                    source=ctx.source, schema_era="v3.0",))
    return findings


# ---------------------------------------------------------------------------
# PS-001: Power sequencing dependency graph
# ---------------------------------------------------------------------------

_ENABLE_PIN_NAMES = ('EN', 'ENABLE', 'CE', 'SHDN', 'ON', 'nSHDN', 'ON_OFF', 'RUN')
# PS-001's power-good names; domain_detectors._PG_PIN_NAMES is a deliberately
# different (wider) set for power-sequencing detection.
_PS_PG_PIN_NAMES = ('PG', 'PGOOD', 'POWER_GOOD', 'nPG', 'PGD', 'POK')

_SEQUENCING_SENSITIVE_KEYWORDS = (
    'stm32', 'esp32', 'nrf52', 'rp2040', 'samd', 'sam3', 'sam4',
    'zynq', 'artix', 'spartan', 'kintex', 'ecp5', 'ice40',
    'ddr', 'lpddr', 'sdram',
    'phy', 'dp83', 'ksz8', 'lan87', 'rtl8',
)


def validate_power_sequencing(
    ctx: AnalysisContext,
    power_regulators: list[dict],
) -> list[dict]:
    """PS-001: Build enable-pin dependency graph and check for sequencing issues."""
    findings: list[dict] = []
    if not power_regulators:
        return findings

    reg_by_output: dict[str, dict] = {}
    reg_by_ref: dict[str, dict] = {}
    for reg in power_regulators:
        ref = reg.get('ref', reg.get('reference', ''))
        output = reg.get('output_rail', '')
        if ref and output:
            reg_by_output[output] = reg
            reg_by_ref[ref] = reg

    enable_edges: list[tuple[str, str]] = []
    for reg in power_regulators:
        ref = reg.get('ref', reg.get('reference', ''))
        en_net = get_pin_net(ctx, ref, _ENABLE_PIN_NAMES)
        if not en_net:
            continue
        if en_net in reg_by_output:
            enabler = reg_by_output[en_net]
            enabler_ref = enabler.get('ref', enabler.get('reference', ''))
            enable_edges.append((enabler_ref, ref))

    adj: dict[str, list[str]] = {}
    for src, dst in enable_edges:
        adj.setdefault(src, []).append(dst)

    def _has_cycle(start: str) -> list[str] | None:
        visited: set[str] = set()
        path: list[str] = []
        def dfs(node: str) -> list[str] | None:
            if node in visited:
                idx = path.index(node) if node in path else -1
                if idx >= 0:
                    return path[idx:] + [node]
                return None
            visited.add(node)
            path.append(node)
            for nxt in adj.get(node, []):
                cycle = dfs(nxt)
                if cycle:
                    return cycle
            path.pop()
            return None
        return dfs(start)

    reported_cycles: set[str] = set()
    for start in adj:
        cycle = _has_cycle(start)
        if cycle:
            cycle_key = '->'.join(sorted(set(cycle)))
            if cycle_key not in reported_cycles:
                reported_cycles.add(cycle_key)
                findings.append(make_finding(
                    detector='validate_power_sequencing', rule_id='PS-001', category='power_integrity',
                    summary=f'Circular enable dependency: {" -> ".join(cycle)}',
                    description=f'Power regulator enable chain forms a cycle: {" -> ".join(cycle)}. No regulator in the cycle can start.',
                    severity='error', confidence='deterministic', evidence_source='topology',
                    components=sorted(set(cycle)),
                    recommendation='Break the cycle by connecting one enable pin to an always-on rail.',
                    impact='System fails to power on', report_section='Power Integrity',
                    provenance=make_provenance('ps_sequence_check', 'heuristic'),
                
                    source=ctx.source, schema_era="v3.0",))

    for reg in power_regulators:
        ref = reg.get('ref', reg.get('reference', ''))
        output_rail = reg.get('output_rail', '')
        if not output_rail:
            continue
        sensitive_loads = []
        for net_name, net_info in ctx.nets.items():
            if net_name != output_rail:
                continue
            for p in net_info.get('pins', []):
                if p['component'] == ref:
                    continue  # a regulator is not sequenced by its own output
                comp = ctx.comp_lookup.get(p['component'])
                if (comp and p['component'] not in sensitive_loads
                        and match_ic_keywords(comp, _SEQUENCING_SENSITIVE_KEYWORDS)):
                    sensitive_loads.append(p['component'])
        if not sensitive_loads:
            continue
        comp = ctx.comp_lookup.get(ref, {})
        mpn = comp.get('mpn') or comp.get('value', '')
        ds_feat = get_regulator_features(mpn, project_dir=ctx.project_dir) if mpn else None
        if ds_feat and not ds_feat.get('quality', {}).get('trusted', True):
            ds_feat = None   # deterministic detectors ignore untrusted extractions
        if ds_feat and ds_feat.get('has_pg') is False:
            continue
        pg_net = get_pin_net(ctx, ref, _PS_PG_PIN_NAMES)
        if not pg_net:
            if ds_feat is None and mpn:
                findings.append(make_finding(
                    detector='validate_power_sequencing', rule_id='PS-001', category='power_integrity',
                    summary=f'Regulator {ref}: PG status unknown for {mpn} (no datasheet extraction)',
                    description=f'Regulator {ref} ({mpn}) supplies {output_rail} to {", ".join(sensitive_loads[:3])} but PG status is unknown. Run sync_datasheets to verify.',
                    severity='info', confidence='heuristic', evidence_source='topology',
                    components=[ref] + sensitive_loads[:3], nets=[output_rail],
                    recommendation=f'Run sync_datasheets to verify whether {mpn} has a PG pin.',
                    report_section='Power Integrity', impact='Downstream devices may latch up or boot incorrectly',
                    provenance=make_provenance('ps_sequence_check', 'heuristic'),
                
                    source=ctx.source, schema_era="v3.0",))
                continue
            findings.append(make_finding(
                detector='validate_power_sequencing', rule_id='PS-001', category='power_integrity',
                summary=f'Regulator {ref}: no power-good feedback, feeds {", ".join(sensitive_loads[:3])}',
                description=f'Regulator {ref} supplies {output_rail} to sequencing-sensitive device(s) ({", ".join(sensitive_loads[:3])}) but has no PG output connected.',
                severity='warning', confidence='heuristic', evidence_source='topology',
                components=[ref] + sensitive_loads[:3], nets=[output_rail],
                recommendation=f'Connect {ref} PG output to downstream regulator enable pins.',
                report_section='Power Integrity', impact='Downstream devices may latch up or boot incorrectly',
                provenance=make_provenance('ps_sequence_check', 'heuristic'),
            
                source=ctx.source, schema_era="v3.0",))

    return findings


# ---------------------------------------------------------------------------
# LR-001: LED resistor sizing validation
# ---------------------------------------------------------------------------

_LED_IF_MAX_DEFAULT_MA = 20
_LED_IF_RECOMMENDED_MA = 10


def _parallel_strings(ctx: AnalysisContext, net: str, string: list[str], far: str) -> int:
    """How many LED strings run from *net* to *far* the same way round as *string* does
    (anode or cathode first): they share the resistor on *net*.  An anti-parallel LED
    conducts on the other half-cycle, and a string that ends on a different signal net
    (another driver pin) is switched on its own; neither is counted.  Any ground or rail
    is an always-on return, so strings ending on different ones still conduct together."""
    pins = [p for p in ctx.nets.get(net, {}).get('pins', [])
            if ctx.comp_lookup.get(p['component'], {}).get('type') == 'led']
    own = next((p.get('pin_number') for p in pins if p['component'] in string), None)

    def key(n):  # every ground and every rail is an always-on return
        return 'static' if n and (ctx.is_ground(n) or ctx.is_power_net(n)) else n
    count = 0
    for p in pins:
        if p.get('pin_number') != own:
            continue
        if p['component'] not in string:
            _, a, b = led_string(ctx, p['component'])
            if key(b if a == net else a) != key(far):
                continue
        count += 1
    return max(1, count)


def _across_supply(ctx: AnalysisContext, ref: str, string: list[str], e1: str, e2: str) -> bool:
    """True when a two-pin LED's *string* runs straight from a rail that has a power symbol
    to ground, forward-biased, and the rail can drive current through it: no part on the
    sheet can limit that current.  Not so for a rail at or below the string's forward
    voltage (each LED's lowest, by colour), nor for a rail of unknown voltage that only
    connectors, jumpers, test points or mounting holes feed on the sheet into three or more
    LEDs (a supply off the sheet sets that current)."""
    if len(ctx.ref_pins.get(ref, {})) != 2:
        return False
    rail = next((r for r, g in ((e1, e2), (e2, e1))
                 if r in ctx.known_power_rails and not ctx.is_ground(r) and ctx.is_ground(g)), None)
    if rail is None:
        return False
    pins = ctx.nets.get(rail, {}).get('pins', [])
    v = ctx.rail_voltage(rail)
    names = {str(p.get('pin_name', '')).upper() for p in pins if p['component'] == ref}
    # Reverse-biased: the anode on a negative rail, the cathode on any other.
    if names & ({'A', 'ANODE'} if v is not None and v < 0 else {'K', 'C', 'CATHODE'}):
        return False
    if v is not None:
        floors = {'ir': 1.1, 'red': 1.6, 'yellow': 1.6}
        return abs(v) > sum(floors.get(led_color(ctx.comp_lookup.get(r, {})), 1.8) for r in string)
    sources = {(ctx.comp_lookup.get(p['component']) or {}).get('type') for p in pins}
    sources -= {'led', 'capacitor', 'power_symbol', 'power_flag', 'flag', None}
    return not (len(string) >= 3 and sources
                and sources <= {'connector', 'jumper', 'test_point', 'mounting_hole'})


def validate_led_resistors(ctx: AnalysisContext) -> list[dict]:
    """LR-001: Check LED current-limiting resistor values."""
    findings: list[dict] = []
    leds = [c for c in ctx.components if c['type'] == 'led']
    if not leds:
        return findings

    resistors = get_components_by_type(ctx, 'resistor')
    resistor_nets, net_to_resistors = index_two_pin_components(ctx, resistors)

    cache_dir = getattr(ctx, 'cache_dir', None)
    dissipation_reported: set[str] = set()

    for led in leds:
        if is_addressable_led(led) or not is_fitted(led):
            continue
        ref = led['reference']
        mpn = led.get('mpn') or led.get('value') or ''
        facts = get_facts(mpn, cache_dir=cache_dir, diagnostics=getattr(ctx, "diagnostics", None)) if mpn else None

        # Probe diode.vf and diode.if_max from datasheet facts.
        # DatasheetFacts has no diode block, so _vf_specs and _if_specs are
        # always None today and the heuristic always fires. The datasheet
        # path activates once a diode block exists.
        _vf_specs = getattr(getattr(facts, 'diode', None), 'vf', None)
        _if_specs = getattr(getattr(facts, 'diode', None), 'if_max', None)

        ds_vf = best(_vf_specs, min_confidence='medium') if has_data(_vf_specs) else None
        ds_if = best(_if_specs, min_confidence='medium') if has_data(_if_specs) else None

        # If either Vf or If is datasheet-backed, treat the whole finding as datasheet-backed.
        # Per-field fallback is handled below when computing the actual values.
        if ds_vf is not None or ds_if is not None:
            lr_confidence = 'datasheet-backed'
            lr_evidence = 'datasheet'
        else:
            lr_confidence = 'heuristic'
            lr_evidence = 'topology'

        n1, n2 = ctx.get_two_pin_nets(ref)
        if not n1 or not n2:
            continue
        if ctx.rail_ignored(n1) or ctx.rail_ignored(n2):
            continue

        # The series resistor sits on the own node(s) at the ends of the LED's series
        # string, not on a rail or ground (those carry pull-ups and every other part
        # on the supply).
        string, e1, e2 = led_string(ctx, ref)
        if not e1 or not e2:
            continue
        own_nets = [n for n in (e1, e2) if not ctx.is_ground(n) and not is_led_rail(ctx, n)]
        series_resistors = []
        has_series_r = False
        for net in own_nets:
            led_other = e2 if net == e1 else e1
            for rref in net_to_resistors.get(net, []):
                rn1, rn2 = resistor_nets.get(rref, (None, None))
                if not rn1 or not rn2:
                    continue
                other = rn2 if rn1 == net else rn1
                if other in (e1, e2):
                    continue  # a bleeder across the LED or its string
                has_series_r = True
                if ctx.is_power_net(other) and not ctx.is_ground(other):
                    rail = other  # high side: rail -> R -> LED
                elif (ctx.is_ground(other) and ctx.is_power_net(led_other)
                      and not ctx.is_ground(led_other)):
                    rail = led_other  # low side: rail -> LED -> R -> ground
                else:
                    continue  # through a transistor or IC: the current is not computable
                ohms = ctx.parsed_values.get(rref)
                if ohms is not None and ohms > 0:
                    series_resistors.append({'ref': rref, 'ohms': ohms, 'rail': rail,
                                             'parallel': _parallel_strings(ctx, net, string, led_other)})
        if not has_series_r:
            has_series_r = any(ctx.comp_lookup.get(p['component'], {}).get('type') == 'resistor_network'
                               for net in own_nets for p in ctx.nets.get(net, {}).get('pins', []))
        if not series_resistors and has_series_r:
            continue

        if not series_resistors:
            # Judged only where the sheet shows the whole current path: a string straight
            # from a rail to ground.  An LED on an IC or module pin, a connector, a pin that
            # leaves the sheet or is unconnected, or another LED or diode is not judged:
            # there is no model of what drives those ends, so silence does not mean safe.
            if _across_supply(ctx, ref, string, e1, e2):
                findings.append(make_finding(
                    detector='validate_led_resistors', rule_id='LR-001', category='component_integrity',
                    summary=f'LED {ref}: no current-limiting resistor found',
                    description=f'LED {ref} ({part_label(led)}) has no series current-limiting resistor.',
                    severity='error', confidence=lr_confidence, evidence_source=lr_evidence,
                    components=[ref], nets=[n for n in (n1, n2) if n],
                    recommendation='Add a current-limiting resistor (typically 330R-1k for 3.3V).',
                    fix_params={'type': 'add_component', 'components': [{'type': 'resistor', 'value': '330', 'net_from': n1, 'net_to': n2}], 'basis': 'LED requires series current limiting'},
                    impact='LED overcurrent causes failure',
                    provenance=make_provenance('lr_resistor_check', 'deterministic'),
                    schema_era='v1.4',
                    source=ctx.source,))
            continue

        # Use datasheet Vf (typ) if available; fall back to color-heuristic or default.
        if ds_vf is not None and ds_vf.typ is not None:
            vf = ds_vf.typ
        else:
            vf = led_forward_voltage(led)
        # A string drops every LED's forward voltage.
        vf += sum(led_forward_voltage(ctx.comp_lookup[r]) for r in string if r != ref)
        # Use datasheet If_max (max, else typ) if available; fall back to constant.
        if ds_if is not None and ds_if.max is not None:
            if_max_ma = ds_if.max * 1000  # SpecValue in amps → mA
        elif ds_if is not None and ds_if.typ is not None:
            if_max_ma = ds_if.typ * 1000
        else:
            if_max_ma = _LED_IF_MAX_DEFAULT_MA

        for sr in series_resistors:
            rail_v = ctx.rail_voltage_or(sr['rail'], parse_voltage_from_net_name)
            rail_v = abs(rail_v) if rail_v is not None else None
            if rail_v is None or rail_v <= vf:
                continue
            # Strings in parallel on one resistor share its current.
            resistor_ma = (rail_v - vf) / sr['ohms'] * 1000
            current_ma = resistor_ma / sr['parallel']
            config_extra = ctx.rail_source_fields(sr['rail'])

            if current_ma > if_max_ma * 2:
                findings.append(make_finding(
                    detector='validate_led_resistors', rule_id='LR-001', category='component_integrity',
                    summary=f'LED {ref}: current too high ({current_ma:.0f}mA via {sr["ref"]})',
                    description=f'LED {ref} draws ~{current_ma:.0f}mA through {sr["ref"]} ({sr["ohms"]:.0f}R) from {sr["rail"]} ({rail_v}V). Exceeds typical {if_max_ma:.0f}mA max.',
                    severity='warning', confidence=lr_confidence, evidence_source=lr_evidence,
                    components=[ref, sr['ref']], nets=[n for n in (n1, n2) if n],
                    recommendation=f'Increase {sr["ref"]} to {(rail_v - vf) / (_LED_IF_RECOMMENDED_MA / 1000):.0f}R for ~{_LED_IF_RECOMMENDED_MA}mA.',
                    fix_params={'type': 'resistor_value_change', 'component': sr['ref'], 'current_value': sr['ohms'], 'target_metric': 'led_current_mA', 'target_value': _LED_IF_RECOMMENDED_MA, 'actual_value': current_ma, 'formula': f'R = (Vrail - Vf) / Iled = ({rail_v} - {vf}) / {_LED_IF_RECOMMENDED_MA/1000}'},
                    impact='LED overcurrent reduces lifespan',
                    provenance=make_provenance('lr_resistor_check', 'deterministic'),
                    schema_era='v1.4',
                    source=ctx.source,
                    **config_extra))

            power_w = (resistor_ma / 1000) ** 2 * sr['ohms']
            if power_w > 0.25 and sr['ref'] not in dissipation_reported:  # once per resistor
                dissipation_reported.add(sr['ref'])
                findings.append(make_finding(
                    detector='validate_led_resistors', rule_id='LR-001', category='component_integrity',
                    summary=f'LED resistor {sr["ref"]}: power dissipation {power_w*1000:.0f}mW',
                    description=f'Resistor {sr["ref"]} dissipates {power_w*1000:.0f}mW. Exceeds 250mW typical for small packages.',
                    severity='info', confidence=lr_confidence, evidence_source=lr_evidence,
                    components=[sr['ref']],
                    recommendation='Use a larger package resistor or increase resistance.',
                    provenance=make_provenance('lr_resistor_check', 'deterministic'),
                    schema_era='v1.4',
                    source=ctx.source,
                    **config_extra))

    return findings


# ---------------------------------------------------------------------------
# XT-001: Crystal load capacitance mismatch
# ---------------------------------------------------------------------------

def _unfitted_load_caps(ctx: AnalysisContext, xc: dict) -> list[dict]:
    """XT-001 (info) for a fitted passive crystal whose load capacitors are drawn but none is
    fitted: as built, only stray and pin capacitance load it, unless the oscillator provides
    load capacitance."""
    ref = xc.get('reference', '')
    if xc.get('type') or not is_fitted(ctx.comp_lookup.get(ref) or {}):
        return []
    caps, nets = [], []
    for net, _ in ctx.ref_pins.get(ref, {}).values():
        if not net or net in nets or ctx.is_power_net(net) or ctx.is_ground(net):
            continue
        for p in ctx.nets.get(net, {}).get('pins', []):
            comp = ctx.comp_lookup.get(p['component']) or {}
            if comp.get('type') != 'capacitor' or is_fitted(comp) or p['component'] in caps:
                continue
            n1, n2 = ctx.get_two_pin_nets(p['component'])
            if ctx.is_ground(n2 if n1 == net else n1):
                caps.append(p['component'])
                if net not in nets:
                    nets.append(net)
    if not caps:
        return []
    tgt = xc.get('target_load_pF')
    tgt_str = f'{tgt:.1f}pF' if tgt else 'its rated load capacitance'
    return [make_finding(
        detector='validate_crystal_load_caps',
        rule_id='XT-001',
        category='timing',
        summary=f'Crystal {ref}: load capacitors not fitted ({", ".join(caps)})',
        description=(
            f'Crystal {ref} has load capacitors drawn ({", ".join(caps)}) but none is fitted, '
            f'so only stray and pin capacitance load it against {tgt_str}. '
            f'An oscillator without internal load capacitance runs off frequency or fails to start.'
        ),
        severity='info',
        confidence='heuristic',
        evidence_source='topology',
        components=[ref] + caps,
        nets=nets,
        recommendation='Fit the load capacitors, or confirm the oscillator provides the load capacitance internally.',
        provenance=make_provenance('xtal_load_cap_check', 'heuristic'),
        schema_era='v1.4',
        source=ctx.source,
    )]


def validate_crystal_load_caps(
    ctx: AnalysisContext,
    crystal_circuits: list[dict],
) -> list[dict]:
    """XT-001: Emit findings when crystal load capacitance is out_of_spec or marginal.

    Reads pre-computed fields from detect_crystal_circuits() output:
    - load_cap_status: 'ok' | 'marginal' | 'unverified' | 'out_of_spec'
    - target_load_source: 'datasheet' | 'parsed_from_value' | 'frequency_default'
    - effective_load_pF, target_load_pF, load_cap_error_pct

    XT-001 fires only for 'out_of_spec' and 'marginal'; 'ok' and 'unverified' are silent.
    Confidence/evidence_source tracks the target_load_source.
    """
    findings: list[dict] = []

    for xc in crystal_circuits:
        status = xc.get('load_cap_status')
        if not xc.get('load_caps'):
            findings.extend(_unfitted_load_caps(ctx, xc))
        if status not in ('out_of_spec', 'marginal'):
            continue

        ref = xc.get('reference', '')
        target_load_source = xc.get('target_load_source')
        effective_pF = xc.get('effective_load_pF')
        target_pF = xc.get('target_load_pF')
        error_pct = xc.get('load_cap_error_pct')

        if target_load_source == 'datasheet':
            xt_confidence = 'datasheet-backed'
            xt_evidence = 'datasheet'
        else:
            xt_confidence = 'heuristic'
            xt_evidence = 'topology'

        severity = 'warning' if status == 'out_of_spec' else 'info'

        load_caps = xc.get('load_caps', [])
        cap_refs = [lc['ref'] for lc in load_caps]

        error_str = f'{error_pct:+.1f}%' if error_pct is not None else 'unknown'
        eff_str = f'{effective_pF:.1f}pF' if effective_pF is not None else 'unknown'
        tgt_str = f'{target_pF:.1f}pF' if target_pF is not None else 'unknown'
        src_label = {'datasheet': 'datasheet', 'parsed_from_value': 'value string', 'frequency_default': 'frequency default'}.get(target_load_source or '', target_load_source or 'unknown')

        findings.append(make_finding(
            detector='validate_crystal_load_caps',
            rule_id='XT-001',
            category='timing',
            summary=f'Crystal {ref}: load capacitance {status.replace("_", " ")} ({eff_str} vs {tgt_str} target)',
            description=(
                f'Crystal {ref} effective load capacitance is {eff_str} '
                f'({error_str} from {tgt_str} target from {src_label}). '
                f'Mismatched CL shifts oscillation frequency and may cause marginal startup.'
            ),
            severity=severity,
            confidence=xt_confidence,
            evidence_source=xt_evidence,
            components=[ref] + cap_refs,
            nets=[lc['net'] for lc in load_caps],
            recommendation=(
                f'Adjust load capacitors so CL_eff = (C1*C2)/(C1+C2) + C_stray ≈ {tgt_str}. '
                f'Typical C_stray is 3-5pF.'
            ),
            provenance=make_provenance('xtal_load_cap_check', xt_confidence),
            schema_era='v1.4',
            source=ctx.source,
        ))

    return findings


# ---------------------------------------------------------------------------
# FS-001: Feedback network stability pre-check
# ---------------------------------------------------------------------------

# Parts with a compensation pin (COMP) that takes an external network.
_REQUIRES_COMPENSATION_KEYWORDS = (
    'tps54', 'tps40',
    'uc384', 'uc282',
)

# Internally-compensated regulators — no external compensation needed.
# Checked BEFORE _REQUIRES_COMPENSATION_KEYWORDS so wins over broad matches
# like 'tps54' (which catches TPS54302's D-CAP2 part by accident).
_INTERNALLY_COMPENSATED_KEYWORDS = (
    'tps54302',                # TI D-CAP2 (already a more-specific 'tps54' match)
    'tps62',                   # TI TPS62xxx DCS-Control family
    'mpm3833',                 # MPS POL module
    'ap6',                     # Diodes Inc. AP6xxx synchronous buck family
)

# Adjustable linear regulators that need a minimum load: their datasheet divider is
# 120-240 ohm on OUT-ADJ (LM317 datasheet, R1 = 240 ohm), so a low divider impedance is intended.
_MIN_LOAD_ADJ_KEYWORDS = ('lm317', 'lm337', 'lm338', 'lm350', 'lm1117', 'ams1117', 'ld1117',
                          'lm1086', 'lt1083', 'lt1084', 'lt1085', 'lt1086', 'az1117', 'ap1117',
                          'ncp1117', 'spx1117', 'tlv1117', 'lm1084', 'lm1085', 'lt1117',
                          'lt317a', 'lm117', 'lm217', 'ld1085', 'ld1086')

# Simple Switcher bucks whose datasheet R1 (FB to ground) range puts the divider below
# _FB_IMPEDANCE_MIN: LM2596 240 ohm to 1.5 kohm, R1 about 1 kohm (SNVS124); LM2576 1 kohm
# to 5 kohm (SNVS107).
_LOW_DIVIDER_R1_RANGE = (('lm2596', 240, 1500), ('lm2576', 1000, 5000))

_FB_IMPEDANCE_MIN = 1000
_FB_IMPEDANCE_MAX = 1000000


def validate_feedback_stability(
    ctx: AnalysisContext,
    power_regulators: list[dict],
) -> list[dict]:
    """FS-001: Check regulator feedback networks for stability concerns."""
    findings: list[dict] = []
    cache_dir = getattr(ctx, 'cache_dir', None)

    for reg in power_regulators:
        ref = reg.get('ref', reg.get('reference', ''))
        fb_div = reg.get('feedback_divider')
        if not fb_div:
            continue

        r_top = fb_div.get('r_top', {}).get('ohms')
        r_bottom = fb_div.get('r_bottom', {}).get('ohms')
        if r_top is None or r_bottom is None:
            continue

        parallel_impedance = (r_top * r_bottom) / (r_top + r_bottom) if (r_top + r_bottom) > 0 else 0

        # Lookup wiring: probe regulator facts (informational only; validation
        # logic stays heuristic). cout_min and esr_range are not yet compared
        # against the schematic.
        mpn = reg.get('mpn') or ''
        if not mpn:
            comp_entry = ctx.comp_lookup.get(ref)
            mpn = (comp_entry.get('mpn') if comp_entry else '') or ''
        facts = get_facts(mpn, cache_dir=cache_dir, diagnostics=getattr(ctx, "diagnostics", None)) if mpn else None
        # facts probe is informational — confidence stays heuristic regardless.

        comp = ctx.comp_lookup.get(ref)
        # The datasheet dividers are the adjustable versions'; a fixed version ties FB to its output.
        adjustable = bool(comp) and lookup_regulator_vref(
            comp.get('value', ''), comp.get('lib_id', ''), mpn)[1] != 'fixed_suffix'
        min_load_adj = (fb_div.get('reference') == 'out_adj'
                        or (adjustable and (
                            match_ic_keywords(comp, _MIN_LOAD_ADJ_KEYWORDS)
                            or any(match_ic_keywords(comp, (kw,)) and lo <= r_bottom <= hi
                                   for kw, lo, hi in _LOW_DIVIDER_R1_RANGE))))
        if parallel_impedance < _FB_IMPEDANCE_MIN and not min_load_adj:
            findings.append(make_finding(
                detector='validate_feedback_stability', rule_id='FS-001', category='power_integrity',
                summary=f'Regulator {ref}: feedback divider impedance too low ({parallel_impedance:.0f}R)',
                description=f'Feedback divider for {ref} has parallel impedance of {parallel_impedance:.0f} ohms. Low impedance wastes quiescent current.',
                severity='info', confidence='heuristic', evidence_source='topology',
                components=[ref, fb_div['r_top'].get('ref', ''), fb_div['r_bottom'].get('ref', '')],
                recommendation=f'Increase divider resistors to achieve >{_FB_IMPEDANCE_MIN} ohm parallel impedance.',
                provenance=make_provenance('fs_stability_check', 'heuristic'),
                schema_era='v1.4',
                source=ctx.source,))

        if parallel_impedance > _FB_IMPEDANCE_MAX:
            findings.append(make_finding(
                detector='validate_feedback_stability', rule_id='FS-001', category='power_integrity',
                summary=f'Regulator {ref}: feedback divider impedance too high ({parallel_impedance/1000:.0f}k)',
                description=f'Feedback divider for {ref} has parallel impedance of {parallel_impedance/1000:.0f}k ohms. High impedance is noise-susceptible.',
                severity='warning', confidence='heuristic', evidence_source='topology',
                components=[ref, fb_div['r_top'].get('ref', ''), fb_div['r_bottom'].get('ref', '')],
                recommendation=f'Decrease divider resistors to below {_FB_IMPEDANCE_MAX/1000:.0f}k parallel impedance.',
                provenance=make_provenance('fs_stability_check', 'heuristic'),
                schema_era='v1.4',
                source=ctx.source,))

        # Only a compensation pin takes an external network; a capacitor on the feedback
        # node of an internally compensated part is not a compensation network.
        if (comp and match_ic_keywords(comp, _REQUIRES_COMPENSATION_KEYWORDS)
                and not match_ic_keywords(comp, _INTERNALLY_COMPENSATED_KEYWORDS)):
            check_net = get_pin_net(ctx, ref, ('COMP', 'CC', 'RC'))
            if check_net:
                # The network may sit behind a bridged-by-default solder jumper.
                comp_nets = [check_net] + _bridged_jumper_neighbor_nets(ctx, check_net)
                caps_on_fb = [p['component'] for n in comp_nets
                              for p in ctx.nets.get(n, {}).get('pins', [])
                              if ctx.comp_lookup.get(p['component'], {}).get('type') == 'capacitor']
                if not caps_on_fb:
                    findings.append(make_finding(
                        detector='validate_feedback_stability', rule_id='FS-001', category='power_integrity',
                        summary=f'Regulator {ref}: missing compensation capacitor',
                        description=f'Regulator {ref} ({part_label(comp)}) typically requires external compensation on {check_net}.',
                        severity='warning', confidence='heuristic', evidence_source='heuristic_rule',
                        components=[ref], nets=[check_net],
                        recommendation=f'Add a compensation network per {comp.get("value", "")} datasheet.',
                        impact='Regulator may oscillate or have poor transient response',
                        provenance=make_provenance('fs_stability_check', 'heuristic'),
                        schema_era='v1.4',
                        source=ctx.source,))

    return findings
