import machine

THRESHOLDS = {
    "temp_warn": 65,
    "temp_crit": 80,
    "load_warn": 50,
    "load_crit": 87.5,
    "cpu_warn": 80,
    "cpu_crit": 95,
    "ram_warn": 70,
    "ram_crit": 85,
    "swap_warn": 50,
    "swap_crit": 80,
    "disk_warn": 75,
    "disk_crit": 90,
    "inode_warn": 80,
    "inode_crit": 90,
}


def _zone(tmp_path, value):
    zone = tmp_path / "class/thermal/thermal_zone0"
    zone.mkdir(parents=True)
    (zone / "temp").write_text(value, encoding="utf-8")


def test_temperature_ok(tmp_path, monkeypatch):
    _zone(tmp_path, "52000\n")
    monkeypatch.setattr(machine, "SYS", tmp_path)
    result = machine.collect(THRESHOLDS)
    assert result["temperature"]["value"] == 52.0
    assert result["temperature"]["status"] == "ok"


def test_temperature_warn(tmp_path, monkeypatch):
    _zone(tmp_path, "70000\n")
    monkeypatch.setattr(machine, "SYS", tmp_path)
    result = machine.collect(THRESHOLDS)
    assert result["temperature"]["status"] == "warn"


def test_temperature_critical(tmp_path, monkeypatch):
    _zone(tmp_path, "85000\n")
    monkeypatch.setattr(machine, "SYS", tmp_path)
    result = machine.collect(THRESHOLDS)
    assert result["temperature"]["status"] == "critical"


def test_temperature_missing(tmp_path, monkeypatch):
    monkeypatch.setattr(machine, "SYS", tmp_path)
    result = machine.collect(THRESHOLDS)
    assert result["temperature"]["status"] == "unknown"


def _loadavg(tmp_path, value):
    (tmp_path / "loadavg").write_text(value, encoding="utf-8")


def test_load_ok(tmp_path, monkeypatch):
    _loadavg(tmp_path, "0.50 0.40 0.30 1/100 12345\n")
    monkeypatch.setattr(machine, "PROC", tmp_path)
    monkeypatch.setattr(machine.os, "cpu_count", lambda: 4)
    result = machine.collect(THRESHOLDS)
    assert result["load"]["1"] == 0.5
    assert result["load"]["status"] == "ok"


def test_load_warn(tmp_path, monkeypatch):
    _loadavg(tmp_path, "2.50 2.00 1.50 1/100 12345\n")
    monkeypatch.setattr(machine, "PROC", tmp_path)
    monkeypatch.setattr(machine.os, "cpu_count", lambda: 4)
    result = machine.collect(THRESHOLDS)
    assert result["load"]["status"] == "warn"


def test_load_critical(tmp_path, monkeypatch):
    _loadavg(tmp_path, "3.80 3.50 3.00 1/100 12345\n")
    monkeypatch.setattr(machine, "PROC", tmp_path)
    monkeypatch.setattr(machine.os, "cpu_count", lambda: 4)
    result = machine.collect(THRESHOLDS)
    assert result["load"]["status"] == "critical"


def test_load_missing(tmp_path, monkeypatch):
    monkeypatch.setattr(machine, "PROC", tmp_path)
    result = machine.collect(THRESHOLDS)
    assert result["load"]["status"] == "unknown"


def test_cpu_first_call(tmp_path, monkeypatch):
    (tmp_path / "stat").write_text("cpu  100 0 100 800 0 0 0 0 0 0\n", encoding="utf-8")
    monkeypatch.setattr(machine, "PROC", tmp_path)
    state = {}
    result = machine.collect(THRESHOLDS, state)
    assert result["cpu"]["percent"] is None
    assert result["cpu"]["status"] == "unknown"


def test_cpu_second_call(tmp_path, monkeypatch):
    stat = tmp_path / "stat"
    stat.write_text("cpu  100 0 100 800 0 0 0 0 0 0\n", encoding="utf-8")
    monkeypatch.setattr(machine, "PROC", tmp_path)
    state = {}
    machine.collect(THRESHOLDS, state)
    stat.write_text("cpu  200 0 200 1600 0 0 0 0 0 0\n", encoding="utf-8")
    result = machine.collect(THRESHOLDS, state)
    assert result["cpu"]["percent"] == 20.0
    assert result["cpu"]["status"] == "ok"


def _meminfo(tmp_path, total, available):
    (tmp_path / "meminfo").write_text(
        f"MemTotal:       {total} kB\n"
        f"MemFree:        {total // 4} kB\n"
        f"MemAvailable:   {available} kB\n",
        encoding="utf-8",
    )


def test_ram_ok(tmp_path, monkeypatch):
    _meminfo(tmp_path, 949616, 400000)
    monkeypatch.setattr(machine, "PROC", tmp_path)
    result = machine.collect(THRESHOLDS)
    assert result["ram"]["total_mb"] == 927
    assert result["ram"]["status"] == "ok"


def test_ram_warn(tmp_path, monkeypatch):
    _meminfo(tmp_path, 949616, 200000)
    monkeypatch.setattr(machine, "PROC", tmp_path)
    result = machine.collect(THRESHOLDS)
    assert result["ram"]["status"] == "warn"


def test_ram_missing(tmp_path, monkeypatch):
    monkeypatch.setattr(machine, "PROC", tmp_path)
    result = machine.collect(THRESHOLDS)
    assert result["ram"]["status"] == "unknown"


def _swapinfo(tmp_path, total, free, swaps=""):
    (tmp_path / "meminfo").write_text(
        f"MemTotal:       949616 kB\n"
        f"MemAvailable:   400000 kB\n"
        f"SwapTotal:      {total} kB\n"
        f"SwapFree:       {free} kB\n",
        encoding="utf-8",
    )
    (tmp_path / "swaps").write_text(swaps, encoding="utf-8")


def test_swap_ok(tmp_path, monkeypatch):
    _swapinfo(
        tmp_path,
        926924,
        600000,
        "Filename\t\t\t\tType\t\tSize\t\tUsed\t\tPriority\n"
        "/dev/zram0                              partition\t905200\t319000\t100\n",
    )
    monkeypatch.setattr(machine, "PROC", tmp_path)
    result = machine.collect(THRESHOLDS)
    assert result["swap"]["type"] == "zram"
    assert result["swap"]["state"] == "aktiv"
    assert result["swap"]["status"] == "ok"


def test_swap_warn(tmp_path, monkeypatch):
    _swapinfo(tmp_path, 926924, 300000)
    monkeypatch.setattr(machine, "PROC", tmp_path)
    result = machine.collect(THRESHOLDS)
    assert result["swap"]["status"] == "warn"


def test_swap_missing(tmp_path, monkeypatch):
    monkeypatch.setattr(machine, "PROC", tmp_path)
    result = machine.collect(THRESHOLDS)
    assert result["swap"]["status"] == "unknown"


def test_system(tmp_path, monkeypatch):
    (tmp_path / "uptime").write_text("90061.5 1000.0\n", encoding="utf-8")
    (tmp_path / "stat").write_text(
        "cpu  1 2 3 4 5 6 7 8\nbtime 1700000000\n", encoding="utf-8"
    )
    (tmp_path / "meminfo").write_text("MemTotal: 949616 kB\n", encoding="utf-8")
    (tmp_path / "sys/kernel").mkdir(parents=True)
    (tmp_path / "sys/kernel/osrelease").write_text(
        "6.18.65+rpt-rpi-v8\n", encoding="utf-8"
    )
    (tmp_path / "device-tree").mkdir()
    (tmp_path / "device-tree/model").write_text(
        "Raspberry Pi 4 Model B Rev 1.5\x00", encoding="utf-8"
    )
    os_release = tmp_path / "os-release"
    os_release.write_text('PRETTY_NAME="Debian 13 (trixie)"\n', encoding="utf-8")

    monkeypatch.setattr(machine, "PROC", tmp_path)
    monkeypatch.setattr(machine, "OS_RELEASE", os_release)
    monkeypatch.setattr(machine.os, "cpu_count", lambda: 4)

    result = machine.collect(THRESHOLDS)
    system = result["system"]
    assert system["uptime"] == "1 Tag, 1 Stunde, 1 Minute"
    assert "November" in system["boot"]
    assert system["boot"] == "14. November 2023, 23:13 Uhr"
    assert system["kernel"] == "6.18.65+rpt-rpi-v8"
    assert system["os"] == "Debian 13 (trixie)"
    assert system["cores"] == 4
    assert system["ram_gb"] == 1
    assert system["hardware"] == "Raspberry Pi 4 Model B Rev 1.5 (4 Kerne, 1 GB RAM)"


def test_hardware_ok(monkeypatch):
    monkeypatch.setattr(machine, "_run", lambda cmd, timeout=5: (0, "throttled=0x0\n"))
    result = machine.collect(THRESHOLDS)
    assert result["hardware"]["status"] == "ok"


def test_hardware_warn(monkeypatch):
    monkeypatch.setattr(
        machine, "_run", lambda cmd, timeout=5: (0, "throttled=0x10000\n")
    )
    result = machine.collect(THRESHOLDS)
    assert result["hardware"]["undervoltage"] == "warn"
    assert result["hardware"]["status"] == "warn"


def test_hardware_critical(monkeypatch):
    monkeypatch.setattr(machine, "_run", lambda cmd, timeout=5: (0, "throttled=0x1\n"))
    result = machine.collect(THRESHOLDS)
    assert result["hardware"]["undervoltage"] == "critical"
    assert result["hardware"]["status"] == "critical"


def test_hardware_missing(monkeypatch):
    monkeypatch.setattr(machine, "_run", lambda cmd, timeout=5: (127, ""))
    result = machine.collect(THRESHOLDS)
    assert result["hardware"]["status"] == "unknown"


def test_network(tmp_path, monkeypatch):
    net = tmp_path / "class/net"
    (net / "eth0").mkdir(parents=True)
    (net / "eth0/address").write_text("dc:a6:32:00:00:01\n", encoding="utf-8")
    (net / "eth0/carrier").write_text("1\n", encoding="utf-8")
    (net / "wlan0").mkdir()

    def fake_run(cmd, timeout=5):
        if cmd[:2] == ["hostname", "-I"]:
            return 0, "192.168.178.100 2a02:908:1a66:ecc0::1 \n"
        if cmd[:2] == ["ip", "route"]:
            return 0, "default via 192.168.178.1 dev eth0\n"
        if cmd[:3] == ["ip", "-6", "addr"]:
            return (
                0,
                "    inet6 2a02:908:1a66:ecc0:da3a:ddff:fe91:f971/64 scope global\n",
            )
        if cmd[:3] == ["ip", "link", "show"]:
            if cmd[3] == "eth0":
                return 0, "2: eth0: <BROADCAST,MULTICAST,UP,LOWER_UP> mtu 1500\n"
            return 0, "3: wlan0: <BROADCAST,MULTICAST> mtu 1500\n"
        return 127, ""

    monkeypatch.setattr(machine, "SYS", tmp_path)
    monkeypatch.setattr(machine, "_run", fake_run)

    result = machine.collect(THRESHOLDS)
    network = result["network"]
    assert network["ipv4"] == "192.168.178.100"
    assert network["gateway"] == "192.168.178.1"
    assert network["ipv6"] == "2a02:908:1a66:ecc0:da3a:ddff:fe91:f971"
    assert network["mac"] == "dc:a6:32:00:00:01"
    assert network["eth0"] == "verbunden"
    assert network["wlan0"] == "deaktiviert"


def test_fan(tmp_path, monkeypatch):
    pwm = tmp_path / "class/pwm/pwmchip0/pwm0"
    pwm.mkdir(parents=True)
    (pwm / "period").write_text("40000\n", encoding="utf-8")
    (pwm / "duty_cycle").write_text("16000\n", encoding="utf-8")

    runtime = tmp_path / "run"
    runtime.mkdir()
    (runtime / "fan-rpm").write_text("1200\n", encoding="utf-8")

    monkeypatch.setattr(machine, "SYS", tmp_path)
    monkeypatch.setattr(machine, "RUNTIME", runtime)

    result = machine.collect(THRESHOLDS)
    fan = result["fan"]
    assert fan["pwm"] == 40
    assert fan["rpm"] == 1200
    assert fan["interval"] == 5
    assert fan["hysteresis"] == 3
    assert len(fan["curve"]) == 9
    assert fan["status"] == "ok"


def test_disk(tmp_path, monkeypatch):
    block = tmp_path / "class/block/mmcblk0/device"
    block.mkdir(parents=True)
    (block / "name").write_text("SD32G\n", encoding="utf-8")
    (block / "type").write_text("SD\n", encoding="utf-8")
    (block / "date").write_text("01/2024\n", encoding="utf-8")

    def fake_run(cmd, timeout=5):
        if cmd[:2] == ["df", "-P"]:
            return 0, (
                "Filesystem     1B-blocks       Used  Available Capacity Mounted on\n"
                "/dev/root    62390272000 30000000000 30000000000      50% /\n"
            )
        if cmd[:2] == ["findmnt", "-rn"]:
            return 0, "/dev/mmcblk0p2 ext4 rw,noatime\n"
        if cmd[:2] == ["readlink", "-f"]:
            return 0, "/dev/mmcblk0p2\n"
        if cmd[:2] == ["df", "-i"]:
            return 0, (
                "Filesystem      Inodes  IUsed   IFree IUse% Mounted on\n"
                "/dev/root      3907584 123456 3784128    4% /\n"
            )
        if cmd[:2] == ["lsblk", "-nro"]:
            return 0, "mmcblk0\n"
        return 127, ""

    monkeypatch.setattr(machine, "SYS", tmp_path)
    monkeypatch.setattr(machine, "_run", fake_run)

    result = machine.collect(THRESHOLDS)
    disk = result["disk"]
    assert disk["percent"] == 50
    assert disk["status"] == "ok"
    assert disk["fstype"] == "ext4"
    assert disk["mount_mode"] == "rw"
    assert disk["inode_percent"] == 4
    assert disk["inode_status"] == "ok"
    assert disk["sd_model"] == "SD32G"
    assert disk["sd_type"] == "SD"
    assert disk["sd_date"] == "01/2024"


def test_frequency(tmp_path, monkeypatch):
    cpufreq = tmp_path / "devices/system/cpu/cpu0/cpufreq"
    cpufreq.mkdir(parents=True)
    (cpufreq / "scaling_cur_freq").write_text("1500000\n", encoding="utf-8")
    (cpufreq / "scaling_min_freq").write_text("600000\n", encoding="utf-8")
    (cpufreq / "cpuinfo_max_freq").write_text("1800000\n", encoding="utf-8")
    (cpufreq / "scaling_governor").write_text("ondemand\n", encoding="utf-8")
    monkeypatch.setattr(machine, "SYS", tmp_path)
    monkeypatch.setattr(machine.os, "cpu_count", lambda: 1)
    state = {}
    result = machine._frequency(state)
    assert result["current_mhz"] == 1500
    assert result["min_mhz"] == 600
    assert result["max_mhz"] == 1800
    assert result["max_ghz"] == 1.8
    assert result["governor"] == "ondemand"
    assert result["avg_mhz"] is None


def test_frequency_average(tmp_path, monkeypatch):
    cpufreq = tmp_path / "devices/system/cpu/cpu0/cpufreq"
    cpufreq.mkdir(parents=True)
    (cpufreq / "scaling_cur_freq").write_text("1800000\n", encoding="utf-8")
    (cpufreq / "scaling_min_freq").write_text("600000\n", encoding="utf-8")
    (cpufreq / "cpuinfo_max_freq").write_text("1800000\n", encoding="utf-8")
    (cpufreq / "scaling_governor").write_text("ondemand\n", encoding="utf-8")
    stats = cpufreq / "stats"
    stats.mkdir()
    time_in_state = stats / "time_in_state"
    time_in_state.write_text("600000 1000\n1800000 1000\n", encoding="utf-8")
    monkeypatch.setattr(machine, "SYS", tmp_path)
    monkeypatch.setattr(machine.os, "cpu_count", lambda: 1)
    state = {}
    machine._frequency(state)
    time_in_state.write_text("600000 2000\n1800000 1000\n", encoding="utf-8")
    result = machine._frequency(state)
    assert result["avg_mhz"] == 600


def test_frequency_multi_core(tmp_path, monkeypatch):
    for cpu, freq in ((0, 600000), (1, 1800000)):
        cpufreq = tmp_path / f"devices/system/cpu/cpu{cpu}/cpufreq"
        cpufreq.mkdir(parents=True)
        (cpufreq / "scaling_cur_freq").write_text("1800000\n", encoding="utf-8")
        (cpufreq / "scaling_min_freq").write_text("600000\n", encoding="utf-8")
        (cpufreq / "cpuinfo_max_freq").write_text("1800000\n", encoding="utf-8")
        (cpufreq / "scaling_governor").write_text("ondemand\n", encoding="utf-8")
        stats = cpufreq / "stats"
        stats.mkdir()
        (stats / "time_in_state").write_text(f"{freq} 0\n", encoding="utf-8")
    monkeypatch.setattr(machine, "SYS", tmp_path)
    monkeypatch.setattr(machine.os, "cpu_count", lambda: 2)
    state = {}
    machine._frequency(state)
    for cpu, freq in ((0, 600000), (1, 1800000)):
        path = tmp_path / f"devices/system/cpu/cpu{cpu}/cpufreq/stats/time_in_state"
        path.write_text(f"{freq} 1000\n", encoding="utf-8")
    result = machine._frequency(state)
    assert result["avg_mhz"] == 1200


def test_diskio(tmp_path, monkeypatch):
    stat = tmp_path / "diskstats"
    stat.write_text(
        "   8       0 sda 1 2 3 4 5 6 7 8 9 10 11\n"
        " 179       0 mmcblk0 100 0 2048 0 50 0 4096 0 0 0 0\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(machine, "PROC", tmp_path)
    times = iter([1000.0, 1002.0])
    monkeypatch.setattr(machine.time, "monotonic", lambda: next(times))
    state = {}
    machine._diskio(state)
    stat.write_text(
        "   8       0 sda 1 2 3 4 5 6 7 8 9 10 11\n"
        " 179       0 mmcblk0 100 0 4096 0 50 0 8192 0 0 0 0\n",
        encoding="utf-8",
    )
    result = machine._diskio(state)
    assert result["read_mb"] == 2.0
    assert result["read_rate"] == 0.5
    assert result["write_rate"] == 1.0


def test_netdev(tmp_path, monkeypatch):
    (tmp_path / "net").mkdir()
    dev = tmp_path / "net/dev"
    dev.write_text(
        "Inter-|   Receive                                                |  Transmit\n"
        " face |bytes    packets errs drop fifo frame compressed multicast"
        "|bytes    packets errs drop fifo colls carrier compressed\n"
        "    lo: 1000 10 0 0 0 0 0 0 1000 10 0 0 0 0 0 0\n"
        "  eth0: 2097152 100 0 0 0 0 0 0 1048576 50 0 0 0 0 0 0\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(machine, "PROC", tmp_path)
    times = iter([1000.0, 1002.0])
    monkeypatch.setattr(machine.time, "monotonic", lambda: next(times))
    state = {}
    machine._netdev(state)
    dev.write_text(
        "Inter-|   Receive                                                |  Transmit\n"
        " face |bytes    packets errs drop fifo frame compressed multicast"
        "|bytes    packets errs drop fifo colls carrier compressed\n"
        "    lo: 1000 10 0 0 0 0 0 0 1000 10 0 0 0 0 0 0\n"
        "  eth0: 4194304 200 0 0 0 0 0 0 2097152 100 0 0 0 0 0 0\n",
        encoding="utf-8",
    )
    result = machine._netdev(state)
    assert result["rx_mb"] == 4.0
    assert result["rx_rate"] == 1024.0
    assert result["tx_rate"] == 512.0


def test_journal(monkeypatch):
    def fake_run(cmd, timeout=5):
        if "--disk-usage" in cmd:
            return (
                0,
                "Archived and active journals take up 12.3M in the file system.\n",
            )
        return (
            0,
            "IDX BOOT ID                          FIRST ENTRY"
            "                 LAST ENTRY\n"
            " -1 abc Tue 2026-12-15 04:02:26 CET Wed 2026-12-16 01:10:48 CET\n"
            "  0 def Wed 2026-12-16 01:10:50 CET Sat 2026-12-19 02:04:54 CET\n",
        )

    monkeypatch.setattr(machine, "_run", fake_run)
    state = {}
    result = machine._journal(state)
    assert result["size_mb"] == 12.3
    assert result["days"] is not None


def test_journal_cache(monkeypatch):
    calls = []

    def fake_run(cmd, timeout=5):
        calls.append(cmd)
        return 0, "Archived and active journals take up 12.3M in the file system.\n"

    monkeypatch.setattr(machine, "_run", fake_run)
    state = {}
    machine._journal(state)
    machine._journal(state)
    assert len(calls) == 2


def test_backups(monkeypatch):
    def fake_run(cmd, timeout=5):
        if "backups_loggerpi-otterpi" in cmd[1]:
            return 0, "1700000000.0 69664743 batches_2026-12-17.sql\n"
        return 127, ""

    monkeypatch.setattr(machine, "_run", fake_run)
    state = {}
    result = machine._backups(state)
    assert result["LoggerPi"]["file"] == "batches_2026-12-17.sql"
    assert result["LoggerPi"]["age_hours"] is not None
    assert result["LoggerPi"]["size_mb"] == 66.4
    assert result["SmartHome"]["file"] is None


def test_backups_cache(monkeypatch):
    calls = []

    def fake_run(cmd, timeout=5):
        calls.append(cmd)
        return 127, ""

    monkeypatch.setattr(machine, "_run", fake_run)
    state = {}
    machine._backups(state)
    machine._backups(state)
    assert len(calls) == 3


def test_service_memory(monkeypatch):
    def fake_run(cmd, timeout=5):
        return 0, (
            "MemoryCurrent=5242880\n"
            "MemoryPeak=8388608\n"
            "MemorySwapCurrent=0\n"
            "Id=nginx.service\n"
            "\n"
            "MemoryCurrent=18034688\n"
            "MemoryPeak=75317248\n"
            "MemorySwapCurrent=19763200\n"
            "Id=otterpi-blast.service\n"
        )

    monkeypatch.setattr(machine, "_run", fake_run)
    result = machine.service_memory(["nginx.service", "otterpi-blast.service"])
    assert result["nginx.service"]["current_mb"] == 5.0
    assert result["nginx.service"]["peak_mb"] == 8.0
    assert result["otterpi-blast.service"]["current_mb"] == 17.2
    assert result["otterpi-blast.service"]["peak_mb"] == 71.8
    assert result["otterpi-blast.service"]["swap_mb"] == 18.8


def test_service_uptime(tmp_path, monkeypatch):
    (tmp_path / "uptime").write_text("90000.0 1000.0\n", encoding="utf-8")

    def fake_run(cmd, timeout=5):
        return 0, (
            "Id=nginx.service\n"
            "ActiveEnterTimestamp=Thu 2026-12-17 03:30:00 CET\n"
            "ActiveEnterTimestampMonotonic=86400000000\n"
            "\n"
            "Id=otterpi-blast.service\n"
            "ActiveEnterTimestamp=\n"
            "ActiveEnterTimestampMonotonic=0\n"
        )

    monkeypatch.setattr(machine, "PROC", tmp_path)
    monkeypatch.setattr(machine, "_run", fake_run)
    result = machine.service_uptime(["nginx.service", "otterpi-blast.service"])
    assert result["nginx.service"]["hours"] == 1.0
    assert result["nginx.service"]["since"] == "Thu 2026-12-17 03:30:00 CET"
    assert result["otterpi-blast.service"]["hours"] is None


def test_blocks():
    out = "MemoryCurrent=1\nId=a.service\n\nId=b.service\nMemoryCurrent=2\n"
    blocks = machine._blocks(out)
    assert len(blocks) == 2
    assert blocks[0]["Id"] == "a.service"
    assert blocks[0]["MemoryCurrent"] == "1"
    assert blocks[1]["Id"] == "b.service"
    assert blocks[1]["MemoryCurrent"] == "2"


def test_time_sync(monkeypatch):
    monkeypatch.setattr(
        machine,
        "_run",
        lambda cmd, timeout=5: (0, "NTPSynchronized=yes\n"),
    )
    assert machine._time_sync()["synced"] is True


def test_time_sync_missing(monkeypatch):
    monkeypatch.setattr(machine, "_run", lambda cmd, timeout=5: (127, ""))
    assert machine._time_sync()["synced"] is None


def test_failed_units(monkeypatch):
    monkeypatch.setattr(
        machine,
        "_run",
        lambda cmd, timeout=5: (0, "foo.service loaded failed failed\n"),
    )
    result = machine._failed_units()
    assert result["count"] == 1
    assert result["units"] == ["foo.service"]


def test_failed_units_none(monkeypatch):
    monkeypatch.setattr(machine, "_run", lambda cmd, timeout=5: (0, ""))
    result = machine._failed_units()
    assert result["count"] == 0
    assert result["units"] == []


def test_kernel_errors(monkeypatch):
    monkeypatch.setattr(
        machine,
        "_run",
        lambda cmd, timeout=5: (0, "[123.456] usb 1-1: error -110\n"),
    )
    result = machine._kernel_errors()
    assert result["count"] == 1
    assert result["last"] == "[123.456] usb 1-1: error -110"


def test_kernel_errors_none(monkeypatch):
    monkeypatch.setattr(machine, "_run", lambda cmd, timeout=5: (0, ""))
    result = machine._kernel_errors()
    assert result["count"] == 0
    assert result["last"] is None


def test_kernel_errors_ignore(monkeypatch):
    monkeypatch.setattr(
        machine,
        "_run",
        lambda cmd, timeout=5: (
            0,
            "CIFS: VFS: bogus file nlink value 0\nusb 1-1: error -110\n",
        ),
    )
    result = machine._kernel_errors()
    assert result["count"] == 1
    assert result["last"] == "usb 1-1: error -110"


def test_mmc_errors(monkeypatch):
    monkeypatch.setattr(
        machine,
        "_run",
        lambda cmd, timeout=5: (0, "[123.456] mmc0: error -110\n"),
    )
    result = machine._mmc_errors()
    assert result["count"] == 1
    assert result["last"] == "[123.456] mmc0: error -110"


def test_mmc_errors_none(monkeypatch):
    monkeypatch.setattr(machine, "_run", lambda cmd, timeout=5: (0, ""))
    result = machine._mmc_errors()
    assert result["count"] == 0
    assert result["last"] is None


def test_desktop_memory(monkeypatch):
    def fake_run(cmd, timeout=5):
        return 0, "MemoryCurrent=212336640\nMemoryPeak=268435456\n"

    monkeypatch.setattr(machine, "_run", fake_run)
    result = machine._desktop_memory()
    assert result["current_mb"] == 202.5
    assert result["peak_mb"] == 256.0
