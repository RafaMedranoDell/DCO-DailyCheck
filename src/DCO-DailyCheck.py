import argparse
from datetime import datetime, timedelta
import importlib
import logging
import os
import sys
from common.DCOconfig import DCOconfig
import common.DCOreport as DCOreport
from getpass import getpass
import common.functions as fn

# Script version and changelog
__version__ = "1.19.2"

CHANGELOG = [
    ("1.0",  "SCRIPT",  "Initial baseline version"),
    ("1.01", "PPCR",    "Improved job duration display to human-readable format (e.g. 1d 02h 30m)"),
    ("",     "PPCR",    "Fixed a report generation error in the Protection Jobs table"),
    ("1.02", "PPCR",    "Updated Policies table color coding based on last backup date"),
    ("1.03", "GETINFO", "Improved compatibility when passing parameters to collection modules"),
    ("1.04", "REPORTS", "Fixed display order of systems (Protection -> Storage -> Compute -> Network)"),
    ("1.05", "VC",      "Updated datastore capacity thresholds (Green<85%, Yellow 85-95%, Red>=95%)"),
    ("1.06", "SCRIPT",  "Added --version and --changelog arguments"),
    ("",     "DOCS", "Renamed and reorganized historical artifacts to match version numbers"),
    ("1.07", "VC",      "Fixed datastore status aggregation (define max_used before rating)"),
    ("1.08", "DOCS",    "Document WinPython dependencies and add requirements-verified list"),
    ("1.09", "DOCS",    "Clarify WinPython portable installation workflow"),
    ("1.10.0", "PPCR",  "Improved compatibility with PPCR 19.22 (v9 auth) and error reporting"),
    ("",       "PPCR",  "Implemented automatic username normalization (lowercase) for IAM"),
    ("",       "DOCS",  "Updated README.md with troubleshooting for upgrades and certs"),
    ("1.11.0", "VC",    "Expanded triggered alarms collection to include Folder-based objects (e.g. license alarms)"),
    ("",       "VC",    "Added acknowledged details (time and user) to DCI report alarms table"),
    ("",       "VC",    "New detailed Host Connectivity table in DCI for disconnected or powered-off hosts"),
    ("1.12.0", "DD",    "Increased replica collection limit from 20 to 100 to prevent data truncation"),
    ("1.13.0", "ESX",   "New ESX standalone module to monitor ESXi hosts without vCenter (SOAP/pyVmomi)"),
    ("1.14.0", "IDRAC", "Simplified iDRAC reports: consolidated 3-row DC summary and filtered DCI detail"),
    ("",       "IDRAC", "Added additional filter for LifeCycle Controller Log in DCI to show only non-OK entries"),
    ("",       "IDRAC", "Implemented row-level color coding for all logs (Critical=Red, Warning=Yellow) in DCI"),
    ("1.14.1", "DEPLOY",  "Fixed ESX module exclusion in deploy-pack.py script"),
    ("",       "DEPLOY",  "Added version prefix to the deployment package filename"),
    ("1.15.0", "CONFIG",  "Implemented Alias System for user-friendly instance names in reports"),
    ("",       "CONFIG",  "Updated config_tool.py to support alias management (--add, --modify, --list)"),
    ("",       "REPORTS", "Improved DCI headers to 'hostname (alias)' format for better technical reference"),
    ("1.15.1", "DOCS",    "Added MANUAL.md with usage guide for colleagues"),
    ("1.15.2", "PPCR",    "Fixed crash when a PPCR policy has no modification date (null modifiedDate)"),
    ("",       "PPCR",    "Hardened format_duration() to safely return 'N/A' for NaN/null/infinite values"),
    ("1.16.0", "CONFIG",  "Added auto-update capability for SSL certificate hashes with security toggle"),
    ("1.16.1", "DD",      "Increased precision of the capacity used percentage from 1 to 2 decimals"),
    ("",       "IDRAC",   "Fixed Log Status color for Warning to use standard pastel yellow"),
    ("",       "DD",      "Fixed System Alerts color mapping to display warnings in pastel yellow"),
    ("",       "DD",      "Fixed a crash in DDreportDCI caused by unhandled alert severities"),
    ("",       "DD",      "Optimized module by removing dead code and unused API calls for alerts and services"),
    ("1.16.2", "PPCR",    "Removed non-existent columns from Alert Detail and filtered Ready tasks from Protection Jobs"),
    ("1.16.3", "PPCR",    "Added storage alerts to System & Storage Alerts table in DC report"),
    ("1.16.4", "REPORTS",  "Updated DD field name from Filesystem Uptime to Last Filesystem Restart"),
    ("",       "REPORTS",  "Updated ESX field name from Host Health to ESXi Status"),
    ("",       "REPORTS",  "Reordered PPCR DC alert fields: Security Alerts before System & Storage Alerts"),
    ("",       "REPORTS",  "Reordered PPCR DC job fields: Protection Jobs before System Jobs"),
    ("1.17.0", "OS10",     "DC alarm severity uses Critical/Major/Minor/Warning/Informational (Acknowledged/Total excluded)"),
    ("",       "OS10",     "Added Active Alarms DCI table and updated color maps to include Minor"),
    ("",       "OS10",     "Renamed Alerts By Severity to Events History"),
    ("",       "OS10",     "Events History includes cleared events and excludes stateless"),
    ("",       "OS10",     "Extended Events History to major, minor, and informational severities"),
    ("",       "OS10",     "Title-cased event severity for correct DC summary status"),
    ("",       "OS10",     "Show Power Supplies and Fans DCI tables only when a component is not up"),
    ("",       "OS10",     "Removed Power Supplies and Fans rows from DC System Summary"),
    ("",       "OS10",     "Removed Temperatures DCI table and Temperature field"),
    ("",       "OS10",     "Removed System Summary and Alarm Summary tables from DCI report"),
    ("",       "OS10",     "Filtered Port Status DCI table to exclude expected-down and actually-down ports"),
    ("",       "OS10",     "Renamed OS10 alert references to alarms for terminology consistency"),
    ("1.17.1", "OS10",     "Fixed process_fans crash when power-supply has no fan-info"),
    ("",       "OS10",     "Use ietf-interfaces:interfaces-state for OS10 port status with ethernetX/Y/Z naming and descriptions"),
    ("1.17.2", "OS10",     "Show Port Status DCI table only when a port status differs from expected"),
    ("",       "OS10",     "Filter OS10 Event History to the last 7 days"),
    ("",       "OS10",     "Add step-by-step INFO logging in OS10processinfo"),
    ("",       "REPORTS",  "Change PASTEL_ORANGE text color from near-black to dark orange #a04000"),
    ("1.18.0", "CONFIG",   "Extend config_tool.py --modify to edit OS10 ports_up interactively"),
    ("",       "CONFIG",   "Validate, normalize, sort and show accepted-format hints for OS10 ports_up"),
    ("",       "CONFIG",   "Preserve existing password in config_tool.py --modify when the password prompt is left empty"),
    ("",       "OS10",     "Reuse common normalize_os10_port_name and os10_port_sort_key in OS10processinfo"),
    ("1.19.0", "FW-SONICWALL", "Initial SonicWall firewall module with getinfo, process, reportDC and reportDCI"),
    ("",       "CONFIG",       "Generic config_tool.py --modify editor for OS10 and FW-SONICWALL ports_up"),
    ("",       "FW-SONICWALL", "Redact authentication_code and registration_code before saving JSON"),
    ("",       "FW-SONICWALL", "Filter audit logs to the last 7 days relative to device system_time"),
    ("",       "DOCS",         "Introduce versioned manuals (MANUAL_vX.Y.Z.md) and update AGENTS.md"),
    ("",       "DEPLOY",       "Add FW-SONICWALL to deploy-pack.py product list"),
    ("1.19.1", "FW-SONICWALL", "Collect full system logs from GUI-equivalent export endpoint /export/log/csv"),
    ("",       "FW-SONICWALL", "Parse exported CSV into the same JSON format used by processinfo"),
    ("",       "FW-SONICWALL", "Keep reporting/log/view as fallback when export/log/csv is unavailable"),
    ("",       "FW-SONICWALL", "Filter system logs to the last 3 days relative to device system_time"),
    ("",       "FW-SONICWALL", "Robustly parse SonicWall timestamps with optional fractional seconds"),
    ("",       "FW-SONICWALL", "Trim system_logs.csv to Time, ID, Category, Priority and Message and sort newest first"),
    ("",       "FW-SONICWALL", "Reduce DC summary to Firewall Name, Serial Number, Firmware Version, Uptime, Restart Required, Ports, System Logs and Audit Logs"),
    ("",       "DOCS",         "Update FW-SONICWALL README, MANUAL_v1.19.1 and AGENTS.md with system-log conventions and reduced DC summary"),
    ("",       "DOCS",         "Document DC summary field conditions for OS10 and FW-SONICWALL in MANUAL_v1.19.1.md and module READMEs"),
    ("1.19.2", "PROCESS",      "Add code-review skill for structured pre-merge quality and release-readiness checks"),
    ("",       "PROCESS",      "Integrate code-review into git-commit-merge-tag-semver before final confirmation"),
    ("",       "DOCS",         "Document code-review conventions in AGENTS.md"),
]

# Get the logger for this module
logger = logging.getLogger(__name__)

def last_hours(arg):
    # Function to validate and convert --last parameter
    try:
        if arg.endswith('d'):
            hours = int(arg[:-1])*24
        elif arg.endswith('h'):
            hours = int(arg[:-1])
        else:
            hours = int(arg)
    except:
        raise argparse.ArgumentTypeError(f'{arg}')
    return hours

def create_parser():
    parser = argparse.ArgumentParser(description='DCO daily report script')
    parser.add_argument('-c', '--cfg', type=str, default='config_encrypted.json',
        help='Use an alternate configuration file (default=config_encrypted.json).')
    parser.add_argument('-l', '--list', action='store_true',
        help='List the system/instances in the configuration file.')
    parser.add_argument('-s', '--scope', type=str, default='',
        help='Run the script only for system or system/instance.')
    parser.add_argument('-p', '--phase',
        choices=['getinfo', 'process', 'reportDC', 'reportDCI'],
        nargs='+',
        default=['getinfo', 'process', 'reportDC', 'reportDCI'],
        help='Run only one phase of the script.')
    parser.add_argument('--last', type=last_hours, default=None,
        help="Number of hours (or days if followed by 'd') to look back")
    parser.add_argument('--email', action="store_true",
        help='Send the report by email.')
    parser.add_argument('-f', '--fmt',
       choices=['html', 'xls', 'all'],
       default='html',
       help='Save the report in one of the formats (default: html).')
    parser.add_argument('--split', action='store_true',
        help='Split DCI report in subreports by system type.')
    parser.add_argument('--numbers', action='store_true',
        help='Adds hierarchical numbering to the report.')
    parser.add_argument('--loglevel',
       choices=['error', 'warn', 'info', 'debug'],
       default='INFO',
       help='Set the logging level.')
    parser.add_argument('--version', action='store_true',
        help='Show the current script version and exit.')
    parser.add_argument('--changelog', action='store_true',
        help='Show a table of all changes per version and exit.')
    return parser

def process_phase(dcocfg, phase, **kwargs):
    """
        For a provided phase, load the modules for the systems present in the config file and execute the default function
        Provide the kargs arguments to the default function
    """

    """
    For each phase:
    - subfix: suffix needed to generate the module name (appended to the system name)
    - function: function name to call inside the module
    """
    phase_info = {
        "getinfo": {"subfix": "getinfo", "function": "getinfo" },
        "process": {"subfix": "processinfo", "function": "proccess_info" },
        "reportDC": {"subfix": "createreportDC", "function": "create_DC" },
        "reportDCI": {"subfix": "createreportDCI", "function": "create_DCI" }
    }
    if phase not in phase_info.keys():
        raise KeyError(f'Module type {phase} not found')

    for system in dcocfg.systems():
        logger.info(f'Running {phase} phase for {system} systems')
        try:
            # Dynamically import the module
            module_name = f'{system}.{system}{phase_info[phase]["subfix"]}'
            module = importlib.import_module(module_name)

            # Get the function for this phase type
            process_func = getattr(module, phase_info[phase]["function"])

            # Call the function with the with the configuration and the provided arguments
            process_func(dcocfg, **kwargs)
        except ImportError as e:
            logger.critical(f'Error importing module {module_name}: {e}')
        except Exception as e:
            # Catch any unhandled exception and log it
            logger.critical(e, exc_info=True)

def gen_report(dcocfg, dcorpt, fmt, rpt_name, gen_index):
    try:
        if fmt in ['all', 'html']:
            report_path = dcocfg.fileTypePath("html")
            dcorpt.save_html(os.path.join(report_path, f"{rpt_name}.html"), gen_index=gen_index)
        if fmt in ['all', 'xls']:
            report_path = dcocfg.fileTypePath("xlsx")
            dcorpt.save_xls(os.path.join(report_path, f"{rpt_name}.xlsx"), gen_index=gen_index)
    except Exception as e:
        # Catch any unhandled exception and log it
        logger.critical(e, exc_info=True)

def send_report(dcocfg, dcorpt, current_time, rpt_name):
    # Load info to send the email and generate the date/time subject
    customer = dcocfg.customerInfo()
    timestr_email = current_time.strftime("%Y-%m-%d %H:%M")

    logger.info(f'Sending {rpt_name}')
    dcorpt.send_email(
        f'{customer["name"]} {rpt_name} ({timestr_email})',
        customer["senderEmail"],
        customer["receiverEmail"],
        customer["smtpServer"],
        customer["smtpPort"])

if __name__ == "__main__":
    parser = create_parser()
    args = parser.parse_args()

    if args.version:
        print(f"DCO-DailyCheck v{__version__}")
        sys.exit()
    if args.changelog:
        print(f"{'Version':<10} {'Module':<10} {'Change'}")
        print("-" * 90)
        for version, module, change in CHANGELOG:
            print(f"{version:<10} {module:<10} {change}")
        sys.exit()

    current_time = datetime.now()
    # Generate date/time format to be used in file names
    timestr_fname = current_time.strftime("%Y%m%d_%H%M")

    # Load the configuration
    dcocfg = DCOconfig(args.cfg)

    # Setup logging
    fn.setup_logging(
        log_path=dcocfg.fileTypePath("log"),
        file_prefix=timestr_fname,
        level = getattr(logging, args.loglevel.upper()))

    # Remove old logs and reports
    fn.remove_logs(dcocfg, keep_days=14, keep_months=True)
    fn.remove_reports(dcocfg, keep_days=14, keep_months=True)

    # Filter system or instance if provided
    dcocfg.limit_to(args.scope)

    # Sanitize the scope to be used in report file names
    rpt_scope = args.scope.replace("/", "_").replace(".", "_") if args.scope else 'ALL'

    # Calculate the start time for filtering
    if args.last == None:
        # Include the weekend logs on Mondays, 24 the Tuesday to Sunday
        args.last = 72 if datetime.today().weekday() == 0 else 24
    dcocfg.set_param("script_start_time", current_time)
    dcocfg.set_param("start_time", current_time - timedelta(hours=args.last))

    # Option --list: list the systems/instances and exit
    if args.list:
        for system in dcocfg.systems():
            for instance in dcocfg.instances(system):
                print(f'{system}/{instance}')
        sys.exit()

    # Create the DC and DCI report objects
    dcorpt_dc = DCOreport.DCOreport("DCO Daily Check report")
    dcorpt_dci = DCOreport.DCOreport("DCO Daily Check Investigation report")

    # Add top level items in the desired order
    for header2 in ["Protection", "Storage", "Compute", "Network"]:
        dcorpt_dc.add_header2(header2)
        dcorpt_dci.add_header2(header2)

    # Process the phases with the present systems in the configuration
    if 'getinfo' in args.phase:
        dcocfg.delete_type("json")
        process_phase(dcocfg, "getinfo", hours_ago=args.last)
        dcocfg.archive_type("json", current_time)
        dcocfg.archive_cleanup("json")
    if 'process' in args.phase:
        dcocfg.delete_type("csv")
        process_phase(dcocfg, "process")
        dcocfg.archive_type("csv", current_time)
        dcocfg.archive_cleanup("csv")
    if 'reportDC' in args.phase:
        process_phase(dcocfg, "reportDC", dcorpt=dcorpt_dc)
        gen_report(dcocfg, dcorpt_dc, args.fmt, f'DCO_DCreport_{timestr_fname}_{rpt_scope}', args.numbers)
        if args.email:
            send_report(dcocfg, dcorpt_dc, current_time, 'DCO_Daily_Check_Automated')
    if 'reportDCI' in args.phase:
        process_phase(dcocfg, "reportDCI", dcorpt=dcorpt_dci)
        gen_report(dcocfg, dcorpt_dci, args.fmt, f'DCO_DCIreport_{timestr_fname}_{rpt_scope}', args.numbers)
        if not args.scope and args.split:
            for system in dcocfg.systems():
                system_rpt_dci = DCOreport.DCOreport(f"DCO Daily Check Investigation report for {system}")
                dcocfg.limit_to(system)
                process_phase(dcocfg, "reportDCI", dcorpt=system_rpt_dci)
                gen_report(dcocfg, system_rpt_dci, args.fmt, f'DCO_DCIreport_{timestr_fname}_{system}', args.numbers)
                dcocfg.remove_limit()
        if args.email:
            send_report(dcocfg, dcorpt_dci, current_time, 'DCO_Daily_Check_Investigation_Automated')
