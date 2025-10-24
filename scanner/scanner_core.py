import socket

# Explanations for common ports
PORT_EXPLANATIONS = {
    21: "FTP - Used for transferring files between computers.",
    22: "SSH - Secure remote login protocol.",
    23: "Telnet - Unsecured remote login (avoid using).",
    25: "SMTP - Used for sending emails.",
    53: "DNS - Resolves domain names to IP addresses.",
    80: "HTTP - Standard web traffic port.",
    110: "POP3 - Email retrieval.",
    143: "IMAP - Modern email retrieval.",
    443: "HTTPS - Secure web traffic port.",
    3306: "MySQL Database server port.",
    3389: "RDP - Remote Desktop Protocol.",
    8080: "Alternative HTTP port, often used for testing servers."
}

# Predefined vulnerability scenarios for the game
VULNERABILITY_SCENARIOS = {
    21: {
        "status": "Dangerous",
        "score": 30,
        "vulnerabilities": [
            {
                "name": "Unencrypted FTP",
                "remediation_steps": [
                    "Disable FTP if not needed.",
                    "Use FTPS (FTP over SSL/TLS) to encrypt traffic.",
                    "Enforce strong password policies for FTP users."
                ]
            }
        ]
    },
    23: {
        "status": "Critical",
        "score": 50,
        "vulnerabilities": [
            {
                "name": "Unencrypted Telnet",
                "remediation_steps": [
                    "Disable Telnet immediately.",
                    "Use SSH (port 22) for secure remote access.",
                    "Block port 23 on the firewall."
                ]
            }
        ]
    },
    80: {
        "status": "Middle",
        "score": 15,
        "vulnerabilities": [
            {
                "name": "Unencrypted HTTP",
                "remediation_steps": [
                    "Implement HTTPS (port 443) to encrypt web traffic.",
                    "Redirect all HTTP traffic to HTTPS.",
                    "Enable HTTP Strict Transport Security (HSTS)."
                ]
            }
        ]
    },
    3306: {
        "status": "Dangerous",
        "score": 40,
        "vulnerabilities": [
            {
                "name": "Exposed MySQL Database",
                "remediation_steps": [
                    "Restrict access to the database to trusted IPs using a firewall.",
                    "Do not expose the database directly to the internet.",
                    "Use strong, unique passwords for all database users."
                ]
            }
        ]
    }
}

def get_vulnerability_scenario(port):
    """Return a vulnerability scenario for a given port."""
    return VULNERABILITY_SCENARIOS.get(port)

def scan_port(target, port, timeout=1.0):
    """Try connecting to a port; return True if open, else False."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(timeout)
            result = s.connect_ex((target, port))
            return result == 0
    except Exception:
        return False

def explain_port(port):
    """Return a friendly explanation for the given port."""
    return PORT_EXPLANATIONS.get(port, "Unknown port — could be used by a custom or private service.")

def process_discovered_ports(open_ports):
    """Process a list of open ports and return structured data."""
    results = []
    for port in open_ports:
        scenario = get_vulnerability_scenario(port)
        if scenario:
            results.append({
                "port": port,
                "status": scenario["status"],
                "score": scenario["score"],
                "explanation": explain_port(port),
                "vulnerabilities": scenario["vulnerabilities"]
            })
        else:
            results.append({
                "port": port,
                "status": "Good",
                "score": 0,
                "explanation": explain_port(port),
                "vulnerabilities": []
            })
    return results