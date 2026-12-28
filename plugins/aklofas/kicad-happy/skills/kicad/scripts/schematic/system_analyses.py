"""System-level analyses (PDN impedance, sleep current, voltage derating, protocol compliance, power budget and sequencing, BOM optimization, test coverage, assembly complexity, USB compliance, inrush)."""
from __future__ import annotations

import math
import re
import sys
from kicad_core.diagnostics import record
from detector_helpers import (
    can_line, can_pin_pair, is_addressable_led, is_esd_array_ic, is_fitted, is_tvs_diode, is_type_c_rd,
    led_forward_voltage, part_label,
    type_c_cc_controller, type_c_rp,
)
from kicad_core.classify import ACTIVE_LOW_ENABLE_NAMES, gpio_port_pins, is_active_low_enable, is_touch_pad
from kicad_types import (
    AnalysisContext, vss_fed_from_negative_rail,
)
from pathlib import (
    Path,
)
from kicad_core.netnames import (
    _clean_hierarchical_name,
)
from schematic.net_analysis import (
    _estimate_rail_voltage,
    can_bus_pairs,
)
from kicad_core.values import (
    format_frequency as _format_frequency,
    component_value,
)
from finding_schema import (
    make_finding,
)
from kicad_core.parts import (
    LED_VF_BY_COLOR,
    MLCC_ESL,
    MLCC_ESR,
)
from kicad_core.pdn import (
    cap_branch_z,
    parallel_impedance,
)


def analyze_pdn_impedance(ctx: AnalysisContext, signal_analysis: dict | None = None) -> dict:
    """PDN impedance profiling per power rail.

    Groups all capacitors by power rail, estimates ESR/ESL from package size,
    computes combined impedance at frequency points (1 kHz to 1 GHz), and flags
    frequency gaps and anti-resonances.
    """
    components = ctx.components
    nets = ctx.nets
    pin_net = ctx.pin_net
    comp_lookup = ctx.comp_lookup
    ref_pins = ctx.ref_pins
    is_power_net = ctx.is_power_net
    is_ground = ctx.is_ground
    # EQ-062: |Z| = √(ESR²+(ωL-1/ωC)²) swept over frequency
    # Package-dependent parasitics
    # Typical MLCC parasitics — the tables EMC uses (kicad_core.parts)
    esl_by_pkg = MLCC_ESL
    # ESR for X5R/X7R at 1 MHz
    esr_base_by_pkg = MLCC_ESR

    def _extract_package_code(footprint: str) -> str | None:
        if not footprint:
            return None
        # Match common patterns like C_0402_1005Metric, R_0805_...
        m = re.search(r'(\d{4})_\d{4}Metric', footprint)
        if m:
            return m.group(1)
        # Direct 4-digit codes
        m = re.search(r'\b(0201|0402|0603|0805|1206|1210|1812|2220)\b', footprint)
        if m:
            return m.group(1)
        return None

    def _is_electrolytic_or_tantalum(comp: dict) -> bool:
        fp = comp.get("footprint", "").lower()
        val = comp.get("value", "").lower()
        lib = comp.get("lib_id", "").lower()
        combined = fp + " " + val + " " + lib
        if any(k in combined for k in ("electrolytic", "tantalum", "cp_", "c_radial", "c_axial")):
            return True
        # Large THT caps or large values without SMD footprint
        if "tht" in fp or "radial" in fp or "axial" in fp:
            return True
        return False

    # Build power rail -> caps mapping
    rail_caps: dict[str, list[dict]] = {}
    for net_name, net_info in nets.items():
        if net_name.startswith("__unnamed_"):
            continue
        if is_ground(net_name):
            continue
        if not is_power_net(net_name):
            continue

        for p in net_info["pins"]:
            comp = comp_lookup.get(p["component"])
            if not comp or comp["type"] != "capacitor":
                continue
            if not is_fitted(comp):
                continue
            # Use pre-computed parsed_values (has component_type context)
            cap_val = ctx.parsed_values.get(comp["reference"])
            if not cap_val or cap_val <= 0:
                continue
            # Check other pin goes to ground
            n1, _ = pin_net.get((p["component"], "1"), (None, None))
            n2, _ = pin_net.get((p["component"], "2"), (None, None))
            other = n2 if n1 == net_name else n1
            if not is_ground(other):
                continue

            pkg = _extract_package_code(comp.get("footprint", ""))
            is_elec = _is_electrolytic_or_tantalum(comp)
            if is_elec:
                esr = max(0.1, 0.5 / math.sqrt(cap_val * 1e6)) if cap_val > 0 else 0.5
                esl = 7.5e-9  # typical 5-10 nH
            elif pkg and pkg in esl_by_pkg:
                esl = esl_by_pkg[pkg]
                base_esr = esr_base_by_pkg.get(pkg, 0.015)
                # ESR scales roughly with 1/sqrt(C in uF), clamped
                c_uf = cap_val * 1e6
                esr = max(0.005, base_esr / math.sqrt(max(c_uf, 0.001)))
            else:
                # Unknown package — assume 0603 MLCC defaults
                esl = 0.5e-9
                c_uf = cap_val * 1e6
                esr = max(0.005, 0.012 / math.sqrt(max(c_uf, 0.001)))

            srf = 1.0 / (2.0 * math.pi * math.sqrt(esl * cap_val)) if esl > 0 and cap_val > 0 else 0

            cap_entry = {
                "ref": p["component"],
                "value": comp["value"],
                "farads": cap_val,
                "package": pkg,
                "esr_ohm": round(esr, 4),
                "esl_nH": round(esl * 1e9, 2),
                "srf_hz": round(srf),
                "srf_formatted": _format_frequency(srf) if srf > 0 else "N/A",
            }
            cap_entry["type"] = "electrolytic/tantalum" if is_elec else "MLCC"

            rail_caps.setdefault(net_name, []).append(cap_entry)

    if not rail_caps:
        return {}

    # Frequency sweep points: 1 kHz to 1 GHz, 10 points per decade
    freq_points = []
    f = 1e3
    while f <= 1.01e9:
        freq_points.append(f)
        f *= 10 ** 0.1  # 10 points per decade

    rails_result = {}
    observations = []

    for rail_name, caps in rail_caps.items():
        # Find VRM driving this rail (from signal_analysis)
        vrm_r_out = None
        vrm_bw = None
        if signal_analysis:
            for reg in signal_analysis.get("power_regulators", []):
                out_rail = reg.get("output_rail", "")
                if out_rail == rail_name:
                    topo = (reg.get("topology") or "").lower()
                    if topo in ("ldo", "linear"):
                        vrm_r_out = 0.05   # 50mΩ typical LDO output impedance
                        vrm_bw = 100e3     # 100kHz LDO bandwidth
                    else:
                        vrm_r_out = 0.1    # 100mΩ typical switching reg output impedance
                        vrm_bw = 50e3      # 50kHz switching reg bandwidth
                    break

        # Compute combined impedance at each frequency point
        impedance_profile = []
        for f in freq_points:
            # EQ-061: Z = ESR + j(2πfL - 1/(2πfC)) per cap, branches in parallel
            branches = [cap_branch_z(f, cap["farads"], cap["esr_ohm"], cap["esl_nH"] * 1e-9)
                        for cap in caps]
            if vrm_r_out is not None:
                # VRM output impedance: R_out, inductive above its bandwidth (+20 dB/decade)
                branches.append(complex(vrm_r_out, vrm_r_out * f / vrm_bw))
            z = parallel_impedance(branches)
            z_total = abs(z) if z is not None else 1e12
            impedance_profile.append({
                "freq_hz": round(f),
                "freq_formatted": _format_frequency(f),
                "impedance_ohm": round(z_total, 6),
            })

        # Find anti-resonance peaks (local maxima in impedance)
        anti_resonances = []
        for i in range(1, len(impedance_profile) - 1):
            z_prev = impedance_profile[i - 1]["impedance_ohm"]
            z_curr = impedance_profile[i]["impedance_ohm"]
            z_next = impedance_profile[i + 1]["impedance_ohm"]
            if z_curr > z_prev and z_curr > z_next:
                anti_resonances.append({
                    "freq_formatted": impedance_profile[i]["freq_formatted"],
                    "freq_hz": impedance_profile[i]["freq_hz"],
                    "impedance_ohm": z_curr,
                })

        # Find min impedance
        min_z = min(impedance_profile, key=lambda x: x["impedance_ohm"])

        rail_result = {
            "capacitors": caps,
            "cap_count": len(caps),
            "total_capacitance_uF": round(sum(c["farads"] for c in caps) * 1e6, 3),
            "impedance_profile": impedance_profile,
            "min_impedance": {
                "freq_formatted": min_z["freq_formatted"],
                "impedance_ohm": min_z["impedance_ohm"],
            },
        }
        if anti_resonances:
            rail_result["anti_resonances"] = anti_resonances
            for ar in anti_resonances:
                if ar["impedance_ohm"] > 1.0:
                    # Below about 2 MHz the peak is the regulator's inductive output against the
                    # bulk capacitance; a ceramic's self-resonance sits far above it.
                    remedy = ("consider adding cap with SRF near this frequency" if ar["freq_hz"] >= 2e6
                              else "add bulk capacitance or damping (ESR), or check the regulator's "
                                   "output impedance at this frequency")
                    observations.append(
                        f"{rail_name}: anti-resonance at {ar['freq_formatted']} "
                        f"({ar['impedance_ohm']:.3f} ohm) — {remedy}"
                    )

        # Check for frequency gaps: if all cap SRFs are below 100 MHz,
        # high-frequency decoupling may be lacking
        max_srf = max((c["srf_hz"] for c in caps), default=0)
        if max_srf < 100e6 and len(caps) > 0:
            observations.append(
                f"{rail_name}: highest SRF is {_format_frequency(max_srf)} — "
                f"consider adding small (100pF-1nF) MLCC for >100 MHz coverage"
            )

        rails_result[rail_name] = rail_result

    result = {"rails": rails_result}
    if observations:
        result["observations"] = observations
    return result


# below this, a resistor bridging a rail to ground/a signal net is a
# current-shunt/sense element, not a pull or bleeder -- a 5 mOhm shunt on
# VBAT computed a nonsensical 740 A "worst-case" pull-up current pre-floor.
SLEEP_PULL_MIN_OHM = 100.0


# Nominal cell voltages by the chemistry a battery symbol's value names.
_CELL_V = ((re.compile(r"lifepo|lfp\b"), 3.2),
           (re.compile(r"li-?ion|li-?po|lipo|18650|21700|14500|\blg mj1\b|\b\ds\d?p?\b"), 3.7),
           (re.compile(r"\b(?:cr|br|bu)\d{4}\b|ms621|\bcoin\b"), 3.0),
           (re.compile(r"ni-?mh|ni-?cd"), 1.2),
           (re.compile(r"(?<![a-wyz])aaa?\b|alkaline"), 1.5))
_CELL_COUNT = re.compile(r"(\d)\s*[x\u00d7]\s*(?:aa|aaa|cell)\b|\b(\d)s\d?p?\b|\b(\d)\s*cells?\b")
_EXPLICIT_V = re.compile(r"(?<![\d.])(\d{1,2}(?:\.\d+)?)\s*v\b")
_LI_ION_NOMINAL_V = 3.7


def _battery_value_voltage(comp: dict) -> float | None:
    """Nominal voltage a battery symbol states in its value (else its symbol name): an
    explicit voltage, else the cell count times the named chemistry's cell voltage; a
    dual-cell symbol is two cells."""
    for text in ((comp.get("value") or "").lower(),
                 (comp.get("lib_id") or "").rpartition(":")[2].lower()):
        m = _EXPLICIT_V.search(text.replace("_", " "))
        if m:
            return float(m.group(1))
        cell_v = next((v for rx, v in _CELL_V if rx.search(text)), None)
        if cell_v is None:
            continue
        m = _CELL_COUNT.search(text)
        if m:
            cells = int(next(g for g in m.groups() if g))
        elif "dual" in (comp.get("lib_id") or "").lower():
            cells = 2
        else:
            cells = 1
        return round(cells * cell_v, 2)
    return None


def _batteries_on(ctx: AnalysisContext, batteries: list, used: set, nets: set) -> list:
    return [c for c in batteries if c["reference"] not in used
            and nets & {n for n, _ in ctx.ref_pins.get(c["reference"], {}).values()}]


def _battery_rail_voltage(ctx: AnalysisContext, rail: str) -> float:
    """A battery-named rail's voltage: the sum of the battery symbols stacked in series from
    the rail (or from one series part away: a reverse-polarity FET or diode, a fuse, a
    switch); else one Li-ion cell, 3.7 V."""
    starts = {rail}
    for p in ctx.nets.get(rail, {}).get("pins", []):
        comp = ctx.comp_lookup.get(p["component"])
        if comp and comp["type"] != "battery":
            starts.update(n for n, _ in ctx.ref_pins.get(p["component"], {}).values()
                          if n and not ctx.is_ground(n))
    batteries = [c for c in ctx.components if c["type"] == "battery"]
    found = set()
    for start in starts:
        net, total, used = start, 0.0, set()
        while net and not ctx.is_ground(net):
            here = _batteries_on(ctx, batteries, used, {net})
            if not here and total:
                # cells joined through a jumper, switch or FET
                hop = {n for p in ctx.nets.get(net, {}).get("pins", [])
                       if ctx.comp_lookup.get(p["component"], {}).get("type") != "battery"
                       for n, _ in ctx.ref_pins.get(p["component"], {}).values() if n and n != net}
                here = _batteries_on(ctx, batteries, used, hop)
                if len(here) == 1:
                    net = next(n for n, _ in ctx.ref_pins.get(here[0]["reference"], {}).values() if n in hop)
            if len(here) != 1:
                break
            v = _battery_value_voltage(here[0])
            if not v:
                total = 0.0
                break
            bref = here[0]["reference"]
            # the far terminal; a net only this symbol touches links its own cells
            others = {n for n, _ in ctx.ref_pins.get(bref, {}).values() if n and n != net
                      and any(p["component"] != bref for p in ctx.nets.get(n, {}).get("pins", []))}
            if len(others) != 1:
                total = 0.0  # a battery symbol with more than two terminals
                break
            used.add(bref)
            total += v
            net = others.pop()
        if total:
            found.add(round(total, 2))
    return found.pop() if len(found) == 1 else _LI_ION_NOMINAL_V


def analyze_sleep_current(ctx: AnalysisContext,
                          signal_analysis: dict | None = None,
                          power_sequencing: dict | None = None) -> dict:
    """Sleep/quiescent current audit.

    Finds all always-on current paths: resistive dividers between power and
    ground, pull-up/pull-down resistors to power rails, LED indicators, and
    regulator quiescent currents (estimated from part family).
    """
    components = ctx.components
    nets = ctx.nets
    pin_net = ctx.pin_net
    comp_lookup = ctx.comp_lookup
    ref_pins = ctx.ref_pins
    is_power_net = ctx.is_power_net
    is_ground = ctx.is_ground
    rail_currents: dict[str, list[dict]] = {}
    _get_two_pin_nets = ctx.get_two_pin_nets

    # rail voltage resolution that also knows about battery rails
    # (VBAT/+BATT) and regulator estimated_vout, not just names
    # _estimate_rail_voltage() can parse a number out of.
    _battery_rail_re = re.compile(r'^\+?(BATT?|VBATT?|BATTERY|BAT\+)$', re.IGNORECASE)
    _reg_vout_by_rail: dict[str, float] = {}
    if signal_analysis:
        for _reg in signal_analysis.get("power_regulators", []):
            _out_rail = _reg.get("output_rail", "")
            _vout = _reg.get("estimated_vout")
            if _out_rail and _vout:
                _reg_vout_by_rail.setdefault(_out_rail, _vout)

    def _estimated_rail_voltage(name: str) -> float | None:
        v = _estimate_rail_voltage(name)
        if v is None:
            v = ctx.rail_voltage(name)
        if v is None and signal_analysis:
            v = signal_analysis.get("rail_voltages", {}).get(_clean_hierarchical_name(name))
        if v is None:
            v = _reg_vout_by_rail.get(name)
        if v is None and name and _battery_rail_re.match(name):
            v = _battery_rail_voltage(ctx, name)
        return v

    def _rail_voltage(name: str) -> float | None:
        v = ctx.rail_voltage_or(name, _estimated_rail_voltage)
        # Sleep draw scales with the rail's magnitude, so a negative rail
        # contributes |V|/R like a positive one.
        return abs(v) if v is not None else None

    # --- Resistors between power and ground ---
    _seen_refs = set()
    for comp in components:
        if comp["type"] != "resistor" or not is_fitted(comp):
            continue
        ref = comp["reference"]
        if ref in _seen_refs:
            continue
        _seen_refs.add(ref)
        r_val = component_value(comp, component_type="resistor")
        if not r_val or r_val <= 0:
            continue
        n1, n2 = _get_two_pin_nets(ref)
        if not n1 or not n2:
            continue

        pwr_net = None
        gnd_net = None
        if is_power_net(n1) and not is_ground(n1) and is_ground(n2):
            pwr_net, gnd_net = n1, n2
        elif is_power_net(n2) and not is_ground(n2) and is_ground(n1):
            pwr_net, gnd_net = n2, n1

        if pwr_net and gnd_net:
            if r_val < SLEEP_PULL_MIN_OHM:
                # a sub-100 Ohm resistor bridging a rail straight
                # to ground is a shunt/sense element, not a bleeder --
                # don't guess a current for it.
                continue
            v_rail = _rail_voltage(pwr_net)
            if v_rail and v_rail > 0:
                current_a = v_rail / r_val
                entry = {
                    "ref": ref,
                    "value": comp["value"],
                    "type": "resistor_to_gnd",
                    "resistance_ohm": r_val,
                    "rail_voltage": v_rail,
                    "current_uA": round(current_a * 1e6, 2),
                }
                # Check if this is part of a voltage divider (second resistor on the non-gnd side)
                if pwr_net in nets:
                    other_resistors = [
                        p["component"] for p in nets[pwr_net]["pins"]
                        if p["component"] != ref
                        and comp_lookup.get(p["component"], {}).get("type") == "resistor"
                    ]
                    if other_resistors:
                        entry["note"] = f"part of divider with {', '.join(other_resistors)}"
                rail_currents.setdefault(pwr_net, []).append(entry)
            continue

        # Pull-up resistor: one side to power rail, other side to a signal net
        if is_power_net(n1) and not is_ground(n1) and not is_power_net(n2):
            pwr_net, sig_net = n1, n2
        elif is_power_net(n2) and not is_ground(n2) and not is_power_net(n1):
            pwr_net, sig_net = n2, n1
        else:
            continue

        v_rail = _rail_voltage(pwr_net)
        if not v_rail or v_rail <= 0:
            continue

        # classify the signal side before assuming worst-case V/R.
        # A second resistor to ground makes this a divider (DC = V/(R1+R2));
        # a shunt cap with no other DC sink makes it an RC filter (DC ~ 0).
        divider_r2_ref = None
        divider_r2_ohm = None
        has_shunt_cap = False
        has_other_dc_sink = False
        if sig_net in nets:
            for p in nets[sig_net]["pins"]:
                if p["component"] == ref:
                    continue
                oc = comp_lookup.get(p["component"])
                if not oc:
                    continue
                o_type = oc.get("type")
                if o_type == "resistor":
                    o1, o2 = _get_two_pin_nets(oc["reference"])
                    o_other = o2 if o1 == sig_net else o1
                    o_val = component_value(oc, component_type="resistor")
                    if o_other and is_ground(o_other) and o_val and o_val > 0:
                        if divider_r2_ref is None:
                            divider_r2_ref = oc["reference"]
                            divider_r2_ohm = o_val
                    else:
                        has_other_dc_sink = True
                elif o_type == "capacitor":
                    o1, o2 = _get_two_pin_nets(oc["reference"])
                    o_other = o2 if o1 == sig_net else o1
                    if o_other and is_ground(o_other):
                        has_shunt_cap = True
                elif o_type in ("switch", "led", "diode", "transistor"):
                    has_other_dc_sink = True

        if divider_r2_ref:
            current_a = v_rail / (r_val + divider_r2_ohm)
            rail_currents.setdefault(pwr_net, []).append({
                "ref": ref,
                "value": comp["value"],
                "type": "divider",
                "resistance_ohm": r_val,
                "divider_partner": divider_r2_ref,
                "total_resistance_ohm": round(r_val + divider_r2_ohm, 1),
                "rail_voltage": v_rail,
                "current_uA": round(current_a * 1e6, 2),
                "note": f"divider with {divider_r2_ref}: I = V/(R1+R2)",
            })
        elif has_shunt_cap and not has_other_dc_sink:
            rail_currents.setdefault(pwr_net, []).append({
                "ref": ref,
                "value": comp["value"],
                "type": "rc_filter",
                "resistance_ohm": r_val,
                "rail_voltage": v_rail,
                "current_uA": 0.0,
                "note": "series-R + shunt-C, no DC load — steady-state ~ 0",
            })
        elif r_val < SLEEP_PULL_MIN_OHM:
            # a sub-100 Ohm resistor here is a shunt/sense
            # element, not a pull -- don't guess a current for it.
            pass
        else:
            # Pull-up: worst case current is V/R (pin driven low)
            current_a = v_rail / r_val
            rail_currents.setdefault(pwr_net, []).append({
                "ref": ref,
                "value": comp["value"],
                "type": "pull_up",
                "resistance_ohm": r_val,
                "rail_voltage": v_rail,
                "current_uA": round(current_a * 1e6, 2),
                "note": "worst-case (signal driven low)",
            })

    # --- LEDs with series resistors ---
    _seen_led_refs = set()
    for comp in components:
        if comp["type"] != "led":
            continue
        ref = comp["reference"]
        if ref in _seen_led_refs:
            continue
        _seen_led_refs.add(ref)
        # Find nets connected to LED pins
        led_nets = [net for net, _ in ref_pins.get(ref, {}).values()]

        for net_name in led_nets:
            if not net_name or net_name not in nets:
                continue
            # Find series resistor on same net
            for p in nets[net_name]["pins"]:
                if p["component"] == ref:
                    continue
                r_comp = comp_lookup.get(p["component"])
                if not r_comp or r_comp["type"] != "resistor":
                    continue
                r_val = component_value(r_comp, component_type="resistor")
                if not r_val or r_val <= 0:
                    continue
                # Find what power rail this LED circuit connects to
                r_n1, r_n2 = _get_two_pin_nets(r_comp["reference"])
                for rn in (r_n1, r_n2):
                    if rn and rn != net_name and is_power_net(rn) and not is_ground(rn):
                        v_rail = _rail_voltage(rn)
                        if v_rail and v_rail > 0:
                            # LED forward voltage ~2V typical
                            v_led = 2.0
                            if v_rail > v_led:
                                current_a = (v_rail - v_led) / r_val
                                led_far = [n for n, _ in ref_pins.get(ref, {}).values()
                                           if n and n != net_name]
                                hardwired = (bool(led_far) and all(is_ground(n) for n in led_far)
                                             and all(is_fitted(c) for c in (comp, r_comp)))
                                rail_currents.setdefault(rn, []).append({
                                    "ref": ref,
                                    "value": comp.get("value", "LED"),
                                    "type": "led_indicator",
                                    "series_resistor": r_comp["reference"],
                                    "resistance_ohm": r_val,
                                    "rail_voltage": v_rail,
                                    "current_uA": round(current_a * 1e6, 2),
                                    "note": "assuming ~2V forward drop, always-on if no switch",
                                    "_hardwired": hardwired,
                                })

    # Drop pull_up entries that are actually LED current-limit
    # resistors. The LED loop above already emitted led_indicator entries
    # with series_resistor pointing at these refs, and the LED arithmetic
    # (V_rail - V_f)/R is the correct one. The pull_up branch's V_rail/R
    # arithmetic over-states the current by ~50% per LED. Symmetric with
    # the detection criterion: drop any ref that appears as BOTH a
    # pull_up entry AND an led_indicator's series_resistor on the same
    # rail.
    for _rail_name, _entries in rail_currents.items():
        _led_series = {e.get("series_resistor") for e in _entries
                       if e.get("type") == "led_indicator" and e.get("series_resistor")}
        if _led_series:
            rail_currents[_rail_name] = [
                e for e in _entries
                if not (e.get("type") == "pull_up" and e.get("ref") in _led_series)
            ]

    # --- Regulator quiescent current estimates ---
    # Use detected regulators from signal analysis to estimate Iq per output rail.
    # These are rough estimates based on part family — actual values depend on
    # load current, switching frequency, and mode (PFM vs PWM).
    _iq_estimates_uA: dict[str, float] = {
        # Part prefix → typical Iq in uA (from datasheets, sleep/shutdown mode)
        "TPS6": 15,      # TPS61xxx/62xxx — ~15-25 uA typical
        "TPS5": 100,     # TPS54xxx — ~100-300 uA typical (not ultra-low-power)
        "LMR51": 24,     # LMR514xx — 24 uA typical
        "LMR33": 25,     # LMR336xx — 24-30 uA
        "RT5": 20,       # Richtek RT56xx — ~20-40 uA
        "AP2112": 55,    # Diodes AP2112 LDO — 55 uA
        "AP6": 20,       # Diodes AP6xxx — ~20 uA
        "MIC29": 500,    # Microchip MIC29xxx — ~500 uA (older LDO)
        "MIC55": 100,    # Microchip MIC55xx — ~100 uA
        "LM317": 5000,   # LM317 — ~5 mA Iq
        "AMS1117": 5000, # AMS1117 — ~5 mA Iq
        "LD1117": 5000,  # LD1117 — ~5 mA Iq
        "XC6": 1,        # Torex XC6xxx — ~0.5-8 uA (ultra low power)
        "TLV71": 3.4,    # TI TLV713/715 — ~3.4 uA
        "TLV75": 18,     # TI TLV757 — ~18 uA
        "NCP1": 50,      # ON Semi NCP1xxx — ~50 uA
    }
    if signal_analysis:
        for reg in signal_analysis.get("power_regulators", []):
            out_rail = reg.get("output_rail", "")
            if not out_rail or not is_fitted(ctx.comp_lookup.get(reg["ref"]) or {}):
                continue
            # Look up Iq by part prefix
            reg_value = reg.get("value", "").upper()
            reg_lib = reg.get("lib_id", "").split(":")[-1].upper() if ":" in reg.get("lib_id", "") else ""
            iq_ua = None
            for prefix, iq in _iq_estimates_uA.items():
                if reg_value.startswith(prefix.upper()) or reg_lib.startswith(prefix.upper()):
                    iq_ua = iq
                    break
            if iq_ua is None:
                # Default estimate based on topology
                topo = reg.get("topology", "")
                if topo == "LDO":
                    iq_ua = 100  # generic LDO
                elif topo == "switching":
                    iq_ua = 50  # generic switcher
                else:
                    continue

            # Check if regulator has an EN pin that could disable it
            has_en = False
            for comp in components:
                if comp["reference"] == reg["ref"]:
                    for pin in comp.get("pins", []):
                        pn_upper = pin.get("name", "").upper()
                        if pn_upper in ("EN", "ENABLE", "ON/OFF", "ON", "SHDN", "CE"):
                            has_en = True
                            break
                    break

            rail_currents.setdefault(out_rail, []).append({
                "ref": reg["ref"],
                "value": reg.get("value", ""),
                "type": "regulator_iq",
                "current_uA": round(iq_ua, 2),
                "has_enable_pin": has_en,
                "note": f"estimated Iq ({'can be disabled via EN' if has_en else 'always-on, no EN pin detected'})",
            })

    for _rail_name in [r for r in rail_currents if ctx.rail_ignored(r)]:
        del rail_currents[_rail_name]
    if not rail_currents:
        return {}

    # Build set of disableable rails. When power_sequencing (real EN
    # connectivity from analyze_power_sequencing) is available, a rail is
    # only disableable if its regulator's EN pin is actually driven by
    # something (en_source == "controlled") — not merely because the part
    # happens to have an EN-named pin. Falls back to the old EN-pin-NAME
    # heuristic when power_sequencing wasn't supplied (back-compat).
    _controlled_rails: set[str] = set()
    _controlled_regs: set[str] = set()
    if power_sequencing:
        for d in power_sequencing.get("dependencies", []):
            if d.get("en_source") == "controlled":
                _controlled_rails.add(d.get("output_rail", ""))
                _controlled_regs.add(d.get("regulator", ""))

    if power_sequencing:
        _disableable_rails: set[str] = _controlled_rails
    else:
        _disableable_rails = set()
        if signal_analysis:
            for reg in signal_analysis.get("power_regulators", []):
                out_rail = reg.get("output_rail", "")
                if not out_rail:
                    continue
                for comp in components:
                    if comp["reference"] == reg.get("ref", ""):
                        for pin in comp.get("pins", []):
                            if pin.get("name", "").upper() in (
                                    "EN", "ENABLE", "ON/OFF", "ON", "SHDN", "CE"):
                                _disableable_rails.add(out_rail)
                        break

    # Add realistic state estimation to each entry
    for rail, entries in rail_currents.items():
        for e in entries:
            etype = e["type"]
            if etype == "pull_up":
                # Check if signal net connects to a pin powered by the same
                # rail (both ends at rail voltage → ~0µA)
                e["likely_state"] = "worst-case (signal driven low)"
                e["realistic_uA"] = e["current_uA"]
            elif etype == "led_indicator":
                # Only an LED whose far side is ground stays lit; one that returns
                # through an IC pin, a transistor or a switch is driven off.
                if not e.pop("_hardwired", False):
                    e["likely_state"] = "GPIO off during sleep"
                    e["realistic_uA"] = 0.0
                elif rail in _disableable_rails:
                    e["likely_state"] = "rail disabled during sleep"
                    e["realistic_uA"] = 0.0
                else:
                    e["likely_state"] = "always conducting"
                    e["realistic_uA"] = e["current_uA"]
            elif etype == "regulator_iq":
                # with real EN connectivity available, only a
                # regulator whose EN is actually driven (en_source ==
                # "controlled") counts as disableable — having an
                # EN-named pin isn't enough on its own.
                if power_sequencing:
                    can_disable = e["ref"] in _controlled_regs
                else:
                    can_disable = bool(e.get("has_enable_pin"))
                if can_disable:
                    e["likely_state"] = "can be disabled via EN"
                    e["realistic_uA"] = 0.0
                else:
                    e["likely_state"] = "always-on"
                    e["realistic_uA"] = e["current_uA"]
                    if e.get("has_enable_pin"):
                        e["note"] = "estimated Iq (always-on, EN not switched)"
            elif etype == "resistor_to_gnd":
                if rail in _disableable_rails:
                    e["likely_state"] = "rail disabled during sleep"
                    e["realistic_uA"] = 0.0
                else:
                    e["likely_state"] = "always conducting"
                    e["realistic_uA"] = e["current_uA"]
            elif etype == "divider":
                if rail in _disableable_rails:
                    e["likely_state"] = "rail disabled during sleep"
                    e["realistic_uA"] = 0.0
                else:
                    e["likely_state"] = "always conducting"
                    e["realistic_uA"] = e["current_uA"]
            elif etype == "rc_filter":
                e["likely_state"] = "no DC path (shunt cap only)"
                e["realistic_uA"] = 0.0

    # Summarize per rail — split always-on vs conditional (pull-ups)
    result_rails = {}
    always_on_uA = 0.0
    conditional_uA = 0.0
    realistic_uA = 0.0
    for rail, entries in rail_currents.items():
        rail_always = sum(e["current_uA"] for e in entries if e["type"] != "pull_up")
        rail_cond = sum(e["current_uA"] for e in entries if e["type"] == "pull_up")
        rail_realistic = sum(e.get("realistic_uA", e["current_uA"]) for e in entries)
        always_on_uA += rail_always
        conditional_uA += rail_cond
        realistic_uA += rail_realistic
        result_rails[rail] = {
            "current_paths": entries,
            "total_uA": round(rail_always + rail_cond, 2),
            "always_on_uA": round(rail_always, 2),
            "conditional_uA": round(rail_cond, 2),
            "realistic_uA": round(rail_realistic, 2),
        }

    observations = [
        f"Always-on current: {always_on_uA:.1f} uA ({always_on_uA / 1000:.2f} mA)"
    ]
    if conditional_uA > 0:
        observations.append(
            f"Conditional current (pull-ups, worst-case): {conditional_uA:.1f} uA ({conditional_uA / 1000:.2f} mA)"
        )
    observations.append(
        f"Realistic sleep estimate: {realistic_uA:.1f} uA ({realistic_uA / 1000:.2f} mA)"
    )

    return {
        "rails": result_rails,
        "total_estimated_sleep_uA": round(always_on_uA, 2),
        "conditional_pull_up_uA": round(conditional_uA, 2),
        "realistic_total_uA": round(realistic_uA, 2),
        "observations": observations,
    }


_DERATING_PROFILES = {
    "commercial": {
        "ceramic_cap": 0.50, "electrolytic_cap": 0.80, "tantalum_cap": 0.80, "unknown_cap": 0.50,
        "ic_abs_max": 0.90, "resistor_power": 0.50,
        "over_designed_cap_margin": 0.80, "over_designed_res_margin": 0.90,
    },
    "military": {
        "ceramic_cap": 0.40, "electrolytic_cap": 0.60, "tantalum_cap": 0.50, "unknown_cap": 0.40,
        "ic_abs_max": 0.80, "resistor_power": 0.50,
        "over_designed_cap_margin": 0.85, "over_designed_res_margin": 0.95,
    },
    "automotive": {
        "ceramic_cap": 0.50, "electrolytic_cap": 0.70, "tantalum_cap": 0.60, "unknown_cap": 0.50,
        "ic_abs_max": 0.85, "resistor_power": 0.50,
        "over_designed_cap_margin": 0.80, "over_designed_res_margin": 0.90,
    },
}


def analyze_voltage_derating(ctx: AnalysisContext, signal_analysis: dict,
                             project_dir: str | None = None,
                             derating_profile: str = "commercial") -> list[dict]:
    """Check component voltage/power ratings against applied conditions.

    Checks capacitors (voltage derating by dielectric type), IC absolute
    max voltage (from datasheet extraction cache), and resistor power
    dissipation (from footprint package size). Also flags over-designed
    components as cost/size optimization opportunities.

    Derating profiles: 'commercial' (default), 'military', 'automotive'.
    """
    components = ctx.components
    nets = ctx.nets
    pin_net = ctx.pin_net
    is_power_net = ctx.is_power_net
    is_ground = ctx.is_ground

    def _parse_voltage_rating(value_str: str) -> float | None:
        if not value_str:
            return None
        for part in re.split(r'[/\s]+', value_str):
            m = re.match(r'^(\d+\.?\d*)\s*[Vv]$', part.strip())
            if m:
                return float(m.group(1))
        return None

    def _classify_cap_dielectric(comp: dict) -> str:
        text = " ".join([comp.get("value", ""), comp.get("footprint", ""),
                         comp.get("description", "")]).upper()
        if any(kw in text for kw in ("X5R", "X7R", "X6S", "X8R", "C0G", "NP0", "COG", "Y5V", "Z5U", "MLCC")):
            return "ceramic"
        if any(kw in text for kw in ("ELECTROLYTIC", "ELCO", "POLAR")) or "CP_ELEC" in text or "CP_" in text:
            return "electrolytic"
        if any(kw in text for kw in ("TANTALUM", "TANT")):
            return "tantalum"
        if "Capacitor_SMD:C_" in comp.get("footprint", ""):
            return "ceramic"
        return "unknown"

    def _estimated_rail_voltage(net_name):
        for reg in signal_analysis.get("power_regulators", []):
            if reg.get("output_rail") == net_name:
                v = reg.get("estimated_vout")
                if v:
                    return v
        v = ctx.rail_by_net.get(net_name)
        return v if v is not None else _estimate_rail_voltage(net_name)

    def _get_rail_voltage(net_name):
        return ctx.rail_voltage_or(net_name, _estimated_rail_voltage)

    def _find_power_net(ref):
        n1, _ = pin_net.get((ref, "1"), (None, None))
        n2, _ = pin_net.get((ref, "2"), (None, None))
        pwr_net = gnd_net = None
        if n1 and is_power_net(n1) and not is_ground(n1):
            pwr_net = n1
        if n2 and is_power_net(n2) and not is_ground(n2):
            pwr_net = pwr_net or n2
        if n1 and is_ground(n1):
            gnd_net = n1
        if n2 and is_ground(n2):
            gnd_net = gnd_net or n2
        if pwr_net and gnd_net and vss_fed_from_negative_rail(ctx, gnd_net, _get_rail_voltage(pwr_net)):
            gnd_net = None
        return pwr_net, gnd_net, n1, n2

    def _read_ic_abs_max(mpn: str) -> dict | None:
        if not project_dir or not mpn:
            return None
        try:
            from datasheet_types.cache_reader import safe_extract_dir
        except ImportError:     # no datasheet_types, no extraction cache
            return None
        extracted_dir = safe_extract_dir(Path(project_dir) / "datasheets" / "extracted")
        if extracted_dir is None:
            return None
        ds_scripts = str(Path(__file__).resolve().parents[3] / "datasheets" / "scripts")
        if ds_scripts not in sys.path:
            sys.path.insert(0, ds_scripts)
        try:
            from datasheet_extract_cache import find_extraction
        except ImportError:
            return None
        # v1.4 extractions keep abs-max ratings per supply domain (AM-001 reads them), not
        # as the part-level absolute_maximum_ratings this check uses.
        data, extract_path = find_extraction(extracted_dir, mpn, v14_first=False)
        if extract_path is None:
            return None
        if data is None:
            record(getattr(ctx, "diagnostics", None),
                   "schematic.system_analyses.analyze_voltage_derating",
                   ValueError(f"{extract_path.name} is not a readable JSON object"),
                   f"IC abs-max derating skipped for {mpn}")
            return None
        abs_max = data.get("absolute_maximum_ratings")
        return abs_max if isinstance(abs_max, dict) else None

    profile = _DERATING_PROFILES.get(derating_profile, _DERATING_PROFILES["commercial"])
    _CAP_DERATING = {"ceramic": profile["ceramic_cap"], "electrolytic": profile["electrolytic_cap"],
                     "tantalum": profile["tantalum_cap"], "unknown": profile["unknown_cap"]}
    _RESISTOR_POWER_RATING = {"0201": 0.05, "0402": 0.0625, "0603": 0.1, "0805": 0.125,
                              "1206": 0.25, "1210": 0.5, "2010": 0.75, "2512": 1.0}

    findings: list[dict] = []

    # ---- Capacitor voltage derating ----
    for comp in components:
        if comp["type"] != "capacitor" or not is_fitted(comp):
            continue
        rated_v = _parse_voltage_rating(comp.get("value", ""))
        if not rated_v:
            continue
        ref = comp["reference"]
        pwr_net, gnd_net, n1, n2 = _find_power_net(ref)
        if not pwr_net:
            continue
        v_rail = _get_rail_voltage(pwr_net)
        # A cap between two rails of known voltage sees their difference
        other_rail = n2 if pwr_net == n1 else n1
        v_other = (_get_rail_voltage(other_rail)
                   if v_rail is not None and not gnd_net and other_rail
                   and other_rail != pwr_net and is_power_net(other_rail) else None)
        if v_other is None:
            other_rail = None
        else:
            v_rail = round(v_rail - v_other, 6)
        v_rail = abs(v_rail) if v_rail is not None else None  # stress is the magnitude
        if v_rail is None or v_rail <= 0:
            continue
        where = f"across {pwr_net} and {other_rail}" if other_rail else f"on {pwr_net}"
        dielectric = _classify_cap_dielectric(comp)
        derating_factor = _CAP_DERATING.get(dielectric, 0.50)
        max_working_v = rated_v * derating_factor
        margin_pct = ((rated_v - v_rail) / rated_v) * 100 if rated_v > 0 else 0
        severity = derating_rule = None
        if v_rail > rated_v:
            severity, derating_rule = "critical", "exceeds_rated_voltage"
        elif v_rail > max_working_v:
            severity, derating_rule = "warning", f"{dielectric}_{int(derating_factor * 100)}pct"
        if severity:
            findings.append(make_finding(
                detector="analyze_voltage_derating", rule_id="VD-001",
                category="component_derating",
                summary=(f"{ref} ({part_label(comp)}) {'exceeds' if severity == 'critical' else 'has marginal'} "
                         f"voltage derating {where} ({v_rail:.1f}V on {rated_v:.0f}V {dielectric} cap)"),
                description=(f"Applied {v_rail:.1f}V {where}; {rated_v:.0f}V-rated {dielectric} capacitor. "
                             f"Derating rule: {derating_rule}. Margin {round(margin_pct, 1)}%."),
                severity="error" if severity == "critical" else "warning",
                confidence="heuristic", evidence_source="topology",
                components=[ref], nets=[pwr_net],
                recommendation=("Increase capacitor voltage rating." if severity == "critical"
                                else f"Consider a higher voltage rating — {dielectric} caps need derating margin."),
                impact="Capacitor may fail short under applied voltage." if severity == "critical" else "",
                derating_rule=derating_rule, rail=pwr_net, rail_voltage=v_rail,
                rated_voltage=rated_v, margin_pct=round(margin_pct, 1), dielectric=dielectric,
            schema_era="v3.0",
                **ctx.rail_source_fields(pwr_net, other_rail),
            ))
        elif margin_pct > profile["over_designed_cap_margin"] * 100:
            suggested_v = v_rail * 2.5
            suggested_ratings = [v for v in (6.3, 10, 16, 25, 50, 100) if v >= suggested_v]
            suggestion = ""
            if suggested_ratings and suggested_ratings[0] < rated_v:
                suggestion = (f"Consider {suggested_ratings[0]:.0f}V rating — "
                              f"{rated_v:.0f}V is significantly over-designed for a {v_rail:.1f}V rail")
            findings.append(make_finding(
                detector="analyze_voltage_derating", rule_id="VD-004",
                category="component_derating",
                summary=(f"{ref} ({part_label(comp)}) is over-designed across {pwr_net} and {other_rail} "
                         f"({rated_v:.0f}V on {v_rail:.1f}V)" if other_rail else
                         f"{ref} ({part_label(comp)}) is over-designed for {pwr_net} ({rated_v:.0f}V on {v_rail:.1f}V rail)"),
                description=(f"{rated_v:.0f}V-rated capacitor with {v_rail:.1f}V {where} — margin {round(margin_pct, 1)}%."
                             if other_rail else
                             f"{rated_v:.0f}V-rated capacitor on a {v_rail:.1f}V rail — margin {round(margin_pct, 1)}%."),
                severity="info", confidence="heuristic", evidence_source="topology",
                components=[ref], nets=[pwr_net],
                recommendation=suggestion or "Consider a lower voltage rating to reduce cost/size.",
                derating_rule="over_designed", rail=pwr_net, rail_voltage=v_rail,
                rated_voltage=rated_v, margin_pct=round(margin_pct, 1),
            schema_era="v3.0",
                **ctx.rail_source_fields(pwr_net, other_rail),
            ))

    # ---- IC absolute max voltage check ----
    abs_max_by_mpn: dict = {}   # read once per part, so a bad file is reported once
    for comp in components:
        if comp["type"] != "ic" or not is_fitted(comp):
            continue
        mpn = comp.get("mpn", "").strip()
        if not mpn or len(mpn) < 3:
            continue
        if mpn not in abs_max_by_mpn:
            abs_max_by_mpn[mpn] = _read_ic_abs_max(mpn)
        abs_max = abs_max_by_mpn[mpn]
        if not abs_max:
            continue
        ref = comp["reference"]
        vin_max = None
        for key in ("vin_max_v", "vcc_max_v", "supply_max_v", "vdd_max_v"):
            if abs_max.get(key) is not None:
                vin_max = abs_max[key]
                break
        if (not isinstance(vin_max, (int, float)) or isinstance(vin_max, bool)
                or not math.isfinite(vin_max)):
            continue
        max_rail_v = 0
        max_rail_name = ""
        for pin in comp.get("pins", []):
            net_name, _ = pin_net.get((ref, pin["number"]), (None, None))
            if not net_name or is_ground(net_name):
                continue
            if is_power_net(net_name):
                v = _get_rail_voltage(net_name)
                v = abs(v) if v is not None else None
                if v is not None and v > max_rail_v:
                    max_rail_v, max_rail_name = v, net_name
        if max_rail_v <= 0:
            continue
        margin_pct = ((vin_max - max_rail_v) / vin_max) * 100 if vin_max > 0 else 0
        if max_rail_v > vin_max:
            findings.append(make_finding(
                detector="analyze_voltage_derating", rule_id="VD-002",
                category="component_derating",
                summary=f"{ref} exceeds datasheet absolute-max voltage on {max_rail_name} ({max_rail_v:.1f}V > {vin_max:.1f}V)",
                description=(f"{ref} ({part_label(comp)}) sees {max_rail_v:.1f}V on {max_rail_name}; datasheet "
                             f"absolute-max input is {vin_max:.1f}V. Margin {round(margin_pct, 1)}%."),
                severity="error", confidence="datasheet-backed", evidence_source="datasheet",
                components=[ref], nets=[max_rail_name],
                recommendation="Reduce the rail voltage or select a part rated for this rail.",
                impact="Operating beyond absolute maximum risks immediate device damage.",
                derating_rule="exceeds_abs_max", rail=max_rail_name, rail_voltage=max_rail_v,
                abs_max_vin=vin_max, margin_pct=round(margin_pct, 1),
            schema_era="v3.0",
                **ctx.rail_source_fields(max_rail_name),
            ))
        elif margin_pct < 10:
            findings.append(make_finding(
                detector="analyze_voltage_derating", rule_id="VD-002",
                category="component_derating",
                summary=f"{ref} operates near datasheet absolute-max voltage on {max_rail_name} ({round(margin_pct, 1)}% margin)",
                description=(f"{ref} ({part_label(comp)}) sees {max_rail_v:.1f}V on {max_rail_name}; datasheet "
                             f"absolute-max input is {vin_max:.1f}V. Only {round(margin_pct, 1)}% margin."),
                severity="warning", confidence="datasheet-backed", evidence_source="datasheet",
                components=[ref], nets=[max_rail_name],
                recommendation="Confirm worst-case rail tolerance leaves margin to absolute max.",
                derating_rule="ic_10pct_abs_max", rail=max_rail_name, rail_voltage=max_rail_v,
                abs_max_vin=vin_max, margin_pct=round(margin_pct, 1),
            schema_era="v3.0",
                **ctx.rail_source_fields(max_rail_name),
            ))

    # ---- Resistor power dissipation check ----
    for comp in components:
        if comp["type"] != "resistor" or not is_fitted(comp):
            continue
        pv = comp.get("parsed_value") or component_value(comp, "resistor")
        if not pv or pv <= 0:
            continue
        ref = comp["reference"]
        pwr_net, gnd_net, n1, n2 = _find_power_net(ref)
        if not pwr_net or not gnd_net:
            v1 = _get_rail_voltage(n1) if n1 and is_power_net(n1) else None
            v2 = _get_rail_voltage(n2) if n2 and is_power_net(n2) else None
            # A sub-ohm part between two rails is a series shunt or link: its drop is I*R, not
            # the difference of the rail voltages.
            if v1 is not None and v2 is not None and v1 != v2 and pv >= 1.0:
                v_across = abs(v1 - v2)
            elif pwr_net and gnd_net:
                v_across = _get_rail_voltage(pwr_net)
                v_across = abs(v_across) if v_across is not None else None
            else:
                continue
        else:
            v_across = _get_rail_voltage(pwr_net)
            v_across = abs(v_across) if v_across is not None else None
        if v_across is None or v_across <= 0:
            continue
        power_w = (v_across ** 2) / pv
        fp = comp.get("footprint", "")
        pkg_match = re.search(r'(\d{4})_\d{4}Metric', fp)
        if not pkg_match:
            continue
        pkg = pkg_match.group(1)
        rated_power = _RESISTOR_POWER_RATING.get(pkg)
        if not rated_power:
            continue
        max_working_power = rated_power * profile["resistor_power"]
        margin_pct = ((rated_power - power_w) / rated_power) * 100 if rated_power > 0 else 0
        severity = derating_rule = None
        if power_w > rated_power:
            severity, derating_rule = "critical", "exceeds_rated_power"
        elif power_w > max_working_power:
            severity, derating_rule = "warning", "resistor_50pct_power"
        if severity:
            findings.append(make_finding(
                detector="analyze_voltage_derating", rule_id="VD-003",
                category="component_derating",
                summary=(f"{ref} ({part_label(comp)}) {'exceeds' if severity == 'critical' else 'has marginal'} "
                         f"power derating ({power_w*1000:.0f}mW on {rated_power*1000:.0f}mW {pkg})"),
                description=(f"{ref} dissipates ~{power_w*1000:.0f}mW ({v_across:.1f}V across {pv:.0f}Ω); "
                             f"{pkg} package rated {rated_power*1000:.0f}mW. Derating rule: {derating_rule}. "
                             f"Margin {round(margin_pct, 1)}%."),
                severity="error" if severity == "critical" else "warning",
                confidence="heuristic", evidence_source="topology",
                components=[ref], nets=[pwr_net or n1] if (pwr_net or n1) else [],
                recommendation=("Use a larger package or higher power rating." if severity == "critical"
                                else "Consider a larger package for power derating margin."),
                impact="Resistor may overheat or fail open." if severity == "critical" else "",
                derating_rule=derating_rule, voltage_across=v_across, resistance_ohms=pv,
                estimated_power_w=round(power_w, 4), rated_power_w=rated_power, package=pkg,
                margin_pct=round(margin_pct, 1),
                schema_era="v3.0",
                **ctx.rail_source_fields(pwr_net, n1, n2),
            ))
        elif margin_pct > profile["over_designed_res_margin"] * 100:
            pkg_sizes = ["0201", "0402", "0603", "0805", "1206", "1210", "2010", "2512"]
            suggested_pkg = None
            for p in pkg_sizes:
                p_rated = _RESISTOR_POWER_RATING.get(p, 0)
                if p_rated > 0 and power_w <= p_rated * profile["resistor_power"]:
                    suggested_pkg = p
                    break
            suggestion = ""
            if suggested_pkg and suggested_pkg != pkg:
                suggestion = (f"Consider {suggested_pkg} package — {pkg} is significantly "
                              f"over-designed ({power_w*1000:.1f}mW vs {rated_power*1000:.0f}mW rated)")
            findings.append(make_finding(
                detector="analyze_voltage_derating", rule_id="VD-004",
                category="component_derating",
                summary=f"{ref} ({part_label(comp)}) package is over-designed ({power_w*1000:.1f}mW in {pkg})",
                description=f"{ref} dissipates ~{power_w*1000:.1f}mW in a {pkg} ({rated_power*1000:.0f}mW rated) — margin {round(margin_pct, 1)}%.",
                severity="info", confidence="heuristic", evidence_source="topology",
                components=[ref], nets=[],
                recommendation=suggestion or "Consider a smaller package to reduce cost/size.",
                derating_rule="over_designed", estimated_power_w=round(power_w, 4),
                rated_power_w=rated_power, package=pkg, margin_pct=round(margin_pct, 1),
            schema_era="v3.0",
                **ctx.rail_source_fields(pwr_net, n1, n2),
            ))

    # ---- Return findings ----
    return findings


def _pull_up_rail_voltage(ctx: AnalysisContext, rail: str | None) -> float | None:
    """The rail map's voltage for a pull-up rail; a supply rail the map has no voltage
    for falls back to its name, as the pull-up voltage compatibility check does. A net that is not a
    supply (a USB data line, say) gets no voltage from its name."""
    v = ctx.rail_voltage(rail)
    if v is None and ctx.is_power_net(rail):
        v = ctx.rail_voltage_or(rail, _estimate_rail_voltage)
    return v


# parts a CAN bus line passes through between the transceiver and the connector
_CAN_SERIES_TYPES = frozenset({"resistor", "inductor", "ferrite_bead", "filter", "net_tie"})


def analyze_protocol_compliance(components: list[dict], nets: dict,
                                design_analysis: dict, signal_analysis: dict,
                                pin_net: dict, *, ctx: AnalysisContext | None = None) -> dict:
    """Validate electrical characteristics of detected communication buses.

    The I2C VOL check reads pull-up rail voltages from ``ctx``'s rail map (a supply
    rail missing from it falls back to its name) and is skipped without a context.
    """
    # EQ-063: t_rise = 0.8473 × R × C (I2C rise time estimation)
    buses = design_analysis.get("bus_analysis", {})
    cross_domain = design_analysis.get("cross_domain_signals", [])
    power_domains = design_analysis.get("power_domains", {}).get("ic_power_rails", {})
    findings = []

    # ---- I2C validation ----
    i2c_buses = buses.get("i2c", [])
    if i2c_buses:
        sda_entries = [b for b in i2c_buses if b.get("line") == "SDA"]
        scl_entries = [b for b in i2c_buses if b.get("line") == "SCL"]
        for sda in sda_entries:
            checks, issues, obs = {}, [], []
            sda_net = sda["net"]
            sda_devs = set(d["ref"] if isinstance(d, dict) else d for d in sda.get("devices", []))
            scl = scl_net = None
            for s in scl_entries:
                if set(d["ref"] if isinstance(d, dict) else d for d in s.get("devices", [])) & sda_devs:
                    scl, scl_net = s, s["net"]
                    break
            sda_pullups = sda.get("pull_ups", [])
            scl_pullups = scl.get("pull_ups", []) if scl else []
            checks["pull_ups_present"] = {"sda": len(sda_pullups) > 0, "scl": len(scl_pullups) > 0,
                                          "status": "pass" if sda_pullups and scl_pullups else "fail"}
            if not sda_pullups:
                issues.append("SDA line missing pull-up resistor")
            if scl and not scl_pullups:
                issues.append("SCL line missing pull-up resistor")
            pullup_checks = {}
            for line_name, pullups in [("sda", sda_pullups), ("scl", scl_pullups)]:
                for pu in pullups:
                    ohms = pu.get("ohms", 0)
                    if ohms <= 0:
                        continue
                    valid_100k, valid_400k = 1000 <= ohms <= 10000, 1000 <= ohms <= 4700
                    pullup_checks[line_name] = {"ref": pu["ref"], "ohms": ohms,
                                                "valid_100khz": valid_100k, "valid_400khz": valid_400k}
                    if not valid_100k:
                        issues.append(f"{line_name.upper()} pull-up {pu['ref']}={pu['value']} "
                                      f"({ohms:.0f}Ω) outside valid range for standard mode (1K-10K)")
                    elif not valid_400k:
                        obs.append(f"{line_name.upper()} pull-up {pu['ref']}={pu['value']} valid for "
                                   f"standard mode but too high for fast mode (max 4.7K)")
            if pullup_checks:
                all_100k = all(v.get("valid_100khz", False) for v in pullup_checks.values())
                checks["pull_up_value"] = {**pullup_checks, "status": "pass" if all_100k else "fail"}
            rise_checks = {}
            for line_name, pullups, entry in [("sda", sda_pullups, sda), ("scl", scl_pullups, scl)]:
                if not pullups or not entry:
                    continue
                ohms = pullups[0].get("ohms", 0)
                if ohms <= 0:
                    continue
                c_bus_pf = entry.get("estimated_bus_capacitance_pF", 10) + 10
                t_rise_ns = 0.8473 * ohms * c_bus_pf * 1e-3
                rise_checks[line_name] = {"rise_time_ns": round(t_rise_ns, 1), "bus_capacitance_pF": c_bus_pf,
                                          "max_100khz_ns": 1000, "max_400khz_ns": 300,
                                          "valid_100khz": t_rise_ns <= 1000, "valid_400khz": t_rise_ns <= 300}
                if t_rise_ns > 1000:
                    issues.append(f"{line_name.upper()} rise time {t_rise_ns:.0f}ns exceeds standard mode max (1000ns)")
                elif t_rise_ns > 300:
                    obs.append(f"{line_name.upper()} rise time {t_rise_ns:.0f}ns OK for standard mode but exceeds fast mode max (300ns)")
            if rise_checks:
                checks["rise_time"] = rise_checks
            if sda_pullups:
                pu_rail = sda_pullups[0].get("to_rail", "")
                pu_voltage = _estimate_rail_voltage(pu_rail) if pu_rail else None
                device_voltages = set()
                # a device fits the pull-up when one of its rails does (an RP2040's 1.1 V core
                # beside its 3.3 V I/O rail, a level shifter's rail on the other side)
                unmatched = set()
                for dev in sda.get("devices", []):
                    dev_ref = dev["ref"] if isinstance(dev, dict) else dev
                    dev_voltages = set()
                    for rail_info in power_domains.get(dev_ref, {}).get("power_rails", []):
                        v = _estimate_rail_voltage(rail_info) if isinstance(rail_info, str) else None
                        if v and v > 0:  # a negative supply is not the bus logic level
                            dev_voltages.add(v)
                    device_voltages |= dev_voltages
                    if pu_voltage and dev_voltages and all(abs(v - pu_voltage) > 0.5 for v in dev_voltages):
                        unmatched |= dev_voltages
                if pu_voltage and device_voltages:
                    mismatched = [v for v in device_voltages if v in unmatched]
                    status = "fail" if mismatched else "pass"
                    checks["voltage_compatibility"] = {"pull_up_rail": pu_rail, "pull_up_voltage": pu_voltage,
                                                       "device_voltages": sorted(device_voltages), "status": status}
                    if mismatched:
                        issues.append(f"Pull-up rail {pu_rail} ({pu_voltage}V) but device(s) on "
                                      f"{', '.join(f'{v}V' for v in mismatched)} — voltage mismatch")
            # UM10204 eq. 1 and Table 10: Rp(min) = (VDD - 0.4 V) / 3 mA in Standard and
            # Fast mode. The fitted pull-ups on a line sink together, so they combine
            # as one Thevenin source. Each line is judged; the worse one is reported.
            iol_ma = 3
            worst = None
            for line_name, line_pullups in (("sda", sda_pullups), ("scl", scl_pullups)):
                vol_pullups = [pu for pu in line_pullups if ctx and pu.get("ohms", 0) > 0
                               and is_fitted(ctx.comp_lookup.get(pu.get("ref")) or {})]
                vol_rails = [_pull_up_rail_voltage(ctx, pu.get("to_rail")) for pu in vol_pullups]
                if not vol_pullups or any(v is None for v in vol_rails):
                    continue
                g_total = sum(1 / pu["ohms"] for pu in vol_pullups)
                r_pu = 1 / g_total
                v_pu = r_pu * sum(v / pu["ohms"] for v, pu in zip(vol_rails, vol_pullups))
                # UM10204 specifies buses up to 5.5 V; a higher pull-up voltage is a bad rail estimate.
                if not 0.4 < v_pu <= 5.5:
                    continue
                r_min = (v_pu - 0.4) / (iol_ma * 1e-3)
                if r_pu < r_min:
                    issues.append(
                        f"{line_name.upper()} pull-up {r_pu:.0f}\u03a9 to {v_pu:g}V is below the "
                        f"{r_min:.0f}\u03a9 minimum for VOL \u2264 0.4V at {iol_ma}mA sink")
                    if worst is None or r_pu / r_min < worst[0]:
                        speed = ("fast" if checks.get("rise_time", {}).get(line_name, {}).get("valid_400khz")
                                 else "standard")
                        worst = (r_pu / r_min, {
                            "status": "warning",
                            "pull_up_ohms": round(r_pu),
                            "min_for_vol": round(r_min),
                            "pull_up_voltage": round(v_pu, 3),
                            "iol_ma": iol_ma,
                            "speed_mode": speed,
                        })
            if worst:
                checks["vol_compatibility"] = worst[1]

            # I2C bus current budget
            # Each device on the bus contributes leakage current (typically 1-10µA)
            # Total must not exceed pull-up sourcing capability
            n_devices = len(sda_devs)
            if n_devices > 0 and sda_pullups:
                # Conservative: 10µA leakage per device
                total_leakage_ua = n_devices * 10
                min_pu = min(pu.get("ohms", 10000) for pu in sda_pullups)
                pu_voltage = checks.get("voltage_compatibility", {}).get("pull_up_voltage")
                if pu_voltage:
                    pull_up_current_ua = (pu_voltage / min_pu) * 1e6
                    if total_leakage_ua > pull_up_current_ua * 0.1:
                        # Leakage exceeds 10% of pull-up current
                        checks["bus_current_budget"] = {
                            "status": "warning",
                            "device_count": n_devices,
                            "estimated_leakage_ua": total_leakage_ua,
                            "pull_up_current_ua": round(pull_up_current_ua),
                        }
                        issues.append(
                            f"I2C bus has {n_devices} devices with ~{total_leakage_ua}\u00b5A "
                            f"total leakage vs {pull_up_current_ua:.0f}\u00b5A pull-up capacity")

            if checks:
                # Merge SDA + SCL device lists, deduplicate by ref
                _all_devs = sda.get("devices", []) + (scl.get("devices", []) if scl else [])
                _seen_refs: set[str] = set()
                _merged_devs: list = []
                for _d in _all_devs:
                    _r = _d["ref"] if isinstance(_d, dict) else _d
                    if _r not in _seen_refs:
                        _seen_refs.add(_r)
                        _merged_devs.append(_d)
                _merged_devs.sort(key=lambda d: d["ref"] if isinstance(d, dict) else d)
                entry_result = {"protocol": "i2c", "sda_net": sda_net, "scl_net": scl_net,
                                "devices": _merged_devs,
                                "checks": checks}
                if issues:
                    entry_result["issues"] = issues
                if obs:
                    entry_result["observations"] = obs
                findings.append(entry_result)

    # ---- SPI validation ----
    for spi in buses.get("spi", []):
        issues = []
        spi_checks: dict = {}
        load_count = spi.get("load_count", 0)
        cs_count = spi.get("chip_select_count", 0)
        if load_count > 1 and cs_count < load_count - 1:
            issues.append(f"{load_count} SPI devices but only {cs_count} CS line(s) — need {load_count - 1}")

        # SPI clock frequency advisory
        # High device counts (>4 devices) increase capacitive loading on SCK
        spi_sigs = spi.get("signals", {})
        sck_sig = spi_sigs.get("SCK", {})
        n_spi_devs = len(sck_sig.get("devices", [])) if isinstance(sck_sig, dict) else 0
        if n_spi_devs == 0:
            n_spi_devs = load_count
        if n_spi_devs > 4:
            issues.append(
                f"SPI bus has {n_spi_devs} devices — capacitive loading may "
                f"limit maximum clock frequency. Consider buffered clock.")
            spi_checks["device_loading"] = {
                "status": "warning",
                "device_count": n_spi_devs,
            }

        # SPI signal integrity advisory for high-speed designs
        # Flag when SPI bus has >2 devices and no series termination detected
        if n_spi_devs > 2:
            has_series_r = False
            for sig_name in ("MOSI", "MISO", "SCK"):
                sig = spi_sigs.get(sig_name, {})
                if isinstance(sig, dict):
                    for dev_ref in sig.get("devices", []):
                        comp = next((c for c in components if c["reference"] == dev_ref), None)
                        if comp and comp.get("type") == "resistor":
                            has_series_r = True
                            break
                if has_series_r:
                    break
            if not has_series_r:
                spi_checks["signal_integrity"] = {
                    "status": "advisory",
                    "detail": "No series termination detected on multi-device SPI bus",
                }

        if issues or spi_checks:
            entry: dict = {"protocol": "spi", "bus_id": spi.get("bus_id", ""),
                           "load_count": load_count, "chip_select_count": cs_count}
            if issues:
                entry["issues"] = issues
            if spi_checks:
                entry["checks"] = spi_checks
            findings.append(entry)

    # ---- UART validation ----
    uart_buses = buses.get("uart", [])
    if uart_buses and cross_domain:
        uart_nets = {u["net"] for u in uart_buses}
        for xd in cross_domain:
            if xd.get("net", "") in uart_nets:
                domains = xd.get("power_domains", [])
                if len(domains) >= 2:
                    findings.append({"protocol": "uart", "net": xd["net"],
                                     "issues": [f"UART signal crosses voltage domains ({', '.join(domains)}) — level shifter may be needed"]})

    # RS-232 transceiver detection and swing validation
    if uart_buses:
        _rs232_keywords = ("max232", "sp232", "sp3232", "max3232", "st3232",
                           "icl232", "adm232", "sipex", "rs232", "rs-232",
                           "max202", "max211", "max213")
        # Build quick lookup from components list
        _comp_by_ref: dict = {c["reference"]: c for c in components}
        rs232_xcvrs: list[str] = []
        for uart_entry in uart_buses:
            for dev in uart_entry.get("devices", []):
                dev_ref = dev["ref"] if isinstance(dev, dict) else dev
                c = _comp_by_ref.get(dev_ref, {})
                val_lib = (c.get("value", "") + " " + c.get("lib_id", "")).lower()
                if any(k in val_lib for k in _rs232_keywords):
                    if dev_ref not in rs232_xcvrs:
                        rs232_xcvrs.append(dev_ref)

        if rs232_xcvrs:
            uart_checks: dict = {}
            uart_issues: list[str] = []
            uart_checks["rs232_transceiver"] = {
                "status": "pass",
                "transceivers": rs232_xcvrs,
                "detail": f"RS-232 transceiver(s) detected: {', '.join(rs232_xcvrs)}",
            }
            # Check for charge pump capacitors (RS-232 transceivers need external caps)
            cap_count = 0
            _seen_caps: set[str] = set()
            for xcvr_ref in rs232_xcvrs:
                for (pref, _pnum), (net_name, _) in pin_net.items():
                    if pref != xcvr_ref:
                        continue
                    if net_name and net_name in nets:
                        for p in nets[net_name]["pins"]:
                            pc = _comp_by_ref.get(p.get("component", ""), {})
                            if pc.get("type") == "capacitor" and pc["reference"] not in _seen_caps:
                                _seen_caps.add(pc["reference"])
                                cap_count += 1
            if cap_count < 4:  # Most RS-232 transceivers need 4-5 charge pump caps
                uart_issues.append(
                    f"RS-232 transceiver {rs232_xcvrs[0]} may have insufficient "
                    f"charge pump capacitors (found ~{cap_count}, typical: 4-5)")
                uart_checks["rs232_charge_pump_caps"] = {
                    "status": "warning",
                    "caps_found": cap_count,
                    "typical_required": 4,
                }
            uart_finding: dict = {"protocol": "uart", "checks": uart_checks}
            if uart_issues:
                uart_finding["issues"] = uart_issues
            findings.append(uart_finding)

    # ---- CAN validation: one result per bus ----
    diff_pairs = design_analysis.get("differential_pairs", [])
    can_entries = buses.get("can", [])
    can_names = [c.get("net", "") for c in can_entries]
    canh = [n for n in can_names if can_line(n, "H")]
    canl = [n for n in can_names if can_line(n, "L")]
    pairs = can_bus_pairs(canh, canl)
    can_dps = [dp for dp in diff_pairs if dp.get("type") == "CAN"]
    judged: set = set()
    findings_before_can = len(findings)

    values_by_ref = {c.get("reference"): c.get("value") or "" for c in components}
    unfitted = {c.get("reference") for c in components if not is_fitted(c)}

    def _judge(nets_of_bus, has_term, term_value, dnp_ref=None):
        issues, obs = [], []
        if not has_term and dnp_ref:
            # A placed-but-unfitted terminator is the per-node option, not an omission
            value = values_by_ref.get(dnp_ref, "")
            named = f"{dnp_ref} ({value})" if value else dnp_ref
            obs.append(f"CAN termination {named} is DNP (fit it on the bus-end nodes)")
        elif not has_term:
            # A node in the middle of a bus, or one terminated in the cable, has none on the board
            obs.append("No CAN termination found on this board (a bus-end node needs 120Ω)")
        elif term_value and abs(term_value - 120) > 12:
            issues.append(f"CAN termination is {term_value}Ω (expected 120Ω ±10%)")
        else:
            obs.append("CAN 120Ω termination present (verify remote end has matching termination)")
        findings.append({"protocol": "can", "nets": nets_of_bus,
                         "has_termination": has_term, "termination_ohms": term_value,
                         "issues": issues or None, "observations": obs or None})

    def _judge_dp(dp, bus_term=False):
        key = (dp.get("positive"), dp.get("negative"))
        if key in judged:
            return
        judged.add(key)
        terms = [t for t in dp.get("termination") or [] if not t.get("dnp")]
        dnp = next((t.get("ref") for t in dp.get("termination") or [] if t.get("dnp")), None)
        # a split termination is on the bus entry: the pair lists only a resistor across the lines
        split = bus_term or any(c.get("termination") for c in can_entries if c.get("net") in key)
        _judge(list(key), bool(terms) or split, terms[0].get("ohms") if terms else None, dnp)

    def _reached(start):
        # nets reached from a bus line through at most two fitted series parts (a common-mode
        # choke, a filter, a ferrite, a net tie or a series resistor under 100 ohms); never through
        # a connector, a jumper, an IC or a rail
        seen, frontier = {start}, [start]
        for _ in range(2):
            nxt = []
            for net in frontier:
                for p in ctx.nets.get(net, {}).get("pins", []):
                    ref = p["component"]
                    comp = ctx.comp_lookup.get(ref)
                    if not comp or not is_fitted(comp) or comp.get("type") not in _CAN_SERIES_TYPES:
                        continue
                    ohms = ctx.parsed_values.get(ref)
                    if comp["type"] == "resistor" and (ohms is None or ohms >= 100):
                        continue
                    for far, _ in ctx.ref_pins.get(ref, {}).values():
                        if far and far not in seen and not ctx.is_ground(far) and not ctx.is_power_net(far):
                            seen.add(far)
                            nxt.append(far)
            frontier = nxt
        return seen

    def _judge_unnamed_bus(can):
        # One result per transceiver bus: its own pin pair, or a CAN pair reached from that pair
        # through series parts (a choke splits one bus into two pairs) when that pair holds the
        # terminator; another transceiver's pair is never credited. With no pin pair of its own
        # (a placeholder), credited by a terminated CAN pair (fitted first, else a DNP option).
        own = []
        if ctx and can.get("transceiver"):
            own = list(can_pin_pair(ctx, can["transceiver"]) or ())
        if own:
            reach_h, reach_l = _reached(own[0]), _reached(own[1])
            near = [d for d in can_dps
                    if set(own) & {d.get("positive"), d.get("negative")}
                    or (d.get("positive") in reach_h and d.get("negative") in reach_l)
                    or (d.get("negative") in reach_h and d.get("positive") in reach_l)]
            own_dp = next((d for d in near if set(own) & {d.get("positive"), d.get("negative")}), None)
            fitted = bool(can.get("termination"))
            dp = None
            if not fitted:
                dp = next((d for d in near if d.get("has_termination")), None)
                if dp is None and not can.get("termination_dnp"):
                    dp = next((d for d in near if d.get("termination")), None)
            dp = dp or own_dp
            if dp:
                _judge_dp(dp, fitted and set(own) == {dp.get("positive"), dp.get("negative")})
            elif tuple(own) not in judged:
                judged.add(tuple(own))
                _judge(own, fitted, None, can.get("termination_dnp"))
            return
        dp = (next((d for d in can_dps if d.get("has_termination")), None)
              or next((d for d in can_dps if d.get("termination")), None))
        if dp:
            _judge_dp(dp)
        else:
            _judge([can_dps[0].get("positive"), can_dps[0].get("negative")] if can_dps else [],
                   bool(can.get("termination")), None, can.get("termination_dnp"))

    for can in can_entries:
        net = can.get("net", "")
        dp = next((d for d in can_dps if net in (d.get("positive"), d.get("negative"))), None)
        pair = next((p for p in pairs if net in p), None)
        if dp:
            _judge_dp(dp)
        elif pair:
            if pair not in judged:
                judged.add(pair)
                _judge(list(pair), bool(can.get("termination")), None, can.get("termination_dnp"))
        elif can.get("transceiver"):
            # an unfitted transceiver's bus is judged only when the board has no other CAN result
            if can["transceiver"] not in unfitted:
                _judge_unnamed_bus(can)
        elif net in canh or net in canl:
            # An unpaired bus line is judged alone only when its bus is unambiguous (at most one CANL net)
            if len(canl) <= 1 and (net,) not in judged:
                judged.add((net,))
                _judge([net], bool(can.get("termination")), None, can.get("termination_dnp"))
        # TX/RX nets are the transceiver's logic side: no termination of their own
    if can_entries and len(findings) == findings_before_can:
        # CAN on the board but no bus net named CANH/CANL (TX/RX only, or a CAN_P/CAN_N pair)
        _judge_unnamed_bus(next((c for c in can_entries if c.get("transceiver")), can_entries[0]))

    if not findings:
        return {}
    return {"protocols_checked": sorted({f["protocol"] for f in findings}), "findings": findings,
            "total_issues": sum(len(f.get("issues", []) or []) for f in findings)}


_LED_NON_TERMINAL_NAMES = {"MNT", "MT", "SH", "SHLD", "SHIELD", "TAB", "NC", "N/C", "EP", "EPAD", "PAD", "HEAT", "THERMAL", "GND_TAB"}


def _is_led_non_terminal(nets: dict, ref: str, pnum, net_name) -> bool:
    pin = next((p for p in nets.get(net_name, {}).get("pins", [])
                if p["component"] == ref and str(p.get("pin_number")) == str(pnum)), None)
    if pin is None:
        return False
    return (str(pin.get("pin_name", "")).upper() in _LED_NON_TERMINAL_NAMES
            or pin.get("pin_type") in ("no_connect", "unconnected"))


# a pin that marks a part typed as an LED as a diode: A, K, K1, RK, GA, COM_A, K_RED, ...
_LED_TERMINAL_PIN = re.compile(
    r"^(?:[RGBWY]?[AK]\d?|ANODE_?\d?|CATHODE_?\d?|COM(?:MON)?_?(?:[AK+-]|ANODE|CATHODE)"
    r"|[AK]_?(?:RED|GREEN|BLUE|WHITE)\w*|(?:RED|GREEN|BLUE|WHITE)_(?:ANODE|CATHODE)"
    r"|[RGBWY][+-]|[AK][RGBWY]|LED_?\d+_?[AK]|[AK]_\d+|RED|GRN|GREEN|BLU|BLUE|WHT|WHITE)$")
# An ESD / TVS array on a supply pin only leaks. 5 uA sits above every maximum in the
# datasheets checked: ST USBLC6-2 (DS4260 Rev 7, p. 2, table 2: IRM 150 nA at 5.25 V),
# TI TPD4S012 (SLVS928B, p. 5, 6.5: supply and IO current 0.5 uA), Nexperia PRTR5V0U2X
# (1 April 2023, p. 4, table 6: IR 100 nA at 3 V).
_ESD_ARRAY_LEAKAGE_MA = 0.005
# below this a resistor is a current-sense shunt or a jumper, not an LED series resistor
_MIN_LED_SERIES_OHMS = 1.0

_LED_DATA_PINS = {"DIN", "DI", "DOUT", "DO", "SDI", "SDO", "CI", "CO", "CKI", "CKO"}
# "LED" or an RGB word as a word of its own in a symbol name: LED_RGB, FixLed307, XL-2012RGBC
_NAME_WORD = re.compile(r"[A-Z]+(?![a-z])|[A-Z]?[a-z]+")


def _names_an_led(*texts: str) -> bool:
    words = {w.upper() for t in texts for w in _NAME_WORD.findall(t or "")}
    return bool(words & {"LED", "LEDS", "ARGB"}) or any(w.startswith("RGB") for w in words)


def analyze_power_budget(ctx: AnalysisContext,
                         signal_analysis: dict) -> dict:
    """Power budget estimation per rail.

    Identifies each rail's regulator and max current, counts ICs per rail with
    rough current estimation by type, and estimates thermal dissipation for LDOs.
    """
    components = ctx.components
    nets = ctx.nets
    pin_net = ctx.pin_net
    comp_lookup = ctx.comp_lookup
    ref_pins = ctx.ref_pins
    is_power_net = ctx.is_power_net
    is_ground = ctx.is_ground

    # Rough current estimates by IC type keywords (mA)
    ic_current_estimates = {
        "esp32": 240, "esp8266": 170, "esp": 200,
        "nrf52": 15, "nrf51": 12, "nrf53": 20, "nrf91": 50,
        "stm32f4": 100, "stm32f1": 50, "stm32l4": 20, "stm32l0": 10,
        "stm32h7": 200, "stm32f7": 150, "stm32": 80,
        "atmega": 20, "attiny": 10, "atsamd": 30, "samd": 30,
        "rp2040": 50, "rp2350": 60,
        "wifi": 250, "wlan": 250, "bluetooth": 50, "ble": 15,
        "lora": 120, "sx127": 120, "sx126": 50,
        "ethernet": 150, "phy": 100, "lan87": 80, "ksz": 100,
        "sensor": 5, "bme": 3, "bmp": 3, "lis": 2, "mpu": 5,
        "flash": 25, "eeprom": 5, "sram": 10,
        "adc": 10, "dac": 10,
        "codec": 30, "amplifier": 20, "opamp": 5,
        "usb": 50, "uart": 5, "spi": 5, "i2c": 5,
    }

    # Map regulators to output rails (built first: candidate_rails below
    # needs it so a regulator's output rail counts even when its name
    # doesn't look power-y and carries no #PWR symbol).
    # An unfitted regulator still marks its output net as a rail, but regulates nothing on it.
    reg_by_rail: dict[str, dict] = {}
    reg_rails: set[str] = set()
    for reg in signal_analysis.get("power_regulators", []):
        out_rail = reg.get("output_rail")
        if out_rail:
            reg_rails.add(out_rail)
            if is_fitted(ctx.comp_lookup.get(reg["ref"]) or {}):
                reg_by_rail[out_rail] = reg

    # Rails of interest: power-named nets, plus regulator output rails.
    candidate_rails = {n for n in nets if is_power_net(n) and not is_ground(n)} | reg_rails

    # A fuse passes its rail through: loads on its unnamed far side draw from the rail.
    fed_through: dict[str, str] = {}
    for comp in components:
        if comp["type"] != "fuse":
            continue
        fn1, fn2 = ctx.get_two_pin_nets(comp["reference"])
        for a, b in ((fn1, fn2), (fn2, fn1)):
            if (a in candidate_rails and not is_ground(a) and b
                    and b not in candidate_rails and not is_ground(b)):
                fed_through.setdefault(b, a)

    # Build power domain mapping: rail -> list of ICs
    rail_ics: dict[str, list[dict]] = {}
    for comp in components:
        if comp["type"] != "ic" or not is_fitted(comp):
            continue
        ref = comp["reference"]
        for pnum, (net_name, _) in ref_pins.get(ref, {}).items():
            if net_name and (net_name in candidate_rails or net_name in fed_through):
                # Look up THE ITERATED PIN specifically: this used
                # to check the first pin `nets[net_name]["pins"]` listed for
                # this component and `break`, which could be a non-power pin
                # that happened to sort first (e.g. ~{SRCLR} before VCC).
                pin = next((p for p in nets[net_name]["pins"]
                           if p["component"] == ref
                           and str(p.get("pin_number")) == str(pnum)), None)
                if pin:
                    ptype = pin.get("pin_type", "")
                    pname = pin.get("pin_name", "").upper()
                    if ptype == "power_in" or pname in (
                        "VCC", "VDD", "AVCC", "AVDD", "VDDIO", "DVDD",
                        "VIN", "VCCA", "VCCB", "VDDQ", "VBUS"
                    ):
                        ic_entry = {
                            "ref": ref,
                            "value": comp["value"],
                        }
                        # Estimate current
                        val_lower = comp.get("value", "").lower()
                        lib_lower = comp.get("lib_id", "").lower()
                        search_str = val_lower + " " + lib_lower
                        est_ma = 10  # default
                        for kw, ma in ic_current_estimates.items():
                            if kw in search_str:
                                est_ma = ma
                                break
                        if is_esd_array_ic(comp):
                            est_ma = _ESD_ARRAY_LEAKAGE_MA
                        ic_entry["estimated_mA"] = est_ma
                        rail_ics.setdefault(fed_through.get(net_name, net_name), []).append(ic_entry)

    # Deduplicate ICs per rail (an IC may have multiple power pins on same rail)
    for rail in rail_ics:
        seen_refs = set()
        deduped = []
        for ic in rail_ics[rail]:
            if ic["ref"] not in seen_refs:
                seen_refs.add(ic["ref"])
                deduped.append(ic)
        rail_ics[rail] = deduped

    # Resistor net index (built once): net -> [resistor refs with a pin
    # there]. Used below so an LED one hop behind a series resistor
    # (rail -> R -> LED -> GND, the common wiring on real boards) still
    # gets attributed to its rail.
    resistor_nets: dict[str, tuple[str | None, str | None]] = {}
    net_to_resistors: dict[str, list[str]] = {}
    for comp in components:
        if comp["type"] != "resistor" or not is_fitted(comp):
            continue
        rref = comp["reference"]
        rn1, rn2 = ctx.get_two_pin_nets(rref)
        resistor_nets[rref] = (rn1, rn2)
        for n in (rn1, rn2):
            if n and rref not in net_to_resistors.get(n, []):
                net_to_resistors.setdefault(n, []).append(rref)

    _die_color = {"R": "red", "G": "green", "B": "blue", "W": "white"}
    _color_word = {"RED": "red", "GRN": "green", "GREEN": "green", "BLU": "blue", "BLUE": "blue",
                   "WHT": "white", "WHITE": "white"}

    def _channel_mA(led: dict, rail: str, channels: list) -> float:
        """A multi-die LED draws (Vrail - Vf) / R through each channel's resistor; Vf by the
        die colour its pin names (RK, GA, ...) else the LED's own colour. 5 mA for a channel
        with no resistor or no rail voltage."""
        v = ctx.rail_voltage_or(rail, _estimate_rail_voltage)
        total = 0.0
        for rref, led_net in channels:
            pname = next((str(p.get("pin_name", "")).upper() for p in nets.get(led_net, {}).get("pins", [])
                          if p["component"] == led["reference"]), "")
            color = (_die_color.get(pname[:1]) if len(pname) == 2 and pname[1] in "AK+-"
                     else _die_color.get(pname[1:]) if len(pname) == 2 and pname[0] in "AK"
                     else _color_word.get(pname))
            vf = LED_VF_BY_COLOR[color][0] if color else led_forward_voltage(led)
            ohms = ctx.parsed_values.get(rref) if rref else None
            if v is None or not ohms or ohms < _MIN_LED_SERIES_OHMS or abs(v) <= vf:
                total += 5
            else:
                total += (abs(v) - vf) / ohms * 1000
        return round(total, 1)

    # Non-IC loads: LEDs draw real current; 5 mA nominal each, or per channel
    # through its resistor for a multi-die (RGB, bicolour) LED.
    rail_other: dict[str, list[dict]] = {}
    numbered_seen: set[str] = set()
    for comp in components:
        if comp["type"] != "led" or not is_fitted(comp):
            continue
        # mounting tabs, shields and no-connect pins are not LED terminals
        led_pins = {k: v for k, v in ref_pins.get(comp["reference"], {}).items()
                    if not _is_led_non_terminal(nets, comp["reference"], k, v[0])}
        led_nets = [n for n, _ in led_pins.values() if n]
        # a part typed as an LED that has no diode pin (a trimmer, a header) keeps the two-pin read
        led_pin_names = {str(p.get("pin_name", "")).upper()
                         for n in led_nets for p in nets.get(n, {}).get("pins", [])
                         if p["component"] == comp["reference"]}
        # pins named by number only say nothing about the dies: the symbol name, value or
        # description has to call the part an LED, and it then counts as one flat load
        numbered = (len(led_pins) > 2 and all(nm.isdigit() or nm in ("", "~") for nm in led_pin_names)
                    and _names_an_led((comp.get("lib_id") or "").split(":")[-1],
                                      comp.get("value"), comp.get("description")))
        if numbered:
            if comp["reference"] in numbered_seen:   # one load per part, however many units
                continue
            numbered_seen.add(comp["reference"])
        multi = len(led_pins) > 2 and (
            is_addressable_led(comp) or numbered
            or any(_LED_TERMINAL_PIN.match(nm) or nm in _LED_DATA_PINS for nm in led_pin_names))
        # an addressable LED (a family name, or a data-in / data-out pin) sets its own
        # current: no series resistor, a flat 5 mA
        addressable = multi and (is_addressable_led(comp) or numbered
                                 or bool(led_pin_names & _LED_DATA_PINS))
        n1, n2 = ctx.get_two_pin_nets(comp["reference"])
        if multi:
            n1, n2 = None, None
            direct_rail = next((fed_through.get(n, n) for n in sorted(set(led_nets))
                                if (n in candidate_rails or n in fed_through) and not is_ground(n)), None)
        else:
            direct_rail = next((fed_through.get(n, n) for n in (n1, n2)
                                if (n in candidate_rails or n in fed_through) and not is_ground(n)), None)
        if direct_rail and multi and not addressable:
            # common-anode / common-cathode: one resistor per die on the other pins
            channels = []
            for n in sorted(set(led_nets)):
                if fed_through.get(n, n) == direct_rail or is_ground(n) or n in candidate_rails:
                    continue
                channels.extend((r, n) for r in net_to_resistors.get(n, []) or [None])
            rail_other.setdefault(direct_rail, []).append(
                {"ref": comp["reference"], "type": "led",
                 "estimated_mA": _channel_mA(comp, direct_rail, channels) if channels else 5})
            continue
        if direct_rail:
            rail_other.setdefault(direct_rail, []).append(
                {"ref": comp["reference"], "type": "led", "estimated_mA": 5})
            continue
        # One resistor hop away: rail -> R -> LED (or LED -> R -> rail).
        # Neither LED pin sits on a candidate rail directly, so look past
        # the series resistor(s) tied to either LED pin for one that lands
        # on a candidate rail on its far end. The anchor net (the LED's own
        # pin) must NOT be ground or a candidate rail itself -- ground is a
        # shared bus, not a series element, so anchoring through it would
        # attribute the LED to any unrelated resistor that happens to sit
        # between GND and some rail (e.g. a bleeder resistor) even when the
        # LED has no series resistor of its own.
        reachable_via: dict[str, list] = {}
        for n in (sorted(set(led_nets)) if multi else (n1, n2)):
            if not n or is_ground(n) or n in candidate_rails:
                continue
            for rref in net_to_resistors.get(n, []):
                rn1, rn2 = resistor_nets[rref]
                other_net = rn2 if rn1 == n else rn1
                if other_net and other_net in candidate_rails and not is_ground(other_net):
                    reachable_via.setdefault(other_net, []).append((rref, n))
        if reachable_via:
            rail = sorted(reachable_via)[0]
            rail_other.setdefault(rail, []).append(
                {"ref": comp["reference"], "type": "led",
                 "estimated_mA": (_channel_mA(comp, rail, reachable_via[rail])
                                  if multi and not addressable else 5),
                 "via": reachable_via[rail][0][0]})

    if not rail_ics and not reg_by_rail and not rail_other:
        return {}

    # All rails of interest
    all_rails = set(rail_ics.keys()) | set(reg_by_rail.keys()) | set(rail_other.keys())

    rails_result = {}
    observations = []

    for rail in sorted(all_rails):
        if ctx.rail_ignored(rail):
            continue
        ics = rail_ics.get(rail, [])
        total_ic_mA = sum(ic["estimated_mA"] for ic in ics)
        other = rail_other.get(rail, [])

        rail_info: dict = {
            "ic_count": len(ics),
            "ics": ics,
            "estimated_load_mA": total_ic_mA + sum(o["estimated_mA"] for o in other),
        }
        if other:
            rail_info["other_loads"] = other

        reg = reg_by_rail.get(rail)
        if reg:
            rail_info["regulator"] = {
                "ref": reg["ref"],
                "value": reg["value"],
                "topology": reg.get("topology", "unknown"),
            }
            v_out = reg.get("estimated_vout")
            v_in_rail = reg.get("input_rail")
            if v_out:
                rail_info["regulator"]["output_voltage"] = v_out

            # LDO thermal dissipation: uses the rail's total estimated load
            # (ICs plus LEDs and other non-IC loads), so the dissipation
            # covers every load on the rail.
            v_ldo_out = ctx.config_rail_voltage(rail)
            if v_ldo_out is None:
                v_ldo_out = v_out
            if reg.get("topology") == "LDO" and v_in_rail and v_ldo_out:
                v_in_signed = ctx.rail_voltage_or(v_in_rail, _estimate_rail_voltage) or 0
                v_in = abs(v_in_signed)
                v_out = abs(v_ldo_out)  # a negative LDO drops |Vin| - |Vout|; both rails share a sign
                if v_in and v_in_signed * v_ldo_out > 0 and v_in > v_out:
                    total_load_mA = rail_info["estimated_load_mA"]
                    v_drop = v_in - v_out
                    power_w = v_drop * (total_load_mA / 1000.0)
                    rail_info["ldo_dissipation"] = {
                        "input_voltage": v_in,
                        "dropout": round(v_drop, 2),
                        "power_mW": round(power_w * 1000, 1),
                    }
                    if power_w > 0.5:
                        observations.append(
                            f"{rail}: LDO {reg['ref']} dissipates ~{power_w * 1000:.0f} mW "
                            f"({v_drop:.1f}V drop x {total_load_mA} mA) — verify thermal rating"
                        )

        rails_result[rail] = rail_info

    result: dict = {"rails": rails_result}
    if observations:
        result["observations"] = observations
    return result


def analyze_power_sequencing(ctx: AnalysisContext,
                             signal_analysis: dict, standalone_sheet: bool = False) -> dict:
    """Power sequencing dependency analysis.

    For each regulator, finds what drives its EN pin and PG (power-good) output,
    builds a dependency graph, and flags floating EN pins. ``standalone_sheet``: the
    file is a sub-sheet read without its root, so a labelled EN net may have its
    driver on a sheet that was not read.
    """
    components = ctx.components
    nets = ctx.nets
    pin_net = ctx.pin_net
    comp_lookup = ctx.comp_lookup
    ref_pins = ctx.ref_pins
    is_power_net = ctx.is_power_net
    is_ground = ctx.is_ground
    regulators = signal_analysis.get("power_regulators", [])
    if not regulators:
        return {}

    dependencies = []
    floating_en = []
    pg_connections = []
    # A regulator's input or output rail is a supply even when its name does not say so.
    supply_nets = {n for r in regulators for n in (r.get("input_rail"), r.get("output_rail")) if n}

    for reg in regulators:
        ref = reg["ref"]
        out_rail = reg.get("output_rail", "")
        ic = comp_lookup.get(ref)
        if not ic or not is_fitted(ic):
            continue

        # Gather all pins for this IC
        ic_pins: dict[str, tuple[str, str]] = {}  # pin_name -> (net_name, pin_number)
        for pin_num, (net_name, _) in ref_pins.get(ref, {}).items():
            pin_name = ""
            if net_name in nets:
                for p in nets[net_name]["pins"]:
                    if p["component"] == ref and p["pin_number"] == pin_num:
                        pin_name = p.get("pin_name", "").upper()
                        break
            ic_pins[pin_name] = (net_name, pin_num)

        # Find EN pin: a whole enable name before a numbered one (a charger's EN1 / EN2 set its
        # input current limit; its ~{CE} / CE# is the enable)
        en_net = None
        en_pin_name = None
        for whole in (True, False):
            for pname, (net, pnum) in ic_pins.items():
                # a charger's ~{CE} (or CE#, CE_N, /CE, nCE) with nothing on it is held on by its
                # internal pull-down
                if pname in ("~{CE}", "CE#", "CE_N", "/CE", "NCE") and not any(
                        p["component"] != ref and not p["component"].startswith("#")
                        and is_fitted(comp_lookup.get(p["component"]) or {})
                        for p in nets.get(net, {}).get("pins", [])):
                    continue
                if (pname in ("EN", "ENABLE", "ON", "~{SHDN}", "SHDN", "~{EN}",
                              "CE", "~{CE}", "CHIP_ENABLE", *ACTIVE_LOW_ENABLE_NAMES) if whole
                        else pname.rstrip("0123456789") == "EN"):
                    en_net = net
                    en_pin_name = pname
                    break
            if en_net:
                break
        active_low = is_active_low_enable(en_pin_name or "", ic.get("value", ""))

        if en_net:
            dep_entry: dict = {
                "regulator": ref,
                "output_rail": out_rail,
                "en_pin": en_pin_name,
                "en_net": en_net,
            }

            # Determine what drives EN
            if is_ground(en_net):
                dep_entry["en_source"] = "always_on" if active_low else "tied_to_ground"
                dep_entry["en_driven_by"] = en_net
            elif is_power_net(en_net):
                dep_entry["en_source"] = "always_on"
                dep_entry["en_driven_by"] = en_net
            elif en_net in nets:
                en_pins = nets[en_net]["pins"]
                # Filter out power symbols, the regulator itself and unfitted parts
                drivers = [
                    p for p in en_pins
                    if p["component"] != ref
                    and not p["component"].startswith("#")
                    and is_fitted(comp_lookup.get(p["component"]) or {})
                ]
                if not drivers:
                    dep_entry["en_source"] = "floating"
                    floating_en.append({
                        "regulator": ref,
                        "output_rail": out_rail,
                        "en_pin": en_pin_name,
                        "warning": f"{ref} EN pin ({en_pin_name}) appears unconnected",
                    })
                else:
                    # Check if driven by another regulator's output rail or PG
                    driver_refs = [d["component"] for d in drivers]
                    driver_types = []
                    for dr in drivers:
                        dc = comp_lookup.get(dr["component"])
                        if dc:
                            driver_types.append(dc["type"])
                    # A resistor pulls EN up when its far end is a supply, down when it is
                    # ground; a capacitor to ground is a start-up delay. Anything else drives EN.
                    pulls = []
                    for d in drivers:
                        dtype = comp_lookup.get(d["component"], {}).get("type")
                        n1, n2 = ctx.get_two_pin_nets(d["component"])
                        far = n2 if n1 == en_net else n1 if n2 == en_net else None
                        if not far or dtype not in ("resistor", "capacitor"):
                            pulls.append(None)
                        elif dtype == "capacitor":
                            pulls.append("cap" if is_ground(far) else None)
                        elif is_ground(far):
                            pulls.append("down")
                        elif ((far in supply_nets or (is_power_net(far) and not is_ground(far)))
                              and (ctx.rail_voltage_or(far, _estimate_rail_voltage) or 0) >= 0):
                            # a resistor to a negative supply does not pull EN up
                            pulls.append("up")
                        else:
                            pulls.append(None)
                    has_pull_up = "up" in pulls
                    # In a sub-sheet read alone, a hierarchical or global label may bring a
                    # driver from a sheet that was not read.
                    labelled = standalone_sheet and any(
                        lb.get("type") in ("hierarchical_label", "global_label")
                        for lb in nets[en_net].get("labels") or [])
                    # A pull-up holds an active-high enable on and an active-low one off; a
                    # pull-down holds an active-low enable on. A pull-down on any other enable
                    # stays controlled: one named without an overbar can still be active low.
                    if (has_pull_up and all(pulls) and not labelled and not active_low):
                        dep_entry["en_source"] = "always_on"
                    elif (active_low and "down" in pulls and not has_pull_up and all(pulls)
                          and not labelled):
                        dep_entry["en_source"] = "always_on"
                    else:
                        dep_entry["en_source"] = "controlled"
                    dep_entry["en_driven_by"] = driver_refs
                    if has_pull_up:
                        dep_entry["has_pull_up"] = True

            dependencies.append(dep_entry)

        # Find PG/PGOOD pin (exclude ground pads like PGND, AGND, EP/GND, and a
        # microcontroller's port-G GPIOs)
        gpio_pins = gpio_port_pins(ic_pins)
        for pname, (net, pnum) in ic_pins.items():
            pn_upper = pname.upper()
            # Skip ground/pad pins that false-match on "PG" substring
            if any(g in pn_upper for g in ("GND", "GROUND", "PAD", "EP")) or pname in gpio_pins:
                continue
            if any(k in pn_upper for k in ("PG", "PGOOD", "POWER_GOOD", "POK")):
                pg_entry: dict = {
                    "regulator": ref,
                    "output_rail": out_rail,
                    "pg_pin": pname,
                    "pg_net": net,
                }
                # Find what PG connects to
                if net in nets:
                    pg_targets = [
                        p["component"] for p in nets[net]["pins"]
                        if p["component"] != ref
                        and not p["component"].startswith("#")
                    ]
                    if pg_targets:
                        pg_entry["connected_to"] = pg_targets
                pg_connections.append(pg_entry)
                break

    # Joined after the loop so the edge does not depend on which regulator is listed first
    for pg_entry in pg_connections:
        if not pg_entry.get("connected_to"):
            continue
        for dep in dependencies:
            if dep.get("en_net") == pg_entry["pg_net"] and dep["regulator"] != pg_entry["regulator"]:
                dep["sequenced_after"] = pg_entry["regulator"]
                dep["sequence_signal"] = "power_good"

    if not dependencies and not floating_en and not pg_connections:
        return {}

    result: dict = {}
    if dependencies:
        result["dependencies"] = dependencies
    if floating_en:
        result["floating_en_warnings"] = floating_en
    if pg_connections:
        result["power_good_signals"] = pg_connections

    observations = []
    always_on = [d for d in dependencies if d.get("en_source") == "always_on"]
    controlled = [d for d in dependencies if d.get("en_source") == "controlled"]
    if always_on:
        observations.append(
            f"{len(always_on)} regulator(s) always enabled: "
            + ", ".join(d["regulator"] for d in always_on)
        )
    if controlled:
        observations.append(
            f"{len(controlled)} regulator(s) with controlled enable"
        )
    if floating_en:
        observations.append(
            f"{len(floating_en)} regulator(s) with floating EN pin — may not start"
        )
    if observations:
        result["observations"] = observations

    return result


def analyze_bom_optimization(components: list[dict]) -> dict:
    """BOM consolidation and optimization suggestions.

    Groups components by type, finds near-value resistors that could be
    consolidated, identifies capacitors with same value but different footprints,
    and flags single-use values.
    """
    # Filter to real components
    real = [c for c in components
            if c["type"] not in ("power_symbol", "power_flag", "flag")]

    if not real:
        return {}

    # Group by type
    by_type: dict[str, list[dict]] = {}
    for c in real:
        by_type.setdefault(c["type"], []).append(c)

    unique_counts: dict[str, int] = {}
    consolidation_suggestions = []

    # --- Resistors: find values within 5% of each other ---
    resistors = by_type.get("resistor", [])
    r_values: dict[float, list[str]] = {}  # parsed_value -> [refs]
    for r in resistors:
        val = component_value(r, component_type="resistor")
        if val and val > 0:
            r_values.setdefault(val, []).append(r["reference"])

    unique_counts["resistor"] = len(r_values)

    sorted_r_vals = sorted(r_values.keys())
    for i, v1 in enumerate(sorted_r_vals):
        for v2 in sorted_r_vals[i + 1:]:
            if v2 > v1 * 1.06:
                break  # sorted, so no more within 5%
            pct_diff = abs(v2 - v1) / v1 * 100
            if pct_diff <= 5.0 and pct_diff > 0:
                # Only suggest if consolidating saves a unique value
                refs1 = r_values[v1]
                refs2 = r_values[v2]
                # Suggest the more commonly used value
                keep_val = v1 if len(refs1) >= len(refs2) else v2
                replace_val = v2 if keep_val == v1 else v1
                replace_refs = refs2 if keep_val == v1 else refs1
                consolidation_suggestions.append({
                    "type": "resistor",
                    "suggestion": f"Consolidate {len(replace_refs)} resistor(s) "
                                  f"({', '.join(replace_refs)}) from "
                                  f"{replace_val:.4g} to {keep_val:.4g} ohm "
                                  f"({pct_diff:.1f}% difference)",
                    "current_values": [v1, v2],
                    "refs_to_change": replace_refs,
                })

    # --- Capacitors: same value, different footprints ---
    capacitors = by_type.get("capacitor", [])
    cap_by_value: dict[str, dict[str, list[str]]] = {}  # value_str -> {footprint -> [refs]}
    c_values: dict[float, list[str]] = {}
    for c in capacitors:
        val_str = c.get("value", "")
        fp = c.get("footprint", "") or "unknown"
        cap_by_value.setdefault(val_str, {}).setdefault(fp, []).append(c["reference"])
        val = component_value(c, component_type="capacitor")
        if val and val > 0:
            c_values.setdefault(val, []).append(c["reference"])

    unique_counts["capacitor"] = len(c_values)

    for val_str, fp_map in cap_by_value.items():
        if len(fp_map) > 1:
            total_refs = sum(len(refs) for refs in fp_map.values())
            if total_refs > 1:
                fp_summary = {fp: len(refs) for fp, refs in fp_map.items()}
                consolidation_suggestions.append({
                    "type": "capacitor",
                    "suggestion": f"Capacitor value '{val_str}' used with "
                                  f"{len(fp_map)} different footprints — consider standardizing",
                    "value": val_str,
                    "footprint_breakdown": fp_summary,
                })

    # --- Single-use values (across all passive types) ---
    single_use_values = []
    for comp_type in ("resistor", "capacitor", "inductor"):
        vals: dict[str, int] = {}
        for c in by_type.get(comp_type, []):
            v = c.get("value", "")
            if v:
                vals[v] = vals.get(v, 0) + 1
        for v, count in vals.items():
            if count == 1:
                single_use_values.append({"type": comp_type, "value": v})

    # --- Count unique footprints ---
    all_footprints = set()
    for c in real:
        fp = c.get("footprint", "")
        if fp:
            all_footprints.add(fp)

    result: dict = {
        "unique_value_counts": unique_counts,
        "total_unique_footprints": len(all_footprints),
        "single_use_passive_values": len(single_use_values),
    }
    if consolidation_suggestions:
        result["consolidation_suggestions"] = consolidation_suggestions
    observations = []
    if len(single_use_values) > 5:
        observations.append(
            f"{len(single_use_values)} single-use passive values — "
            f"consider standardizing to reduce BOM line items"
        )
    if consolidation_suggestions:
        observations.append(
            f"{len(consolidation_suggestions)} potential consolidation(s) identified"
        )
    if observations:
        result["observations"] = observations
    return result


def analyze_test_coverage(ctx: AnalysisContext) -> dict:
    """Test point and debug interface coverage analysis.

    Finds test points, checks which key nets have them, and identifies
    debug connectors (SWD, JTAG, UART headers).
    """
    components = ctx.components
    nets = ctx.nets
    pin_net = ctx.pin_net
    comp_lookup = ctx.comp_lookup
    ref_pins = ctx.ref_pins
    is_power_net = ctx.is_power_net
    is_ground = ctx.is_ground

    # Find test points
    test_points = []
    tp_nets = set()
    for comp in components:
        ref = comp["reference"]
        fp = comp.get("footprint", "").lower()
        is_tp = ((ref.startswith("TP") or
                  "testpoint" in fp or "test_point" in fp or
                  "testpad" in fp or "test_pad" in fp or
                  comp.get("value", "").lower() in ("testpoint", "test_point", "tp",
                                                     "testpad", "test_pad"))
                 and not is_touch_pad(ref, comp.get("value", ""), fp))
        if is_tp:
            # Find what net it's on
            for pnum, (net_name, _) in ref_pins.get(ref, {}).items():
                if net_name:
                    test_points.append({
                        "ref": ref,
                        "net": net_name,
                        "value": comp.get("value", ""),
                    })
                    tp_nets.add(net_name)
                    break

    # Find debug connectors
    debug_connectors = []
    debug_keywords = {
        "swd": ["SWDIO", "SWCLK", "SWO", "NRST"],
        "jtag": ["TDI", "TDO", "TCK", "TMS", "TRST"],
        "uart": ["TX", "RX", "TXD", "RXD"],
    }
    for comp in components:
        if comp["type"] != "connector":
            continue
        ref = comp["reference"]
        val = comp.get("value", "").lower()
        fp = comp.get("footprint", "").lower()
        lib = comp.get("lib_id", "").lower()
        combined = val + " " + fp + " " + lib

        # Collect connected net names for this connector (try pin_net first, fall back to nets dict)
        conn_nets = [net for net, _ in ref_pins.get(ref, {}).values() if net]
        # Fallback: if pin_net gave few results (e.g., pin number collisions with "?"),
        # also scan the nets dict for this connector's connections
        if len(conn_nets) < 3:
            for net_name, net_info in nets.items():
                for p in net_info.get("pins", []):
                    if p["component"] == ref and net_name not in conn_nets:
                        conn_nets.append(net_name)
        conn_nets_upper = [n.upper() for n in conn_nets]

        for iface, expected_pins in debug_keywords.items():
            # Match on connector name/footprint/lib_id OR on connected net names
            name_match = iface in combined or any(p.lower() in combined for p in expected_pins)
            net_match = sum(1 for p in expected_pins if any(p in n for n in conn_nets_upper)) >= 2
            if name_match or net_match:
                debug_connectors.append({
                    "ref": ref,
                    "value": comp.get("value", ""),
                    "interface": iface,
                    "connected_nets": conn_nets,
                })
                break

    # Check key nets without test points
    key_net_patterns = {
        "power_rails": [],
        "i2c": ["SDA", "SCL"],
        "spi": ["MOSI", "MISO", "SCK", "SCLK", "SDI", "SDO"],
        "uart": ["TX", "RX", "TXD", "RXD", "UART"],
        "reset": ["RESET", "RST", "NRST", "~{RST}", "~{RESET}"],
    }

    uncovered_key_nets = []
    for net_name in nets:
        if net_name.startswith("__unnamed_"):
            continue
        if net_name in tp_nets:
            continue

        is_key = False
        category = ""

        # Power rails
        if is_power_net(net_name) and not is_ground(net_name):
            is_key = True
            category = "power_rail"

        # Signal patterns
        if not is_key:
            nu = net_name.upper()
            for cat, patterns in key_net_patterns.items():
                if cat == "power_rails":
                    continue
                for pat in patterns:
                    if pat in nu:
                        is_key = True
                        category = cat
                        break
                if is_key:
                    break

        if is_key:
            uncovered_key_nets.append({
                "net": net_name,
                "category": category,
            })

    result: dict = {
        "test_points": test_points,
        "test_point_count": len(test_points),
        "covered_nets": sorted(tp_nets),
    }
    if debug_connectors:
        result["debug_connectors"] = debug_connectors
    if uncovered_key_nets:
        result["uncovered_key_nets"] = uncovered_key_nets

    observations = []
    if not test_points:
        observations.append("No test points found in design")
    else:
        observations.append(f"{len(test_points)} test point(s) covering {len(tp_nets)} net(s)")
    if not debug_connectors:
        observations.append("No debug connectors (SWD/JTAG/UART) identified")
    if uncovered_key_nets:
        by_cat: dict[str, int] = {}
        for u in uncovered_key_nets:
            by_cat[u["category"]] = by_cat.get(u["category"], 0) + 1
        parts = [f"{count} {cat}" for cat, count in sorted(by_cat.items())]
        observations.append(f"Key nets without test points: {', '.join(parts)}")
    if observations:
        result["observations"] = observations
    return result


def analyze_assembly_complexity(components: list[dict]) -> dict:
    """Assembly complexity scoring.

    Counts components by package type, scores difficulty, and flags
    fine-pitch components.
    """
    real = [c for c in components
            if c["type"] not in ("power_symbol", "power_flag", "flag")]
    if not real:
        return {}

    # Package classification
    hard_smd = {"0201", "01005"}
    medium_hard_smd = {"0402"}
    medium_smd = {"0603", "0805"}
    easy_smd = {"1206", "1210", "1812", "2220", "2512"}

    # IC package patterns
    hard_ic_patterns = ["bga", "wlcsp", "ucsp", "flip_chip"]
    medium_hard_ic_patterns = ["qfn", "dfn", "mlp", "son", "vson", "wson", "udfn"]
    medium_ic_patterns = ["tssop", "msop", "ssop", "lqfp", "tqfp", "qfp"]
    easy_ic_patterns = ["soic", "sop", "sot-23", "sot23", "sot-223", "sot223",
                        "sot-89", "sot89", "sc-70", "sc70", "to-252", "dpak",
                        "to-263", "d2pak", "to-220", "to-92"]

    difficulty_counts: dict[str, int] = {"hard": 0, "medium": 0, "easy": 0}
    package_breakdown: dict[str, int] = {}
    fine_pitch_components = []
    tht_count = 0
    smd_count = 0

    def _extract_package_info(footprint: str) -> tuple[str, str]:
        """Returns (package_name, difficulty)."""
        if not footprint:
            return ("unknown", "medium")
        fp_lower = footprint.lower()

        # Check for THT
        if any(k in fp_lower for k in ("tht", "through_hole", "dip", "to-220", "to-92")):
            return ("THT", "easy")

        # Check SMD passive packages
        m = re.search(r'(\d{4,5})_\d{4,5}Metric', footprint)
        if m:
            pkg = m.group(1)
            if pkg in hard_smd:
                return (pkg, "hard")
            elif pkg in medium_hard_smd:
                return (pkg, "hard")
            elif pkg in medium_smd:
                return (pkg, "medium")
            elif pkg in easy_smd:
                return (pkg, "easy")
            return (pkg, "medium")

        # Check IC packages
        for pat in hard_ic_patterns:
            if pat in fp_lower:
                return (pat.upper(), "hard")
        for pat in medium_hard_ic_patterns:
            if pat in fp_lower:
                return (pat.upper(), "hard")
        for pat in medium_ic_patterns:
            if pat in fp_lower:
                return (pat.upper(), "medium")
        for pat in easy_ic_patterns:
            if pat in fp_lower:
                return (pat.upper(), "easy")

        return ("other_SMD", "medium")

    for comp in real:
        fp = comp.get("footprint", "")
        pkg_name, difficulty = _extract_package_info(fp)

        package_breakdown[pkg_name] = package_breakdown.get(pkg_name, 0) + 1
        difficulty_counts[difficulty] = difficulty_counts.get(difficulty, 0) + 1

        if pkg_name == "THT":
            tht_count += 1
        else:
            smd_count += 1

        # Check for fine pitch (<= 0.5mm)
        if fp:
            fp_lower = fp.lower()
            m = re.search(r'pitch[_\-]?(\d+\.?\d*)', fp_lower)
            if m:
                pitch = float(m.group(1))
                if pitch <= 0.5:
                    fine_pitch_components.append({
                        "ref": comp["reference"],
                        "value": comp.get("value", ""),
                        "footprint": fp,
                        "pitch_mm": pitch,
                    })
            # BGA/QFN often fine pitch
            elif any(k in fp_lower for k in ("bga", "wlcsp")):
                fine_pitch_components.append({
                    "ref": comp["reference"],
                    "value": comp.get("value", ""),
                    "footprint": fp,
                    "pitch_mm": None,
                    "note": "BGA/WLCSP — likely fine pitch",
                })

    # Compute complexity score (0-100)
    total = len(real)
    if total == 0:
        return {}
    score = 0
    score += (difficulty_counts["hard"] / total) * 80
    score += (difficulty_counts["medium"] / total) * 40
    score += (difficulty_counts["easy"] / total) * 10
    # Unique footprint penalty
    unique_fps = len(package_breakdown)
    if unique_fps > 15:
        score += min(20, (unique_fps - 15) * 2)
    score = min(100, round(score))

    result: dict = {
        "total_components": total,
        "smd_count": smd_count,
        "tht_count": tht_count,
        "complexity_score": score,
        "difficulty_breakdown": difficulty_counts,
        "package_breakdown": dict(sorted(package_breakdown.items(), key=lambda x: -x[1])),
        "unique_footprints": unique_fps,
    }
    if fine_pitch_components:
        result["fine_pitch_components"] = fine_pitch_components

    observations = []
    if score >= 70:
        observations.append(f"High assembly complexity (score {score}/100) — professional assembly recommended")
    elif score >= 40:
        observations.append(f"Moderate assembly complexity (score {score}/100)")
    else:
        observations.append(f"Low assembly complexity (score {score}/100) — hand assembly feasible")
    if difficulty_counts["hard"] > 0:
        observations.append(f"{difficulty_counts['hard']} hard-to-solder component(s) (0201/0402/BGA/QFN)")
    if fine_pitch_components:
        observations.append(f"{len(fine_pitch_components)} fine-pitch component(s) requiring stencil/reflow")
    if observations:
        result["observations"] = observations
    return result


def _is_type_c_rp(ohms: float, rail_v: float | None) -> bool:
    """Rp to a rail of *rail_v* volts; an unknown rail accepts either table."""
    return type_c_rp(ohms, rail_v, any_rail=True) is not None


def _cc_termination(r_info: dict) -> bool:
    """A sink Rd to ground or a source Rp to a supply."""
    return bool((r_info["to_ground"] and is_type_c_rd(r_info["ohms"]))
                or (r_info["to_power"] and _is_type_c_rp(r_info["ohms"], r_info["rail_v"])))


def _series_rd(ctx, first: dict, node: str | None, grounds) -> float | None:
    """Ohms of *first* plus the one other fitted resistor that takes *node* to ground: an Rd
    built from two resistors (the total resistance into the CC pin is what the table judges).
    None when the node holds another resistor or none to ground."""
    if not node or node not in ctx.nets or ctx.is_ground(node) or ctx.is_power_net(node):
        return None
    others = {p["component"] for p in ctx.nets[node]["pins"]
              if p["component"] != first["reference"]
              and (ctx.comp_lookup.get(p["component"]) or {}).get("type") == "resistor"}
    if len(others) != 1:
        return None
    second = ctx.comp_lookup[others.pop()]
    if not is_fitted(second):
        return None
    n1, n2 = ctx.get_two_pin_nets(second["reference"])
    far = n2 if n1 == node else n1
    r1 = component_value(first, component_type="resistor")
    r2 = component_value(second, component_type="resistor")
    if not r1 or not r2 or not far or not (ctx.is_ground(far) or far in grounds):
        return None
    return r1 + r2


def _dead_battery_rd(ic: dict, pin: dict, net_pins: list) -> bool:
    """A TPD6S300 / TPD8S300 port protector whose RPD_G pin is tied to the same CC line: its
    dead-battery Rd is on that line (TPD8S300 data sheet SLVSDD6B and TPD6S300 SLVSDK3C, pin
    functions RPD_G1 / RPD_G2, p. 3)."""
    name = ((ic.get("value") or "") + " " + (ic.get("lib_id") or "")).lower()
    return (("tpd8s300" in name or "tpd6s300" in name)
            and any(q["component"] == pin["component"]
                    and (q.get("pin_name") or "").upper().startswith("RPD_G") for q in net_pins))


def _cc_controller_behind_protector(ctx: AnalysisContext, ic: dict, pin: dict) -> str | None:
    """The IC on the system side of a TPD6S300 / TPD8S300 CC line: the protector's C_CCn pin
    faces the connector and its CCn pin goes to the CC / PD controller (TPD8S300 data sheet
    SLVSDD6B and TPD6S300 SLVSDK3C, pin functions C_CC1 / CC1, p. 3). The controller is the
    other IC with a CC pin (CC1, UCPD1_CC1) on the net of the protector's CCn pin."""
    name = ((ic.get("value") or "") + " " + (ic.get("lib_id") or "")).lower()
    m = re.fullmatch(r"C_CC([12])", (pin.get("pin_name") or "").upper())
    if not m or not ("tpd8s300" in name or "tpd6s300" in name):
        return None
    ref = pin["component"]
    for net_name, _ in ctx.ref_pins.get(ref, {}).values():
        pins = ctx.nets.get(net_name, {}).get("pins", [])
        if not any(q["component"] == ref and (q.get("pin_name") or "").upper() == "CC" + m.group(1)
                   for q in pins):
            continue
        for q in pins:
            other = ctx.comp_lookup.get(q["component"])
            if (q["component"] != ref and other and other["type"] == "ic"
                    and _cc_side(q.get("pin_name") or "") in ("CC1", "CC2", "CC")):
                return q["component"]
    return None


_TYPE_C_NAME = re.compile(r"(?<![A-Z0-9])(?:USB[_-]?C|TYPE[-_]?C)(?![A-Z0-9])")
# Non-Type-C receptacles that are device ports, and the dual-role ones among them.
_USB_DEVICE_PORT = re.compile(
    r"(?<![A-Z0-9])(?:USB[_-]?(?:MICRO|MINI)?[_-]?B|(?:MICRO|MINI)[_-]?B|USB[_-]?B)(?![A-Z0-9])")
_USB_DUAL_ROLE = re.compile(r"OTG|(?<![A-Z0-9])(?:MICRO|MINI)?[_-]?AB(?![A-Z0-9])|[-_]AB[-_]|-AB$")
_USB_DATA_PIN = re.compile(r"(?:USB_?)?D(?:[PMN]|\d?[+-]|_[PMN])_?\d?")
# USB 2.0 Specification section 7.2.4.1: a device presents at most 10 uF at attach.
_USB_DEVICE_VBUS_MAX_UF = 10.0


def _connector_pin_names(ctx: AnalysisContext, ref: str) -> set[str]:
    """Pin names on the symbol (every unit) plus those seen on nets."""
    names = set()
    for comp in ctx.components:
        if comp.get("reference") == ref:
            names.update(p.get("name") or "" for p in comp.get("pins") or [])
    for net_name, _ in ctx.ref_pins.get(ref, {}).values():
        for p in ctx.nets.get(net_name, {}).get("pins", []):
            if p.get("component") == ref:
                names.add(p.get("pin_name") or "")
    return names


def _cc_side(pin_name: str) -> str | None:
    """"CC1", "CC2", "CC" (a plug's single CC) or None for a pin name.

    Names often prefix the contact (A5/CC1) or subscript the index (CC_{1}).
    """
    toks = [t for t in re.split(r"[^A-Z0-9]+", pin_name.upper()) if t]
    for i, tok in enumerate(toks):
        if tok in ("CC1", "CC2"):
            return tok
        if tok == "CC":
            nxt = toks[i + 1] if i + 1 < len(toks) else ""
            return "CC" + nxt if nxt in ("1", "2") else "CC"
    return None


def _cc_sides(pin_names: set[str]) -> set[str]:
    return {side for side in map(_cc_side, pin_names) if side}


def analyze_usb_compliance(ctx: AnalysisContext,
                           signal_analysis: dict) -> dict:
    """USB spec compliance checks.

    Checks USB-C CC pull-downs, D+/D- series resistors, VBUS protection
    and decoupling, and ESD protection ICs.
    """
    components = ctx.components
    nets = ctx.nets
    pin_net = ctx.pin_net
    comp_lookup = ctx.comp_lookup
    ref_pins = ctx.ref_pins
    is_ground = ctx.is_ground

    # Find USB connectors
    usb_connectors = []
    _seen_refs = set()
    for comp in components:
        if comp["type"] != "connector":
            continue
        ref = comp["reference"]
        if ref in _seen_refs:
            continue
        _seen_refs.add(ref)
        if not is_fitted(comp):
            continue
        val = comp.get("value", "").upper()
        fp = comp.get("footprint", "").upper()
        lib = comp.get("lib_id", "").upper()
        combined = val + " " + fp + " " + lib
        if "USB" in combined:
            cc_sides = _cc_sides(_connector_pin_names(ctx, ref))
            usb_connectors.append({
                "ref": ref,
                "value": comp.get("value", ""),
                "is_type_c": bool(cc_sides) or bool(_TYPE_C_NAME.search(combined)),
                "has_cc_pins": bool(cc_sides),
                # A plug carries one CC pin; the check then covers that one side.
                "single_cc": not (cc_sides & {"CC1", "CC2"}) and bool(cc_sides),
                "is_device_port": (not _USB_DUAL_ROLE.search(combined)
                                   and bool(_USB_DEVICE_PORT.search(combined))),
            })

    if not usb_connectors:
        return {}

    checklist = []
    usb_findings: list[dict] = []

    for conn in usb_connectors:
        ref = conn["ref"]
        role = None
        conn_checks: dict = {
            "connector": ref,
            "value": conn["value"],
            "is_type_c": conn["is_type_c"],
            "checks": {},
        }

        # Gather connector pin nets
        conn_pin_nets: dict[str, str] = {}  # pin_name -> net_name
        for pin_num, (net_name, _) in ref_pins.get(ref, {}).items():
            if net_name:
                # Find pin name
                if net_name in nets:
                    for p in nets[net_name]["pins"]:
                        if p["component"] == ref and p["pin_number"] == pin_num:
                            pname = p.get("pin_name", "").upper()
                            conn_pin_nets[pname] = net_name
                            break

        # --- CC1/CC2 pull-down check (Type-C only) ---
        if conn["is_type_c"] and not conn["has_cc_pins"]:
            conn_checks["checks"]["cc_pins"] = "info"
            conn_checks["usb_c_cc_status"] = {
                "status": "skipped",
                "note": "no pin named CC/CC1/CC2 on this symbol; CC checks skipped",
            }
        elif conn["is_type_c"]:
            cc1_net = None
            cc2_net = None
            cc1_resistor = None  # {ref, ohms, to_ground, to_power, rail_v}
            cc2_resistor = None
            cc_unread: dict[str, list[dict]] = {"CC1": [], "CC2": []}
            conn_vbus = next((n for pn, n in conn_pin_nets.items()
                              if pn in ("VBUS", "V+", "VCC", "VUSB")), None)
            # The net of the connector's own GND pins is its return even when not named one,
            # unless another of its pins (VBUS, a data line) shares that net.
            conn_gnd_nets = {n for pn, n in conn_pin_nets.items() if "GND" in pn}
            conn_gnd_nets -= {n for pn, n in conn_pin_nets.items()
                              if not any(k in pn for k in ("GND", "SHIELD", "SHELL"))}
            pd_controller = None

            single_cc = conn["single_cc"]
            for pname, net_name in conn_pin_nets.items():
                side = _cc_side(pname)
                if side is None or (side == "CC") != single_cc:
                    continue
                is_cc1 = side != "CC2"
                if is_cc1:
                    cc1_net = net_name
                else:
                    cc2_net = net_name

                if net_name not in nets:
                    continue

                # Check for PD controller on this CC net
                if not pd_controller:
                    for p in nets[net_name]["pins"]:
                        ic = comp_lookup.get(p["component"])
                        if not ic or ic["type"] != "ic":
                            continue
                        if type_c_cc_controller(ic) is not None:
                            pd_controller = p["component"]
                            break
                        # A port protector passes the CC line on to the controller behind it.
                        pd_controller = _cc_controller_behind_protector(ctx, ic, p)
                        if pd_controller:
                            break
                        if _dead_battery_rd(ic, p, nets[net_name]["pins"]):
                            pd_controller = p["component"]
                            break

                # Check for resistors on CC net
                for p in nets[net_name]["pins"]:
                    rc = comp_lookup.get(p["component"])
                    if not rc or rc["type"] != "resistor":
                        continue
                    if not is_fitted(rc):
                        continue
                    r_val = component_value(rc, component_type="resistor")
                    if r_val is None:
                        cc_unread["CC1" if is_cc1 else "CC2"].append(
                            {"ref": rc["reference"], "value": rc.get("value", "")})
                        continue
                    if not r_val:
                        continue
                    rn1, _ = pin_net.get((rc["reference"], "1"), (None, None))
                    rn2, _ = pin_net.get((rc["reference"], "2"), (None, None))
                    other = rn2 if rn1 == net_name else rn1
                    # The connector's own VBUS pin net is a 5 V pull-up rail even unnamed.
                    to_vbus = other is not None and other == conn_vbus
                    to_ground = is_ground(other) or other in conn_gnd_nets
                    if not to_ground and not to_vbus:
                        series = _series_rd(ctx, rc, other, conn_gnd_nets)
                        if series is not None and is_type_c_rd(series):
                            r_val, to_ground = series, True
                    r_info = {
                        "ref": rc["reference"],
                        "ohms": r_val,
                        "to_ground": to_ground,
                        "to_power": ((to_vbus or ctx.is_power_net(other))
                                     if not to_ground else False),
                        "rail_v": 5.0 if to_vbus else ctx.rail_voltage(other),
                    }
                    # Several resistors on one CC pin: the termination (Rd or Rp) is judged.
                    held = cc1_resistor if is_cc1 else cc2_resistor
                    if held is not None and _cc_termination(held) and not _cc_termination(r_info):
                        continue
                    if is_cc1:
                        cc1_resistor = r_info
                    else:
                        cc2_resistor = r_info

            # A resistor whose value cannot be read is reported, not failed.
            cc1_unread = cc_unread["CC1"] if cc1_resistor is None and not pd_controller else []
            cc2_unread = cc_unread["CC2"] if cc2_resistor is None and not pd_controller else []
            for r_info in (cc1_resistor, cc2_resistor):
                if r_info:
                    rail_v = r_info.pop("rail_v")
                    r_info["_rp"] = r_info["to_power"] and _is_type_c_rp(r_info["ohms"], rail_v)

            # Determine role and status
            issues: list[str] = []
            if pd_controller:
                role = "pd_controlled"
            else:
                # Check for sink (5.1k pull-down) vs source (56k pull-up)
                cc1_sink = (cc1_resistor and is_type_c_rd(cc1_resistor["ohms"])
                            and cc1_resistor["to_ground"])
                cc2_sink = (cc2_resistor and is_type_c_rd(cc2_resistor["ohms"])
                            and cc2_resistor["to_ground"])
                cc1_source = cc1_resistor and cc1_resistor["_rp"]
                cc2_source = cc2_resistor and cc2_resistor["_rp"]

                if cc1_source or cc2_source:
                    role = "source"
                elif cc1_sink or cc2_sink:
                    role = "sink"
                else:
                    role = "unknown"

                # Validate
                if role == "sink":
                    if not cc1_sink and not cc1_unread:
                        issues.append("missing_cc1_resistor")
                    if not cc2_sink and not cc2_unread:
                        issues.append("missing_cc2_resistor")
                    if cc1_sink and cc2_sink:
                        if abs(cc1_resistor["ohms"] - cc2_resistor["ohms"]) > 200:
                            issues.append("asymmetric_cc")
                elif role == "source":
                    if not cc1_source and not cc1_unread:
                        issues.append("missing_cc1_resistor")
                    if not cc2_source and not cc2_unread:
                        issues.append("missing_cc2_resistor")
                    if cc1_source and cc2_source:
                        if abs(cc1_resistor["ohms"] - cc2_resistor["ohms"]) > 5000:
                            issues.append("asymmetric_cc")
                elif role == "unknown":
                    # Check for partial/wrong values
                    if cc1_resistor and not cc2_resistor:
                        if not cc2_unread:
                            issues.append("missing_cc2_resistor")
                            issues.append("asymmetric_cc")
                    elif cc2_resistor and not cc1_resistor:
                        if not cc1_unread:
                            issues.append("missing_cc1_resistor")
                            issues.append("asymmetric_cc")
                    elif not cc1_resistor and not cc2_resistor:
                        if not cc1_unread:
                            issues.append("missing_cc1_resistor")
                        if not cc2_unread:
                            issues.append("missing_cc2_resistor")
                    # A 5.1k that does not return to ground is not a sink's Rd.
                    if cc1_resistor and not ((is_type_c_rd(cc1_resistor["ohms"])
                                              and cc1_resistor["to_ground"]) or cc1_resistor["_rp"]):
                        issues.append("wrong_cc_value")
                    if cc2_resistor and not ((is_type_c_rd(cc2_resistor["ohms"])
                                              and cc2_resistor["to_ground"]) or cc2_resistor["_rp"]):
                        issues.append("wrong_cc_value")
            for r_info in (cc1_resistor, cc2_resistor):
                if r_info:
                    del r_info["_rp"]

            # One Rd shared by CC1 and CC2: with an e-marked cable the plug's Ra on the other CC
            # pin sits in parallel with it and the source reads an audio accessory (no VBUS).
            # An IC pin on that net means the receptacle carries another signal (a CAN line).
            shared_cc = (not single_cc and role == "sink"
                         and cc1_net is not None and cc1_net == cc2_net
                         and not any(comp_lookup.get(p["component"], {}).get("type") == "ic"
                                     for p in nets.get(cc1_net, {}).get("pins", [])))
            if shared_cc:
                issues.append("shared_cc_resistor")
            if single_cc:
                issues = [{"missing_cc1_resistor": "missing_cc_resistor"}.get(i, i)
                          for i in issues if i not in ("missing_cc2_resistor", "asymmetric_cc")]
            cc_status = "pass" if not issues else "fail"
            cc_detail: dict = ({"cc_net": cc1_net, "cc_resistor": cc1_resistor} if single_cc else {
                "cc1_net": cc1_net,
                "cc2_net": cc2_net,
                "cc1_resistor": cc1_resistor,
                "cc2_resistor": cc2_resistor,
            })
            cc_detail.update({
                "role": role,
                "pd_controller": pd_controller,
                "status": cc_status,
                "issues": issues,
            })
            unread = [
                {"pin": pin, "ref": r["ref"], "value": r["value"],
                 "note": (f"{ref} {pin}: value {r['value']!r} of {r['ref']} not read; "
                          f"{pin} check skipped")}
                for pin, rs in (("CC" if single_cc else "CC1", cc1_unread), ("CC2", cc2_unread))
                for r in rs]
            if unread:
                cc_detail["unread_resistors"] = unread
            conn_checks["usb_c_cc_status"] = cc_detail

            # Legacy check keys for summary compatibility
            if single_cc:
                cc_ok = (cc1_resistor and is_type_c_rd(cc1_resistor["ohms"])
                         and cc1_resistor["to_ground"])
                conn_checks["checks"]["cc_pulldown_5k1"] = (
                    "pass" if pd_controller or cc_ok else "info"
                    if role == "source" or cc1_unread else "fail")
            elif pd_controller:
                conn_checks["checks"]["cc1_pulldown_5k1"] = "pass"
                conn_checks["checks"]["cc2_pulldown_5k1"] = "pass"
            elif role == "source":
                # Source uses pull-ups, not pull-downs — not a failure
                conn_checks["checks"]["cc1_pulldown_5k1"] = "info"
                conn_checks["checks"]["cc2_pulldown_5k1"] = "info"
            else:
                cc1_ok = (cc1_resistor and is_type_c_rd(cc1_resistor["ohms"])
                          and cc1_resistor["to_ground"])
                cc2_ok = (cc2_resistor and is_type_c_rd(cc2_resistor["ohms"])
                          and cc2_resistor["to_ground"])
                conn_checks["checks"]["cc1_pulldown_5k1"] = (
                    "pass" if cc1_ok else "info" if cc1_unread else "fail")
                conn_checks["checks"]["cc2_pulldown_5k1"] = (
                    "fail" if shared_cc else "pass" if cc2_ok else "info" if cc2_unread else "fail")

        # --- D+/D- series resistors ---
        dp_net = None
        dm_net = None
        for pname, net_name in conn_pin_nets.items():
            if pname in ("D+", "DP", "D_P", "USB_DP"):
                dp_net = net_name
            elif pname in ("D-", "DM", "D_M", "USB_DM", "DN", "D_N"):
                dm_net = net_name

        dp_series_r = False
        dm_series_r = False
        for data_net, is_dp in [(dp_net, True), (dm_net, False)]:
            if not data_net or data_net not in nets:
                continue
            for p in nets[data_net]["pins"]:
                rc = comp_lookup.get(p["component"])
                if not rc or rc["type"] != "resistor":
                    continue
                r_val = component_value(rc, component_type="resistor")
                if r_val and 20 <= r_val <= 33:
                    if is_dp:
                        dp_series_r = True
                    else:
                        dm_series_r = True

        if dp_net or dm_net:
            conn_checks["checks"]["dp_series_resistor"] = "pass" if dp_series_r else "info"
            conn_checks["checks"]["dm_series_resistor"] = "pass" if dm_series_r else "info"

        # --- VBUS protection and decoupling ---
        vbus_net = None
        for pname, net_name in conn_pin_nets.items():
            if pname in ("VBUS", "V+", "VCC", "VUSB"):
                vbus_net = net_name
                break

        # Shared ESD-part keyword list: vbus_esd_protection credit
        # + the usb_esd_ic check below.
        esd_keywords = ("usblc", "prtr5v", "ip4", "sp0", "tpd", "esd", "pesd",
                        "rclamp", "nup", "lesd")

        if vbus_net and vbus_net in nets:
            # ESD/TVS on VBUS
            has_esd = False
            has_decoupling = False
            vbus_caps: list[dict] = []
            # A cap to the connector's own ground or shield pin returns to ground even when
            # that net's name is not one (Gusb, Earth).
            own_ground = {n for pn, n in conn_pin_nets.items()
                          if any(k in pn for k in ("GND", "SHIELD", "SHELL"))}
            # A switch or regulator output on the net makes this a supplied port, not an attach.
            vbus_driven = any(
                p.get("pin_type") in ("power_out", "output")
                and (comp_lookup.get(p["component"]) or {}).get("type") == "ic"
                for p in nets[vbus_net]["pins"])
            for p in nets[vbus_net]["pins"]:
                pc = comp_lookup.get(p["component"])
                if not pc:
                    continue
                if pc["type"] == "diode":
                    if is_tvs_diode(pc):
                        has_esd = True
                elif pc["type"] == "ic":
                    # ESD arrays (USBLC6 etc.) protect VBUS through
                    # their own VBUS pin — credit them even when the net is
                    # unnamed (resolution is by connector pin, not net name).
                    _combined = (pc.get("value", "") + " "
                                 + pc.get("lib_id", "")).lower()
                    if any(k in _combined for k in esd_keywords):
                        has_esd = True
                if pc["type"] == "capacitor":
                    has_decoupling = True
                    cap_val = component_value(pc, component_type="capacitor")
                    if not is_fitted(pc):
                        continue
                    returns = [n for pn, (n, _) in ref_pins.get(pc["reference"], {}).items()
                               if n and n != vbus_net]
                    if not any(is_ground(n) or n in own_ground for n in returns):
                        continue
                    if cap_val and cap_val > 0:
                        vbus_caps.append({
                            "ref": pc["reference"],
                            "value": pc.get("value", ""),
                            "farads": cap_val,
                        })

            conn_checks["checks"]["vbus_esd_protection"] = "pass" if has_esd else "fail"
            conn_checks["checks"]["vbus_decoupling"] = "pass" if has_decoupling else "fail"

            # USB VBUS capacitor sizing
            # USB 2.0: 1-10µF bulk + 100nF local recommended
            # USB 3.x: 10-120µF for higher power
            # USB PD: up to 100µF for 100W
            if vbus_caps:
                total_uf = sum(c["farads"] for c in vbus_caps) * 1e6
                if total_uf < 1.0:
                    conn_checks["checks"]["vbus_capacitance"] = "warning"
                    conn_checks["vbus_capacitance_detail"] = {
                        "total_uf": round(total_uf, 2),
                        "recommended_min_uf": 1.0,
                        "detail": (f"VBUS decoupling may be insufficient: {total_uf:.1f}\u00b5F total "
                                   f"(recommended \u22651\u00b5F for USB 2.0, \u226510\u00b5F for USB 3.x)"),
                    }
                elif (total_uf > _USB_DEVICE_VBUS_MAX_UF
                      and not vbus_driven
                      and any(_USB_DATA_PIN.fullmatch(pn) for pn in conn_pin_nets)
                      and (role == "sink" or (not conn["is_type_c"]
                                              and conn["is_device_port"]))):
                    conn_checks["checks"]["vbus_capacitance"] = "warning"
                    conn_checks["vbus_capacitance_detail"] = {
                        "total_uf": round(total_uf, 2),
                        "detail": (f"VBUS capacitance may exceed the USB limit: {total_uf:.1f}\u00b5F "
                                   f"on a device port (USB 2.0 allows \u226410\u00b5F at attach "
                                   f"unless inrush is limited)"),
                    }
                else:
                    conn_checks["checks"]["vbus_capacitance"] = "pass"
                    conn_checks["vbus_capacitance_detail"] = {
                        "total_uf": round(total_uf, 2),
                    }

        # --- USB ESD protection ICs ---
        esd_ic_found = False
        for comp_c in components:
            if comp_c["type"] not in ("ic", "diode"):
                continue
            combined_lower = (comp_c.get("value", "") + " " + comp_c.get("lib_id", "")).lower()
            if any(k in combined_lower for k in esd_keywords):
                # Check if it's connected to a USB data net
                for pnum, (net_name, _) in ref_pins.get(comp_c["reference"], {}).items():
                    if net_name in (dp_net, dm_net, vbus_net):
                            esd_ic_found = True
                            break
                if esd_ic_found:
                    break

        conn_checks["checks"]["usb_esd_ic"] = "pass" if esd_ic_found else "info"

        # promote failed checks to rich findings so they reach
        # findings[] / summaries instead of living only in this aux section.
        _uc_specs = {
            "vbus_decoupling": (
                "UC-001",
                f"No decoupling capacitor on VBUS at {ref}",
                f"USB connector {ref}: no capacitor found on the VBUS net. "
                f"USB 2.0 recommends >=1uF bulk + 100nF local decoupling on VBUS.",
                f"Add bulk (>=1uF) + 100nF decoupling on VBUS near {ref}.",
                [vbus_net] if vbus_net else [],
            ),
            "vbus_esd_protection": (
                "UC-002",
                f"No ESD/TVS protection on VBUS at {ref}",
                f"USB connector {ref}: no TVS diode or ESD array found on the "
                f"VBUS net. VBUS is exposed to external ESD/surge events.",
                f"Add a TVS diode or ESD array on VBUS at {ref}.",
                [vbus_net] if vbus_net else [],
            ),
            "cc1_pulldown_5k1": (
                "UC-003",
                f"CC1 missing 5.1k pull-down at {ref}",
                f"USB-C sink {ref}: CC1 has no 5.1k pull-down to GND and no "
                f"PD controller was found. A source will not present VBUS.",
                f"Add a 5.1k pull-down on CC1 (or a PD controller) at {ref}.",
                [],
            ),
            "cc_pulldown_5k1": (
                "UC-003",
                f"CC missing 5.1k pull-down at {ref}",
                f"USB-C sink {ref}: the plug's CC pin has no 5.1k pull-down to GND and "
                f"no PD controller was found. A source will not present VBUS.",
                f"Add a 5.1k pull-down on CC (or a PD controller) at {ref}.",
                [],
            ),
            "cc2_pulldown_5k1": (
                "UC-003",
                f"CC1 and CC2 share one pull-down at {ref}",
                f"USB-C sink {ref}: CC1 and CC2 are joined on one net with one pull-down. "
                f"With an e-marked cable the plug's Ra on the other CC pin sits in parallel "
                f"with it, the source reads an audio accessory and does not present VBUS.",
                f"Give CC1 and CC2 a 5.1k pull-down each at {ref}.",
                [],
            ) if "shared_cc_resistor" in (conn_checks.get("usb_c_cc_status") or {}).get(
                "issues", []) else (
                "UC-003",
                f"CC2 missing 5.1k pull-down at {ref}",
                f"USB-C sink {ref}: CC2 has no 5.1k pull-down to GND and no "
                f"PD controller was found. A source will not present VBUS.",
                f"Add a 5.1k pull-down on CC2 (or a PD controller) at {ref}.",
                [],
            ),
        }
        for _check_name, _spec in _uc_specs.items():
            if conn_checks["checks"].get(_check_name) != "fail":
                continue
            _rid, _summary, _desc, _rec, _nets_f = _spec
            usb_findings.append(make_finding(
                detector="analyze_usb_compliance",
                rule_id=_rid,
                category="usb_compliance",
                summary=_summary,
                description=_desc,
                severity="warning",
                confidence="deterministic",
                evidence_source="topology",
                components=[ref],
                nets=[n for n in _nets_f if n],
                recommendation=_rec,
                report_section="USB Compliance",
                impact="USB functionality / robustness",
                check=_check_name,
                schema_era="v3.0",
            ))
        if conn_checks["checks"].get("vbus_capacitance") == "warning":
            _detail = conn_checks.get("vbus_capacitance_detail", {})
            _over = (_detail.get("total_uf") or 0) > _USB_DEVICE_VBUS_MAX_UF
            usb_findings.append(make_finding(
                detector="analyze_usb_compliance",
                rule_id="UC-004",
                category="usb_compliance",
                summary=(f"VBUS capacitance may exceed the USB limit at {ref} "
                         f"({_detail.get('total_uf')}uF total)" if _over else
                         f"VBUS decoupling may be undersized at {ref} "
                         f"({_detail.get('total_uf')}uF total)"),
                description=_detail.get(
                    "detail", "VBUS capacitance below recommended minimum."),
                severity="warning",
                confidence="heuristic" if _over else "deterministic",
                evidence_source="topology",
                components=[ref],
                nets=[vbus_net] if vbus_net else [],
                recommendation=(f"Limit VBUS capacitance at {ref} to <=10uF or add "
                                f"inrush limiting (USB 2.0)." if _over else
                                f"Increase VBUS bulk capacitance at {ref} "
                                f"to >=1uF (USB 2.0)."),
                report_section="USB Compliance",
                impact="VBUS inrush on connect" if _over else "VBUS droop on connect",
                check="vbus_capacitance",
                schema_era="v3.0",
            ))

        checklist.append(conn_checks)

    # Summarize
    all_checks: dict[str, int] = {"pass": 0, "fail": 0, "info": 0}
    for conn_c in checklist:
        for status in conn_c["checks"].values():
            all_checks[status] = all_checks.get(status, 0) + 1

    observations = []
    if all_checks["fail"] > 0:
        observations.append(f"{all_checks['fail']} USB compliance check(s) failed")
    if all_checks["pass"] > 0:
        observations.append(f"{all_checks['pass']} USB compliance check(s) passed")
    if all_checks["info"] > 0:
        observations.append(f"{all_checks['info']} USB check(s) informational (optional)")

    result: dict = {
        "connectors": checklist,
        "summary": all_checks,
    }
    if usb_findings:
        result["findings"] = usb_findings
    if observations:
        result["observations"] = observations
    return result


def analyze_inrush_current(ctx: AnalysisContext,
                           signal_analysis: dict) -> dict:
    """Inrush current estimation.

    For each regulator, finds total output capacitance and estimates inrush
    current. Flags rails where output capacitance may cause startup issues.
    """
    components = ctx.components
    nets = ctx.nets
    pin_net = ctx.pin_net
    comp_lookup = ctx.comp_lookup
    ref_pins = ctx.ref_pins
    is_ground = ctx.is_ground
    regulators = signal_analysis.get("power_regulators", [])
    if not regulators:
        return {}

    rails_result = []
    observations = []

    for reg in regulators:
        out_rail = reg.get("output_rail")
        if not out_rail or out_rail not in nets or ctx.rail_ignored(out_rail):
            continue

        # Find total output capacitance on this rail
        total_cap_f = 0.0
        output_caps = []
        for p in nets[out_rail]["pins"]:
            comp = comp_lookup.get(p["component"])
            if not comp or comp["type"] != "capacitor" or not is_fitted(comp):
                continue
            # Use pre-computed parsed_values (has component_type context)
            cap_val = ctx.parsed_values.get(comp["reference"])
            if not cap_val or cap_val <= 0:
                continue
            # Check other pin goes to ground
            n1, _ = pin_net.get((comp["reference"], "1"), (None, None))
            n2, _ = pin_net.get((comp["reference"], "2"), (None, None))
            other = n2 if n1 == out_rail else n1
            if is_ground(other):
                total_cap_f += cap_val
                output_caps.append({
                    "ref": comp["reference"],
                    "value": comp["value"],
                    "farads": cap_val,
                })

        if not output_caps:
            continue

        v_cfg = ctx.config_rail_voltage(out_rail)
        v_out = (abs(v_cfg) if v_cfg is not None
                 else abs(reg.get("estimated_vout") or 0)
                 or abs(ctx.rail_by_net.get(out_rail) or _estimate_rail_voltage(out_rail) or 0))
        if not v_out or v_out <= 0:
            continue

        rail_entry: dict = {
            "regulator": reg["ref"],
            "output_rail": out_rail,
            "output_voltage": v_out,
            "topology": reg.get("topology", "unknown"),
            "output_caps": output_caps,
            "total_output_capacitance_uF": round(total_cap_f * 1e6, 2),
        }

        # Estimate inrush: I = C * dV/dt
        # For a typical soft-start time of ~1ms for switching regs, ~0.5ms for LDOs
        if reg.get("topology") == "LDO":
            soft_start_s = 0.5e-3
        else:
            soft_start_s = 1.0e-3

        inrush_a = total_cap_f * v_out / soft_start_s
        rail_entry["estimated_inrush_A"] = round(inrush_a, 3)
        rail_entry["assumed_soft_start_ms"] = round(soft_start_s * 1e3, 1)

        # Flag if inrush is high
        if inrush_a > 1.0:
            rail_entry["concern"] = "high_inrush"
            observations.append(
                f"{out_rail}: estimated inrush {inrush_a:.2f}A with "
                f"{total_cap_f * 1e6:.0f}uF output capacitance — "
                f"verify regulator can handle, consider soft-start"
            )
        elif inrush_a > 0.5:
            rail_entry["concern"] = "moderate_inrush"
            observations.append(
                f"{out_rail}: moderate inrush {inrush_a:.2f}A with "
                f"{total_cap_f * 1e6:.0f}uF output capacitance"
            )

        rails_result.append(rail_entry)

    if not rails_result:
        return {}

    result: dict = {"rails": rails_result}
    if observations:
        result["observations"] = observations
    return result
