#!/usr/bin/env python3
import json, os, sys, time, requests
from lxml import etree

URL          = os.environ.get("URL")
POLL         = int(os.environ.get("POLL", "60"))
EVENT_TYPE   = os.environ.get("EVENT_TYPE", "emergencywa_alert")

HA_URL       = "http://supervisor/core/api"
SUP_TOKEN    = os.environ["SUPERVISOR_TOKEN"]  # provided by Supervisor
HEADERS      = {"Authorization": f"Bearer {SUP_TOKEN}", "Content-Type": "application/json"}

SEEN_PATH = "/data/seen.json"
try:
    seen = set(json.load(open(SEEN_PATH)))
except Exception:
    seen = set()

def save_seen():
    try:
        json.dump(sorted(list(seen)), open(SEEN_PATH, "w"))
    except Exception as e:
        print(f"warn: couldn't save seen: {e}", file=sys.stderr)

def fetch_xml():
    r = requests.get(URL, timeout=30)
    r.raise_for_status()
    return r.content

def parse_cap(xml_bytes):
    # Basic CAP parser for CAP 1.2 / CAP-AU
    ns = {"cap": "urn:oasis:names:tc:emergency:cap:1.2"}
    root = etree.fromstring(xml_bytes)
    alerts = root.findall(".//cap:alert", ns) or ([root] if root.tag.endswith("alert") else [])
    results = []
    for a in alerts:
        identifier = (a.findtext("cap:identifier", default="", namespaces=ns) or "").strip()
        sent       = (a.findtext("cap:sent", default="", namespaces=ns) or "").strip()
        msg_type   = (a.findtext("cap:msgType", default="", namespaces=ns) or "").strip()
        status     = (a.findtext("cap:status", default="", namespaces=ns) or "").strip()
        scope      = (a.findtext("cap:scope", default="", namespaces=ns) or "").strip()
        infos      = a.findall("cap:info", ns)

        # Take first info block for headline/desc (CAP-AU may have multiple)
        headline = description = category = severity = certainty = ""
        polygon = ""
        if infos:
            i = infos[0]
            headline    = (i.findtext("cap:headline", default="", namespaces=ns) or "").strip()
            description = (i.findtext("cap:description", default="", namespaces=ns) or "").strip()
            category    = (i.findtext("cap:category", default="", namespaces=ns) or "").strip()
            severity    = (i.findtext("cap:severity", default="", namespaces=ns) or "").strip()
            certainty   = (i.findtext("cap:certainty", default="", namespaces=ns) or "").strip()
            area = i.find("cap:area", ns)
            if area is not None:
                polygon = (area.findtext("cap:polygon", default="", namespaces=ns) or "").strip()

        results.append({
            "identifier": identifier,
            "sent": sent,
            "msg_type": msg_type,
            "status": status,
            "scope": scope,
            "headline": headline,
            "description": description,
            "category": category,
            "severity": severity,
            "certainty": certainty,
            "polygon": polygon,
        })
    return results

def post_event(event_type, payload):
    url = f"{HA_URL}/events/{event_type}"
    r = requests.post(url, headers=HEADERS, data=json.dumps(payload), timeout=30)
    if r.status_code >= 300:
        print(f"error: posting event failed {r.status_code}: {r.text}", file=sys.stderr)

def main():
    print(f"Starting Emergency WA CAP poller: {URL} every {POLL}s → event {EVENT_TYPE}", flush=True)
    while True:
        try:
            xml = fetch_xml()
            alerts = parse_cap(xml)
            for alert in alerts:
                key = f"{alert['identifier']}|{alert['sent']}"
                if key in seen:
                    continue
                post_event(EVENT_TYPE, alert)
                seen.add(key)
                save_seen()
        except Exception as e:
            print(f"poll error: {e}", file=sys.stderr)
        time.sleep(POLL)

if __name__ == "__main__":
    main()
