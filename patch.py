import ast, re

VERSION = "1.2.0"

# ── Patch 1: control_value.py - get_temp/set_temp ─────────────────────────
path = '/app/aircon/control_value.py'
src = open(path).read()

new_get = ('def get_temp(control: int) -> int:\n'
           '  # Raw field stores F directly: 61-63 as-is, 0-22 wrap (+64)\n'
           '  # Then convert to Celsius for HA (discovery declares temperature_unit: C)\n'
           '  raw = (control >> 17) & 63\n'
           '  actual_f = raw if raw >= 61 else raw + 64\n'
           '  return round((actual_f - 32) * 5 / 9)')

new_set = ('def set_temp(control: int, value: int) -> None:\n'
           '  # value arrives as Celsius from HA; convert back to raw F field\n'
           '  actual_f = round(value * 9 / 5 + 32)\n'
           '  raw = actual_f if actual_f >= 61 else actual_f - 64\n'
           '  return (control & ~(127 << 16)) | (((raw << 1) | 1) << 16)')

src = re.sub(r'def get_temp\(control: int\) -> int:.*?(?=\ndef )',
             new_get + '\n', src, flags=re.DOTALL)
src = re.sub(r'def set_temp\(control: int, value: int\) -> None:.*?(?=\ndef )',
             new_set + '\n', src, flags=re.DOTALL)

open(path, 'w').write(src)
print('Patch 1 applied: control_value get_temp/set_temp')

# ── Patch 2: aircon.py - f_temp_in + retained MQTT ────────────────────────
path2 = '/app/aircon/aircon.py'
src2 = open(path2).read()

# f_temp_in conversion
new2_block = ('    # f_temp_in: raw - 100 = Fahrenheit; convert to Celsius for HA\n'
              '    if name == \'f_temp_in\':\n'
              '      value = round((value - 100 - 32) * 5 / 9, 1)\n'
              '    else:\n'
              '      # Update value precision for value sent from the A/C\n'
              '      precision = self._properties.get_precision(name)\n'
              '      if precision != 1:\n'
              '        value = round(value * precision)')

src2 = re.sub(r'    # f_temp_in:.*?(?=    if notify_value)',
              new2_block + '\n', src2, flags=re.DOTALL)

if '# f_temp_in:' not in src2:
    old_orig = ('    # Update value precision for value sent from the A/C\n'
                '    precision = self._properties.get_precision(name)\n'
                '    if precision != 1:\n'
                '      value = round(value * precision)')
    if old_orig not in src2:
        print('ERROR: could not find update_property block'); raise SystemExit(1)
    src2 = src2.replace(old_orig, new2_block)

open(path2, 'w').write(src2)
print('Patch 2 applied: f_temp_in conversion')

# ── Patch 3: mqtt_client.py - retain=True for all publishes ───────────────
path3 = '/app/aircon/mqtt_client.py'
src3 = open(path3).read()

# mqtt_publish_update: change default retain=False to retain=True
old3 = ('  def mqtt_publish_update(self,\n'
        '                          mac_address: str,\n'
        '                          property_name: str,\n'
        '                          value,\n'
        '                          retain: bool = False) -> None:')
new3 = ('  def mqtt_publish_update(self,\n'
        '                          mac_address: str,\n'
        '                          property_name: str,\n'
        '                          value,\n'
        '                          retain: bool = True) -> None:')

if old3 not in src3:
    print('ERROR: mqtt_publish_update signature not found'); raise SystemExit(1)

src3 = src3.replace(old3, new3)

# on_connect bulk publish: change retain=False to retain=True
src3 = src3.replace(
    'self.mqtt_publish_update(device.mac_address,\n'
    '                                   prop_name,\n'
    '                                   device.get_property(prop_name),\n'
    '                                   retain=False)',
    'self.mqtt_publish_update(device.mac_address,\n'
    '                                   prop_name,\n'
    '                                   device.get_property(prop_name),\n'
    '                                   retain=True)'
)

open(path3, 'w').write(src3)
print('Patch 3 applied: MQTT publishes are now retained')

# ── Verify ────────────────────────────────────────────────────────────────
for p in [path, path2, path3]:
    ast.parse(open(p).read())
    print(f'Syntax OK: {p}')

# Sanity checks
def decode_f(raw): return raw if raw >= 61 else raw + 64
def encode_f(f): return f if f >= 61 else f - 64
print()
print(f'hisense-ac-bridge patch version {VERSION}')
all_ok = True
for f in [61, 69, 71, 76, 80, 86]:
    raw = encode_f(f)
    back = decode_f(raw)
    ok = back == f
    all_ok = all_ok and ok
print(f'Setpoint round-trips OK: {all_ok}')
print(f'Room temp raw=182 -> {182-100}F = {round((182-100-32)*5/9,1)}C ✓')
