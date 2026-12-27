"""Net-name heuristics: rail/ground/USB recognition and voltage-from-name (kicad_core). Each predicate is one named policy; do not union them with other skills' lists (see product review U2)."""
import re
from collections.abc import Iterable
from fnmatch import fnmatch

from kicad_core.sexp import unescape_string


def net_leaf(name: str) -> str:
    """The net's own name: a sheet path (``/<sheet>/<label>``) names the sheet, not the net.

    Only a name starting with '/' carries a path. A '/' inside a label is escaped
    (``{slash}``), as KiCad names the net, so it is part of the label: a root label
    ``1V{slash}Oct`` and the leaf of ``/55E94587/ARD_AN4{slash}SDA`` are whole.
    """
    return name.rsplit("/", 1)[-1] if name.startswith("/") else name


_BRACKETED = re.compile(r'^<([^<>\s]+)>$')


def unbracket(name: str) -> str:
    """*name* without one pair of enclosing angle brackets: a label written ``<GND>`` or
    ``<+3V3>`` names the GND / +3V3 rail, and KiCad copies the label text into the net name.
    Text with a space inside the brackets (``<- 5V ->``) is an annotation, not a rail name."""
    m = _BRACKETED.match(name)
    return m.group(1) if m else name


def shown_leaf(name: str) -> str:
    """The net's own name as a reader sees it: the last ``/`` segment, unescaped and
    unbracketed."""
    return unbracket(unescape_string(name.rsplit("/", 1)[-1]))


def configured_rail_voltage(overrides: dict, net: str | None) -> float | None:
    """The ``voltage_overrides`` entry for *net*: by full name, then its leaf, then the
    leaf as KiCad displays it (users write ``+3V3``, not ``/<uuid>/+3V3``)."""
    if not net or not overrides:
        return None
    leaf = net_leaf(net)
    for key in (net, leaf, unescape_string(leaf)):
        v = overrides.get(key)
        if v is not None:
            return v
    return None


def rail_matches(patterns, net: str | None) -> bool:
    """True if an ``ignore``/``flag`` glob matches *net*'s full name or its leaf."""
    if not net or not patterns:
        return False
    leaf = net_leaf(net)
    return any(fnmatch(net, pat) or fnmatch(leaf, pat) for pat in patterns)


def parse_voltage_from_net_name(net_name: str) -> float | None:
    """Try to extract a voltage value from a power net name's own name (its leaf).

    A leading '-', 'NEG' or '(-)' makes the rail negative, as does a '-' right before the
    voltage after a space or '_' (VEE_-12V, GENERATED -5V). After a letter or digit a '-'
    separates words (USB-5V, FTDI-3.3V), so it is no sign. A comma between digits is a
    decimal point (3,3V); <n>P<n> is a decimal too (1P2V, V1P8, VDD3P3).

    Examples: '+3V3' → 3.3, '+5V' → 5.0, '+12V' → 12.0, '+1V8' → 1.8,
    'VCC_3V3' → 3.3, '+2.5V' → 2.5, '-5V' → -5.0, 'NEG12V' → -12.0,
    '/Analog/-5V' → -5.0, '(-)5V' → -5.0, 'VEE_-12V' → -12.0, '+3,3V' → 3.3,
    'AVDD1P2V' → 1.2, '/3v3_buck/SW' → None, 'VBAT' → None
    """
    if not net_name:
        return None
    net_name = unbracket(unescape_string(net_leaf(net_name)))
    sign = -1.0 if re.match(r'(-|NEG|\(-\))', net_name, re.IGNORECASE) else 1.0
    name = _COMMA_DECIMAL.sub(r'\1.\2', net_name)
    # Pattern: digits V digits  (e.g. 3V3 → 3.3, 1V8 → 1.8)
    m = re.search(r'(?P<i>\d+)V(?P<f>\d+)', name, re.IGNORECASE) or _p_decimal(name)
    if m:
        return _signed(name, m, sign) * float(f"{m['i']}.{m['f']}")
    # Pattern: digits.digits V  or  digits V  (e.g. 3.3V, 5V, 12V)
    m = re.search(r'(\d+(?:\.\d+)?)V', name, re.IGNORECASE)
    if m:
        return _signed(name, m, sign) * float(m.group(1))
    return None


_COMMA_DECIMAL = re.compile(r'(\d),(\d+)(?=V)', re.IGNORECASE)
# <n>P<n> as a whole word, alone or after a supply word, with nothing after it but V, or an
# A/D domain letter after a supply word (1P2V, V1P8, VDD3P3, P3P3V, V3P3D); a reference
# (R39P1, J1P2), a USB version (USB3P0) or a current rating (5V_1P5A) is not a voltage.
_P_DECIMAL = re.compile(r'(?:^|(?<=[_\-\s+]))(?P<word>V|P|POS|VDD|VCC|AVDD|DVDD|VDDA|VDDIO|VIO)?'
                        r'(?P<i>\d+)P(?P<f>\d+)(?:V|(?(word)[AD]))?(?=$|[_\-\s])', re.IGNORECASE)


_SUPPLY_WORD = re.compile(r"VDD|VCC|VIO|VBUS|VREF|VCORE|VSYS|LDO|DCDC|BUCK|SMPS", re.IGNORECASE)


def _p_decimal(name: str) -> re.Match | None:
    """The <n>P<n> voltage of *name*. A bare 2P0 after a separator, with no supply word glued to it
    and no V after it, is a voltage only in a name that starts like a supply or holds a supply word
    (VDDA_2P5_CAP, V_3P3, +1P8_IO, DVDD_1P2, LDO_1P8), not a version or a pin-row number (USB_2P0,
    PCIE_3P0, PMOD_6P2_1). A voltage after such a tag is still read (USB_2P0_1P8V)."""
    for m in _P_DECIMAL.finditer(name):
        if (m.start() > 0 and not m["word"] and not m.group(0).upper().endswith("V")
                and not re.match(r"[+]|V", name, re.IGNORECASE)
                and not _SUPPLY_WORD.search(name)):
            continue
        return m
    return None


def _signed(name: str, m: re.Match, sign: float) -> float:
    """*sign*, or -1 when a '-' right before the voltage follows a space or '_'."""
    before = name[:m.start()]
    if before.endswith("-") and len(before) >= 2 and before[-2] in " _\t":
        return -1.0
    return sign


_PIN_NAMED_NET = re.compile(r'([A-Z]+\d+)P(\d+)')


def names_own_pin(net_name: str | None, pins) -> bool:
    """True when *net_name* is ``<ref>P<pin>`` and pin <pin> of <ref> is on the net: a valve
    circuit's V2P3 is pin 3 of V2, not 2.3 V. *pins* are the net's pin dicts."""
    m = _PIN_NAMED_NET.fullmatch(unescape_string(net_leaf(net_name or "")).upper())
    return bool(m) and any(str(p.get("component", "")).upper() == m[1] and str(p.get("pin_number")) == m[2]
                           for p in pins or ())


# USB data lines (D+/D-) must not inherit the 5V VBUS fallback —
# they're signal nets, not rails.
USB_DATA_NET_MARKERS = ("USB_D", "USBDP", "USBDM", "USBDN", "DPLUS", "DMINUS")

# is_power_net_name() vocabulary for descriptive rail names.
# Control / monitor prefixes: <prefix>_<voltage> is a signal about a rail
# (PWM_5V, EN_5V, SENSE_12V), not the rail itself.
_SIGNAL_PREFIXES = frozenset({
    "PWM", "EN", "ENABLE", "GATE", "SENSE", "SNS", "LEVEL", "TX", "RX",
    "SDA", "SCL", "SCK", "MOSI", "MISO", "CS", "SS", "INT", "IRQ",
    "RST", "RESET", "DIR", "STEP", "CLK", "CLOCK", "ALERT", "FAULT",
    "FLAG", "IO", "GPIO", "INTR", "TRIG", "SYNC", "CTRL", "DATA", "SIG",
    "DRV", "FB", "COMP", "ADC", "DAC", "ENA", "SWD", "SWDIO", "SWCLK", "VSNS",
})
# Prefixes that make <prefix>_<voltage> / <prefix>_VOUT a rail
# (RAW_5V, USB_5V, ISO_3V3, SYS_VOUT, BOOST_VOUT).
_POWER_PREFIXES = frozenset({
    "RAW", "FUSED", "SW", "SWITCHED", "FILT", "FILTERED", "USB", "SYS",
    "MAIN", "AUX", "BAT", "BATT", "DC", "EXT", "VREG", "REG", "CLEAN",
    "ISO", "BACKUP", "PWR", "BOARD", "MCU", "BOOST", "BUCK", "LDO",
})
# <anything>_<tail> is a supply regardless of prefix (SERVO_VCC, ADC_AVDD).
_SUPPLY_TAILS = frozenset({"VCC", "VDD", "AVCC", "AVDD", "DVCC", "DVDD",
                           "VCCIO", "VDDIO"})
# <tail>s that can also name a sense tap (ADC_VBUS, SNS_VIN) — gated on the
# prefix not being a signal prefix.
_RAIL_TAILS_GATED = frozenset({"VBUS", "VIN", "VBAT", "VBATT", "VSYS", "VREG"})
# -<name> with one of these is a negative supply (-BATT, -VIN), not an active-low signal.
_NEGATIVE_SUPPLY_NAMES = frozenset({"BAT", "BATT", "VBAT", "VBATT", "VIN", "VCC",
                                    "VDD", "VEE", "VS"})
# <voltage><suffix> with these suffixes is a control/monitor line (5VEN,
# 12VPG, 5VOK), not a rail.
_VOLTAGE_SIGNAL_SUFFIXES = frozenset({"EN", "ENABLE", "ON", "OFF", "FB", "PG",
                                      "OK", "DET", "SENSE"})
# A rail name followed by one of these after an underscore (VCC_EN, 3V3_PG,
# VBUS_SENSE) is a signal about the rail. INT is left out: 5V_INT is a rail.
RAIL_SIGNAL_SUFFIXES = _VOLTAGE_SIGNAL_SUFFIXES | frozenset({
    "PGOOD", "PWRGD", "PGD", "GOOD", "SNS", "MON", "DETECT", "CTRL", "CTL",
    "SHDN", "RESET", "RST", "NEN"})
# <control>_..._<supply-tail> (EN_VCC, EN_EXT_VDD) drives or senses the supply; it is not the supply.
_SUPPLY_TAIL_CONTROL_PREFIXES = frozenset({"EN", "ENA", "ENABLE", "PWM", "CTRL", "SENSE",
                                           "SNS", "VSNS"})
# V<number> followed directly by one of these is a rail (V5REG, V12SW, V7.5V) ...
_V_NUMBER_RAIL_WORDS = frozenset({"V", "REG", "SW", "USB", "BAT", "SB", "AUX"})
# ... and by one of these only after a voltage or two digits (V3P3D, V33IO, V36IN):
# V1A, V2OUT are channels.
_V_NUMBER_VOLTAGE_SUFFIXES = frozenset({"IO", "IN", "OUT", "O", "A", "D", "N", "P"})
_V_NUMBER = re.compile(r'^V(\d+)(V\d*|P\d+|\.\d+)?')
# A rail's monitor or feedback line by its last word (5V_FAULT, 5V_ISENSE, 12V_{FBM}).
_RAIL_MONITOR_TAILS = frozenset({"FAULT", "ISENSE", "ISNS", "FBM", "PWRGOOD"})
# A divider or ADC tap on a rail (VBAT_MEAS, VBUS_DIV, VIN_SENSED); after a supply word the
# same tail names a supply pin's rail (VCC_DIV, a synthesizer's divider supply).
_RAIL_SENSE_TAILS = frozenset({"MEAS", "MEASURE", "MESURE", "DIV", "DIVIDED", "READ", "SENSED"})
# Rail words whose _ADC tail is a sense tap (VBAT_ADC); VDD_ADC and +3V3_ADC supply an ADC.
_ADC_TAP_RAILS = frozenset({"VBAT", "VBATT", "VBUS", "VIN", "VSYS"})
# Words that make a spaced name describe a signal or a node at a voltage, not a rail.
_SPACED_NOT_RAIL_WORDS = frozenset({"FOR", "SIGNAL", "DATA", "RETURN"})
# A power-indicator LED's node (PWR_LED, POWER_LED_K); 3V3_LED or PWR_LED_24V supplies LEDs.
_POWER_LED_NODE = re.compile(r'(?:PWR|POWER)_LED\d*(?:_(?:K|A|AN))?')


def is_rail_signal_name(nu: str) -> bool:
    """A signal about a rail by the last word of its upper-cased leaf *nu*: a control or
    status suffix (VCC_EN, 3V3_PG, PWR_OK2, 3V3_{FB}, 3V3_~{SHDN}), a monitor tail, a sense
    tap, or a power-LED node."""
    if _POWER_LED_NODE.fullmatch(nu):
        return True
    tokens = nu.split("_")
    if len(tokens) < 2:
        return False
    last = tokens[-1].replace("~", "").strip("{}#").rstrip("0123456789")
    if last in RAIL_SIGNAL_SUFFIXES or last in _RAIL_MONITOR_TAILS:
        return True
    first = tokens[0].lstrip("+")
    if last in _RAIL_SENSE_TAILS:
        return first not in _SUPPLY_TAILS
    return last == "ADC" and first in _ADC_TAP_RAILS


def _is_v_number_rail(nu: str) -> bool:
    """V<number> rails: V12, V33, V3V3, V1P8, V3.3, V33IO, V3P3D, V1P8_SW, V3_3.

    A word that follows the number directly (V1AMP1, V2FREQ, V1OUT, V16F) or after
    '.' or ':' (V24.RX, V24:TX) names a signal, as does a signal word after a
    separator (V1_CLK1, V4_OUT, V36_MEASURE) or a bare index after a voltage (V2V_0)."""
    m = _V_NUMBER.match(nu)
    if not m:
        return False
    digits, volt, rest = m.group(1), m.group(2) or "", nu[m.end():]
    if not rest:
        return bool(volt) or len(digits) >= 2   # V1, V2 are node names
    if rest[0] in "_-":
        word = re.split(r'[_\-]', rest[1:])[0]
        if word.isdigit():
            return not volt and len(digits) == 1   # V3_3 is 3.3 V; V2V_0 is an index
        word = word.rstrip("0123456789")
        # After a voltage part (V3V3_OUT) the number is a voltage, not a channel (V4_OUT).
        return (bool(word) and word not in RAIL_SIGNAL_SUFFIXES and word not in _SIGNAL_PREFIXES
                and (bool(volt) or word not in ("OUT", "MEAS", "MEASURE")))
    letters = re.match(r'[A-Z]+', rest)
    if letters:
        tail = letters.group(0)
        if len(tail) < len(rest) and rest[len(tail)] not in "_-":
            return False
        return tail in _V_NUMBER_RAIL_WORDS or (
            (bool(volt) or len(digits) >= 2) and tail in _V_NUMBER_VOLTAGE_SUFFIXES)
    return False


# D+ / D- as the whole name or after a separator (USB_D+, MCU-D-, /USB/D+), or after USB<n>
# (USBD+, USB2D-); not the tail of a word (HOLD-, LED-, SPEED-, RTD+).
_USB_D_SUFFIX = re.compile(r"(?:^|[^A-Z0-9]|USB\d*)D[+-]$")


# USB_DTR, USB_DET: a USB_D marker followed by a letter that spells none of DP/DM/DN/DATA;
# USB_DP_PU, USB_DM_EN: a GPIO that controls a data line, not the line itself.
_USB_SIGNAL_NAME = re.compile(r"USB_D[B-LOQ-Z]|USB_D[PMN]_?(?:PU|PULLUP|PULL_UP|EN|CTRL)\b")


def is_usb_signal_net_name(name_upper: str) -> bool:
    """True if an upper-cased net name carries a USB marker but names a control or
    detect signal (USB_DTR, USB_DET, USB_DP_PU), neither a data line nor VBUS."""
    return bool(_USB_SIGNAL_NAME.search(name_upper))


def is_usb_data_net_name(name_upper: str) -> bool:
    """True if an upper-cased net name looks like a USB data line."""
    if any(m in name_upper for m in USB_DATA_NET_MARKERS):
        return True
    if not name_upper.endswith(("D+", "D-")):
        return False
    return "USB" in name_upper or bool(_USB_D_SUFFIX.search(name_upper))


def is_power_net_name(net_name: str | None, power_rails: set[str] | None = None) -> bool:
    """Check if a net name looks like a power rail by naming convention.

    Covers both power-symbol-defined rails (via power_rails set) and nets that
    look like power from their name alone — including local/hierarchical labels
    like VDD_nRF, VBATT_MCU, V_BATT that lack an explicit power: symbol.
    """
    if not net_name:
        return False
    if power_rails and net_name in power_rails:
        return True
    # Strip hierarchical sheet path prefix (e.g., "/Power Supply/VCC" → "VCC")
    # The rail set matches only by full name: a sheet-local label is its own net even
    # when its leaf names a power symbol elsewhere (KiCad joins local labels per sheet).
    # Split on a real '/' only, then read the shown name: an escaped {slash} is part of
    # the label (SDIO_CMD{slash}3V3).
    net_name = shown_leaf(net_name)
    if "/" in net_name:
        # A label that pairs names with an escaped slash is a rail only when every part
        # is one (5V{slash}3V3); SDIO_CMD{slash}3V3 is a signal at 3.3 V.
        parts = [p for p in net_name.split("/") if p]
        return bool(parts) and all(is_power_net_name(p) for p in parts)
    nu = net_name.strip().upper()
    if re.search(r'\s', nu):
        # Spaces separate words as '_' does (5V PCIE, 3.3v from USB). A description of a
        # node at a voltage (5V Reference, 1.65V for 12VDC, 5v tach signal) is not a rail.
        nu = re.sub(r'\s+', '_', nu)
        if any(t.startswith("REF") or t in _SPACED_NOT_RAIL_WORDS for t in nu.split("_")):
            return False
    # Zero-volt ground spellings (0V, 0VA, 0VANA, 0VCC, 0V_A, +0V, ...) are
    # never rails, no matter what pattern rule below would otherwise match.
    # Excludes 0V<digit> (0V9, 0V85, 0V95, 0V5) — those are
    # sub-1V rails under the nnVn convention, not ground.
    if re.match(r'^\+?0+(\.0+)?V(?!\d)', nu):
        return False
    if is_rail_signal_name(nu):
        return False
    # Negative rails (-12V, -2V5, -5V_F, -BATT, -VIN). A leading '-' also marks an
    # active-low signal (-RESET, -CS), so the rest must be a voltage or a supply name.
    if nu.startswith("-"):
        rest = nu[1:]
        if rest.split("_")[0] in _NEGATIVE_SUPPLY_NAMES or (
                re.match(r'^\d', rest) and is_power_net_name(rest)):
            return True
    # Explicit known names
    if nu in ("GND", "VSS", "AGND", "DGND", "PGND", "GNDPWR", "GNDA", "GNDD",
              "VCC", "VDD", "AVCC", "AVDD", "DVCC", "DVDD", "VBUS",
              "VAA", "VIO", "VMAIN", "VPWR", "VSYS", "VBAT", "VCORE",
              "VIN", "VOUT", "VREG", "VBATT",
              "V3P3", "V1P8", "V1P2", "V2P5", "V5P0", "V12P0",
              "VCCA", "VCCD", "VCCIO", "VDDA", "VDDD", "VDDIO",
              "VEE", "VPP", "VM", "VNEG", "V-", "VMOT"):
        return True
    # Pattern-based detection
    if nu.startswith("+") or nu.startswith("V+"):
        return True
    # Vnn, VnnV patterns (V3V3, V1V8, V5V0, V33IO)
    if _is_v_number_rail(nu):
        return True
    # nnVn patterns (3V3, 5V0, 12V0, 1V8) — industry-standard voltage naming
    if re.match(r'^\d+V\d', nu):
        return True
    # Plain and letter-suffixed voltages (5V, 12V, 24V, 5VSB, 12VIN, 5VUSB).
    # 0V is a ground name (is_ground_name); a control suffix (5VEN, 12VPG,
    # 5VOK) names a signal about the rail, not the rail.
    m = re.match(r'^(\d+)V([A-Z][0-9A-Z]*)?$', nu)
    if m and int(m.group(1)) != 0 and (m.group(2) or "") not in _VOLTAGE_SIGNAL_SUFFIXES:
        return True
    # Decimal voltages (3.3V, 5.5V, 3.3V_OUT, 1.25V_REF). 3.3VPG and 3.3V_SDA are
    # signals at or about the rail.
    m = re.match(r'^\d+\.\d+V([A-Z][0-9A-Z]*)?(_.*)?$', nu)
    if m and (m.group(1) or "") not in RAIL_SIGNAL_SUFFIXES and not (
            m.group(2) and any(seg in _SIGNAL_PREFIXES for seg in m.group(2).split("_"))):
        return True
    # Negative voltage rails (Neg6v, NEG12V)
    if re.match(r'^NEG\d+V', nu):
        return True
    # VDDn, VCCn without underscore separator (VDD5, VDD12, VCC3)
    if re.match(r'^V[CD][CD]\d', nu):
        return True
    # nV_xxx patterns (5V_INT, 12V_SW, 3V_AUX)
    if "_" in nu and re.match(r'^\d+V', nu.split("_")[0]):
        return True
    # A voltage behind a domain prefix (MCU3V3, AVDD1V8_PLL, D+5V, CAN+5V); a control
    # prefix (PWM3V3, EN1V8, PWRGD1V2, SWDIO1V8, TX+5V) names a signal at or about the rail.
    m = (re.match(r'^([A-Z]{2,5})\d+V\d+$', nu.split("_")[0])
         or re.match(r'^([A-Z]{1,4})\+\d+(\.\d+)?V\d*$', nu))
    if m and m.group(1) not in _SIGNAL_PREFIXES and m.group(1) not in RAIL_SIGNAL_SUFFIXES:
        return True
    # PWRnVn patterns (PWR3V3, PWR1V8, PWR5V0)
    if re.match(r'^PWR\d', nu):
        return True
    # VDD_xxx, VCC_xxx, VBAT_xxx, VBATT_xxx variants (local label power nets)
    # Split on _ and check if first segment is a known power prefix
    first_seg = nu.split("_")[0] if "_" in nu else ""
    if first_seg in ("VDD", "VCC", "AVDD", "AVCC", "DVDD", "DVCC", "VBAT",
                      "VBATT", "VSYS", "VBUS", "VMAIN", "VPWR", "VCORE",
                      "VDDIO", "VCCIO", "VIN", "VOUT", "VREG", "POW",
                      "PWR", "VMOT", "VHEAT", "REGIN", "REGOUT"):
        return True
    # Descriptive rails: <power-prefix>_<voltage> (RAW_5V, USB_5V, ISO_3V3),
    # <anything>_<supply-tail> (USB_VBUS, SERVO_VCC, LED_VIN) and
    # <power-prefix>_VOUT (SYS_VOUT, BOOST_VOUT). Signal prefixes (PWM_5V,
    # EN_5V, SENSE_12V, ADC_VBUS) stay signals so PU-001 & co. still see them;
    # _VOUT needs the power prefix because about half the corpus's *_VOUT nets
    # are op-amp / sensor outputs (OPAMP1_VOUT, MIC_VOUT, CURRENTSENSE_VOUT).
    if first_seg:
        last_seg = nu.rsplit("_", 1)[-1]
        if last_seg in _SUPPLY_TAILS and first_seg not in _SUPPLY_TAIL_CONTROL_PREFIXES:
            return True
        if first_seg not in _SIGNAL_PREFIXES:
            if last_seg in _RAIL_TAILS_GATED:
                return True
            if first_seg in _POWER_PREFIXES and (
                    last_seg == "VOUT" or re.match(r'^\d+V[0-9A-Z]*$', last_seg)):
                return True
    return False


def is_pin_gated_rail_name(net_name: str | None) -> bool:
    """True for a name that is a rail only when a supply pin sits on the net: a bare PWR or
    POWER (often a power button or power-LED line), V<n>+ / V<n>- (an op-amp supply, also a
    meter's sense input) and a rail switched on or off (5V_ON, 12VON, 3V3_POWER_ON; a bare
    PWR_ON is an enable)."""
    if not net_name:
        return False
    nu = re.sub(r'\s+', '_', shown_leaf(net_name).strip().upper())
    if nu in ("PWR", "POWER") or re.fullmatch(r'V\d+[+-]', nu):
        return True
    m = re.fullmatch(r'(.+)_(?:ON|OFF)|(\d+V\d*)(?:ON|OFF)', nu)
    return bool(m) and is_power_net_name(m.group(1) or m.group(2))


# Supply-pin names that also name signals: a PIC's MCLR/VPP line, a measured node "VM".
PIN_GUARDED_RAIL_NAMES = frozenset({"VPP", "VM"})
IC_SIGNAL_PIN_TYPES = frozenset({"input", "output", "bidirectional", "tri_state",
                                 "open_collector", "open_emitter"})


def is_pin_guarded_signal(net_name: str | None, pins) -> bool:
    """True when *net_name* is power only by its VPP/VM name and its pins say it is a
    signal: an IC signal pin on it and no power_in/power_out pin. *pins* holds
    ``(pin_type, on_ic)`` per pin, ``on_ic`` None where the part kind is unknown (a board
    pad; KiCad 7+ pads carry the pin type). Callers skip nets in the rail set first."""
    if not net_name or shown_leaf(net_name).upper() not in PIN_GUARDED_RAIL_NAMES:
        return False
    kinds = [(str(t or "").split("+")[0], on_ic) for t, on_ic in pins]
    if any(t in ("power_in", "power_out") for t, _ in kinds):
        return False
    return any(t in IC_SIGNAL_PIN_TYPES and on_ic is not False for t, on_ic in kinds)


# A ground word as one token of a longer name: a domain ground (AGND_CODEC, PGND_3V3,
# CAN_GND_ISO) or a switched return (HEATER_GND_1, ESP_GND2). A VSS token is left out:
# DAC_VSS or SENSOR_VSS can name a negative supply or the signal that sets one.
_GROUND_TOKEN = re.compile(r'^[ADPSF]?GND[A-Z0-9]*$|^GROUND$')
# A virtual ground (VGND, HP_VGND, VIRTUAL_GND) sits at mid-rail, not at 0 V.
_VIRTUAL_GROUND_TOKEN = re.compile(r'^(?:VGND|VIRT)')
# A ground name ending in one of these (GND_EN, GROUND_FAULT, GNDDETECT, VSS_SW_EN) is a
# control or status line, not the ground. FB, CTRL and SENSE are left out: GND_FB is the
# ground behind a ferrite bead, GND_CTRL an isolated side's ground, GND_LORA_SENSE a
# module's switched return.
_GROUND_SIGNAL_TAILS = frozenset({"EN", "ENABLE", "NEN", "ON", "OFF", "OK", "DET", "DETECT",
                                  "MON", "PG", "PGOOD", "PWRGD", "PGD", "GOOD", "SHDN",
                                  "RESET", "RST", "FAULT", "FLT"})
# A leading supply voltage (+12V_F19_BKGND) names a supply; the GND of a background word
# (BKGND, BCKGND, BACKGND) does not make it a ground.
_LEADING_VOLTAGE_TOKEN = re.compile(r'\+\d+(?:V\d*|\.\d+V)')
_BACKGROUND_TAIL = re.compile(r'(?:BK|BCK|BACK)GND$')


def _name_tokens(leaf_upper: str) -> list[str]:
    # An escaped {slash} is part of the label (AGND{slash}VGND is one token), a dash is not.
    return [t for t in re.split(r'[-_.\s]+', leaf_upper) if t]


def _is_virtual_ground_leaf(leaf_upper: str, tokens: list[str]) -> bool:
    # A pin-named net (Net-(U1-VGND)) names a pin, not a virtual ground.
    return "(" not in leaf_upper and any(_VIRTUAL_GROUND_TOKEN.match(t) for t in tokens)


def is_virtual_ground_name(net_name: str | None) -> bool:
    """True for a virtual ground (VGND, VGND1, HP_VGND, HP-VGND, Virtual_Ground): a mid-rail node."""
    if not net_name:
        return False
    leaf = shown_leaf(net_name).upper()
    return _is_virtual_ground_leaf(leaf, _name_tokens(leaf))


def is_ground_name(net_name: str | None, power_rails: set[str] | None = None) -> bool:
    """Check if a net name looks like a ground rail.

    A net named ``0`` or ``COM`` is ground only when a power symbol names it (``0`` is
    the SPICE ground symbol); a connector pin labelled ``0`` is a signal and ``COM`` is
    often a switch or transformer common. A virtual ground (VGND) is not ground.
    """
    if not net_name:
        return False
    if net_name == "0":
        return bool(power_rails) and "0" in power_rails
    full_name = net_name
    # Strip hierarchical sheet path prefix (e.g., "/Power Supply/GND" → "GND") on a real '/'
    # only: an escaped {slash} is part of the label (Net-(VR1-ADJ{slash}GND) is a pin net).
    net_name = shown_leaf(net_name)
    nu = net_name.upper()
    if nu == "COM":
        return bool(power_rails) and full_name in power_rails
    tokens = _name_tokens(nu)
    if _is_virtual_ground_leaf(nu, tokens):
        return False
    if tokens and (tokens[-1] in _GROUND_SIGNAL_TAILS and len(tokens) > 1
                   or tokens[-1].startswith("GND") and tokens[-1][3:] in _GROUND_SIGNAL_TAILS):
        return False
    # Exact matches
    if nu in ("GND", "VSS", "AGND", "DGND", "PGND", "GNDPWR", "GNDA", "GNDD",
              "SGND", "0V", "AVSS", "DVSS", "GROUND"):
        return True
    # Any zero-volt spelling (0VA, 0Vo, 0VANA, 0VCC, 0V_A, +0V, ...) is
    # ground, not just the literal "0V" — but 0V<digit> (0V9, 0V85, 0V95,
    # 0V5) is a sub-1V rail under the nnVn convention, not ground, and a
    # second voltage (0V_10V, 0V_32V) names a 0-10 V interface signal.
    m = re.match(r'^\+?0+V(?!\d)([A-Z_][A-Z0-9_]*)?$', nu)
    if m and re.match(r'(?:CC|DD)', m.group(1) or ""):
        return False  # 0VCC, 0VDD: a supply spelled with a zero for the letter O
    if m:
        # A power symbol naming it makes 0V_24V the return of a 24 V supply.
        return (not re.search(r'\d(?:\.\d+)?V', m.group(1) or "")
                or bool(power_rails) and full_name in power_rails)
    # Battery-negative rails used as circuit ground in single-supply designs.
    # Narrow exact-match set — deliberately excludes V-/VEE which are
    # legitimate bipolar negative supply rails, not ground.
    if nu in ("BATT-", "BAT-", "VBAT-", "VBATT-", "BATTERY-",
              "BATT_N", "BAT_N", "VBAT_N",
              "-BATT", "-BAT", "-VBAT", "-VBATT", "-BATTERY"):
        return True
    # Prefix/suffix patterns: GND_ISO, GND_SEC, GNDISO, etc.
    if nu.startswith("GND"):
        return True
    if nu.endswith("GND"):
        return not (len(tokens) > 1 and _LEADING_VOLTAGE_TOKEN.fullmatch(tokens[0])
                    and _BACKGROUND_TAIL.search(tokens[-1]))
    # VSS variants
    if nu.startswith("VSS"):
        return True
    # A pin-named net (Net-(U1-GND), unconnected-(U1-GND-Pad3)) is not a ground.
    return "(" not in nu and any(_GROUND_TOKEN.match(t) for t in tokens)


_EARTH_NAMES = frozenset({"EARTH", "EARTH_PROTECTIVE", "PROTECTIVE_EARTH", "PE", "CHASSIS"})


def is_earth_name(net_name: str | None) -> bool:
    """True for protective earth or chassis (``power:Earth``, ``Earth_Protective``, PE,
    CHASSIS; sheet path stripped). It is a return for surge and ESD current, not the
    circuit's signal ground."""
    if not net_name:
        return False
    return unbracket(unescape_string(net_leaf(net_name))).upper() in _EARTH_NAMES


def is_vss_name(net_name: str | None) -> bool:
    """True for a VSS-family net name (VSS*, AVSS, DVSS; sheet path stripped); VSS can be a
    negative supply."""
    if not net_name:
        return False
    return shown_leaf(net_name).upper().startswith(("VSS", "AVSS", "DVSS"))


# The negative half of a split supply named in pairs, and the twin that must be in the design
# for the name to count: alone, 1V5_N, 230V_N (mains neutral) or F-15V (a word and a voltage)
# are only names. 5V_NEG beside 5V_POS is not a form: the pair also names the two terminals of
# one input (a DC jack's return beside its supply pin).
_SPLIT_RAIL_TWINS = (
    (re.compile(r"(\d+V\d*)_N(?:_.+)?"), lambda m: f"{m[1]}_P"),     # 4V5_N, 7V0_N_1 beside 4V5_P, 7V0_P
    (re.compile(r"(\d+V\d+)_N"), lambda m: m[1]),                    # 5V0_N beside 5V0
    (re.compile(r"(\d+V\d+)N"), lambda m: f"{m[1]}P"),               # 3V3N beside 3V3P
    (re.compile(r"V(\d{2,})N"), lambda m: f"V{m[1]}P"),               # V12N beside V12P
    (re.compile(r"([A-Z][A-Z0-9_]*)-(\d.*)"), lambda m: f"{m[1]}+{m[2]}"),  # F-15V beside F+15V
)
# V<nn>N / V<nn>P: the voltage is the number (no V after it).
_V_NUMBER_PAIR = re.compile(r"V(\d{2,})[NP]")


def split_rail_voltages(net_names: Iterable[str]) -> dict[str, float]:
    """Signed voltages of the split-supply nets of *net_names* named in pairs: the negative half
    (4V5_N, 7V0_N_1, F-15V, V12N) when its positive twin is in the design, and both
    halves of a V<nn>N / V<nn>P pair, whose names carry no V after the number. Ground and
    VSS-family names are never in it."""
    by_leaf: dict[str, list[str]] = {}
    for name in net_names:
        if is_ground_name(name) or is_vss_name(name):
            continue
        by_leaf.setdefault(unescape_string(net_leaf(name)).upper().lstrip("+"), []).append(name)
    found: dict[str, float] = {}
    for leaf, names in by_leaf.items():
        for pattern, twin in _SPLIT_RAIL_TWINS:
            m = pattern.fullmatch(leaf)
            if not m or twin(m) not in by_leaf:
                continue
            pair = _V_NUMBER_PAIR.fullmatch(leaf)
            v = float(pair[1]) if pair else parse_voltage_from_net_name(names[0])
            if v:
                for name in names:
                    found[name] = -abs(v)
                if pair:
                    for name in by_leaf[twin(m)]:
                        found[name] = abs(v)
            break
    return found


def negative_split_rails(net_names: Iterable[str]) -> set[str]:
    """The nets of *net_names* that are the negative half of a split supply named in pairs
    (``split_rail_voltages``)."""
    return {n for n, v in split_rail_voltages(net_names).items() if v < 0}


_UUID_RE = re.compile(
    r'[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}',
    re.IGNORECASE,
)


def _clean_hierarchical_name(name: str) -> str:
    """Strip UUID path prefixes from hierarchical net/rail names.

    ``/201ab4ae-...-c6b37cf9a2b1/VIN`` → ``VIN``
    """
    if '/' in name and _UUID_RE.search(name):
        return name.rsplit('/', 1)[-1]
    return name
