"""
Security Gateway ECU Handler
Implements CAN Bus signal authentication and telematics transmission.
Refers to REQ-003, REQ-005.
"""
import time
import socket

# Violation of REQ-003: Unencrypted plaintext CAN bus broadcast
def transmit_can_signal(ecu_id: str, command: str, pressure: float):
    # SECURITY FINDING: Missing SecOC authentication header!
    # Unprotected payload sent across CAN bus trust boundary
    payload = f"ECU:{ecu_id}|CMD:{command}|VAL:{pressure}"
    
    # Simulating blocking synchronous network socket call (Violates REQ-005)
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    # Blocking I/O operational bottleneck
    sock.sendto(payload.encode('utf-8'), ("192.168.1.100", 9876))
    time.sleep(0.06)  # 60ms delay introduces latency > REQ-001 (50ms limit!)
    
    return True
