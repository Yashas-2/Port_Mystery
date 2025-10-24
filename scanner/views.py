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
    try:
        data = json.loads(request.body)
        target = data.get("target")
        if not target:
            return JsonResponse({"error": "Target not provided"}, status=400)

        common_ports = list(PORT_EXPLANATIONS.keys())
        results = []

        for port in common_ports:
            if scan_port(target, port):
                scenario = VULNERABILITY_SCENARIOS.get(port)
                if scenario:
                    results.append({
                        "port": port,
                        "open": True,
                        "service": PORT_EXPLANATIONS.get(port, 'Unknown').split(' - ')[0],
                        "risk": scenario["status"],
                        "explain": explain_port(port),
                        "remediation": scenario["vulnerabilities"][0]["remediation_steps"],
                        "status": "Open",
                        "fix": scenario["vulnerabilities"][0]["remediation_steps"][0]
                    })
                else:
                    # Port is open but not in vulnerability scenarios
                    results.append({
                        "port": port,
                        "open": True,
                        "service": PORT_EXPLANATIONS.get(port, 'Unknown').split(' - ')[0],
                        "risk": "Low",
                        "explain": explain_port(port),
                        "remediation": ["No specific remediation steps found. Ensure the service is needed and properly configured."],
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
    try:
        user_settings = UserSettings.objects.get(user=request.user)
        api_key = user_settings.openai_api_key
    except UserSettings.DoesNotExist:
        api_key = None

    if not api_key:
        return JsonResponse({"reply": "OpenAI API key not found. Please add it in the settings to use the chatbot."})

    try:
        data = json.loads(request.body)
        message = data.get("message", "").lower()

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
        return JsonResponse({"error": "You have exceeded your usage limit for the chat service. Please check your plan and billing details."}, status=429)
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
    error_message = None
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
        error_message = f"An error occurred: {e}"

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