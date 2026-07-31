import logging
from datetime import datetime, timedelta
import pandas as pd
import common.functions as fn
from common.DCOconfig import DCOconfig

# Global variable that defines the type of system this file works with
system = "FW-SONICWALL"

# Configure module logger
logger = fn.get_module_logger(__name__)


def process_version(data, system, instance, dcocfg):
    """Extract relevant fields from version.json for the system summary."""
    return {
        "firmware_version": data.get("firmware_version", ""),
        "model": data.get("model", ""),
        "serial_number": data.get("serial_number", ""),
        "system_time": data.get("system_time", ""),
        "system_uptime": data.get("system_uptime", ""),
    }


def process_system_status(data, system, instance, dcocfg):
    """Extract relevant fields from system_status.json for the system summary."""
    # Defense in depth: ensure sensitive keys are never passed forward
    if isinstance(data, dict):
        for key in ("authentication_code", "registration_code"):
            data.pop(key, None)
    return {
        "firewall_name": data.get("firewall_name", ""),
        "model": data.get("model", ""),
        "firmware_version": data.get("firmware_version", ""),
        "system_time": data.get("system_time", ""),
        "up_time": data.get("up_time", ""),
        "primary_wan": data.get("primary_wan", ""),
        "current_connections": data.get("current_connections", ""),
        "max_connections": data.get("max_connections", ""),
        "connection_usage": data.get("connection_usage", ""),
        "restart_required": data.get("restart_required", False),
    }


def process_interfaces(data, system, instance, dcocfg):
    """Process interfaces_status.json into port_status.csv and return port status."""
    instance_info = dcocfg.instanceInfo(system, instance)
    expected_up = instance_info.get("ports_up", [])

    if not expected_up:
        logger.info(f"{system}/{instance}: no ports_up configured, skipping port status")
        return "n/a"

    interfaces = pd.DataFrame(data)

    # Preserve original display name and derive base name for matching
    interfaces["Display Name"] = interfaces["name"]
    interfaces["Interface"] = interfaces["name"].apply(fn.normalize_sonicwall_port_name)
    interfaces = interfaces.dropna(subset=["Interface"])

    # Normalize expected-up list to base names
    expected_up_norm = {fn.normalize_sonicwall_port_name(n) for n in expected_up}
    expected_up_norm.discard(None)

    # Determine actual and expected status
    interfaces["Status"] = interfaces["link_status"].apply(
        lambda x: "Up" if x and x != "No link" else "Down"
    )
    interfaces["Expected Status"] = interfaces["Interface"].apply(
        lambda x: "Up" if x in expected_up_norm else "Down"
    )

    # Filter out interfaces that are expected down and actually down (not actionable)
    interfaces = interfaces[
        ~((interfaces["Status"] == "Down") & (interfaces["Expected Status"] == "Down"))
    ].copy()

    # Sort by natural order: X1, X2, ..., X9, X10, ..., X21, X22, U0, MGMT
    interfaces = interfaces.sort_values(
        "Interface", key=lambda s: s.apply(fn.sonicwall_port_sort_key)
    ).reset_index(drop=True)

    # Select and rename final columns
    port_status = interfaces[["Interface", "Display Name", "ip_address", "Status", "Expected Status"]]
    port_status = port_status.rename(columns={"ip_address": "IP Address"})

    dcocfg.save_dataframe_to_csv(port_status, system, instance, "portStatus")

    unexpected_downs = port_status[
        (port_status["Status"] == "Down") & (port_status["Expected Status"] == "Up")
    ]
    unexpected_ups = port_status[
        (port_status["Status"] == "Up") & (port_status["Expected Status"] == "Down")
    ]

    if not unexpected_downs.empty:
        return "Critical"
    if not unexpected_ups.empty:
        return "Warning"
    return "OK"


def _priority_status(priority):
    """Map a SonicWall log priority to a summary status."""
    if not isinstance(priority, str):
        return "n/a"
    priority = priority.strip().lower()
    if priority == "error":
        return "Critical"
    if priority in ("alert", "warning"):
        return "Warning"
    if priority in ("information", "informational", "notice", "debug"):
        return "OK"
    return "n/a"


def process_system_logs(data, system, instance, dcocfg):
    """Process system_logs.json into system_logs.csv and return log status."""
    if not data:
        logger.info(f"{system}/{instance}: system logs are empty")
        return "n/a"

    logs = pd.DataFrame(data)

    # Rename columns for readability
    column_map = {
        "time": "Time",
        "id": "ID",
        "category": "Category",
        "priority": "Priority",
        "src_int_": "Source Interface",
        "dst_int_": "Destination Interface",
        "src_ip": "Source IP",
        "dst_ip": "Destination IP",
        "src_port": "Source Port",
        "dst_port": "Destination Port",
        "ip_protocol": "Protocol",
        "user_name": "User",
        "application": "Application",
        "notes": "Notes",
        "message": "Message",
    }
    logs = logs.rename(columns=column_map)

    # Parse timestamps and keep only entries from the last 7 days relative to the
    # firewall system_time. SonicWall timestamps may include fractional seconds.
    if "Time" in logs.columns:
        time_parsed = pd.to_datetime(
            logs["Time"], format="%m/%d/%Y %H:%M:%S.%f", errors="coerce"
        )
        time_parsed = time_parsed.fillna(
            pd.to_datetime(logs["Time"], format="%m/%d/%Y %H:%M:%S", errors="coerce")
        )
        logs["_time_dt"] = time_parsed

        reference_time = _parse_system_time(dcocfg, system, instance) or datetime.now()
        logs = logs[logs["_time_dt"] >= (reference_time - timedelta(days=7))].copy()

        dedup_cols = [
            col for col in [
                "Time", "ID", "Category", "Priority",
                "Source Interface", "Destination Interface",
                "Source IP", "Destination IP",
                "Source Port", "Destination Port",
                "Message",
            ] if col in logs.columns
        ]
        if dedup_cols:
            logs = logs.drop_duplicates(subset=dedup_cols, keep="first")

        logs["Time"] = logs["_time_dt"].dt.strftime(fn.DCO_DATETIME_FMT)
        logs = logs.drop(columns=["_time_dt"])

    # Ensure a consistent column order
    final_columns = [
        "Time", "ID", "Category", "Priority", "Source Interface",
        "Destination Interface", "Source IP", "Destination IP",
        "Source Port", "Destination Port", "Protocol", "User",
        "Application", "Notes", "Message",
    ]
    for col in final_columns:
        if col not in logs.columns:
            logs[col] = ""
    logs = logs[final_columns]

    dcocfg.save_dataframe_to_csv(logs, system, instance, "systemLogs")

    # Determine overall status from the most critical priority in the logs
    priorities = logs["Priority"].dropna().astype(str)
    if priorities.empty:
        return "n/a"
    status_order = {"OK": 0, "Warning": 1, "Critical": 2}
    return max((_priority_status(p) for p in priorities), key=lambda s: status_order.get(s, -1))


def _parse_system_time(dcocfg, system, instance):
    """Return the firewall's system_time as a datetime, or None on failure."""
    for data_type in ("system-status", "version"):
        try:
            data = dcocfg.load_json(system, instance, data_type)
            time_str = data.get("system_time") if data else None
            if time_str:
                return datetime.strptime(time_str, "%m/%d/%Y %H:%M:%S")
        except (FileNotFoundError, ValueError, TypeError):
            continue
    return None


def process_audit_logs(data, system, instance, dcocfg):
    """Process audit_logs.json into audit_logs.csv and return audit status."""
    if not data:
        logger.info(f"{system}/{instance}: audit logs are empty")
        return "n/a"

    reference_time = _parse_system_time(dcocfg, system, instance) or datetime.now()

    logs = pd.DataFrame(data)

    # Parse audit timestamps and keep only entries from the last 7 days
    if "time" in logs.columns:
        logs["_time_dt"] = pd.to_datetime(
            logs["time"], format="%H:%M:%S %b %d %Y", errors="coerce"
        )
        logs = logs[logs["_time_dt"] >= (reference_time - timedelta(days=7))].copy()
        logs = logs.drop(columns=["_time_dt"])

    if logs.empty:
        logger.info(f"{system}/{instance}: no audit logs in the last 7 days")
        return "OK"

    # Clean description (strip surrounding whitespace and optional single quotes)
    if "description" in logs.columns:
        logs["description"] = logs["description"].str.strip().str.strip("'")

    # Reformat timestamps
    logs = fn.df_reformat_dates(logs, ["time"], "%H:%M:%S %b %d %Y")

    # Rename/select columns for readability
    column_map = {
        "time": "Time",
        "id": "ID",
        "description": "Description",
        "old_value": "Old Value",
        "new_value": "New Value",
        "user": "User",
        "session": "Session",
        "mode": "Mode",
        "status": "Status",
        "failed_reason": "Failed Reason",
        "source": "Source",
        "destination": "Destination",
        "interface": "Interface",
    }
    logs = logs.rename(columns=column_map)

    final_columns = [
        "Time", "ID", "Description", "Old Value", "New Value",
        "User", "Session", "Mode", "Status", "Failed Reason",
        "Source", "Destination", "Interface",
    ]
    for col in final_columns:
        if col not in logs.columns:
            logs[col] = ""
    logs = logs[final_columns]

    dcocfg.save_dataframe_to_csv(logs, system, instance, "auditLogs")

    statuses = logs["Status"].dropna().astype(str).str.strip()
    if (statuses != "Succeeded").any():
        return "Critical"
    return "Warning"


def proccess_info(dcocfg):
    """Main function that coordinates all tasks for FW-SONICWALL."""
    logger.info(f"Processing {system} systems")

    for instance in dcocfg.instances(system):
        logger.info(f"{system}: processing info from '{instance}'")

        version_data = fn.process_if_not_empty(
            process_version, system, instance, "version", dcocfg
        )
        system_status_data = fn.process_if_not_empty(
            process_system_status, system, instance, "system-status", dcocfg
        )
        ports_status = fn.process_if_not_empty(
            process_interfaces, system, instance, "interfaces-status", dcocfg
        )
        system_logs_status = fn.process_if_not_empty(
            process_system_logs, system, instance, "system-logs", dcocfg
        )
        audit_logs_status = fn.process_if_not_empty(
            process_audit_logs, system, instance, "audit-logs", dcocfg
        )

        # Ensure dicts for summary construction
        if not isinstance(version_data, dict):
            version_data = {}
        if not isinstance(system_status_data, dict):
            system_status_data = {}

        restart_required = system_status_data.get("restart_required", False)
        restart_str = "Yes" if restart_required else "No"

        # Use system_status as primary source, fall back to version for model/firmware/uptime
        model = system_status_data.get("model") or version_data.get("model", "")
        firmware = system_status_data.get("firmware_version") or version_data.get("firmware_version", "")
        uptime = system_status_data.get("up_time") or version_data.get("system_uptime", "")

        instance_summary = [
            ["Firewall Name", system_status_data.get("firewall_name", "")],
            ["Serial Number", version_data.get("serial_number", "")],
            ["Model", model],
            ["Firmware Version", firmware],
            ["System Time", system_status_data.get("system_time", "")],
            ["Uptime", uptime],
            ["Primary WAN", system_status_data.get("primary_wan", "")],
            ["Restart Required", restart_str],
            ["Ports", ports_status],
            ["System Logs", system_logs_status],
            ["Threat Logs", "n/a"],
            ["Audit Logs", audit_logs_status],
            ["Log Categories", "n/a"],
        ]

        dcocfg.save_dataframe_to_csv(
            pd.DataFrame(instance_summary, columns=["Firewall", instance]),
            system,
            instance,
            "systemSummary",
        )


if __name__ == "__main__":
    dcocfg = DCOconfig("config_encrypted.json")
    fn.setup_logging(dcocfg.fileTypePath("log"), f"{system}debug", level=logging.DEBUG)
    proccess_info(dcocfg)
