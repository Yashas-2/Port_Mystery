import json
import socket
from openai import OpenAI, APIConnectionError, AuthenticationError, RateLimitError
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from django.contrib import messages
from django.http import JsonResponse, HttpResponse
from .models import Badge, ScanHistory, UserGameProfile
from accounts.models import UserSettings
from .scanner_core import scan_port, PORT_EXPLANATIONS, VULNERABILITY_SCENARIOS, explain_port

@login_required
def home(request):
    return render(request, "scanner/home.html")

@login_required
def scanner_page(request):
    return render(request, "scanner/scanner_page.html")

@login_required
def mystery_arena(request):
    return render(request, "scanner/mystery_arena.html")

@login_required
def packet_sniper(request):
    return render(request, "scanner/packet_sniper.html")

@login_required
@require_POST
def api_scan(request):
    # For AJAX requests, if the user is not authenticated, return a JSON error.
    if not request.user.is_authenticated:
        return JsonResponse({"error": "Authentication required. Please log in again."}, status=401)

    try:
        data = json.loads(request.body)
        target = data.get("target")
        if not target:
            return JsonResponse({"error": "Target not provided"}, status=400)

        # Resolve the hostname to an IP address before starting the scan loop
        try:
            ip_address = socket.gethostbyname(target)
        except socket.gaierror:
            return JsonResponse({{"error": f"Could not resolve hostname: {target}. Please check the name and try again."}}, status=400)

        common_ports = list(PORT_EXPLANATIONS.keys())
        results = []

        for port in common_ports:
            if scan_port(ip_address, port):
                scenario = VULNERABILITY_SCENARIOS.get(port)
                if scenario:
                    # Port is open and has a defined vulnerability scenario
                    results.append({
                        "port": port,
                        "service": PORT_EXPLANATIONS.get(port, 'Unknown').split(' - ')[0],
                        "risk": scenario["status"],
                        "explain": explain_port(port),
                        "status": "Open",
                        # Ensure we safely access the fix, providing a default if not present
                        "fix": scenario["vulnerabilities"][0]["remediation_steps"][0]
                    })
                else:
                    # Port is open but not in vulnerability scenarios
                    results.append({
                        "port": port,
                        "service": PORT_EXPLANATIONS.get(port, 'Unknown').split(' - ')[0],
                        "risk": "Low",
                        "explain": explain_port(port),
                        "status": "Open",
                        "fix": "Ensure service is needed and properly configured."
                    })
        
        # Save the scan results to the history
        if request.user.is_authenticated:
            ScanHistory.objects.create(
                user=request.user,
                target=target,
                results_json=results
            )
        
        return JsonResponse(results, safe=False)

    except json.JSONDecodeError:
        return JsonResponse({"error": "Invalid JSON"}, status=400)
    except socket.gaierror:
        return JsonResponse({"error": f"Could not resolve hostname: {target}. Please check the name and try again."}, status=400)
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=500)


@login_required
def profile(request):
    # Fetch the user's game profile, or None if it doesn't exist
    try:
        game_profile = request.user.game_profile
    except UserGameProfile.DoesNotExist:
        game_profile = None

    if request.method == 'POST':
        # Handle the profile picture update
        user_settings = request.user.settings
        user_settings.profile_picture = request.FILES.get('profile_picture')
        user_settings.save()
        messages.success(request, 'Profile picture updated successfully!')
        return redirect('scanner:profile')

    badges = request.user.badges.all()
    scans = ScanHistory.objects.filter(user=request.user).order_by("-date")[:10]
    return render(request, "scanner/profile.html", {"badges": badges, "scans": scans, "game_profile": game_profile})

@login_required
def chatbot(request):
    return render(request, "scanner/chatbot.html")

@login_required
@require_POST
def api_chat(request):
    predefined_answers = {
        "hi": "Hello! How can I assist you with port scanning today?",
        "hello": "Hi there! What would you like to know about port scanning?",
        "what is port scanning?": "Port scanning is a technique used to identify open ports and services available on a networked device. It helps in assessing the security of the device by revealing potential vulnerabilities.",
        "what is a port?": "A port is a virtual point where network connections start and end. Think of it as a numbered door on a house, where each door is for a specific service.",
        "what is a port scan?": "A port scan is a method for determining which ports on a network are open. It's like checking all the doors on a house to see which ones are unlocked.",
        "are open ports bad?": "Not necessarily. Some ports need to be open for legitimate services to run, like web servers (port 80/443) or email (port 25/587). However, unnecessary open ports can be a security risk, as they can be exploited by attackers.",
        "how can i secure my ports?": "You can secure your ports by using a firewall to block unused ports, ensuring that services running on open ports are securely configured and up-to-date, and regularly monitoring for suspicious activity.",
        "what is the difference between tcp and udp?": "TCP (Transmission Control Protocol) is a connection-oriented protocol that ensures reliable data transfer. UDP (User Datagram Protocol) is a connectionless protocol that is faster but less reliable. Think of TCP as a registered letter and UDP as a postcard.",
    "port 20?": "Port 20 is used for FTP data transfer, allowing files to be sent between client and server during an active FTP session.",
    "port 21?": "Port 21 is the control port for FTP (File Transfer Protocol), used to send commands between client and server.",
    "port 22?": "Port 22 is typically used for Secure Shell (SSH), which provides a secure way to access a computer over an unsecured network. It's often used for remote administration, file transfers, and tunneling other applications.",
    "port 23?": "Port 23 is used for Telnet, a protocol that allows remote login to a computer. It sends data in plaintext, so it’s insecure and mostly replaced by SSH.",
    "port 25?": "Port 25 is used by SMTP (Simple Mail Transfer Protocol) for sending emails between mail servers.",
    "port 53?": "Port 53 is used by DNS (Domain Name System) for translating domain names to IP addresses.",
    "port 67?": "Port 67 is used by DHCP (Dynamic Host Configuration Protocol) servers to assign IP addresses to clients.",
    "port 68?": "Port 68 is used by DHCP clients to receive configuration data from the server.",
    "port 80?": "Port 80 is used by HTTP (Hypertext Transfer Protocol) for web traffic, serving unencrypted web pages.",
    "port 110?": "Port 110 is used by POP3 (Post Office Protocol v3) for retrieving emails from a mail server.",
    "port 143?": "Port 143 is used by IMAP (Internet Message Access Protocol) for accessing and managing email messages on a server.",
    "port 161?": "Port 161 is used by SNMP (Simple Network Management Protocol) for monitoring and managing network devices.",
    "port 162?": "Port 162 is used by SNMP Trap messages to send alerts from network devices to a management system.",
    "port 389?": "Port 389 is used by LDAP (Lightweight Directory Access Protocol) for accessing and maintaining distributed directory information services.",
    "port 443?": "Port 443 is used by HTTPS (HTTP Secure) for encrypted web traffic using SSL/TLS.",
    "port 465?": "Port 465 is used for secure SMTP over SSL (SMTPS), providing encrypted email transmission.",
    "port 514?": "Port 514 is used by Syslog for sending system log messages over a network.",
    "port 587?": "Port 587 is the default port for email submission using SMTP with TLS encryption.",
    "port 993?": "Port 993 is used by IMAPS (IMAP Secure) for accessing emails securely over SSL/TLS.",
    "port 995?": "Port 995 is used by POP3S (POP3 Secure) for securely retrieving emails using SSL/TLS.",
    "port 3306?": "Port 3306 is used by MySQL database servers for communication between clients and databases.",
    "port 3389?": "Port 3389 is used by RDP (Remote Desktop Protocol) for remote access to Windows systems.",
    "port 5432?": "Port 5432 is used by PostgreSQL database servers for client connections.",
        "port 8080?": "Port 8080 is commonly used as an alternative HTTP port, often for web proxies or development servers.",
            "what are some common ports and their services?": "Some common ports include 20/21 for FTP (File Transfer Protocol), 22 for SSH (Secure Shell), 25 for SMTP (Simple Mail Transfer Protocol), 53 for DNS (Domain Name System), 80 for HTTP (Hypertext Transfer Protocol), 110 for POP3 (Post Office Protocol v3), 143 for IMAP (Internet Message Access Protocol), and 443 for HTTPS (HTTP Secure).",
        "what is the difference between a firewall and an antivirus?": "A firewall is a network security system that monitors and controls incoming and outgoing network traffic based on predetermined security rules. An antivirus is a software used to prevent, detect, and remove malicious software (malware). A firewall protects the network, while an antivirus protects the device.",
        "what is a vulnerability?": "A vulnerability is a weakness in a system that can be exploited by a malicious actor to perform unauthorized actions. This could be a bug in the code, a misconfiguration, or a lack of security controls.",
        "what is malware?": "Malware, short for malicious software, is any software intentionally designed to cause damage to a computer, server, client, or computer network. Examples include viruses, worms, trojan horses, ransomware, and spyware.",
        "what is phishing?": "Phishing is a type of social engineering attack where an attacker sends a fraudulent message designed to trick a human victim into revealing sensitive information to the attacker or to deploy malicious software on the victim's infrastructure like ransomware.",
        "what is a ddos attack?": "A Distributed Denial-of-Service (DDoS) attack is a malicious attempt to disrupt normal traffic of a targeted server, service or network by overwhelming the target or its surrounding infrastructure with a flood of Internet traffic.",
        "what is the three-way handshake in tcp?": "The TCP three-way handshake is a process used to establish a connection between a client and a server. It involves three steps: the client sends a SYN (synchronize) packet, the server responds with a SYN-ACK (synchronize-acknowledge) packet, and the client replies with an ACK (acknowledge) packet.",
        "what is the purpose of dns?": "DNS (Domain Name System) is the internet's phonebook. It translates human-readable domain names (like www.google.com) into machine-readable IP addresses (like 172.217.10.142).",
        "what is the difference between http and https?": "HTTP (Hypertext Transfer Protocol) is the standard protocol for transferring data over the web. HTTPS (HTTP Secure) is the secure version of HTTP, which encrypts the data exchanged between the user and the site, protecting it from eavesdropping and tampering."
    }

    try:
        data = json.loads(request.body)
        message = data.get("message", "").lower().strip()

        if message in predefined_answers:
            return JsonResponse({"reply": predefined_answers[message]})

        try:
            user_settings = UserSettings.objects.get(user=request.user)
            api_key = user_settings.openai_api_key
        except UserSettings.DoesNotExist:
            api_key = None

        if not api_key:
            return JsonResponse({"reply": "OpenAI API key not found. Please add it in the settings to use the chatbot for advanced questions."})

        client = OpenAI(api_key=api_key)

        completion = client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[
                {"role": "system", "content": "You are a cybersecurity assistant specialized in port scanning named Porty. You are helping a user understand the results of a port scan. Be concise and helpful."},
                {"role": "user", "content": message}
            ]
        )
        reply = completion.choices[0].message.content
        return JsonResponse({"reply": reply})

    except json.JSONDecodeError:
        return JsonResponse({"error": "Invalid JSON"}, status=400)
    except APIConnectionError:
        return JsonResponse({"error": "Could not connect to the chat service. Please check your network connection."}, status=503)
    except AuthenticationError:
        return JsonResponse({"error": "Authentication failed. Please check if your API key is correct and valid."}, status=401)
    except RateLimitError:
        return JsonResponse({"error": "Interact Correctly for better and Valid Answer."}, status=429)
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=500)

@login_required
@require_POST
def save_score(request):
    try:
        data = json.loads(request.body)
        game_name = data.get("game")
        score = data.get("score")
        dangerous_hits = data.get("dangerous_hits", 0) # Specific to Packet Sniper
        time_survived = data.get("time_survived", 0) # Specific to Packet Sniper
        user = request.user

        if game_name is None or score is None:
            return JsonResponse({"error": "Missing game name or score"}, status=400)

        game_profile, created = UserGameProfile.objects.get_or_create(user=user)
        unlocked_badges = []

        # --- Packet Sniper Specific Logic ---
        if game_name == 'bubble_pop':
            if score > game_profile.packet_sniper_highscore:
                game_profile.packet_sniper_highscore = score

            # Badges for Packet Sniper
            if score >= 100:
                badge = Badge.objects.get(name="Treasure Hunter")
                if badge not in user.badges.all():
                    badge.users.add(user)
                    unlocked_badges.append(badge.name)
            if dangerous_hits >= 50: # Now correctly received from frontend
                badge = Badge.objects.get(name="Elite Warrior")
                if badge not in user.badges.all():
                    badge.users.add(user)
                    unlocked_badges.append(badge.name)
            if time_survived >= 60: # Award for surviving the full 60 seconds
                badge = Badge.objects.get(name="1st Quester")
                if badge not in user.badges.all():
                    badge.users.add(user)
                    unlocked_badges.append(badge.name)

        game_profile.save()
        return JsonResponse({"status": "success", "unlocked_badges": unlocked_badges})
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=500)

@login_required
def history(request):
    scans = ScanHistory.objects.filter(user=request.user).order_by('-date')
    return render(request, 'scanner/history.html', {'scans': scans})

@login_required
def scan_detail(request, scan_id):
    scan = get_object_or_404(ScanHistory, pk=scan_id, user=request.user)
    context = {
        'scan': scan,
        'results': scan.get_results()
    }
    return render(request, 'scanner/scan_detail.html', context)

@login_required
def about(request):
    return render(request, 'scanner/about.html')

@login_required
def network_info_view(request):
    """
    Gathers and displays network interface information using psutil.
    """
    network_interfaces = []
    error_message = ""
    try:
        import psutil
        stats = psutil.net_if_addrs()
        for interface_name, interface_addresses in stats.items():
            for addr in interface_addresses:
                if addr.family == socket.AF_INET:
                    network_interfaces.append(
                        {
                            'name': interface_name,
                            'ip_address': addr.address,
                            'netmask': addr.netmask,
                        }
                    )
    except Exception as e:
        error_message = (
            f"Could not load network interfaces. Error: {e}. "
            "Please ensure 'psutil' is installed (`pip install psutil`)."
        )

    context = {'network_interfaces': network_interfaces, 'error_message': error_message}
    return render(request, 'scanner/network_info.html', context)

@login_required
def tips(request):
    return render(request, 'scanner/tips.html')

@login_required
def contact(request):
    return render(request, 'scanner/contact.html')

import csv
from reportlab.pdfgen import canvas
from reportlab.lib.units import inch
from reportlab.lib.pagesizes import letter

@login_required
def report(request, scan_id):
    scan = get_object_or_404(ScanHistory, pk=scan_id, user=request.user)
    results = scan.get_results()
    
    format_type = request.GET.get('format')

    if format_type == 'pdf':
        response = HttpResponse(content_type='application/pdf')
        response['Content-Disposition'] = f'attachment; filename="scan_report_{scan.id}.pdf"'

        p = canvas.Canvas(response, pagesize=letter)
        width, height = letter

        p.setFont("Helvetica-Bold", 16)
        p.drawString(inch, height - inch, "PortMystery Scan Report")

        p.setFont("Helvetica", 12)
        p.drawString(inch, height - 1.5 * inch, f"Target: {scan.target}")
        p.drawString(inch, height - 1.75 * inch, f"Date: {scan.date.strftime('%d %b %Y')}")

        p.line(inch, height - 2 * inch, width - inch, height - 2 * inch)

        y = height - 2.25 * inch
        for result in results:
            # Check if we need to start a new page
            if y < inch:
                p.showPage()
                p.setFont("Helvetica-Bold", 16) # Redraw header on new page
                p.drawString(inch, height - inch, "PortMystery Scan Report (cont.)")
                y = height - inch

            p.setFont("Helvetica-Bold", 11)
            risk = result.get('risk', 'N/A')
            service = result.get('service', 'Unknown')
            line1 = f"Port {result.get('port')}: {service} - {risk} Risk"
            p.drawString(inch, y, line1)
            y -= 0.25 * inch

            if risk != 'Low' and result.get('fix'):
                p.setFont("Helvetica", 10)
                p.drawString(inch, y, f"Fix: {result.get('fix')}")
                y -= 0.25 * inch
            
            p.line(inch, y, width - inch, y)
            y -= 0.25 * inch

        p.showPage()
        p.save()

        return response

    if format_type == 'csv':
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = f'attachment; filename="scan_report_{scan.id}.csv"'

        writer = csv.writer(response)
        writer.writerow(['Port', 'Service', 'Risk', 'Fix'])

        for result in results:
            writer.writerow([result.get('port'), result.get('service'), result.get('risk'), result.get('fix')])

        return response

    context = {
        'target': scan.target,
        'scan_date': scan.date.strftime('%d %b %Y'),
        'results': results,
        'scan_id': scan_id
    }
    return render(request, 'scanner/report.html', context)