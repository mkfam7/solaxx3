from solaxx3 import SolaxX3

# adjust the serial port and baud rate as necessary
inverter = SolaxX3(port="/dev/ttyUSB0", baudrate=115200)
inverter.snapshot()

for name in inverter.list_register_names():
    value, unit = inverter.read(name)
    print(f"{name}: {value} {unit}")

battery_temperature = inverter.read("temperature_battery")
print(f"\n\nBattery temperature: {battery_temperature.value}")
