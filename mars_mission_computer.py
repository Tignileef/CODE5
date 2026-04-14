import ctypes
import json
import os
import platform
import random
import re
import subprocess
import threading
import time


class DummySensor:
    def __init__(self):
        self.env_values = {
            'mars_base_internal_temperature': 0.0,
            'mars_base_external_temperature': 0.0,
            'mars_base_internal_humidity': 0.0,
            'mars_base_external_illuminance': 0.0,
            'mars_base_internal_co2': 0.0,
            'mars_base_internal_oxygen': 0.0
        }

    def set_env(self):
        self.env_values['mars_base_internal_temperature'] = round(
            random.uniform(18, 30), 2
        )
        self.env_values['mars_base_external_temperature'] = round(
            random.uniform(0, 21), 2
        )
        self.env_values['mars_base_internal_humidity'] = round(
            random.uniform(50, 60), 2
        )
        self.env_values['mars_base_external_illuminance'] = round(
            random.uniform(500, 715), 2
        )
        self.env_values['mars_base_internal_co2'] = round(
            random.uniform(0.02, 0.10), 4
        )
        self.env_values['mars_base_internal_oxygen'] = round(
            random.uniform(4, 7), 2
        )

    def get_env(self):
        return self.env_values


ds = DummySensor()


class MissionComputer:
    def __init__(self):
        self.env_values = {
            'mars_base_internal_temperature': 0.0,
            'mars_base_external_temperature': 0.0,
            'mars_base_internal_humidity': 0.0,
            'mars_base_external_illuminance': 0.0,
            'mars_base_internal_co2': 0.0,
            'mars_base_internal_oxygen': 0.0
        }
        self.history = []
        self.is_running = True
        self.settings = self.load_settings()

    def load_settings(self):
        default_settings = {
            'operating_system': True,
            'operating_system_version': True,
            'cpu_type': True,
            'cpu_core_count': True,
            'memory_size': True,
            'cpu_usage_percent': True,
            'memory_usage_percent': True
        }

        if not os.path.exists('setting.txt'):
            return default_settings

        try:
            with open('setting.txt', 'r', encoding='utf-8') as file:
                for line in file:
                    line = line.strip()

                    if not line:
                        continue

                    if '=' not in line:
                        continue

                    key, value = line.split('=', 1)
                    key = key.strip()
                    value = value.strip().lower()

                    if key in default_settings:
                        default_settings[key] = (value == 'true')
        except Exception:
            return default_settings

        return default_settings

    def stop_listener(self):
        while self.is_running:
            user_input = input().strip().lower()

            if user_input == 'stop':
                self.is_running = False
                print('System stopped....')
                break

    def print_five_min_average(self):
        if len(self.history) < 5:
            return

        recent_history = self.history[-5:]
        average_values = {}

        for key in self.env_values:
            total = 0.0

            for item in recent_history:
                total += item[key]

            average_values[key] = round(total / len(recent_history), 4)

        print('\n=== 5회 평균 환경값 ===')
        print(json.dumps(average_values, indent=4, ensure_ascii=False))
        print('=======================\n')

    def get_sensor_data(self):
        count = 0

        listener = threading.Thread(
            target=self.stop_listener,
            daemon=True
        )
        listener.start()

        print('환경 정보를 출력합니다. 종료하려면 stop 을 입력하세요.')

        try:
            while self.is_running:
                ds.set_env()
                sensor_values = ds.get_env()

                for key in self.env_values:
                    self.env_values[key] = sensor_values[key]

                self.history.append(dict(self.env_values))

                print(json.dumps(self.env_values, indent=4, ensure_ascii=False))

                count += 1

                if count % 5 == 0:
                    self.print_five_min_average()

                if not self.is_running:
                    break

                time.sleep(1)

        except KeyboardInterrupt:
            self.is_running = False
            print('\nSystem stopped....')

    def get_mission_computer_info(self):
        mission_computer_info = {}

        if self.settings.get('operating_system', True):
            mission_computer_info['operating_system'] = self.safe_execute(
                self._get_operating_system
            )

        if self.settings.get('operating_system_version', True):
            mission_computer_info['operating_system_version'] = self.safe_execute(
                self._get_operating_system_version
            )

        if self.settings.get('cpu_type', True):
            mission_computer_info['cpu_type'] = self.safe_execute(
                self._get_cpu_type
            )

        if self.settings.get('cpu_core_count', True):
            mission_computer_info['cpu_core_count'] = self.safe_execute(
                self._get_cpu_core_count
            )

        if self.settings.get('memory_size', True):
            mission_computer_info['memory_size'] = self.safe_execute(
                self._get_memory_size
            )

        print('=== 미션 컴퓨터 시스템 정보 ===')
        print(json.dumps(mission_computer_info, indent=4, ensure_ascii=False))
        print('==============================\n')

        return mission_computer_info

    def get_mission_computer_load(self):
        mission_computer_load = {}

        if self.settings.get('cpu_usage_percent', True):
            mission_computer_load['cpu_usage_percent'] = self.safe_execute(
                self._get_cpu_usage_percent
            )

        if self.settings.get('memory_usage_percent', True):
            mission_computer_load['memory_usage_percent'] = self.safe_execute(
                self._get_memory_usage_percent
            )

        print('=== 미션 컴퓨터 실시간 부하 정보 ===')
        print(json.dumps(mission_computer_load, indent=4, ensure_ascii=False))
        print('===================================\n')

        return mission_computer_load

    def safe_execute(self, func):
        try:
            return func()
        except Exception as exc:
            return f'확인 불가: {exc}'

    def _get_operating_system(self):
        return platform.system()

    def _get_operating_system_version(self):
        return platform.version()

    def _get_cpu_type(self):
        cpu_type = platform.processor()

        if not cpu_type:
            cpu_type = platform.machine()

        if not cpu_type:
            cpu_type = 'Unknown'

        return cpu_type

    def _get_cpu_core_count(self):
        return os.cpu_count()

    def _get_memory_size(self):
        total_memory_bytes = self._get_total_memory_bytes()
        total_memory_gb = total_memory_bytes / (1024 ** 3)

        return f'{total_memory_gb:.2f} GB'

    def _get_total_memory_bytes(self):
        operating_system = platform.system()

        if operating_system == 'Windows':
            memory_status = self._get_windows_memory_status()
            return memory_status.ullTotalPhys

        if operating_system == 'Linux':
            with open('/proc/meminfo', 'r', encoding='utf-8') as file:
                for line in file:
                    if line.startswith('MemTotal:'):
                        memory_kb = int(line.split()[1])
                        return memory_kb * 1024

            raise RuntimeError('메모리 정보를 찾을 수 없습니다.')

        if operating_system == 'Darwin':
            result = subprocess.check_output(
                ['sysctl', '-n', 'hw.memsize'],
                text=True,
                encoding='utf-8'
            )
            return int(result.strip())

        raise RuntimeError('지원하지 않는 운영체계입니다.')

    def _get_cpu_usage_percent(self):
        operating_system = platform.system()

        if operating_system == 'Windows':
            result = subprocess.check_output(
                [
                    'powershell',
                    '-NoProfile',
                    '-Command',
                    '(Get-Counter "\\Processor(_Total)\\% Processor Time").CounterSamples.CookedValue'
                ],
                text=True,
                encoding='cp949',
                errors='ignore'
            )

            result = result.strip().replace(',', '.')
            match = re.search(r'([0-9]+(?:\.[0-9]+)?)', result)

            if not match:
                raise RuntimeError('CPU 사용량 정보를 찾을 수 없습니다.')

            return round(float(match.group(1)), 2)

        if operating_system == 'Linux':
            first = self._read_linux_cpu_stat()
            time.sleep(0.5)
            second = self._read_linux_cpu_stat()

            total_diff = second['total'] - first['total']
            idle_diff = second['idle'] - first['idle']

            if total_diff <= 0:
                return 0.0

            cpu_usage = (1 - (idle_diff / total_diff)) * 100
            return round(cpu_usage, 2)

        if operating_system == 'Darwin':
            result = subprocess.check_output(
                ['top', '-l', '2', '-n', '0'],
                text=True,
                encoding='utf-8',
                errors='ignore'
            )

            cpu_lines = [
                line for line in result.splitlines()
                if 'CPU usage:' in line
            ]

            if not cpu_lines:
                raise RuntimeError('CPU 사용량 정보를 찾을 수 없습니다.')

            last_line = cpu_lines[-1]
            match = re.search(r'([0-9.]+)% idle', last_line)

            if not match:
                raise RuntimeError('CPU idle 값을 찾을 수 없습니다.')

            idle_percent = float(match.group(1))
            return round(100 - idle_percent, 2)

        raise RuntimeError('지원하지 않는 운영체계입니다.')

    def _get_memory_usage_percent(self):
        operating_system = platform.system()

        if operating_system == 'Windows':
            memory_status = self._get_windows_memory_status()
            return round(float(memory_status.dwMemoryLoad), 2)

        if operating_system == 'Linux':
            meminfo = {}

            with open('/proc/meminfo', 'r', encoding='utf-8') as file:
                for line in file:
                    key, value = line.split(':', 1)
                    meminfo[key] = value.strip()

            total_kb = int(meminfo['MemTotal'].split()[0])
            available_kb = int(meminfo['MemAvailable'].split()[0])
            used_kb = total_kb - available_kb

            memory_usage = (used_kb / total_kb) * 100
            return round(memory_usage, 2)

        if operating_system == 'Darwin':
            result = subprocess.check_output(
                ['top', '-l', '1', '-n', '0'],
                text=True,
                encoding='utf-8',
                errors='ignore'
            )

            for line in result.splitlines():
                if 'PhysMem:' in line:
                    return self._parse_macos_memory_usage_percent(line)

            raise RuntimeError('메모리 사용량 정보를 찾을 수 없습니다.')

        raise RuntimeError('지원하지 않는 운영체계입니다.')

    def _read_linux_cpu_stat(self):
        with open('/proc/stat', 'r', encoding='utf-8') as file:
            first_line = file.readline()

        values = list(map(int, first_line.split()[1:8]))

        user = values[0]
        nice = values[1]
        system = values[2]
        idle = values[3]
        iowait = values[4]
        irq = values[5]
        softirq = values[6]

        idle_total = idle + iowait
        total = user + nice + system + idle + iowait + irq + softirq

        return {
            'idle': idle_total,
            'total': total
        }

    def _get_windows_memory_status(self):
        class MemoryStatusEx(ctypes.Structure):
            _fields_ = [
                ('dwLength', ctypes.c_ulong),
                ('dwMemoryLoad', ctypes.c_ulong),
                ('ullTotalPhys', ctypes.c_ulonglong),
                ('ullAvailPhys', ctypes.c_ulonglong),
                ('ullTotalPageFile', ctypes.c_ulonglong),
                ('ullAvailPageFile', ctypes.c_ulonglong),
                ('ullTotalVirtual', ctypes.c_ulonglong),
                ('ullAvailVirtual', ctypes.c_ulonglong),
                ('ullAvailExtendedVirtual', ctypes.c_ulonglong)
            ]

        memory_status = MemoryStatusEx()
        memory_status.dwLength = ctypes.sizeof(MemoryStatusEx)

        ctypes.windll.kernel32.GlobalMemoryStatusEx(
            ctypes.byref(memory_status)
        )

        return memory_status

    def _parse_macos_memory_usage_percent(self, line):
        match = re.search(
            r'PhysMem:\s*([0-9.]+[KMGTP]) used.*,\s*([0-9.]+[KMGTP]) unused',
            line
        )

        if not match:
            raise RuntimeError('macOS 메모리 형식을 해석할 수 없습니다.')

        used_bytes = self._convert_unit_to_bytes(match.group(1))
        unused_bytes = self._convert_unit_to_bytes(match.group(2))
        total_bytes = used_bytes + unused_bytes

        if total_bytes <= 0:
            return 0.0

        memory_usage = (used_bytes / total_bytes) * 100
        return round(memory_usage, 2)

    def _convert_unit_to_bytes(self, value_text):
        unit = value_text[-1].upper()
        number = float(value_text[:-1])

        unit_map = {
            'K': 1024,
            'M': 1024 ** 2,
            'G': 1024 ** 3,
            'T': 1024 ** 4,
            'P': 1024 ** 5
        }

        if unit not in unit_map:
            raise RuntimeError('알 수 없는 메모리 단위입니다.')

        return int(number * unit_map[unit])


def main():
    runComputer = MissionComputer()
    runComputer.get_mission_computer_info()
    runComputer.get_mission_computer_load()

    # 문제 7 기능까지 확인하려면 아래 주석 해제
    # runComputer.get_sensor_data()


if __name__ == '__main__':
    main()