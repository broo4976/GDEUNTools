"""
list_ag_at_not_in_tier.py
Author:         Brooke Reams (breams@esri.com)
Date:           May 5, 2025
Description:    Loops through all tiers in all tier groups to retrieve
                all asset groups and asset types and reports any asset
                groups\asset types in network, but not in tier.

Updates:


Versions:
ArcGIS Pro 3.4.3
Python 3.11.10
"""

import arcpy
import os

# Overwrite existing output
arcpy.env.overwriteOutput = 1
    

def get_assets(items: list) -> list:
    """Take in a list of device/juction/line objects and return
        list of strings: '{asset group code}\{asset type code}'

        Args:
            items (list): List of device/junction/line objects

        Returns:
            list: List of formatted strings of asset group code and
            asset type code
        """
    
    item_list = []
    for i in items:
        asset_types = i.assetTypes
        for at in asset_types:
            item_list.append(f"{i.assetGroupCode}\{at.assetTypeCode}")

    return item_list


def log_it(message: str):
    """Print string to console if script is run from IDE, or
        add message to GP window if script is run as a GP tool.

        Args:
            message (str): String that will be printed as message to user
        """
    
    print(message)
    arcpy.AddMessage(message)


# Get path to UN
un = arcpy.GetParameterAsText(0)
domain_network_name = arcpy.GetParameterAsText(1)
out_txt = arcpy.GetParameterAsText(2)

# Describe un object
desc = arcpy.Describe(un)

# Get list of domain networks
domain_networks = desc.domainNetworks

# Init dictionaries for storing domain network and tier data
domain_dict = {}
tier_dict = {}
# Init dictionaries for storing asset group and type codes/names
device_group_dict = {}
device_type_dict = {}
junction_group_dict = {}
junction_type_dict = {}
line_group_dict = {}
line_type_dict = {}

log_it("Getting asset groups and asset tags from each tier within each tier group")
for dn in domain_networks:
    if dn.domainNetworkName == domain_network_name:
        # Get tiers
        tiers = dn.tiers
        # Get all asset group\asset type in devices, junctions, and edges
        for t in tiers:
            tier_group_name = t.tierGroupName
            tier_dict[f"{tier_group_name}\{t.name}"] = []
            devices = t.validDevices
            junctions = t.validJunctions
            lines = t.validLines
            feat_type_dict = {"Devices": devices, "Junctions": junctions, "Lines": lines}
            for ft_name, ft in feat_type_dict.items():
                ft_list = get_assets(ft)
                tier_dict[f"{tier_group_name}\{t.name}"].append({ft_name: ft_list})

        # Get network devices
        network_devices = [i for i in dn.junctionSources if "device" in i.sourceName.lower()]
        if network_devices:
            device_list = []
            network_device = network_devices[0]
            asset_groups = network_device.assetGroups
            for ag in asset_groups:
                device_group_dict[ag.assetGroupCode] = ag.assetGroupName
                for at in ag.assetTypes:
                    device_type_dict[at.assetTypeCode] = at.assetTypeName
                    device_list.append(f"{ag.assetGroupCode}\{at.assetTypeCode}")
            domain_dict["Devices"] = device_list

        # Get network junctions
        network_junctions = [i for i in dn.junctionSources if "junction" in i.sourceName.lower() and "junctionobject" not in i.sourceName.lower()]
        if network_junctions:
            junction_list = []
            network_junction = network_junctions[0]
            asset_groups = network_junction.assetGroups
            for ag in asset_groups:
                junction_group_dict[ag.assetGroupCode] = ag.assetGroupName
                for at in ag.assetTypes:
                    junction_type_dict[at.assetTypeCode] = at.assetTypeName
                    junction_list.append(f"{ag.assetGroupCode}\{at.assetTypeCode}")
            domain_dict["Junctions"] = junction_list

        # Get network lines
        network_lines = [i for i in dn.edgeSources if "line" in i.sourceName.lower() and "subnetline" not in i.sourceName.lower()]
        if network_lines:
            line_list = []
            network_line = network_lines[0]
            asset_groups = network_line.assetGroups
            for ag in asset_groups:
                line_group_dict[ag.assetGroupCode] = ag.assetGroupName
                for at in ag.assetTypes:
                    line_type_dict[at.assetTypeCode] = at.assetTypeName
                    line_list.append(f"{ag.assetGroupCode}\{at.assetTypeCode}")
            domain_dict["Lines"] = line_list


# Check if tier dictionary has data
if tier_dict:
    log_it(f"Writing results to text file: {out_txt}")
    # Loop through tier data and write any missing asset groups/asset types to text file
    with open(out_txt, "w") as f_out:
        f_out.write("Listing non-participating asset groups and asset types by tier group and tier name\n\n")
        for k, v in tier_dict.items():
            f_out.write(f"{k}\n")
            for item_dict in v:
                for item_type, item_info in item_dict.items():
                    if item_type == "Devices":
                        f_out.write("\tDevices:\n")
                        for info in domain_dict["Devices"]:
                            if info not in item_info:
                                ag = device_group_dict[int(info.split("\\")[0])]
                                at = device_type_dict[int(info.split("\\")[1])]
                                f_out.write(f"\t\t{ag}\\{at}\n")
                    elif item_type == "Junctions":
                        f_out.write("\tJunctions:\n")
                        for info in domain_dict["Junctions"]:
                            if info not in item_info:
                                ag = junction_group_dict[int(info.split("\\")[0])]
                                at = junction_type_dict[int(info.split("\\")[1])]
                                f_out.write(f"\t\t{ag}\\{at}\n")
                    else:
                        f_out.write("\tLines:\n")
                        for info in domain_dict["Lines"]:
                            if info not in item_info:
                                ag = line_group_dict[int(info.split("\\")[0])]
                                at = line_type_dict[int(info.split("\\")[1])]
                                f_out.write(f"\t\t{ag}\\{at}\n")

    # Open text file
    os.startfile(out_txt)
else:
    log_it(f"There were no tier types found in domain network: {domain_network_name}")


                

