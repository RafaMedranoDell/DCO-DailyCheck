import csv
import io
import logging
import requests
import urllib3
import common.functions as fn
from common.DCOconfig import DCOconfig

system = "FW-SONICWALL"

logger = fn.get_module_logger(__name__)

# Sensitive keys from the system-status endpoint that must not be written to disk
SENSITIVE_STATUS_KEYS = {"authentication_code", "registration_code"}


def _redact_sensitive_status(data):
    """Remove sensitive keys from the system-status response before saving."""
    if isinstance(data, dict):
        for key in SENSITIVE_STATUS_KEYS:
            data.pop(key, None)
    return data

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

l = logging.getLogger("urllib3")
l.propagate = False


class FWSonicWallAPI:
    """
    SonicOS API client for FW-SONICWALL data collection.
    """

    def __init__(self, instance, api_port, username, password, cert_hash):
        self.instance = instance
        self.base_url = f"https://{instance}:{api_port}/api/sonicos"
        self.cert_hash = cert_hash

        requests.packages.urllib3.disable_warnings()

        self.session = requests.Session()
        self.session.auth = (username, password)
        self.session.verify = False
        self.session.headers.update({
            "Accept": "application/json",
            "Content-Type": "application/json"
        })

    def log(self, level, msg):
        logger.log(level, f"{system}/{self.instance}: {msg}")

    def command(self, method, url, **kwargs):
        full_url = "/".join((self.base_url, url.strip("/")))
        self.log(logging.DEBUG, f"{method} {full_url}")
        response = self.session.request(method, full_url, **kwargs)
        self.log(logging.DEBUG, f"status_code: {response.status_code}")
        return response

    def check_login(self):
        """
        POST /auth validates the credentials and returns a status object.
        The real response contains model, read_only, privilege, etc.
        """
        response = self.command("POST", "/auth")
        if response.status_code != requests.codes.ok:
            self.log(logging.ERROR, f"{response.status_code}:{response.text}")
            return None

        response_json = response.json()
        status = response_json.get("status", {})
        if not status.get("success"):
            self.log(logging.ERROR, f"Login failed: {status}")
            return None

        info = status.get("info", [{}])[0]
        self.log(
            logging.INFO,
            f"Login OK - model: {info.get('model')} read_only: {info.get('read_only')} privilege: {info.get('privilege')}"
        )
        return info

    def get(self, url, **kwargs):
        response = self.command("GET", url, **kwargs)
        if response.status_code != requests.codes.ok:
            self.log(logging.ERROR, f"{response.status_code}:{response.text}")
            return {}
        return response.json()

    def version(self):
        return self.get("version")

    def system_status(self):
        return self.get("reporting/status/system")

    def interfaces_status(self):
        return self.get("reporting/status/interfaces")

    # Map headers from the GUI/CSV export to the JSON keys used by processinfo.
    _CSV_HEADER_MAP = {
        "Time": "time",
        "ID": "id",
        "Category": "category",
        "Group": "group",
        "Event": "event",
        "Msg. Type": "msg_type",
        "Priority": "priority",
        "Ether Type": "ether_type",
        "Src. MAC": "src_mac",
        "Src. Vendor": "src_vendor",
        "Src. Int.": "src_int_",
        "Src. Zone": "src_zone",
        "Dst. MAC": "dst_mac",
        "Dst. Vendor": "dst_vendor",
        "Dst. Int.": "dst_int_",
        "Dst. Zone": "dst_zone",
        "Src. IP": "src_ip",
        "Src. Port": "src_port",
        "Src. Name": "src_name",
        "Src.NAT IP": "src_nat_ip",
        "Src.NAT Port": "src_nat_port",
        "In SPI": "in_spi",
        "Dst. IP": "dst_ip",
        "Dst. Port": "dst_port",
        "Dst. Name": "dst_name",
        "Dst.NAT IP": "dst_nat_ip",
        "Dst.NAT Port": "dst_nat_port",
        "Out SPI": "out_spi",
        "IP Protocol": "ip_protocol",
        "ICMP Type": "icmp_type",
        "ICMP Code": "icmp_code",
        "RX Bytes": "rx_bytes",
        "TX Bytes": "tx_bytes",
        "Access Rule": "access_rule",
        "NAT Policy": "nat_policy",
        "User Name": "user_name",
        "Session Time": "session_time",
        "Session Type": "session_type",
        "IDP Rule": "idp_rule",
        "IDP Priority": "idp_priority",
        "HTTP OP": "http_op",
        "URL": "url",
        "VPN Policy": "vpn_policy",
        "HTTP Result": "http_result",
        "Block Cat": "block_cat",
        "Application": "application",
        "FW Action": "fw_action",
        "DPI": "dpi",
        "Notes": "notes",
        "Message": "message",
        "HTTP Referer": "http_referer",
    }

    def _normalize_csv_header(self, header):
        if not header:
            return None
        return self._CSV_HEADER_MAP.get(header, header.strip().lower().replace(" ", "_").replace(".", "_"))

    def _csv_text_to_json(self, csv_text):
        """Convert a CSV string (GUI export format) into the same dict list used by the API."""
        if not csv_text or not csv_text.strip():
            return []
        rows = []
        f = io.StringIO(csv_text.strip(" \t\r\n\ufeff"))
        for row in csv.DictReader(f):
            entry = {}
            for col, val in row.items():
                if col is None:
                    continue
                key = self._normalize_csv_header(col)
                if key is None:
                    continue
                entry[key] = val if val != "" else None
            rows.append(entry)
        return rows

    def export_logs_csv(self):
        """Call the GUI-equivalent export endpoint and return the raw CSV text, or None on failure."""
        # The OpenAPI default Accept is application/json, but the GUI likely returns text/csv.
        for accept in ("text/csv", "application/json"):
            response = self.command("GET", "export/log/csv", headers={"Accept": accept})
            if response.status_code == requests.codes.ok:
                break
            self.log(logging.DEBUG, f"export/log/csv with Accept={accept} returned {response.status_code}")
        else:
            self.log(logging.ERROR, f"export/log/csv failed with both Accept headers")
            return None

        content_type = response.headers.get("Content-Type", "")
        self.log(logging.DEBUG, f"export/log/csv content-type: {content_type}")

        if "json" in content_type:
            try:
                data = response.json()
            except ValueError:
                return response.text
            status = data.get("status") if isinstance(data, dict) else None
            if isinstance(status, dict) and not status.get("success"):
                self.log(logging.ERROR, f"export/log/csv returned unsuccessful status: {data}")
                return None
            if isinstance(data, dict):
                # Some SonicOS versions may wrap the CSV in a string field.
                for value in data.values():
                    if isinstance(value, str) and ("Time" in value or "Category" in value):
                        return value
            self.log(logging.WARNING, f"export/log/csv JSON response did not contain CSV text: {data}")
            return None

        return response.text

    def system_logs(self):
        # Prefer the GUI export endpoint because /reporting/log/view is a live,
        # collapsed view that only returns the latest occurrence per event id.
        csv_text = self.export_logs_csv()
        if csv_text:
            logs = self._csv_text_to_json(csv_text)
            if logs:
                self.log(logging.INFO, f"Collected {len(logs)} system log row(s) from export/log/csv")
                return logs
            self.log(logging.WARNING, "export/log/csv returned empty CSV; falling back to reporting/log/view")
        else:
            self.log(logging.WARNING, "export/log/csv failed; falling back to reporting/log/view")
        return self._system_logs_view()

    def _system_logs_view(self):
        # Legacy live log view fallback. Returns one recent row per active event id.
        summary = self.get("reporting/log/view")
        if not isinstance(summary, list):
            return summary if summary else []

        def _log_key(entry):
            return (
                str(entry.get("time", "")),
                str(entry.get("id", "")),
                str(entry.get("category", "")),
                str(entry.get("priority", "")),
                str(entry.get("src_int_", "")),
                str(entry.get("dst_int_", "")),
                str(entry.get("src_ip", "")),
                str(entry.get("dst_ip", "")),
                str(entry.get("src_port", "")),
                str(entry.get("dst_port", "")),
                str(entry.get("message", "")),
            )

        all_logs = []
        seen = set()
        for entry in summary:
            key = _log_key(entry)
            if key not in seen:
                seen.add(key)
                all_logs.append(entry)

        event_ids = {entry.get("id") for entry in summary if entry.get("id") is not None}
        self.log(logging.DEBUG, f"Expanding {len(event_ids)} event id(s) from log view summary")
        for event_id in sorted(event_ids, key=lambda x: int(x) if isinstance(x, (int, str)) and str(x).isdigit() else 0):
            detail = self.get(f"reporting/log/view/id/{event_id}")
            if not isinstance(detail, list):
                continue
            self.log(logging.DEBUG, f"Event id {event_id}: {len(detail)} detail row(s)")
            for entry in detail:
                key = _log_key(entry)
                if key not in seen:
                    seen.add(key)
                    all_logs.append(entry)

        self.log(logging.INFO, f"Collected {len(all_logs)} system log row(s) from reporting/log/view ({len(summary)} summary, {len(all_logs) - len(summary)} expanded)")
        return all_logs

    def log_categories(self):
        return self.get("reporting/log/categories")

    def audit_logs(self):
        return self.get("log/audit/view")

    def logout(self):
        self.command("DELETE", "/auth")


def getinfo(dcocfg, **kwargs):
    logger.info(f"Getting info from {system} systems")

    for instance in dcocfg.instances(system):
        logger.info(f"{system}: getting info from '{instance}'")

        api_port, username, password, cert_hash = dcocfg.loginInfo(system, instance)

        if not fn.valid_certificate_fingerprint(instance, api_port, cert_hash, dcocfg, system, instance):
            continue

        api = FWSonicWallAPI(instance, api_port, username, password, cert_hash)

        if not api.check_login():
            logger.error(f"ERROR: Unable to login to '{instance}'.")
            continue

        logger.info(f"{system}/{instance}: Fetching version")
        dcocfg.save_json(api.version(), system, instance, "version")

        logger.info(f"{system}/{instance}: Fetching system status")
        system_status = _redact_sensitive_status(api.system_status())
        dcocfg.save_json(system_status, system, instance, "system-status")

        logger.info(f"{system}/{instance}: Fetching interfaces status")
        dcocfg.save_json(api.interfaces_status(), system, instance, "interfaces-status")

        logger.info(f"{system}/{instance}: Fetching system logs")
        dcocfg.save_json(api.system_logs(), system, instance, "system-logs")

        logger.info(f"{system}/{instance}: Fetching log categories")
        dcocfg.save_json(api.log_categories(), system, instance, "log-categories")

        logger.info(f"{system}/{instance}: Fetching audit logs")
        dcocfg.save_json(api.audit_logs(), system, instance, "audit-logs")

        api.logout()


if __name__ == "__main__":
    dcocfg = DCOconfig("config_encrypted.json")
    fn.setup_logging(dcocfg.fileTypePath("log"), f"{system}debug", level=logging.DEBUG)
    getinfo(dcocfg)
