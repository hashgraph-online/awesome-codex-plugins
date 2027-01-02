"""Component, IC-function, connector and jumper classification policies (kicad_core)."""
import re

from kicad_core.parts import (fixed_vout_is_table_code, is_r78_module, match_known_switching,
                              regulator_vref_key)


# Component types that are not physical BOM parts (symbols, markers, mechanicals).
NON_COMPONENT_TYPES = frozenset({"power_symbol", "power_flag", "flag", "test_point",
                                 "mounting_hole", "fiducial", "graphic"})

_CONNECTOR_WORDS = re.compile(r"header|conn(?:ector)?(?:_|\b|s?-)|pin_?socket")


def _v_prefix_jumper_or_connector(val: str, lib: str, fp: str) -> str | None:
    """A V-prefixed part from a jumper or connector library ("V1" as Jumper_2_Bridged, a
    Header_1x2 or a VGA socket) is that part, not a varistor. A varistor word always wins."""
    if "varistor" in lib or "varistor" in val:
        return None
    if "jumper" in lib or "jumper" in val:
        return "jumper"
    if any(_CONNECTOR_WORDS.search(x) for x in (val, lib, fp)):
        return "connector"
    return None


_TOUCH_MARKERS = ("touch", "capacitive", "captouch", "cap_touch")


# Parts whose plain-named EN / CE pin is active-low (ground enables it), by Value prefix:
#   XL1509  XLSEMI XL1509 datasheet Rev 2.0, Table 1 (p. 2): "Drive ON/OFF pin low to turn on the
#           device, drive it high to turn it off. Floating is default low."
#   XL7015  XLSEMI XL7015 datasheet Rev 1.7, Table 1 (p. 2): EN works at low level, shuts down at
#           high level, floating reads low.
#   BQ25628, BQ25629  TI SLUSEG4C, Table 6-1 (p. 6): CE "Active Low Charge Enable Pin".
#   BQ25628E          TI SLUSFA4C (rev. Feb 2025), Table 6-1 (p. 6): CE "Active Low Charge Enable Pin".
_ACTIVE_LOW_EN_PARTS = re.compile(r"^(?:XL1509|XL7015|BQ2562[89])", re.IGNORECASE)

# Active-low enable pin names spelled without an overbar, upper-cased.
ACTIVE_LOW_ENABLE_NAMES = ("CE#", "CE_N", "/CE", "NCE", "EN#", "EN_N", "/EN", "NEN")


def is_active_low_enable(pin_name: str, part_value: str = "") -> bool:
    """True when an enable pin is active-low, so ground enables it: an overbar or one of the
    ``ACTIVE_LOW_ENABLE_NAMES`` spellings (``CE#``, ``CE_N``, ``/CE``, ``nCE`` and the ``EN``
    forms) marks it, or *part_value* names a part whose plain ``EN`` / ``CE`` pin is active-low.

    An overbar shutdown (``~{SHDN}``, ``~{SHUTDOWN}``) is asserted by ground instead.
    Any other enable pin's polarity is not known from its name. The caller passes
    *pin_name* upper-cased.
    """
    if pin_name in ("EN", "CE") and _ACTIVE_LOW_EN_PARTS.match((part_value or "").strip()):
        return True
    if pin_name in ACTIVE_LOW_ENABLE_NAMES:
        return True
    return pin_name.startswith("~") and "SHDN" not in pin_name and "SHUTDOWN" not in pin_name


# A GPIO pin on a port other than H (PA0, PG12); H is left out because a multi-phase
# regulator's PH1/PH2 would match it.
_GPIO_PORT_PIN_LETTER = re.compile(r"^P([A-GI-K])\d{1,2}$")


def gpio_port_pins(pin_names) -> set[str]:
    """The GPIO-named pins of a part whose such pins span two or more ports (PA0 + PB1): a
    microcontroller. A regulator's power-good pins PG1/PG2 sit on one letter and are not GPIOs."""
    by_name = {n: m.group(1) for n in pin_names if (m := _GPIO_PORT_PIN_LETTER.match(n.upper()))}
    return set(by_name) if len(set(by_name.values())) >= 2 else set()


def is_touch_pad(reference: str, value: str, footprint: str) -> bool:
    """A capacitive touch electrode: a touch marker in the footprint or value, or a TOUCH/TCH
    reference. A test-point footprint is never one, whatever its value says."""
    fp = (footprint or "").lower()
    if "testpoint" in fp or "test_point" in fp:
        return False
    val = (value or "").lower()
    return (any(k in fp for k in _TOUCH_MARKERS) or any(k in val for k in _TOUCH_MARKERS)
            or (reference or "").upper().startswith(("TOUCH", "TCH")))


_LED_WORD = re.compile(r'(?<![a-z])led(?![a-z])')
_NON_LED_DIODE_SYMBOL = re.compile(r'(?<![a-z])(zener|schottky|tvs|1n4\d{3}|bat\d{2}|bav\d{2}|d_small|d_bridge)'
                                   r'|^d(_[a-z]+)?$|^diode')


def _led_lib_evidence(lib_low: str, val_low: str) -> bool:
    """A D-prefixed part is an LED when its symbol name or value says LED, or its library
    nickname does, unless the nickname is a rescue library (KiCad names it after the
    project) or the symbol name names another diode kind."""
    nick, _, sym = lib_low.rpartition(":")
    if _LED_WORD.search(sym + " " + val_low):
        return True
    if not nick or nick.endswith(("-rescue", "_rescue")) or _NON_LED_DIODE_SYMBOL.search(sym):
        return False
    return bool(_LED_WORD.search(nick))


_IC_LIB_PREFIXES = ("analog_", "audio", "battery_management",
                    "comparator", "converter_",
                    "driver_", "display_", "fpga_", "interface_",
                    "logic_", "mcu_", "memory_", "motor_",
                    "multiplexer", "power_management", "power_supervisor",
                    "regulator_", "sensor_", "timer", "rf_")
_SYMBOL_DESIGNATOR = (
    (re.compile(r'^led(?![a-z])'), "D"),
    (re.compile(r'^cp?(_|$)'), "C"),
    (re.compile(r'^r(_|$)'), "R"),
    (re.compile(r'^l(_|$)'), "L"),
    (re.compile(r'^(d(_|$)|diode)'), "D"),
    (re.compile(r'^q(_|$)|(?<![a-z])(npn|pnp|nmos|pmos|n?jfet|pjfet|mosfet|bjt)(?![a-z])'), "Q"),
)
_NOT_A_DESIGNATOR_SYMBOL = re.compile(r'varistor|thermistor|ntc|ptc|fuse|ldr')
# Varistor words and part-number families: EPCOS S14K/B722, Panasonic ERZ-V/ERZE and ZNR,
# TVR, Littelfuse V..LA, Bourns CG0603MLC, and the nDnnnK disc code (07D471K, 7D471K).
_VARISTOR_WORD = re.compile(r'varistor|voltage.dependent|(?<![a-z])(mov|vdr|tmov|znr)(?![a-z])'
                            r'|(?<![a-z0-9])(\d{1,2}d\d{3}k|s\d{2}k\d{2,3}|b722\d|erz-?[ve]\d|tvr\d'
                            r'|v\d{2,4}la\d|cg\d{4}mlc)')
_SPICE_SOURCE_SYMBOL = re.compile(r'^[vi](dc|ac|sin|pulse|pwl|am|exp|sffm|trnoise|trrandom|source)(?![a-z])')
_LOGIC_IC_VALUE = re.compile(r'^(sn|mc|cd|hef|hc|hd|m)?(74|40|45)[a-z]{0,3}\d{2,}(?!\s*m?a\b)')


def _symbol_name(lib_low: str) -> tuple[str, str]:
    """(library nickname, symbol name); a KiCad 5 rescue copy (CP-Device, C-RESCUE-<project>)
    loses its suffix."""
    nick, _, sym = lib_low.rpartition(":")
    if sym.endswith("-rescue"):
        # rescued twice: <name>-<library>-<project>-rescue (more rounds only lengthen the tail)
        sym = sym.split("-", 1)[0]
    elif "-rescue-" in sym:
        sym = sym.split("-rescue-", 1)[0]
    elif "-" in sym and (sym.endswith("-device") or nick.endswith(("-rescue", "_rescue"))):
        sym = sym.rsplit("-", 1)[0]
    return nick, sym


def _rescue_library(lib_low: str) -> str:
    """The library a KiCad 5 rescue copy came from (``proj-rescue:TPS560430-Regulator_Switching``
    came from Regulator_Switching), else the empty string."""
    nick, _, sym = lib_low.rpartition(":")
    if nick.endswith(("-rescue", "_rescue")) and "-" in sym:
        return sym.rsplit("-", 1)[1]
    return ""


# A trimmer or potentiometer named by its footprint library or description (Bourns 3296W on
# Potentiometer_THT, "Through Hole Trimmer Pot").
_POT_DESCRIPTION = re.compile(r"trimmer|trim\s*pot|trimpot|potentiometer|(?<![a-z])poti?(?![a-z])")


def _pot_evidence(lib_low: str, fp_low: str, desc_low: str) -> bool:
    """A trimmable resistor or potentiometer: a trim symbol (Device:R_Trim), a Potentiometer_*
    footprint library, or a description that says trimmer or potentiometer. A trimmer capacitor
    or trimmable inductor symbol (C_Trim, L_Trim) is not one."""
    if _symbol_designator(lib_low) in ("C", "L"):
        return False
    return ("trim" in _symbol_name(lib_low)[1] or fp_low.startswith("potentiometer")
            or bool(_POT_DESCRIPTION.search(desc_low)))


# An Espressif module or chip named in a value or symbol (ESP32-WROOM-32, WROOM32, ESP-12E,
# ESP32-C6); a development board (ESP32-DEVKIT-V1, ESP32_Thing) is not one.
_ESPRESSIF_MODULE = re.compile(r"wroom|wrover|(?<![a-z])esp-?(01|07|12)(?!\d)|esp32-[chs]\d(?!\d)")
# A development board built around a module or chip keeps its own type, whatever module it names.
_DEV_BOARD = re.compile(r"dev[-_ ]?kit|dev_on_headers|nodemcu|d1[-_ ]?mini|xiao|lolin|ttgo|m5stack|m5stamp"
                        r"|feather|breakout|(?<![a-z])(thing|cam)(?![a-z])")

_REGULATOR_WORD = re.compile(r"(?<![a-z])(ldo|regulator)(?![a-z])")
# A diode or transistor that serves a regulator ("Zener voltage regulator", "regulator pass transistor")
_DIODE_OR_TRANSISTOR_WORD = re.compile(r"(?<![a-z])(zener|diode|tvs|transistor|mosfet)(?![a-z])")


def _regulator_library_or_part(val_low: str, lib_low: str, fp_low: str) -> bool:
    """A regulator library or footprint, or a common regulator part number in the value."""
    return ("regulator" in lib_low or "regulator" in fp_low
            or any(x in val_low for x in ("ams1117", "lm78", "lm317", "ld1117", "lm1117", "ap1117")))


def _names_regulator(value: str, lib_id: str, val_low: str, lib_low: str, fp_low: str,
                     desc_low: str) -> bool:
    """A voltage regulator: a regulator library, footprint or description, or a part number the
    regulator tables know (an LM78xx / NCP1117 order code, a Vref table part, an R-78 module).
    A diode, transistor, varistor or SPICE source keeps its own type whatever its description says."""
    if _regulator_library_or_part(val_low, lib_low, fp_low):
        return True
    sym = _symbol_name(lib_low)[1]
    if (_symbol_designator(lib_low) in ("D", "Q") or _SPICE_SOURCE_SYMBOL.match(sym)
            or _VARISTOR_WORD.search(" ".join((lib_low, val_low, fp_low, desc_low)))
            or _DIODE_OR_TRANSISTOR_WORD.search(desc_low + " " + sym)):
        return False
    if ("vreg" in fp_low or _REGULATOR_WORD.search(desc_low)
            or _REGULATOR_WORD.search(val_low + " " + sym)):
        return True
    return bool(regulator_vref_key(value, lib_id) or fixed_vout_is_table_code(value, lib_id)
                or is_r78_module(value, lib_id) or match_known_switching(value, lib_id))


# An inductance written in the value: 22uH, 10 µH, or a bare 22u / 2u2 / 1m5.
_INDUCTANCE_VALUE = re.compile(r"\d\s*[pnuµμm]?h\b|^\d+([.,]\d+)?\s*[nuµμm]$"
                               r"|^\d+[nuµμm]\d+$")
# A capacitance with its farad unit: 5pF, 0.1 uF, 100nF.
_CAPACITANCE_VALUE = re.compile(r"^\d+([.,]\d+)?\s*[pnuµμ]f(?![a-z])")


def _symbol_designator(lib_low: str) -> str | None:
    """The reference letter a symbol's own name stands for: C for Device:C or C_0402, D for a
    diode or LED_Small, Q for Q_NPN_BEC or BJT_NPN, R and L for the resistor and inductor
    symbols. None when the name does not say."""
    nick, sym = _symbol_name(lib_low)
    if _NOT_A_DESIGNATOR_SYMBOL.search(sym):
        return None
    for rx, letter in _SYMBOL_DESIGNATOR:
        if rx.search(sym):
            return letter
    if nick.startswith("diode") or nick == "led":
        return "D"
    if nick.startswith("transistor"):
        return "Q"
    return None


def _v_letter_part(prefix: str, lib_low: str, val_low: str, fp_low: str, desc_low: str,
                   pins: list | None) -> str | None:
    """What a part whose type comes from a bare V reference letter is. The letter alone does
    not make a varistor (KiCad's varistor is RV, its V symbols are sources): a varistor word
    in the symbol, value, footprint or description does (None keeps varistor). Otherwise a
    trimmer or potentiometer (a trim symbol, a Potentiometer footprint, a description that
    says so) is a resistor; a SPICE source is "other"; a symbol that names a letter returns
    that letter; a logic, protection or other IC library or a 74/40/45-family value is "ic";
    GOST VD and VT name a diode and a transistor on a part with at most 4 and 6 pins; an
    ESD/TVS/protection nickname or value left over is "ic". A part nothing names is "other"."""
    nick, sym = _symbol_name(lib_low)
    if _VARISTOR_WORD.search(" ".join((lib_low, val_low, fp_low, desc_low))) or sym == "vr":
        return None
    if _pot_evidence(lib_low, fp_low, desc_low):
        return "R"
    if _SPICE_SOURCE_SYMBOL.match(sym):
        return "other"
    letter = _symbol_designator(lib_low)
    if letter:
        return letter
    if (nick in ("74xx", "4xxx", "reference_voltage", "power_protection")
            or nick.startswith(_IC_LIB_PREFIXES) or _LOGIC_IC_VALUE.match(val_low)):
        return "ic"
    if prefix == "VD" and (pins is None or len(pins) <= 4):
        return "D"
    if prefix == "VT" and (pins is None or len(pins) <= 6):
        return "Q"
    # An ESD / TVS array (USBLC6-2 on a VD reference) is an IC, as on a U reference
    if any(w in nick or w in val_low for w in ("esd", "tvs", "protection")):
        return "ic"
    return "other"


_OSCILLATOR_WORDS = re.compile(r"oscillat|\bosc\b|\b[a-z]*xo\b|clock|\bclk|crystal|resonat|mems|timing",
                               re.IGNORECASE)


def names_other_part(description: str) -> bool:
    """A description that says what the part is without an oscillator, clock or crystal word."""
    text = (description or "").strip()
    return bool(text) and not _OSCILLATOR_WORDS.search(text)


def in_stock_oscillator_library(lib_id: str) -> bool:
    """The part is in KiCad's own Oscillator library, whatever its description says."""
    return (lib_id or "").split(":", 1)[0] == "Oscillator"


def classify_component(ref: str, lib_id: str, value: str, is_power: bool = False,
                       footprint: str = "", in_bom: bool = False,
                       description: str = "", pins: list | None = None) -> str:
    """Classify component type from reference designator and library.

    pins: optional list of pin dicts (as produced by extract_lib_symbols,
    each with a "name" key) for the oscillator corroboration check.
    None means pin data wasn't available to the caller (e.g. legacy .sch
    parsing) — corroboration is skipped and prior (permissive) behavior
    is preserved.
    """
    # Power symbols: trust the lib_symbol (power) flag unconditionally.
    # Components in the power: library WITHOUT the (power) flag
    # (e.g., DD4012SA buck converter) are real parts, not power symbols —
    # only treat them as power symbols if they're not in BOM.
    if is_power:
        return "power_symbol"
    if lib_id.startswith("power:") and not in_bom:
        return "power_symbol"
    # Fallback: #PWR references are always power symbols even if the
    # (power) flag is missing from lib_symbols (can happen after KiCad
    # version upgrades that reorganize the symbol library structure).
    # KiCad uses #PWR for all power symbols including GND, VCC, +3V3, etc.
    if ref.startswith("#PWR"):
        return "power_symbol"

    prefix = ""
    for c in ref:
        if c.isalpha() or c == "#":
            prefix += c
        else:
            break

    type_map = {
        # Passive components
        "R": "resistor", "RS": "resistor", "RN": "resistor_network",
        "RM": "resistor_network", "RA": "resistor_network",
        "C": "capacitor", "VC": "capacitor", "L": "inductor",
        "D": "diode", "TVS": "diode", "CR": "diode", "V": "varistor",
        # Semiconductors
        "Q": "transistor", "FET": "transistor",
        "U": "ic", "IC": "ic",
        # Connectors and mechanical
        "J": "connector", "P": "connector",
        "SW": "switch", "S": "switch", "BUT": "switch", "BTN": "switch", "BUTTON": "switch",
        "K": "relay",
        "F": "fuse", "FUSE": "fuse",
        "Y": "crystal",
        # Connector prefixes that conflict with single-char fallback (LAN→L→inductor)
        "LAN": "connector", "CON": "connector", "USB": "connector",
        "HDMI": "connector", "RJ": "connector", "ANT": "connector",
        "BT": "battery",
        "BZ": "buzzer", "LS": "speaker", "SP": "speaker",
        "OK": "optocoupler", "OC": "optocoupler",
        "NTC": "thermistor", "TH": "thermistor", "RT": "thermistor",
        "PTC": "thermistor",
        "VAR": "varistor", "RV": "varistor",
        "SAR": "surge_arrester",
        "NT": "net_tie",
        "MOV": "varistor",
        "A": "ic",
        "TP": "test_point",
        "MH": "mounting_hole", "H": "mounting_hole",
        "FB": "ferrite_bead", "FL": "filter",
        "LED": "led",
        "T": "transformer", "TR": "transformer",
        # Mechanical/manufacturing
        "FID": "fiducial",
        "MK": "fiducial",
        "JP": "jumper", "SJ": "jumper",
        "LOGO": "graphic",
        "MP": "mounting_hole",
        "#PWR": "power_flag", "#FLG": "flag",
    }

    # --- Full prefix match: high confidence ---
    result = type_map.get(prefix)
    if result:
        val_low = value.lower() if value else ""
        lib_low = lib_id.lower() if lib_id else ""
        fp_low = footprint.lower() if footprint else ""
        if any(x in val_low or x in lib_low or x in fp_low
               for x in ("testpad", "test_pad", "testpoint", "test_point")):
            return "test_point"
        # Unambiguous lib_id patterns override ref prefix.
        _lib_prefix = lib_low.split(":")[0] if ":" in lib_low else ""
        _lib_type_overrides = {
            "connector": "connector", "connector_audio": "connector",
            "connector_generic": "connector", "connector_generic_shielded": "connector",
            "sensor_temperature": "ic", "sensor": "ic",
            "motor": "motor",
        }
        _override = _lib_type_overrides.get(_lib_prefix)
        if _override:
            return _override
        if "circuitbreaker" in lib_low or "circuit_breaker" in lib_low:
            return "switch"
        # A capacitor symbol outranks a resistor, thermistor or diode prefix (RS.C3 or CR1 on
        # Device:C). A bare R keeps its letter: EMC passes a footprint library here, and an
        # R part on a capacitor footprint is a resistor.
        if (prefix != "R" and result in ("resistor", "resistor_network", "thermistor", "diode")
                and _symbol_designator(lib_low) == "C"):
            return "capacitor"
        # Crystal/oscillator override: Q-prefix crystals (Q for quartz),
        # CR-prefix oscillators, or any prefix where lib_id clearly says crystal/oscillator
        if result not in ("crystal", "oscillator"):
            has_xtal = any(x in lib_low for x in ("crystal", "xtal"))
            has_osc = "oscillator" in lib_low
            if has_xtal:
                return "crystal"
            # an oscillator word in a resistor, capacitor or connector's library is the sheet or
            # block it sits in (Altium "Local Oscillator_2_RES_0"), not the part; so is one in a
            # library named after an oscillator sheet when the part's description names something
            # else (a sensor, a flip-flop). KiCad's own Oscillator library is always oscillators.
            if (has_osc and result not in ("resistor", "capacitor", "connector")
                    and (in_stock_oscillator_library(lib_id) or not names_other_part(description))):
                return "oscillator"
        # Description-based oscillator detection for custom lib symbols
        if result not in ("crystal", "oscillator", "resistor", "capacitor", "connector"):
            _desc_low = description.lower() if description else ""
            if any(x in _desc_low for x in ("oscillator", "clock oscillator",
                                              "mems oscillator", "tcxo", "vcxo", "ocxo")):
                if "crystal" not in _desc_low:
                    # bare "oscillator" substring over-fires on bus
                    # peripherals (ADC/MCU/sensor ICs) whose datasheet
                    # description merely mentions a built-in reference/timing
                    # oscillator. Exclude that phrasing, then require pin
                    # evidence of an actual clock-output part.
                    _osc_internal_phrases = ("internal oscillator", "on-chip oscillator",
                                              "internal reference", "with oscillator")
                    if not any(x in _desc_low for x in _osc_internal_phrases):
                        _clock_pin_names = {"OUT", "OUTPUT", "CLK", "CLKOUT", "XOUT", "FOUT"}
                        _has_clock_pin = pins is not None and any(
                            (p.get("name") or "").strip().upper() in _clock_pin_names
                            for p in pins)
                        if pins is None or _has_clock_pin or len(pins) <= 4:
                            return "oscillator"
        if result == "varistor":
            _desc_low = (description or "").lower()
            if ("r_pot" in lib_low or "pot" in lib_low or "potentiometer" in lib_low
                    or "potentiometer" in val_low
                    or (not _VARISTOR_WORD.search(" ".join((lib_low, val_low, fp_low, _desc_low)))
                        and _pot_evidence(lib_low, fp_low, _desc_low))):
                return "resistor"
            not_varistor = _v_prefix_jumper_or_connector(val_low, lib_low, fp_low)
            if not_varistor:
                return not_varistor
            if _names_regulator(value, lib_id, val_low, lib_low, fp_low, _desc_low):
                return "ic"
            if prefix == "V":
                part = _v_letter_part(prefix, lib_low, val_low, fp_low,
                                      (description or "").lower(), pins)
                if part in type_map:
                    return classify_component(part + "1", lib_id, value, False, footprint,
                                              in_bom, description, pins)
                if part:
                    return part
        if result == "transformer":
            # Common-mode chokes — classify as inductor, not transformer
            if any(x in val_low for x in ("cmc", "common mode", "common_mode",
                                           "rfcmf", "acm", "dlw")):
                return "inductor"
            if any(x in lib_low for x in ("common_mode", "cmc", "emi_filter")):
                return "inductor"
            if any(x in lib_low or x in val_low or x in fp_low
                   for x in ("mosfet", "fet", "transistor", "bjt",
                             "q_npn", "q_pnp", "q_nmos", "q_pmos")):
                return "transistor"
            if any(x in lib_low or x in val_low
                   for x in ("amplifier", "rf_amp", "mmic")):
                return "ic"
        if result == "thermistor" and any(x in lib_low or x in val_low
                                          for x in ("fuse", "polyfuse", "pptc",
                                                    "reset fuse", "ptc fuse")):
            return "fuse"
        if result == "thermistor" and any(x in lib_low or x in val_low
                                          for x in ("mov", "varistor")):
            return "varistor"
        if result == "diode" and _led_lib_evidence(lib_low, val_low):
            return "led"
        # Addressable LEDs (SK6812, WS2812) with D prefix
        if result == "diode" and any(k in val_low or k in lib_low
                                     for k in ("ws2812", "ws2813", "ws2815",
                                               "sk6812", "apa102", "apa104",
                                               "sk9822", "ws2811", "neopixel")):
            return "led"
        if result == "inductor":
            # A ferrite-core inductor symbol (Device:L_Ferrite, L_Core_Ferrite) with an
            # inductance in its value is an inductor; a bead word, or a ferrite symbol whose
            # value states no inductance (600R, BLM18), is a bead.
            if ("bead" in lib_low or "bead" in val_low or "ferrite" in val_low
                    or ("ferrite" in lib_low and not _INDUCTANCE_VALUE.search(val_low.strip()))):
                return "ferrite_bead"
            # Ferrite bead impedance notation (600R/200mA, 120R@100MHz, 330 OHM@100MHZ)
            # A value that states an inductance is an inductor, whatever DCR or rating follows.
            if (re.search(r'\d\s*(r|\u03c9|ohms?)\s*[/@]\s*\d', val_low)
                    and not re.search(r'\d\s*[pnu\u00b5\u03bcm]?h\b', val_low)):
                return "ferrite_bead"
        # MX/Cherry/Kailh keyboard switches (K prefix maps to relay)
        if result == "relay":
            if any(x in lib_low for x in ("mx", "cherry", "kailh", "gateron",
                                           "alps_hybrid", "key_switch")):
                return "switch"
            if any(x in val_low for x in ("mx-", "cherry", "kailh", "gateron")):
                return "switch"
        # An F-prefixed logic/analog IC (74LS32 as F1, seen in the corpus) is
        # an IC, not a fuse — PP-001 must not bridge it.
        if result == "fuse":
            if (lib_low.startswith(("74xx", "4xxx", "logic", "amplifier", "interface"))
                    or _LOGIC_IC_VALUE.match(val_low)):
                return "ic"
        return result

    # --- No full-prefix match.  Try lib_id / value before single-char fallback ---
    # This ordering ensures that DA1 with lib=Analog_DAC gets "ic" (not D→diode),
    # and PS1 with lib=Regulator_Linear gets "ic" (not P→connector).
    val_lower = value.lower() if value else ""
    lib_lower = lib_id.lower() if lib_id else ""

    if any(x in val_lower for x in ["mountinghole", "mounting_hole"]):
        return "mounting_hole"
    if any(x in val_lower for x in ["fiducial"]):
        return "fiducial"
    if any(x in val_lower for x in ["testpad", "test_pad"]):
        return "test_point"
    if any(x in lib_lower for x in ["mounting_hole", "mountinghole"]):
        return "mounting_hole"
    if any(x in lib_lower for x in ["fiducial"]):
        return "fiducial"
    if any(x in lib_lower for x in ["test_point", "testpoint", "testpad", "test_pad"]):
        return "test_point"

    # X prefix: crystal or oscillator if value/lib suggests it, otherwise connector
    # Distinguish passive crystals (need load caps) from active MEMS/IC oscillators
    if prefix == "X":
        desc_lower = description.lower() if description else ""
        # Active oscillator ICs (MEMS, TCXO, VCXO) — have VCC/GND/OUT, no load caps
        if any(x in lib_lower for x in ["oscillator"]) and not any(x in lib_lower for x in ["crystal", "xtal"]):
            return "oscillator"
        # Custom lib symbols with oscillator in description
        if any(x in desc_lower for x in ("oscillator", "xo ", "xtal osc",
                                          "clock osc", "mems osc")):
            if "crystal" not in desc_lower:
                return "oscillator"
        if any(x in val_lower for x in ["dsc6", "si5", "sg-", "asfl", "sit8", "asco"]):
            return "oscillator"
        # Passive crystals
        # Also catch compact frequency notation like "8M", "12M", "32.768K"
        if any(x in val_lower for x in ["xtal", "crystal", "mhz", "khz", "osc"]):
            return "crystal"
        if re.match(r'^\d+\.?\d*[mkMK]$', value):
            return "crystal"
        if any(x in lib_lower for x in ["crystal", "xtal", "osc", "clock"]):
            return "crystal"
        return "connector"

    # MX key switches (keyboard projects)
    if prefix == "MX" or "cherry" in val_lower or "kailh" in val_lower:
        return "switch"

    # Common prefixes that are context-dependent
    if prefix in ("RST", "RESET", "PHYRST"):
        return "switch"  # reset buttons/circuits
    if prefix == "BAT" or prefix == "BATSENSE":
        return "connector"  # battery connector
    if prefix == "RGB" or prefix == "PWRLED":
        return "led"

    # Library-based fallback for non-standard reference prefixes
    if "circuitbreaker" in lib_lower or "circuit_breaker" in lib_lower:
        return "switch"
    if "thermistor" in lib_lower or "thermistor" in val_lower or "ntc" in val_lower:
        return "thermistor"
    if "varistor" in lib_lower or "varistor" in val_lower:
        return "varistor"
    if "optocoupler" in lib_lower or "opto" in lib_lower:
        return "optocoupler"
    lib_prefix = lib_lower.split(":")[0] if ":" in lib_lower else lib_lower
    if lib_prefix == "led" or val_lower.startswith("led/") or val_lower == "led":
        return "led"
    if "ws2812" in val_lower or "neopixel" in val_lower or "sk6812" in val_lower:
        return "led"
    if "jumper" in lib_lower or val_lower in ("opened", "closed") or val_lower.startswith("opened("):
        return "jumper"
    # Connector detection: lib names and common connector part number patterns
    if "connector" in lib_lower or "conn_" in val_lower:
        return "connector"
    # Audio jack connectors
    if "connector_audio" in lib_lower or "audio_jack" in lib_lower:
        return "connector"
    if any(value.startswith(p) for p in ("PJ-3", "SJ-3", "MJ-3")):
        return "connector"
    if any(x in val_lower for x in ["usb_micro", "usb_c", "usb-c", "rj45", "rj11",
                                     "pin_header", "pin_socket", "barrel_jack"]):
        return "connector"
    # JST and similar connector part numbers in value
    if any(value.startswith(p) for p in ["S3B-", "S4B-", "S6B-", "S8B-", "SM0",
                                        "B2B-", "BM0", "MISB-", "ZL2", "ZL3",
                                        "HN1x", "NH1x", "NS(HN", "NS(NH",
                                        "FL40", "FL20", "FPV-", "SCJ3",
                                        "TFC-", "68020-", "RJP-", "RJ45"]):
        return "connector"
    # Common non-standard connector prefixes (OLIMEX, etc.)
    if prefix in ("CON", "USB", "USBUART", "MICROSD", "UEXT", "LAN",
                   "HDMI", "EXT", "GPIO", "CAN", "SWD", "JTAG",
                   "ANT", "RJ", "SUPPLY"):
        return "connector"
    # A Regulator_Switching symbol is a regulator, whatever its library name contains; a KiCad 5
    # rescue copy names its library after the symbol (TPS560430-Regulator_Switching)
    if lib_prefix.startswith("regulator_") or _rescue_library(lib_lower).startswith("regulator_"):
        return "ic"
    # An Espressif module (M401 valued WROOM32) on a reference no type is mapped to
    if prefix[:1] not in type_map:
        _named = val_lower + " " + _symbol_name(lib_lower)[1]
        if _ESPRESSIF_MODULE.search(_named) and not _DEV_BOARD.search(_named + " " + (footprint or "").lower()):
            return "ic"
    # Catch MX/Cherry/Kailh keyboard switches before relay detection
    if "switch" in lib_lower or "button" in lib_lower:
        return "switch"
    if any(x in lib_lower for x in ("cherry_mx", "mx_switch", "kailh", "gateron")):
        return "switch"
    if any(x in val_lower for x in ("button", "tact", "push", "t1102", "t1107", "yts-a",
                                     "cherry_mx", "mx_switch", "kailh", "gateron")):
        return "switch"
    if "relay" in lib_lower:
        return "relay"
    if "nettie" in lib_lower or "net_tie" in val_lower or "nettie" in val_lower:
        return "net_tie"
    if "led" in lib_lower and "diode" in lib_lower:
        return "led"
    # IC detection from KiCad stdlib library prefixes (Analog_ADC, MCU_*, Regulator_*, etc.)
    if lib_prefix.startswith(_IC_LIB_PREFIXES):
        return "ic"
    if "transistor" in lib_lower or "mosfet" in lib_lower:
        return "transistor"
    if "diode" in lib_lower:
        return "diode"
    if "fuse" in lib_lower or "polyfuse" in lib_lower:
        return "fuse"
    if "ferritebead" in lib_lower or "ferrite_bead" in lib_lower:
        return "ferrite_bead"
    if "inductor" in lib_lower or "choke" in lib_lower:
        return "inductor"
    if "capacitor" in lib_lower:
        return "capacitor"
    if "resistor" in lib_lower:
        return "resistor"

    # --- Last resort: single-char prefix fallback ---
    # Only reached when lib_id/value didn't resolve the type.
    # Deliberately placed last so lib_id always takes priority.
    # After single-char match, check lib_id/footprint/value for
    # contradicting evidence that overrides the single-char classification.
    if len(prefix) > 1:
        result = type_map.get(prefix[0])
        if result:
            fp_lower = footprint.lower() if footprint else ""
            # The symbol's own name outranks the first letter (RF-C10 on Device:C is a
            # capacitor, LD4 on Device:LED an LED, PD1 on R_Small a resistor). A C first
            # letter stays: C-prefixed parts on a resistor symbol carry capacitor values.
            # A V first letter is left to the varistor checks below.
            letter = _symbol_designator(lib_lower)
            if letter and result not in ("capacitor", "varistor"):
                return classify_component(letter + "1", lib_id, value, False, footprint,
                                          in_bom, description, pins)
            # A value with a farad unit outranks an R first letter (RF-C10 valued 5pF)
            if not letter and result == "resistor" and _CAPACITANCE_VALUE.match(val_lower.strip()):
                return "capacitor"
            if result == "transformer":
                if "tvs" in lib_lower or "tvs" in val_lower:
                    return "diode"
                if "test" in lib_lower or "tp" in fp_lower:
                    return "test_point"
                if any(x in lib_lower or x in val_lower or x in fp_lower
                       for x in ("mosfet", "fet", "transistor", "bjt",
                                 "q_npn", "q_pnp", "q_nmos", "q_pmos")):
                    return "transistor"
            if result == "fuse":
                if "fiducial" in lib_lower:
                    return "fiducial"
                if "filter" in lib_lower or "emi" in lib_lower:
                    return "filter"
                if "ferrite" in lib_lower or "bead" in lib_lower:
                    return "ferrite_bead"
                # An F-prefixed logic/analog IC (74LS32 as F1, seen in the
                # corpus) is an IC, not a fuse — PP-001 must not bridge it.
                if (lib_lower.startswith(("74xx", "4xxx", "logic", "amplifier", "interface"))
                        or _LOGIC_IC_VALUE.match(val_lower)):
                    return "ic"
            if result == "capacitor":
                if "shield" in lib_lower or "clip" in lib_lower:
                    return "mechanical"
            if result == "switch":
                if "standoff" in lib_lower or "smtso" in val_lower:
                    return "mounting_hole"
            if result == "varistor":
                if "pot" in lib_lower or "potentiometer" in lib_lower:
                    return "resistor"
                not_varistor = _v_prefix_jumper_or_connector(val_lower, lib_lower, fp_lower)
                if not_varistor:
                    return not_varistor
                # GOST VD and VT name a diode and a transistor (_v_letter_part): only a regulator
                # library, footprint or part number outranks the letter, not a description
                if (_regulator_library_or_part(val_lower, lib_lower, fp_lower) if prefix in ("VD", "VT")
                        else _names_regulator(value, lib_id, val_lower, lib_lower, fp_lower,
                                              (description or "").lower())):
                    return "ic"
                part = _v_letter_part(prefix, lib_lower, val_lower, fp_lower,
                                      (description or "").lower(), pins)
                if part in type_map:
                    return classify_component(part + "1", lib_id, value, False, footprint,
                                              in_bom, description, pins)
                if part:
                    return part
            if result == "ic":
                if "bjt" in lib_lower or "transistor" in lib_lower:
                    return "transistor"
                if "transformer" in lib_lower:
                    return "transformer"
            return result

    return "other"


# Words naming an IC's own function ahead of a "protection" it mentions.
_OWN_FUNCTION_WORDS = ("transceiver", "rs-485", "rs485", "rs-422", "translator", "mux",
                       "isolator", "regulator", "ldo", "buck", "boost", "load switch")


def classify_ic_function(lib_id: str, value: str, description: str = "") -> str:
    """Classify an IC's functional role from its lib_id, value, and description.

    Returns one of: mcu, fpga, memory, communication, sensor, power_management,
    audio, display, motor_driver, adc, dac, clock, protection, interface, other_ic.
    """
    combined = (lib_id + " " + value + " " + description).lower()

    # Order matters: more specific matches first to avoid false positives.
    # MCU / microcontroller
    if any(k in combined for k in ("stm32", "esp32", "esp8266", "rp2040", "rp2350",
                                    "atmega", "attiny", "atsamd", "atsam", "pic16",
                                    "pic18", "pic32", "nrf5", "nrf9", "msp430",
                                    "cy8c", "efm32", "gd32", "ch32", "ch552",
                                    "microcontroller", "mcu_")):
        return "mcu"

    # FPGA / CPLD
    if any(k in combined for k in ("fpga", "cpld", "ice40", "ecp5", "spartan",
                                    "artix", "kintex", "zynq", "cyclone", "max10",
                                    "gowin", "lattice", "altera", "xilinx")):
        return "fpga"

    # Memory
    if any(k in combined for k in ("flash", "eeprom", "sram", "dram", "sdram",
                                    "w25q", "at24c", "25lc", "is62", "is66",
                                    "mt48", "as4c", "ly68", "memory_")):
        return "memory"

    # ADC (before sensor — some ADC ICs have "sensor" in description)
    if any(k in combined for k in ("analog_adc", "adc_", "_adc", "ads1", "mcp320",
                                    "mcp330", "max11", "ltc24")):
        return "adc"

    # DAC
    if any(k in combined for k in ("analog_dac", "dac_", "_dac", "mcp47", "mcp48",
                                    "dac81", "dac71")):
        return "dac"

    # Audio
    if any(k in combined for k in ("audio", "codec", "i2s", "pcm51", "pcm17",
                                    "wm8", "max98", "tas2", "tas5", "ssm2",
                                    "cs42", "cs43", "sgtl5", "tlv320")):
        return "audio"

    # Display driver
    if any(k in combined for k in ("display", "lcd_driver", "oled_driver", "ssd1306",
                                    "st7735", "st7789", "ili9", "hx8357",
                                    "max7219", "ht16k33")):
        return "display"

    # Motor driver
    if any(k in combined for k in ("motor_driver", "motor driver", "drv8", "a4988",
                                    "tmc2", "l298", "l293", "tb6612", "uln2003")):
        return "motor_driver"

    # Clock / oscillator / PLL
    if any(k in combined for k in ("clock", "pll", "si5351", "cdce", "lmk0",
                                    "ics5", "clock_generator", "clock_buffer",
                                    "timer_", "si544", "ds1085",
                                    # Skyworks Si53320-28 data sheet Rev 1.2 p.1: fanout clock buffers
                                    "si533")):
        return "clock"

    # Sensor
    if any(k in combined for k in ("sensor", "accel", "gyro", "imu", "magneto",
                                    "bme2", "bme6", "bmp2", "bmp3", "bmp5",
                                    "sht3", "sht4", "hdc1", "tmp1", "lm75",
                                    "mpu6", "icm20", "lis3", "lsm6", "ina2",
                                    "ina3", "max31", "thermocouple", "rtd")):
        return "sensor"

    # Protection (ESD, TVS array, overvoltage, overcurrent). A bare "protection" does not
    # count when the text names the part's own function: transceivers, translators, muxes,
    # load switches, isolators and regulators mention their own ESD or overcurrent protection.
    if any(k in combined for k in ("esd_protection", "tvs_array", "usblc",
                                    "tpd4e", "prtr5v", "sp0505", "pesd",
                                    "ip4220", "sn65220", "power_protection:")) or (
            "protection" in combined and not any(k in combined for k in _OWN_FUNCTION_WORDS)):
        return "protection"

    # Communication (after MCU to avoid false positives on MCU descriptions)
    if any(k in combined for k in ("uart", "ethernet", "wifi", "bluetooth", "lora",
                                    "can_", "spi_", "i2c_", "rs232", "rs485",
                                    "rs-232", "rs-485", "phy_", "transceiver",
                                    "modem", "usb_hub", "usb_", "zigbee",
                                    "interface_uart", "interface_can",
                                    "ch340", "cp210", "ft232", "max232",
                                    "max485", "max3232", "sn65hvd")):
        return "communication"

    # Power management (regulators, PMICs, battery chargers, supervisors)
    if any(k in combined for k in ("regulator", "ldo", "buck", "boost", "pmic",
                                    "battery_management", "charger", "power_management",
                                    "power_supervisor", "supervisor", "voltage_reference",
                                    "ams1117", "lm317", "tps5", "tps6", "tps7",
                                    "mp1584", "mp2359", "lt308", "ltc36",
                                    "mcp1640", "mcp1603",
                                    # NanJing Top Power TP4056 data sheet REV_2.4 p.1: 1A
                                    # standalone linear Li-ion battery charger
                                    "tp4056")):
        return "power_management"

    # Interface (level shifters, buffers, muxes, I/O expanders)
    if any(k in combined for k in ("interface_", "level_shift", "buffer", "mux",
                                    "multiplexer", "demux", "io_expander",
                                    "logic_level", "74hc", "74lvc", "74ahc",
                                    "txb0", "txs0", "pca953", "pca955",
                                    "mcp23", "pcf857", "tca6",
                                    # onsemi FSUSB42/D Rev 3 p.1: two-port USB 2.0 switch;
                                    # ADI ADuM4160 data sheet Rev E p.1: USB digital isolator
                                    "fsusb", "adum")):
        return "interface"

    return "other_ic"


def _row_layout(text: str) -> str | None:
    """'single' or 'dual' when the text names a pin-row layout. Single is tested first:
    the dual pattern also matches Conn_01xNN. An N x 1 count (CONN_3x1, JUMP_2x1,
    Conn_02x01) is one row of N pins."""
    if re.search(r'(?:conn_01x\d+|conn_1x\d+|_1x\d+|\d+x1_)', text) or \
       re.search(r'[a-z_]\d+x0?1(?=$|[_-])', text) or \
       re.search(r'pin_header.*1x\d+|pin_socket.*1x\d+', text):
        return "single"
    if re.search(r'(?:conn_\d+x\d+|_2x\d+|\d+x2_)', text) or \
       re.search(r'pin_header.*2x\d+|pin_socket.*2x\d+', text):
        return "dual"
    return None


# A pad or body size in a footprint name (PAD_SMD_1x2.65, Keystone_1x12mm,
# 1_7X1_7X1_0MM) and a coin-cell count (Keystone_1060_1x2032) are not row counts.
_FOOTPRINT_SIZE = re.compile(r'\d+_\d+x\d+_\d+x\d+_\d+'
                             r'|\d+x\d+(?:\.\d+|mm)|\d+x\d{4,}')


def _footprint_row_layout(footprint: str) -> str | None:
    """'single' or 'dual' from the row count in the footprint's own name (PinHeader_2x05,
    JST_PH_B4B-PH-K_1x04); the library nickname is left out."""
    name = _FOOTPRINT_SIZE.sub(" ", footprint.rsplit(":", 1)[-1].lower())
    return _row_layout(name)


def classify_connector(lib_id: str, value: str, pin_count: int = 0,
                       footprint: str = "") -> tuple[bool, str]:
    """Classify a connector's external status and layout type.

    Returns (is_external, layout) where:
    - is_external: True if connector faces an external cable/user
    - layout: one of usb_c, barrel, rj45, rj11, screw_terminal, dual, single, other
    """
    combined = (lib_id + " " + value).lower()

    # Layout detection — order matters, most specific first
    if any(k in combined for k in ("usb_c", "usb-c", "type-c", "typec")):
        layout = "usb_c"
    elif any(k in combined for k in ("barrel_jack", "barrel jack", "dc_jack",
                                      "dc jack", "pj-", "pwrj")):
        layout = "barrel"
    elif "rj45" in combined or "8p8c" in combined:
        layout = "rj45"
    elif "rj11" in combined or "rj12" in combined or "6p6c" in combined or "4p4c" in combined:
        layout = "rj11"
    elif any(k in combined for k in ("screw_terminal", "screw terminal", "phoenix",
                                      "pluggable_terminal", "terminal_block")):
        layout = "screw_terminal"
    else:
        # The symbol name outranks the value (a Conn_02x02 symbol valued Conn_01x02_Pin is dual);
        # the library nickname names the library, not the part. When the symbol name gives
        # no layout the footprint's row count does, ahead of the value.
        symbol_name = lib_id.rsplit(":", 1)[-1]
        layout = (_row_layout(symbol_name.lower()) or _footprint_row_layout(footprint)
                  or _row_layout(value.lower()) or "other")

    # External classification
    # Explicitly external connectors
    if any(k in combined for k in ("usb", "rj45", "rj11", "rj12", "barrel", "dc_jack",
                                    "hdmi", "displayport", "dvi", "vga",
                                    "audio_jack", "headphone", "line_in", "line_out",
                                    "sma", "sma_", "bnc", "f_conn", "n_conn",
                                    "db9", "db25", "dsub", "d-sub",
                                    "sd_card", "micro_sd", "sim_card")):
        is_external = True
    elif any(k in combined for k in ("screw_terminal", "screw terminal", "phoenix",
                                      "terminal_block", "pluggable_terminal",
                                      "molex", "jst", "jst_", "s3b-", "s4b-",
                                      "wire_to_board", "wire-to-board")):
        is_external = True
    elif any(k in combined for k in ("test", "debug", "tp_", "testpoint", "test_point",
                                      "tag_connect", "tag-connect", "cortex_debug",
                                      "swd", "jtag", "isp", "icsp")):
        is_external = False
    elif any(k in combined for k in ("pin_header", "pin_socket", "conn_01x", "conn_02x",
                                      "conn_1x", "conn_2x")):
        # Generic headers: small headers (<=6 pins) are typically internal
        is_external = pin_count > 6
    else:
        is_external = False

    return is_external, layout


def classify_jumper_default_state(value: str, lib_id: str = "",
                                  footprint: str = "") -> str:
    """Classify a jumper's default conduction state from its symbol/footprint.

    KiCad ships distinct symbol and footprint variants for solder jumpers,
    and whether a jumper starts closed or open is a design-intent fact the
    layout encodes — not something an analyzer should guess from the ref.

    Returns one of:
      'bridged'     — closed/conducting by default (e.g.
                      Jumper:SolderJumper_2_Bridged,
                      footprint ending *_Bridged*). The user has to score/
                      cut the bridge to break the connection.
      'open'        — open/non-conducting by default (e.g.
                      Jumper:Jumper_2_Open, footprint ending *_Open*). The
                      user has to solder the pads to close it.
      'switchable'  — a physical jumper (shunt/header) whose state is set
                      by a removable part (Conn_01x02, Jumper_3_Bridged12,
                      etc.). Treat as 'unknown' for conduction purposes —
                      the schematic can't tell you.
      'unknown'     — any other jumper-like component we can't classify.
    """
    val = (value or "").lower()
    lib = (lib_id or "").lower()
    fp = (footprint or "").lower()

    # Footprint wins when present — it's the physical reality.
    if "_bridged" in fp:
        # Mixed 3-pin cases like Bridged12 / Bridged23 are "partial" — treat
        # as bridged because at least some pins are connected.
        return "bridged"
    if "_open" in fp:
        return "open"

    # Symbol/value fallbacks when the footprint is absent or non-specific.
    if "bridged" in val or "bridged" in lib or val == "closed":
        return "bridged"
    if val in ("open", "opened") or val.startswith("opened(") or \
       "jumper_2_open" in lib or "_open" in lib.split(":", 1)[-1]:
        return "open"

    # A shorting block across a pin header is user-configurable.
    if "conn_01x" in lib or "pinheader" in lib.replace("_", ""):
        return "switchable"

    if "jumper" in lib or "jumper" in val:
        return "unknown"

    return "unknown"
