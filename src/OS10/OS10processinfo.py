import logging
import re
from datetime import datetime, timedelta
import pandas as pd
import numpy as np
import common.functions as fn
import common.DCOreport as DCOreport
from common.DCOconfig import DCOconfig

# Global variable that defines the type of system this file works with
system = "OS10"

# Configure module logger
logger = fn.get_module_logger(__name__)

OS10_DATETIME_FMT = "%a %b %d %H:%M:%S %Y"

def process_alarm_summary(data, system, instance, dcocfg):
    # Alarm summary
    severity_order = ["critical", "major", "minor", "warning", "informational"]
    alarm_summary = pd.DataFrame(list(data.items()), columns=["Severity", "Count"])
    alarm_summary["Severity"] = alarm_summary["Severity"].str.replace("-count", "")
    alarm_summary = alarm_summary[alarm_summary["Severity"].isin(severity_order)]
    alarm_summary["Severity"] = alarm_summary["Severity"].str.title()
    severity_order_titled = [s.title() for s in severity_order]
    alarm_summary["Severity"] = pd.Categorical(alarm_summary["Severity"], categories=severity_order_titled, ordered=True)
    alarm_summary["Count"] = pd.to_numeric(alarm_summary["Count"], errors="coerce").fillna(0).astype(int)
    alarm_summary = alarm_summary.sort_values("Severity")

    alarm_summary = alarm_summary[alarm_summary["Count"] > 0]
    alarm_summary_status = fn.get_most_critical(alarm_summary, "Severity", ["Critical", "Major", "Minor", "Warning"], "OK")
    return alarm_summary_status

def process_event_history(data, system, instance, dcocfg):
    # Event history detail
    selected_columns = {
        'severity': 'Severity',
        'state': 'Status',
        'timestamp': 'Date',
        'description':'Description'
    }
    event_list = pd.DataFrame(data)
    event_list = event_list[event_list['state'].isin(['raised', 'cleared'])]
    event_list = event_list[event_list['severity'].isin(['critical', 'major', 'minor', 'warning', 'informational'])]
    event_list = fn.df_reformat_dates(event_list, ["timestamp"], OS10_DATETIME_FMT)
    event_list = event_list.reindex(columns=selected_columns.keys())
    event_list = event_list.rename(columns=selected_columns)
    event_list["Severity"] = event_list["Severity"].str.title()

    # Show only events from the last 7 days
    seven_days_ago = datetime.utcnow() - timedelta(days=7)
    event_list = fn.filter_by_time(event_list, "Date", fn.DCO_DATETIME_FMT, seven_days_ago)

    dcocfg.save_dataframe_to_csv(event_list, system, instance, "eventHistory")
    severity_counts = event_list['Severity'].value_counts().reset_index()
    event_history_status = fn.get_most_critical(severity_counts, "Severity", ["Critical", "Major", "Minor", "Warning"], "OK")
    return event_history_status

def process_active_alarms(data, system, instance, dcocfg):
    if not data:
        return "OK"
    selected_columns = {
        'severity': 'Severity',
        'source': 'Source',
        'name': 'Name',
        'description': 'Description',
        'detail-description': 'Detail Description',
        'raise-time': 'Raise Time',
        'acknowledge-time': 'Acknowledge Time',
        'acknowledged': 'Acknowledged'
    }
    active_alarms = pd.DataFrame(data)
    active_alarms = active_alarms[active_alarms['severity'].isin(['critical', 'major', 'minor', 'warning', 'informational'])]
    active_alarms = active_alarms.reindex(columns=selected_columns.keys())
    active_alarms = active_alarms.rename(columns=selected_columns)
    active_alarms["Severity"] = active_alarms["Severity"].str.title()
    dcocfg.save_dataframe_to_csv(active_alarms, system, instance, "activeAlarms")
    severity_counts = active_alarms['Severity'].value_counts().reset_index()
    return fn.get_most_critical(severity_counts, "Severity", ["Critical", "Major", "Minor", "Warning"], "OK")

def process_unit_state(data, system, instance, dcocfg):
    unitsdf = pd.DataFrame(data["dell-equipment:system"]["node"]["unit"])
    units_state = (unitsdf["unit-state"]=="up").all()
    return "OK" if units_state else "Critical"

def process_power_supplies(data, system, instance, dcocfg):
    powersupliesdf = pd.DataFrame(data["dell-equipment:system"]["node"]["power-supply"])
    powersuplies_state = (powersupliesdf["status"]=="up").all()
    # Save the DataFrame as a CSV
    dcocfg.save_dataframe_to_csv(powersupliesdf[['psu-id', 'status']], system, instance, "powersuplies")
    return "OK" if powersuplies_state else "Critical"

def process_fans(data, system, instance, dcocfg):
    node = data["dell-equipment:system"]["node"]
    fan_parts = []

    ## Power Supplies Fans
    if "power-supply" in node:
        powersupliesdf = pd.DataFrame(node["power-supply"])
        if "fan-info" in powersupliesdf.columns:
            ps_with_fans = powersupliesdf[powersupliesdf["fan-info"].apply(lambda x: isinstance(x, list) and len(x) > 0)].copy()
            if not ps_with_fans.empty:
                exploded_df = ps_with_fans.explode('fan-info')
                normalized_inner = pd.json_normalize(exploded_df['fan-info'])
                normalized_inner.index = exploded_df.index
                psfan_all = pd.concat([exploded_df[["psu-id"]], normalized_inner[["fan-id", "fan-status"]]], axis=1)
                psfan_all['container_id'] = 'Power Supply ' + psfan_all['psu-id'].astype(str)
                psfan_all = psfan_all[['container_id', 'fan-id', 'fan-status']]
                fan_parts.append(psfan_all)

    ## Fan Trays
    if "fan-tray" in node:
        fansdf = pd.DataFrame(node["fan-tray"])
        if "fan-info" in fansdf.columns:
            ft_with_fans = fansdf[fansdf["fan-info"].apply(lambda x: isinstance(x, list) and len(x) > 0)].copy()
            if not ft_with_fans.empty:
                exploded_df = ft_with_fans.explode('fan-info')
                normalized_inner = pd.json_normalize(exploded_df['fan-info'])
                normalized_inner.index = exploded_df.index
                trayfan_all = pd.concat([exploded_df[["fan-tray-id"]], normalized_inner[["fan-id", "fan-status"]]], axis=1)
                trayfan_all['container_id'] = 'Fan Tray ' + trayfan_all['fan-tray-id'].astype(str)
                trayfan_all = trayfan_all[['container_id', 'fan-id', 'fan-status']]
                fan_parts.append(trayfan_all)

    fan_all = pd.concat(fan_parts, ignore_index=True) if fan_parts else pd.DataFrame(columns=['container_id', 'fan-id', 'fan-status'])
    fan_state = (fan_all["fan-status"]=="up").all() if not fan_all.empty else True

    # Save the DataFrame as a CSV
    fan_all.rename(columns={'container_id':'Container', 'fan-id':'Fan ID', 'fan-status':'status'}, inplace=True)
    dcocfg.save_dataframe_to_csv(fan_all, system, instance, "fans")

    return "OK" if fan_state else "Critical"

def process_ports(data, system, instance, dcocfg):
    instance_info = dcocfg.instanceInfo(system, instance)
    expected_up = instance_info.get("ports_up", [])

    if not expected_up:
        return "n/a"

    def _normalize_port_name(name):
        """Normalize any OS10 port name to the canonical ethernet1/1/X form.

        Accepts inputs such as:
          - ethernet1/1/1, eth 1/1/1, Eth 1/1/1
          - phy-eth1/1/1
          - ethernet1/1/24:1 (sub-port suffix is stripped to use the base port)
        """
        name = name.strip().lower()
        name = re.sub(r"\s+", "", name)
        name = re.sub(r"^phy-eth", "ethernet", name)
        name = re.sub(r"^eth(ernet)?", "ethernet", name)
        if ":" in name:
            name = name.split(":")[0]
        return name

    def _port_sort_key(name):
        """Sort port names numerically by slot/port (e.g. 1/1/10 after 1/1/9)."""
        parts = name.replace("ethernet", "").split("/")
        return tuple(int(p) for p in parts if p)

    # Build a DataFrame from the ietf-interfaces:interfaces-state response
    interfaces = pd.DataFrame(data.get("interface", []))
    # Keep only physical Ethernet interfaces (exclude VLAN, LAG, etc.)
    interfaces = interfaces[interfaces["type"] == "iana-if-type:ethernetCsmacd"].copy()
    interfaces["port_name"] = interfaces["name"].apply(_normalize_port_name)

    # Normalize expected-up list to the same naming convention
    expected_up_norm = {_normalize_port_name(n) for n in expected_up}

    # Determine the set of all base ports present in interfaces-state plus any
    # expected ports that may not appear in the JSON (treat missing as down).
    all_port_names = sorted(set(interfaces["port_name"]).union(expected_up_norm), key=_port_sort_key)

    # Group sub-interfaces (e.g. breakout 24:1, 24:2) by base port. A base port
    # is considered up if any of its sub-interfaces is oper-status == up.
    # The description is taken from the first non-empty sub-interface description.
    is_up = {}
    descriptions = {}
    for port_name in all_port_names:
        sub = interfaces[interfaces["port_name"] == port_name]
        if sub.empty:
            is_up[port_name] = False
            descriptions[port_name] = ""
        else:
            is_up[port_name] = (sub["oper-status"] == "up").any()
            desc_series = sub.get("dell-ethernet:description", pd.Series(dtype=object))
            desc = desc_series.dropna().astype(str).str.strip()
            desc = desc[desc != ""]
            descriptions[port_name] = desc.iloc[0] if not desc.empty else ""

    port_status = pd.DataFrame({
        "Port name": all_port_names,
        "Description": [descriptions[p] for p in all_port_names],
        "Status": ["Up" if is_up[p] else "Down" for p in all_port_names],
        "Expected Status": ["Up" if p in expected_up_norm else "Down" for p in all_port_names]
    })

    # Check unexpected downs (expected up but actually down)
    unexpected_downs = port_status[(port_status["Status"] == "Down") & (port_status["Expected Status"] == "Up")]

    # Check unexpected ups (expected down but actually up)
    unexpected_ups = port_status[(port_status["Status"] == "Up") & (port_status["Expected Status"] == "Down")]

    # Filter out ports that are expected down and actually down (not actionable)
    port_status = port_status[~((port_status["Status"] == "Down") & (port_status["Expected Status"] == "Down"))]

    # Save the DataFrame as a CSV
    dcocfg.save_dataframe_to_csv(port_status[["Port name", "Description", "Status", "Expected Status"]], system, instance, "port_status")

    if not unexpected_downs.empty:
        return "Critical"
    elif not unexpected_ups.empty:
        return "Warning"
    else:
        return "OK"

def proccess_info(dcocfg):
    """
    Main function that coordinates all tasks by loading the configuration
    and processing the necessary data for each system and instance.

    This function processes system health, job group activities, activities that
    were not OK, and storage systems based on the configuration file and JSON data.
    """

    # Process each instance in the system
    logger.info(f'Process info from {system} systems')
    for instance in dcocfg.instances(system):
        logger.info(f'{system}: processing info from "{instance}"')

        # Hardware status
        logger.info(f'{system}/{instance}: Processing equipment/environment')
        unit_state = fn.process_if_not_empty(process_unit_state, system, instance, "equipment", dcocfg)
        logger.info(f'{system}/{instance}: Processing power supplies')
        fn.process_if_not_empty(process_power_supplies, system, instance, "equipment", dcocfg)
        logger.info(f'{system}/{instance}: Processing fans')
        fn.process_if_not_empty(process_fans, system, instance, "equipment", dcocfg)

        # Alarms
        logger.info(f'{system}/{instance}: Processing alarm summary')
        alarm_summary_status = fn.process_if_not_empty(process_alarm_summary, system, instance, "alarm-summary", dcocfg)
        logger.info(f'{system}/{instance}: Processing event history')
        event_history_status = fn.process_if_not_empty(process_event_history, system, instance, "event-history", dcocfg)
        logger.info(f'{system}/{instance}: Processing active alarms')
        fn.process_if_not_empty(process_active_alarms, system, instance, "active-alarms", dcocfg)

        # Ports
        logger.info(f'{system}/{instance}: Processing interfaces state')
        ports_status = fn.process_if_not_empty(process_ports, system, instance, "interfaces-state", dcocfg)

        instance_summary = [
            ["Unit State", unit_state],
            ["Ports", ports_status],
            ["Alarms", alarm_summary_status],
            ["Events", event_history_status]
        ]

        pd.DataFrame(instance_summary, columns=["TOR", instance])
        dcocfg.save_dataframe_to_csv(
            pd.DataFrame(instance_summary, columns=["TOR", instance]),
            system, instance, "systemSummary")
        #create final_csv
        # unify_csv_files(dcocfg, system, instance, csvPath)

if __name__ == '__main__':
    # Load configuration
    dcocfg = DCOconfig("config_encrypted.json")
    fn.setup_logging(dcocfg.fileTypePath("log"), f"{system}debug", level=logging.DEBUG)
    proccess_info(dcocfg)