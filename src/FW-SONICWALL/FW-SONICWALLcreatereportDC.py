import common.functions as fn
import functools
import common.DCOreport as DCOreport
from common.DCOconfig import DCOconfig

color_status = functools.partial(
    DCOreport.key_color_value,
    key_color={
        "Critical": DCOreport.PASTEL_RED,
        "Major": DCOreport.PASTEL_ORANGE,
        "Warning": DCOreport.PASTEL_YELLOW,
        "OK": DCOreport.PASTEL_GREEN,
        "Yes": DCOreport.PASTEL_RED,
        "No": DCOreport.PASTEL_GREEN,
        "n/a": DCOreport.PASTEL_BLUE,
    },
)


def create_DC(dcocfg, dcorpt):
    system = "FW-SONICWALL"

    summaryDf = fn.systemSummary(system, "Firewall", "systemSummary", dcocfg)
    if not summaryDf.empty:
        summaryDfsty = DCOreport.table_base_styler(summaryDf, fixed=True)

        for instance in summaryDfsty.data.columns:
            summaryDfsty = DCOreport.apply_styler_map(
                summaryDfsty, color_status, subset=[instance]
            )

        dcorpt.add_table("Network", "", "", "Firewalls", summaryDfsty)


if __name__ == "__main__":
    dcocfg = DCOconfig("config_encrypted.json")
    dcorpt = DCOreport.DCOreport("DCO Daily Check report")
    create_DC(dcocfg, dcorpt)
    dcorpt.save_html("reports/FW-SONICWALLreportDC.html")
