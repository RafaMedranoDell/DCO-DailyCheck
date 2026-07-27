import functools
import pandas as pd
import common.DCOreport as DCOreport
from common.DCOconfig import DCOconfig

def colorRedNonZero(val):
    return DCOreport.PASTEL_RED if val != 0 else ''

def colorYellowNonZero(val):
    return DCOreport.PASTEL_YELLOW if val != 0 else ''

colorEventHistoryBySeverity = functools.partial(
    DCOreport.key_color_rows,
    column="Severity",
    key_color={
        "Critical": DCOreport.PASTEL_RED,
        "Major": DCOreport.PASTEL_ORANGE,
        "Minor": DCOreport.PASTEL_YELLOW,
        "Warning": DCOreport.PASTEL_YELLOW,
        "Informational": DCOreport.PASTEL_GREEN
    }
)

colorActiveAlarmsBySeverity = functools.partial(
    DCOreport.key_color_rows,
    column="Severity",
    key_color={
        "Critical": DCOreport.PASTEL_RED,
        "Major": DCOreport.PASTEL_ORANGE,
        "Minor": DCOreport.PASTEL_YELLOW,
        "Warning": DCOreport.PASTEL_YELLOW,
        "Informational": DCOreport.PASTEL_GREEN
    }
)

def colorByStatus(row):
    return DCOreport.key_color_rows(row, "status", key_color={"up": DCOreport.GREEN}, def_color=DCOreport.PASTEL_RED)

def colorPortByExpectedStatus(row):
    color = ''
    if row['Expected Status'] == "Up" and row['Status'] == "Down":
        color = DCOreport.PASTEL_RED
    elif row['Expected Status'] == "Down" and row['Status'] == "Up":
        color = DCOreport.PASTEL_YELLOW
    elif row['Expected Status'] == "Up" and row['Status'] == "Up":
        color = DCOreport.PASTEL_GREEN
    return [color] * len(row)

def create_DCI(dcocfg, dcorpt):
    system = "OS10"

    for instance in dcocfg.instances(system):
        full_name = dcocfg.get_instance_full_name(system, instance)
        powersuplies = DCOreport.csv_to_styleddf(system, instance,  "powersuplies", dcocfg)
        if not powersuplies.data.empty and (powersuplies.data["status"] != "up").any():
            powersuplies = powersuplies.apply(colorByStatus, axis=1)
            dcorpt.add_table("Network", "Switches", full_name, "Power Supplies", powersuplies, tableset="Summary2/col1")

        fans = DCOreport.csv_to_styleddf(system, instance,  "fans", dcocfg)
        if not fans.data.empty and (fans.data["status"] != "up").any():
            fans = fans.apply(colorByStatus, axis=1)
            dcorpt.add_table("Network", "Switches", full_name, "Fans", fans, tableset="Summary2/col1")

        portSummary = DCOreport.csv_to_styleddf(system, instance,  "port_status", dcocfg)
        if not portSummary.data.empty and (portSummary.data['Status'] != portSummary.data['Expected Status']).any():
            portSummary = portSummary.apply(colorPortByExpectedStatus, axis=1)
            dcorpt.add_table("Network", "Switches", full_name, "Port Status", portSummary, tableset="Summary2")

        eventHistory = DCOreport.csv_to_styleddf(system, instance,  "eventHistory", dcocfg)
        if not eventHistory.data.empty:
            eventHistory = DCOreport.column_wordwrap(eventHistory, ["Description"])
            eventHistory = eventHistory.apply(colorEventHistoryBySeverity, axis=1)
            dcorpt.add_table("Network", "Switches", full_name, "Events History", eventHistory, tableset="eventHistory")

        activeAlarms = DCOreport.csv_to_styleddf(system, instance,  "activeAlarms", dcocfg)
        if not activeAlarms.data.empty:
            activeAlarms = DCOreport.column_wordwrap(activeAlarms, ["Description", "Detail Description"])
            activeAlarms = activeAlarms.apply(colorActiveAlarmsBySeverity, axis=1)
            dcorpt.add_table("Network", "Switches", full_name, "Active Alarms", activeAlarms, tableset="activeAlarms")

if __name__ == "__main__":
    # Load configuration and create a report
    dcocfg = DCOconfig("config_encrypted.json")
    dcorpt = DCOreport.DCOreport("OS10")
    create_DCI(dcocfg, dcorpt)
    dcorpt.save_html("reports/OS10reportDCI.html")
