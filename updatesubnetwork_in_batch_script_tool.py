# -*- coding: utf-8 -*-
import arcpy, csv, os, sys

arcpy.env.overwriteOutput = True

def add_msg(msg, level="INFO"):
    text = f"[{level}] {msg}"
    try:
        if level == "ERROR":
            arcpy.AddError(text)
        elif level == "WARNING":
            arcpy.AddWarning(text)
        else:
            arcpy.AddMessage(text)
    except Exception:
        print(text)

def iter_subnetwork_names(csv_file):
    with open(csv_file, newline='', encoding='utf-8-sig') as f:
        sample = f.read(1024)
        f.seek(0)
        try:
            has_header = csv.Sniffer().has_header(sample)
        except csv.Error:
            has_header = False

        if has_header:
            reader = csv.DictReader(f)
            # case-insensitive find
            field = None
            for fn in (reader.fieldnames or []):
                if fn and fn.strip().lower() == "subnetwork_name":
                    field = fn
                    break
            if not field:
                raise ValueError("CSV has a header but no 'subnetwork_name' column.")
            for row in reader:
                val = (row.get(field) or "").strip()
                if val:
                    yield val
        else:
            reader = csv.reader(f)
            for row in reader:
                if row and row[0].strip():
                    yield row[0].strip()

def unique(seq):
    seen = set()
    for x in seq:
        if x not in seen:
            seen.add(x)
            yield x

def main():
    # Read Script Tool parameters (indices must match your tool's parameter order)
    csv_path            = arcpy.GetParameterAsText(0)  # File (CSV)
    in_utility_network  = arcpy.GetParameterAsText(1)  # Dataset or String (UN path or name)
    domain_network      = arcpy.GetParameterAsText(2)  # String, default "Electric"
    tier                = arcpy.GetParameterAsText(3)  # String, default "Electric Distribution"
    include_barriers    = arcpy.GetParameterAsText(4)  # String, "INCLUDE_BARRIERS"/"EXCLUDE_BARRIERS"
    traversability      = arcpy.GetParameterAsText(5)  # String, "BOTH_JUNCTIONS_AND_EDGES", etc.
    cont_on_fail_bool   = arcpy.GetParameter(6)        # Boolean; True -> CONTINUE_ON_FAILURE

    # Map boolean to the GP enum string
    continue_on_failure = "CONTINUE_ON_FAILURE" if cont_on_fail_bool else "STOP_ON_FAILURE"

    if not os.path.isfile(csv_path):
        raise FileNotFoundError(f"CSV not found: {csv_path}")

    names = list(unique(iter_subnetwork_names(csv_path)))
    if not names:
        add_msg("No subnetwork names found in CSV.", level="WARNING")
        return

    total = len(names)
    add_msg(f"Found {total} subnetwork(s) to process.")

    for i, sn in enumerate(names, start=1):
        add_msg(f"({i}/{total}) Updating '{sn}'")
        try:
            arcpy.un.UpdateSubnetwork(
                in_utility_network=in_utility_network,
                domain_network=domain_network or "Electric",
                tier=tier or "Electric Distribution",
                all_subnetworks_in_tier="SPECIFIC_SUBNETWORK",
                subnetwork_name=sn,
                continue_on_failure=continue_on_failure,
                condition_barriers=None,
                function_barriers=None,
                include_barriers=include_barriers or "INCLUDE_BARRIERS",
                traversability_scope=traversability or "BOTH_JUNCTIONS_AND_EDGES",
                propagators=None
            )
        except Exception as ex:
            add_msg(f"Failed '{sn}': {ex}", level="WARNING")

if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        add_msg(str(e), level="ERROR")
        sys.exit(1)