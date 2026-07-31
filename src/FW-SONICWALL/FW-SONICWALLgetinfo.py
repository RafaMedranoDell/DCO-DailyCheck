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

    def get(self, url):
        response = self.command("GET", url)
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

    def system_logs(self):
        return self.get("reporting/log/view")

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
