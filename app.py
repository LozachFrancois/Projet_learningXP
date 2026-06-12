from flask import Flask, render_template, request, jsonify
from markupsafe import Markup
from math import radians, sin, cos, sqrt, atan2
import requests, os
from dotenv import load_dotenv
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from datetime import datetime


load_dotenv()

limiter = Limiter(get_remote_address, app=None)

app = Flask(__name__)
API_KEY  = os.environ["SNCF_API_KEY"]
ADEME_KEY = os.environ.get("ADEME_API_KEY", "")
BASE = "https://api.sncf.com/v1/coverage/sncf"

limiter.init_app(app)

@app.after_request
def security_headers(response):
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Permissions-Policy"] = "geolocation=(), microphone=(), camera=()"

    # Important si tu passes par HTTPS (Nginx)
    response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"

    return response

@app.before_request
def basic_security():
    # Bloque méthodes non utilisées
    if request.method not in ["GET", "POST"]:
        return jsonify({"error": "Method not allowed"}), 405

# ─── Couleurs lignes ────────────────────────────────────────────────────────
LINE_COLORS = {
    "A": "#e2001a", "B": "#4e81bd", "C": "#f5c300", "D": "#008b5e", "E": "#c3559f",
    "1": "#f5c300", "2": "#003da5", "3": "#837902", "3B": "#6ec4e8",
    "4": "#cf009e", "5": "#ff7e2e", "6": "#6eca97", "7": "#fa9ab5",
    "7B": "#6eca97", "8": "#e19bdf", "9": "#cdc900", "10": "#e3b32a",
    "11": "#8d5e2a", "12": "#007852", "13": "#6ec4e8", "14": "#62259d",
    "15": "#b90845", "16": "#f3a002", "17": "#c3d031", "18": "#6ebd45",
    "H": "#7b6b97", "J": "#c9a850", "K": "#8a5c1e", "L": "#7b3f98",
    "N": "#004e97", "P": "#f08220", "R": "#de5585", "U": "#b0459a",
    "TGV": "#e2001a", "INOUI": "#e2001a", "OUIGO": "#e2006a",
    "INTERCITES": "#1e4598", "TER": "#0d7c3d",
    "EUROSTAR": "#052b5a", "LYRIA": "#e2001a", "THALYS": "#aa0031",
}
RER_LINES   = {"A","B","C","D","E"}
METRO_LINES = {"1","2","3","3B","4","5","6","7","7B","8","9","10","11","12","13","14","15","16","17","18"}

def get_color(label):
    if not label: return "#444466"
    u = label.strip().upper()
    if u in LINE_COLORS: return LINE_COLORS[u]
    for k, v in LINE_COLORS.items():
        if k in u: return v
    return "#444466"

def get_letter(label):
    if not label: return "?"
    u = label.strip().upper()
    if "INOUI" in u: return "TGV"
    if "OUIGO" in u: return "OUI"
    if "INTERCIT" in u: return "IC"
    if "EUROSTAR" in u: return "ES"
    if "LYRIA" in u: return "LY"
    if "THALYS" in u: return "TH"
    if "TER" in u: return "TER"
    return label.strip()[:3]

def is_rer(label):
    return bool(label) and label.strip().upper() in RER_LINES

def is_metro(label):
    return bool(label) and label.strip().upper() in METRO_LINES

app.jinja_env.filters['line_color']  = lambda l: Markup(get_color(l))
app.jinja_env.filters['pill_letter'] = lambda l: Markup(get_letter(l))
app.jinja_env.filters['is_rer']      = is_rer
app.jinja_env.filters['is_metro']    = is_metro
app.jinja_env.filters['line_style']  = lambda l: Markup(f"background:{get_color(l)};")
app.jinja_env.filters['pill_style']  = lambda l: Markup(f"background:{get_color(l)};")

# ─── Helpers ────────────────────────────────────────────────────────────────
def sncf_get(endpoint, params={}):
    r = requests.get(f"{BASE}/{endpoint}", params=params, auth=(API_KEY, ""))
    r.raise_for_status()
    return r.json()

def resolve(q):
    data = sncf_get("places", {"q": q, "type[]": "stop_area", "count": 1})
    places = data.get("places", [])
    if not places:
        raise ValueError(f"Gare introuvable : '{q}'. Essayez un nom plus précis.")
    return places[0]["id"]

def resolve_with_coords(q):
    data = sncf_get("places", {"q": q, "type[]": "stop_area", "count": 1})
    places = data.get("places", [])
    if not places:
        raise ValueError(f"Gare introuvable : '{q}'.")
    p = places[0]
    coord = p.get("stop_area", {}).get("coord", {})
    return p["id"], float(coord.get("lat", 0)), float(coord.get("lon", 0))

def haversine_km(lat1, lon1, lat2, lon2):
    R = 6371
    dlat = radians(lat2 - lat1)
    dlon = radians(lon2 - lon1)
    a = sin(dlat/2)**2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(dlon/2)**2
    return R * 2 * atan2(sqrt(a), sqrt(1-a))

def ademe_co2_train(km):
    """Calcul CO2 officiel ADEME — ID 2 = TGV, retourne kg CO2e"""
    if not ADEME_KEY or km <= 0:
        return None
    try:
        r = requests.get(
            "https://impactco2.fr/api/v1/transport",
            params={"km": round(km), "transports": "2"},
            headers={"Authorization": f"Bearer {ADEME_KEY}"},
            timeout=4
        )
        r.raise_for_status()
        items = r.json().get("data", [])
        if items:
            return round(items[0].get("value", 0), 2)
    except:
        pass
    return None

def is_past_date(date_str):
    try:
        dt = datetime.strptime(date_str, "%Y%m%dT%H%M%S")
        return dt < datetime.now()
    except:
        return False

# ─── Routes ────────────────────────────────────────────────────────────────
@app.route("/")
def index():
    return render_template("index.html")

@app.route("/autocomplete")
def autocomplete():
    q = request.args.get("q", "")
    if len(q) < 2:
        return jsonify([])
    try:
        data = sncf_get("places", {"q": q, "type[]": "stop_area", "count": 6})
        return jsonify([{"name": p["name"], "id": p["id"]} for p in data.get("places", [])])
    except:
        return jsonify([])


def get_coords_from_id(place_id):
    print(f"get_coords_from_id called with: {place_id}")
    try:
        key = os.environ["SNCF_API_KEY"]
        # Construire l URL manuellement pour eviter l encodage des :
        base = "https://api.sncf.com/v1/coverage/sncf/stop_areas/"
        r = requests.get(base + place_id, auth=(key, ""))
        r.raise_for_status()
        areas = r.json().get("stop_areas", [])
        if areas:
            coord = areas[0].get("coord", {})
            return float(coord.get("lat", 0)), float(coord.get("lon", 0))
    except Exception as e:
        print(f"get_coords_from_id error for {place_id}: {e}")
    return 0, 0

@app.route("/search")
def search():
    q_from  = request.args.get("from", "").strip()
    q_to    = request.args.get("to", "").strip()
    
    #if not q_from or not q_to:
    #return render_template(
        #"results.html",
        #error="Veuillez renseigner une gare de départ et une gare d'arrivée.",
        #journeys=[],
        #q_from=q_from,
        #q_to=q_to
    #)

    from_id = request.args.get("from_id", "").strip()
    to_id   = request.args.get("to_id", "").strip()
    date    = request.args.get("date", "").strip() or "20260610T080000"
    
    # 🚫 blocage sécurité backend
    if is_past_date(date):
        return render_template(
            "results.html",
             error="❌ Impossible de rechercher dans le passé.",
             journeys=[],
             q_from=q_from,
             q_to=q_to,
             date=date
        )


    mode    = request.args.get("mode", "depart")

    try:
        # Résolution avec coordonnées pour le calcul ADEME
        from_lat = from_lon = to_lat = to_lon = 0
        if from_id:
            from_lat, from_lon = get_coords_from_id(from_id)
        if not from_id or (from_lat == 0 and from_lon == 0):
            from_id, from_lat, from_lon = resolve_with_coords(q_from)
        if to_id:
            to_lat, to_lon = get_coords_from_id(to_id)
        if not to_id or (to_lat == 0 and to_lon == 0):
            to_id, to_lat, to_lon = resolve_with_coords(q_to)

        # Distance vol d'oiseau × 1.2 (facteur sinuosité rail)
        dist_km = haversine_km(from_lat, from_lon, to_lat, to_lon) * 1.2
        print(f"DEBUG coords from=({from_lat},{from_lon}) to=({to_lat},{to_lon}) dist={dist_km}")
        ademe_co2 = ademe_co2_train(dist_km)
        print(f"DEBUG ademe={ademe_co2}")

        params = {
            "from": from_id, "to": to_id,
            "datetime": date, "disable_geojson": "true",
            "data_freshness": "realtime" if not is_past_date(date) else "base_schedule", "count": 6
        }
        if request.args.get("accessible") == "1":
            params["wheelchair"] = "true"
        if mode == "arrival":
            params["datetime_represents"] = "arrival"

        data = sncf_get("journeys", params)
        journeys = []

        for j in data.get("journeys", []):
            sections, trains = [], []
            for s in j.get("sections", []):
                stype = s.get("type", "")
                info  = s.get("display_informations", {})
                from_sp = s.get("from") or {}
                to_sp   = s.get("to") or {}
                sections.append({
                    "type": stype,
                    "dep": s.get("departure_date_time", ""),
                    "arr": s.get("arrival_date_time", ""),
                    "duration_min": s.get("duration", 0) // 60,
                    "from_name": from_sp.get("name", ""),
                    "to_name":   to_sp.get("name", ""),
                    "line":      info.get("label", ""),
                    "network":   info.get("network", ""),
                    "direction": info.get("direction", ""),
                })
                if stype == "public_transport":
                    trains.append({
                        "line": info.get("label",""), "network": info.get("network",""),
                        "dep": s.get("departure_date_time",""), "arr": s.get("arrival_date_time",""),
                    })

            sncf_co2 = round(j.get("co2_emission", {}).get("value", 0) / 1000, 2)
            # Priorité ADEME si disponible, sinon fallback SNCF
            co2_display = ademe_co2 if ademe_co2 is not None else sncf_co2
            co2_source  = "ADEME" if ademe_co2 is not None else "SNCF"

            journeys.append({
                "departure":    j.get("departure_date_time", ""),
                "arrival":      j.get("arrival_date_time", ""),
                "duration_min": j.get("duration", 0) // 60,
                "co2_value":    co2_display,
                "co2_source":   co2_source,
                "dist_km":      round(dist_km),
                "transfers":    j.get("nb_transfers", 0),
                "status":       j.get("status", ""),
                "tags":         j.get("tags", []),
                "trains":       trains,
                "sections":     sections,
            })

        return render_template("results.html", journeys=journeys, q_from=q_from, q_to=q_to, date=date)

    except Exception as e:
        return render_template("results.html", error=str(e), journeys=[], q_from=q_from, q_to=q_to, date=date)

@app.route("/disruptions")
def disruptions_page():
    return render_template("disruptions.html")


# ─── API JSON pour le refresh JS ──────────────────────────────────────────────
@app.route("/api/disruptions")
def api_disruptions():
    try:
        data = sncf_get("disruptions", {"count": 25})
        disruptions = []
        for d in data.get("disruptions", []):
            severity = d.get("severity", {}).get("effect", "UNKNOWN_EFFECT")
            if severity in ("NO_SERVICE", "SIGNIFICANT_DELAYS"):
                sev = "blocking" if severity == "NO_SERVICE" else "delays"
            else:
                sev = "info"

            msgs = d.get("messages", [])
            title = ""
            message = ""
            for m in msgs:
                ch = m.get("channel", {}).get("name", "")
                txt = m.get("text", "").strip()
                if not txt:
                    continue
                if ch in ("titre", "title", "summary") and not title:
                    title = txt
                elif not message:
                    message = txt
            if not title and message:
                title = message[:80]
                message = ""

            # Construire un titre depuis les données techniques si vide
            if not title:
                cause = d.get("cause", "")
                effect = d.get("severity", {}).get("name", "")
                stops = [
                    obj.get("pt_object", {}).get("name", "")
                    for obj in d.get("impacted_objects", [])
                    if obj.get("pt_object", {}).get("embedded_type") == "stop_area"
                ]
                trips = [
                    obj.get("pt_object", {}).get("name", "")
                    for obj in d.get("impacted_objects", [])
                    if obj.get("pt_object", {}).get("embedded_type") == "trip"
                ]
                if cause:
                    title = cause.capitalize()
                elif stops:
                    title = f"Impact sur {', '.join(stops[:2])}"
                elif trips:
                    # Nettoyer l'ID du train : garder juste le numero
                    import re
                    raw = trips[0]
                    num = re.search(r":(\d{5,6}):", raw)
                    train_num = num.group(1) if num else raw.split(":")[-2]
                    title = f"Train {train_num} affecté"
                elif effect:
                    title = effect.replace("_", " ").capitalize()
                else:
                    title = "Perturbation en cours"

            # Construire un message depuis les arrêts impactés
            if not message:
                # Gares impactées
                impacted_stops = []
                for obj in d.get("impacted_objects", []):
                    for stop in obj.get("impacted_stops", []):
                        name = stop.get("stop_point", {}).get("name", "")
                        effect = stop.get("stop_time_effect", "")
                        if name and effect:
                            impacted_stops.append(f"{name} ({effect})")
                if impacted_stops:
                    message = "Arrêts impactés : " + ", ".join(impacted_stops[:4])

                # Période si toujours vide
                if not message:
                    periods = d.get("application_periods", [])
                    if periods:
                        p = periods[0]
                        debut = p.get("begin", "")
                        fin = p.get("end", "")
                        message = f"Période : {debut[:8]} {debut[9:13]}h → {fin[:8]} {fin[9:13]}h"

            # Lignes affectées
            lines = ", ".join([
                pt.get("pt_object", {}).get("name", "")
                for pt in d.get("impacted_objects", [])
                if pt.get("pt_object", {}).get("embedded_type") == "line"
            ])[:60]

            disruptions.append({
                "title": title,
                "message": message,
                "severity": sev,
                "lines": lines
            })
        return jsonify({"disruptions": disruptions})
    except Exception as e:
        return jsonify({"disruptions": [], "error": str(e)})

@app.route("/api/journeys")
def api_journeys():
    q_from  = request.args.get("from", "").strip()
    q_to    = request.args.get("to", "").strip()
    from_id = request.args.get("from_id", "").strip()
    to_id   = request.args.get("to_id", "").strip()
    date    = request.args.get("date", "").strip() or "20260610T080000"
    
    if is_past_date(date):
        return jsonify({
            "error": "date_invalide",
            "journeys": []
       })
    
    mode    = request.args.get("mode", "depart")

    try:
        from_lat = from_lon = to_lat = to_lon = 0
        if not from_id:
            from_id, from_lat, from_lon = resolve_with_coords(q_from)
        else:
            from_lat, from_lon = get_coords_from_id(from_id)
        if not to_id:
            to_id, to_lat, to_lon = resolve_with_coords(q_to)
        else:
            to_lat, to_lon = get_coords_from_id(to_id)

        dist_km = haversine_km(from_lat, from_lon, to_lat, to_lon) * 1.2
        ademe_co2 = ademe_co2_train(dist_km)

        params = {
            "from": from_id, "to": to_id,
            "datetime": date, "disable_geojson": "true",
            "data_freshness": "realtime" if not is_past_date(date) else "base_schedule", "count": 6
        }
        if mode == "arrival":
            params["datetime_represents"] = "arrival"

        data = sncf_get("journeys", params)
        journeys = []

        for j in data.get("journeys", []):
            sections, trains = [], []
            for s in j.get("sections", []):
                stype = s.get("type", "")
                info  = s.get("display_informations", {})
                from_sp = s.get("from") or {}
                to_sp   = s.get("to") or {}
                sections.append({
                    "type": stype,
                    "dep": s.get("departure_date_time", ""),
                    "arr": s.get("arrival_date_time", ""),
                    "duration_min": s.get("duration", 0) // 60,
                    "from_name": from_sp.get("name", ""),
                    "to_name":   to_sp.get("name", ""),
                    "line":      info.get("label", ""),
                    "network":   info.get("network", ""),
                    "direction": info.get("direction", ""),
                })
                if stype == "public_transport":
                    trains.append({"line": info.get("label",""), "network": info.get("network","")})

            sncf_co2 = round(j.get("co2_emission", {}).get("value", 0) / 1000, 2)
            co2_display = ademe_co2 if ademe_co2 is not None else sncf_co2

            journeys.append({
                "departure":    j.get("departure_date_time", ""),
                "arrival":      j.get("arrival_date_time", ""),
                "duration_min": j.get("duration", 0) // 60,
                "co2_value":    co2_display,
                "co2_source":   "ADEME" if ademe_co2 is not None else "SNCF",
                "dist_km":      round(dist_km),
                "transfers":    j.get("nb_transfers", 0),
                "status":       j.get("status", ""),
                "tags":         j.get("tags", []),
                "trains":       trains,
                "sections":     sections,
            })

        return jsonify({"journeys": journeys})
    except Exception as e:
        return jsonify({"error": str(e), "journeys": []})

if __name__ == "__main__":
    app.run(debug=True, host='0.0.0.0', port=5000)
