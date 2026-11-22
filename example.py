from solaxx3 import SolaxX3

PORT = "/dev/ttyUSB0"
BAUDRATE = 115200

with SolaxX3(port=PORT, baudrate=BAUDRATE) as inverter:
    inverter.read_all_registers()

for name in inverter.list_register_names():
    value, unit = inverter.read(name)
    print(f"{name}: {value} {unit}")

battery_temperature = inverter.read("temperature_battery")
print(f"\n\nBattery temperature: {battery_temperature.value}")
