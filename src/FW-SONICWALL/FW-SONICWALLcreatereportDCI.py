import pandas as pd
import common.DCOreport as DCOreport
from common.DCOconfig import DCOconfig


def colorPortByExpectedStatus(row):
    if row["Expected Status"] == "Up" and row["Status"] == "Down":
        color = DCOreport.PASTEL_RED
    elif row["Expected Status"] == "Down" and row["Status"] == "Up":
        color = DCOreport.PASTEL_YELLOW
    elif row["Expected Status"] == "Up" and row["Status"] == "Up":
        color = DCOreport.PASTEL_GREEN
    else:
        color = ""
    return [color] * len(row)


def create_DCI(dcocfg, dcorpt):
    system = "FW-SONICWALL"

    for instance in dcocfg.instances(system):
        full_name = dcocfg.get_instance_full_name(system, instance)

        portSummary = DCOreport.csv_to_styleddf(
            system, instance, "portStatus", dcocfg, fixed=False
        )
        if (
            not portSummary.data.empty
            and (portSummary.data["Status"] != portSummary.data["Expected Status"]).any()
        ):
            portSummary = portSummary.apply(colorPortByExpectedStatus, axis=1)
            dcorpt.add_table(
                "Network", "Firewalls", full_name, "Port Status", portSummary, tableset="Summary2"
            )


if __name__ == "__main__":
    dcocfg = DCOconfig("config_encrypted.json")
    dcorpt = DCOreport.DCOreport("FW-SONICWALL")
    create_DCI(dcocfg, dcorpt)
    dcorpt.save_html("reports/FW-SONICWALLreportDCI.html")
