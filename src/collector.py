"""Read and summarize the IPv4 routing table from the R1 lab router."""

import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parents[1]
COMMAND = ["docker", "compose", "exec", "-T", "r1", "vtysh", "-c", "show ip route json"]
TIMEOUT_SECONDS = 10


def collect_route_json():
    """Run the read-only FRR command from the project directory."""
    result = subprocess.run(
        COMMAND,
        cwd=PROJECT_DIR,
        capture_output=True,
        text=True,
        timeout=TIMEOUT_SECONDS,
        check=True,
    )
    return result.stdout


def parse_routes(output):
    """Flatten FRR's prefix-to-entries mapping into one row per entry."""
    table = json.loads(output)
    if not isinstance(table, dict):
        raise ValueError("Expected a JSON object keyed by route prefix.")

    routes = []
    for prefix, entries in table.items():
        if not isinstance(entries, list):
            raise ValueError(f"Expected a list of route entries for {prefix}.")

        for entry in entries:
            if not isinstance(entry, dict):
                raise ValueError(f"Expected a route object for {prefix}.")

            nexthops = entry.get("nexthops", [])
            if not isinstance(nexthops, list) or any(
                not isinstance(hop, dict) for hop in nexthops
            ):
                raise ValueError(f"Expected a list of nexthop objects for {prefix}.")

            routes.append({
                "prefix": prefix,
                "protocol": entry.get("protocol") or "unknown",
                "distance": entry.get("distance"),
                "metric": entry.get("metric"),
                "vrf": entry.get("vrfName") or entry.get("vrfId"),
                "nexthops": nexthops,
                "uptime": entry.get("uptime"),
                "selected": entry.get("selected") is True,
                "installed": entry.get("installed") is True,
            })

    return routes


def nexthop_type(hop):
    """Classify a nexthop using FRR's flags in priority order."""
    for flag, label in (
        ("blackhole", "blackhole"),
        ("unreachable", "unreachable"),
        ("directlyConnected", "directly connected"),
    ):
        if hop.get(flag) is True:
            return label
    return "conventional"


def print_nexthops(nexthops):
    """Show each nexthop and distinguish missing attributes from false flags."""
    if not nexthops:
        print("    Nexthops: -")
        return

    print("    Nexthops:")
    for number, hop in enumerate(nexthops, start=1):
        attributes = []
        for label, field in (
            ("IP", "ip"),
            ("Interface", "interfaceName"),
            ("Weight", "weight"),
            ("Active", "active"),
            ("FIB", "fib"),
        ):
            value = hop.get(field)
            if isinstance(value, bool):
                value = "yes" if value else "no"
            attributes.append(f"{label}: {value if value is not None else '-'}")

        print(f"      {number}. {nexthop_type(hop)} ({', '.join(attributes)})")


def print_report(routes):
    """Print totals and the details of each FRR route entry."""
    protocols = Counter(route["protocol"] for route in routes)
    print("R1 IPv4 routing table")
    print(f"Unique prefixes: {len({route['prefix'] for route in routes})}")
    print(f"Route entries: {len(routes)}")
    print(f"Selected entries: {sum(route['selected'] for route in routes)}")
    print(f"Installed entries (FRR): {sum(route['installed'] for route in routes)}")

    if not routes:
        print("\nThe routing table is empty.")
        return

    print("\nEntries by protocol")
    for protocol, count in sorted(protocols.items()):
        print(f"  {protocol}: {count}")

    print("\nRoute details")
    for route in routes:
        print(f"  {route['prefix']} [{route['protocol']}]")
        for label, field in (
            ("Administrative distance", "distance"),
            ("Metric", "metric"),
            ("VRF", "vrf"),
            ("Uptime", "uptime"),
        ):
            value = route[field]
            print(f"    {label}: {value if value is not None else '-'}")
        print_nexthops(route["nexthops"])
        print(f"    Selected: {'yes' if route['selected'] else 'no'}")
        print(f"    Installed (FRR): {'yes' if route['installed'] else 'no'}")


def main():
    try:
        routes = parse_routes(collect_route_json())
    except subprocess.TimeoutExpired:
        error = f"Docker command timed out after {TIMEOUT_SECONDS} seconds."
    except subprocess.CalledProcessError as exc:
        details = (exc.stderr or exc.stdout or "").strip()
        error = f"Docker command failed (exit {exc.returncode})."
        if details:
            error = f"{error} {details}"
    except OSError as exc:
        error = f"Could not run the Docker command: {exc}"
    except json.JSONDecodeError as exc:
        error = f"Invalid FRR JSON (line {exc.lineno}, column {exc.colno}): {exc.msg}."
    except ValueError as exc:
        error = f"Unexpected FRR route data: {exc}"
    else:
        print_report(routes)
        return 0

    print(f"Error: {error}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
