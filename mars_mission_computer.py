import random
import time
import json
import threading
import sys
import termios
import tty


class DummySensor:
    def set_env(self):
        self.mars_base_internal_temperature = round(random.uniform(18.0, 30.0), 2)
        self.mars_base_external_temperature = round(random.uniform(-80.0, 0.0), 2)
        self.mars_base_internal_humidity = round(random.uniform(30.0, 60.0), 2)
        self.mars_base_external_illuminance = round(random.uniform(500.0, 715.0), 2)
        self.mars_base_internal_co2 = round(random.uniform(0.02, 0.1), 4)
        self.mars_base_internal_oxygen = round(random.uniform(19.0, 23.0), 2)

    def get_internal_temperature(self):
        return self.mars_base_internal_temperature

    def get_external_temperature(self):
        return self.mars_base_external_temperature

    def get_internal_humidity(self):
        return self.mars_base_internal_humidity

    def get_external_illuminance(self):
        return self.mars_base_external_illuminance

    def get_internal_co2(self):
        return self.mars_base_internal_co2

    def get_internal_oxygen(self):
        return self.mars_base_internal_oxygen


class MissionComputer:
    def __init__(self):
        self.env_values = {
            'mars_base_internal_temperature': None,
            'mars_base_external_temperature': None,
            'mars_base_internal_humidity': None,
            'mars_base_external_illuminance': None,
            'mars_base_internal_co2': None,
            'mars_base_internal_oxygen': None,
        }
        self.ds = DummySensor()
        self._stop_event = threading.Event()
        self._history = {key: [] for key in self.env_values}

    def _wait_for_key(self):
        fd = sys.stdin.fileno()
        old_settings = termios.tcgetattr(fd)
        try:
            tty.setraw(fd)
            sys.stdin.read(1)
        finally:
            termios.tcsetattr(fd, termios.TCSADRAIN, old_settings)
        self._stop_event.set()

    def _print_average(self):
        averages = {
            key: round(sum(vals) / len(vals), 4)
            for key, vals in self._history.items()
            if vals
        }
        print('\n[5-minute average]')
        print(json.dumps(averages, indent=4))
        print()

    def get_sensor_data(self):
        key_thread = threading.Thread(target=self._wait_for_key, daemon=True)
        key_thread.start()

        readings_per_average = 60  # 5분 / 5초 = 60회
        reading_count = 0

        while not self._stop_event.is_set():
            self.ds.set_env()

            self.env_values['mars_base_internal_temperature'] = self.ds.get_internal_temperature()
            self.env_values['mars_base_external_temperature'] = self.ds.get_external_temperature()
            self.env_values['mars_base_internal_humidity'] = self.ds.get_internal_humidity()
            self.env_values['mars_base_external_illuminance'] = self.ds.get_external_illuminance()
            self.env_values['mars_base_internal_co2'] = self.ds.get_internal_co2()
            self.env_values['mars_base_internal_oxygen'] = self.ds.get_internal_oxygen()

            for key in self.env_values:
                self._history[key].append(self.env_values[key])

            print(json.dumps(self.env_values, indent=4))

            reading_count += 1
            if reading_count >= readings_per_average:
                self._print_average()
                self._history = {key: [] for key in self.env_values}
                reading_count = 0

            self._stop_event.wait(5)

        print('System stopped....')


RunComputer = MissionComputer()
RunComputer.get_sensor_data()
