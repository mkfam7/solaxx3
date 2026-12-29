from solaxx3 import SolaxX3, SolaxX3Error

# adjust the serial port and baud rate as necessary
inverter = SolaxX3(port="/dev/ttyUSB0", baudrate=115200)

try:
    inverter.snapshot()
except SolaxX3Error as exc:
    raise SystemExit(f"Could not read the inverter: {exc}") from exc

for name in inverter.list_register_names():
    try:
        value, unit = inverter.read(name)
    except SolaxX3Error as exc:
        # one implausible register must not stop the whole listing
        print(f"{name}: {exc}")
    else:
        print(f"{name}: {value} {unit}")
