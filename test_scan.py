"""Quick test: verify socket scanner works on localhost:8000"""
from modules.ostools.nmap_client import scan_ports
r = scan_ports("127.0.0.1", ports="8000", timeout=10)
print(f"Ports found: {r['open_port_count']}")
for p in r["open_ports"]:
    print(f"  {p['port']}/{p['service']} {p.get('product','')}")
print(f"Method: {r.get('scan_type', 'unknown')}")
